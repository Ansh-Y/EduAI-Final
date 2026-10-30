import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.entities import StudentProgress, Section, Course, Enrollment, Certificate, User
from app.schemas.schemas import VideoProgressUpdate, StudentProgressResponse
from app.api.deps import get_current_user
from app.services.feedback_events import trigger_feedback_event
from app.services.certificate_generator import generate_certificate_pdf

router = APIRouter()

@router.post("/video")
def update_video_progress(
    update: VideoProgressUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    section = db.query(Section).filter(Section.id == update.section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    course = section.course
    duration = max(1.0, update.duration_seconds)
    watched = min(duration, max(0.0, update.watched_seconds))
    watch_pct = round((watched / duration) * 100.0, 1)

    progress = db.query(StudentProgress).filter(
        StudentProgress.student_id == current_user.id,
        StudentProgress.section_id == section.id
    ).first()

    if not progress:
        progress = StudentProgress(
            student_id=current_user.id,
            section_id=section.id,
            video_watched_seconds=watched,
            video_duration_seconds=duration,
            video_watch_percentage=watch_pct,
            is_video_completed=(watch_pct >= 80.0),
            is_unlocked=True
        )
        db.add(progress)
    else:
        # Don't decrease watched seconds
        if watched > progress.video_watched_seconds:
            progress.video_watched_seconds = watched
        progress.video_duration_seconds = duration
        progress.video_watch_percentage = max(progress.video_watch_percentage, watch_pct)
        if progress.video_watch_percentage >= 80.0:
            progress.is_video_completed = True
        progress.last_accessed_at = datetime.now(timezone.utc)

    db.commit()

    # Trigger FB-06 if reached >= 80%
    if progress.video_watch_percentage >= 80.0:
        trigger_feedback_event(
            db=db,
            event_type="FB-06",
            message=f"Section Lecture Completed: You watched {progress.video_watch_percentage}% of '{section.title}'.",
            student_id=current_user.id,
            course_id=course.id,
            section_id=section.id,
            create_notification=True
        )

        # Unlock next section if quiz is also passed!
        if progress.is_quiz_passed:
            next_sec = db.query(Section).filter(
                Section.course_id == course.id,
                Section.section_number == section.section_number + 1
            ).first()
            if next_sec:
                next_p = db.query(StudentProgress).filter(
                    StudentProgress.student_id == current_user.id,
                    StudentProgress.section_id == next_sec.id
                ).first()
                if not next_p:
                    next_p = StudentProgress(student_id=current_user.id, section_id=next_sec.id, is_unlocked=True)
                    db.add(next_p)
                else:
                    next_p.is_unlocked = True
                db.commit()

    # Check Course-level Completion for FB-07 and Certificate Generation
    all_sections = course.sections
    total_secs = len(all_sections)
    if total_secs > 0:
        completed_secs = db.query(StudentProgress).filter(
            StudentProgress.student_id == current_user.id,
            StudentProgress.section_id.in_([s.id for s in all_sections]),
            StudentProgress.video_watch_percentage >= 80.0,
            StudentProgress.is_quiz_passed == True
        ).count()

        if completed_secs == total_secs:
            # Student has passed all sections!
            enrollment = db.query(Enrollment).filter(
                Enrollment.student_id == current_user.id,
                Enrollment.course_id == course.id
            ).first()

            if enrollment and not enrollment.is_completed:
                enrollment.is_completed = True
                enrollment.completion_date = datetime.now(timezone.utc)
                db.commit()

                # Generate Certificate
                cert_code = f"EDU-{uuid.uuid4().hex[:8].upper()}"
                cert = Certificate(
                    certificate_code=cert_code,
                    student_id=current_user.id,
                    course_id=course.id,
                    institution_id=course.institution_id,
                    verification_hash=uuid.uuid4().hex
                )
                db.add(cert)
                db.commit()
                db.refresh(cert)

                # Generate real PDF certificate
                try:
                    inst_name = course.institution.name if course.institution else "EduAI University"
                    pdf_path = generate_certificate_pdf(
                        student_name=current_user.full_name,
                        course_title=course.title,
                        institution_name=inst_name,
                        certificate_code=cert_code,
                        issued_at=cert.issued_at
                    )
                    cert.pdf_url = f"/api/v1/certificates/download/{cert_code}"
                    db.commit()
                except Exception as e:
                    pass

                # Trigger FB-07
                trigger_feedback_event(
                    db=db,
                    event_type="FB-07",
                    message=f"Course Completed! You have earned your accredited Certificate of Completion for '{course.title}'.",
                    student_id=current_user.id,
                    course_id=course.id,
                    metadata_json={"certificate_code": cert_code, "link_url": "/certificates"},
                    create_notification=True
                )

    return {
        "section_id": section.id,
        "watch_percentage": progress.video_watch_percentage,
        "is_video_completed": progress.is_video_completed,
        "is_quiz_passed": progress.is_quiz_passed
    }

@router.get("/course/{course_id}")
def get_student_course_progress(
    course_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    sections_progress = {}
    for sec in course.sections:
        prog = db.query(StudentProgress).filter(
            StudentProgress.student_id == current_user.id,
            StudentProgress.section_id == sec.id
        ).first()

        # Section 1 is always unlocked
        is_unlocked = (sec.section_number == 1) or (prog.is_unlocked if prog else False)

        sections_progress[sec.id] = {
            "section_id": sec.id,
            "section_number": sec.section_number,
            "video_watched_seconds": prog.video_watched_seconds if prog else 0.0,
            "video_duration_seconds": prog.video_duration_seconds if prog else 600.0,
            "video_watch_percentage": prog.video_watch_percentage if prog else 0.0,
            "is_video_completed": prog.is_video_completed if prog else False,
            "is_quiz_passed": prog.is_quiz_passed if prog else False,
            "is_unlocked": is_unlocked
        }

    return {"course_id": course_id, "sections": sections_progress}
