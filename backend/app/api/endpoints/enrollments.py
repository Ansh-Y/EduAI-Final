from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models.entities import Enrollment, Course, StudentProgress, Section, User
from app.api.deps import get_current_user

router = APIRouter()

@router.get("/my")
def get_my_enrolled_courses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    enrollments = (
        db.query(Enrollment)
        .filter(Enrollment.student_id == current_user.id)
        .order_by(Enrollment.enrolled_at.asc())
        .all()
    )
    results = []
    seen_course_ids = set()

    for enr in enrollments:
        c = enr.course
        if not c or c.id in seen_course_ids:
            continue
        seen_course_ids.add(c.id)

        # Calculate overall progress percentage (distinct sections, capped at 100%)
        total_sections = len(c.sections)
        if total_sections == 0:
            pct = 0.0
        else:
            completed_sections = (
                db.query(StudentProgress.section_id)
                .filter(
                    StudentProgress.student_id == current_user.id,
                    StudentProgress.section_id.in_([s.id for s in c.sections]),
                    StudentProgress.video_watch_percentage >= 80.0,
                    StudentProgress.is_quiz_passed == True,
                )
                .distinct()
                .count()
            )
            pct = min(100.0, round((completed_sections / total_sections) * 100.0, 1))

        results.append({
            "enrollment_id": enr.id,
            "course_id": c.id,
            "title": c.title,
            "description": c.description,
            "subject_domain": c.subject_domain,
            "academic_level": c.academic_level,
            "teacher_name": c.teacher.full_name if c.teacher else "Faculty Member",
            "sections_count": total_sections,
            "progress_percentage": pct,
            "is_completed": enr.is_completed,
            "enrolled_at": enr.enrolled_at
        })

    return results

@router.post("/enroll/{course_id}")
def enroll_in_course(
    course_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == "student" and not course.is_published:
        raise HTTPException(status_code=403, detail="Cannot enroll in an unpublished course")

    existing = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == course_id
    ).first()

    if existing:
        return {"message": "Already enrolled in this course", "enrollment_id": existing.id}

    new_enr = Enrollment(
        institution_id=course.institution_id,
        student_id=current_user.id,
        course_id=course_id
    )
    db.add(new_enr)
    db.commit()
    db.refresh(new_enr)

    # Initialize Section 1 progress as unlocked
    sec1 = db.query(Section).filter(Section.course_id == course.id, Section.section_number == 1).first()
    if sec1:
        prog = db.query(StudentProgress).filter(
            StudentProgress.student_id == current_user.id,
            StudentProgress.section_id == sec1.id
        ).first()
        if not prog:
            db.add(StudentProgress(
                student_id=current_user.id,
                section_id=sec1.id,
                is_unlocked=True
            ))
            db.commit()

    return {"message": "Successfully enrolled in course", "enrollment_id": new_enr.id}
