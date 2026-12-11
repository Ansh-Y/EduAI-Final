import os
import shutil
import asyncio
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from pypdf import PdfReader

from app.core.database import get_db
from app.core.config import settings
from app.models.entities import (
    Course, Section, CourseSourceMaterial, GenerationJob, GeneratedArtifact,
    Department, Institution, User, Enrollment, Notification
)
from app.schemas.schemas import (
    CourseGenerationRequest, CourseUpdateRequest, CourseResponse, SectionResponse,
    GenerationJobResponse, CourseApprovalRequest
)
from app.api.deps import get_current_user, require_role
from app.services.pipeline_service import run_course_generation_pipeline, retry_failed_sections_pipeline
from app.services.feedback_events import trigger_feedback_event
from app.services.storage_service import storage_service

router = APIRouter()

@router.post("/generate", response_model=GenerationJobResponse)
async def generate_course_endpoint(
    request: CourseGenerationRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    inst_id = current_user.institution_id
    if not inst_id:
        default_inst = db.query(Institution).first()
        inst_id = default_inst.id if default_inst else "default-inst"

    # Find or use department
    dept = db.query(Department).filter(Department.institution_id == inst_id).first()
    dept_id = current_user.department_id or (dept.id if dept else None)
    
    if not dept_id:
        # Create default department if none exists for this institution
        dept = Department(
            institution_id=inst_id,
            name="School of Computing & Data Sciences",
            code="CS-DEPT"
        )
        db.add(dept)
        db.commit()
        db.refresh(dept)
        dept_id = dept.id

    # Create Course Record
    objectives_str = "\n".join(request.learning_objectives) if request.learning_objectives else None
    new_course = Course(
        institution_id=inst_id,
        department_id=dept_id,
        teacher_id=current_user.id,
        title=request.title,
        description=request.description or request.prompt[:350],
        subject_domain=request.subject_domain,
        target_audience=request.target_audience,
        academic_level=request.academic_level,
        semester_or_year=request.semester_or_year or "Semester 1",
        teaching_style=request.preferred_teaching_style,
        language=request.language,
        duration_hours=request.course_duration_hours,
        pedagogical_objectives=objectives_str,
        topics_list_json=request.topics_list or [],
        difficulty_preference=request.difficulty_preference or "Intermediate",
        assessment_preferences=request.assessment_preferences,
        additional_instructions=request.additional_instructions,
        is_published=False,
        approval_status="draft"
    )
    db.add(new_course)
    db.commit()
    db.refresh(new_course)

    # Create Generation Job Record
    job = GenerationJob(
        course_id=new_course.id,
        status="queued",
        progress_percent=5,
        current_task="Queued for AI curriculum and media generation"
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    if os.getenv("VERCEL"):
        # Serverless freezes background tasks after response, so execute pipeline inline
        await run_course_generation_pipeline(
            job.id,
            new_course.id,
            request.prompt,
            request.number_of_sections
        )
        db.refresh(job)
    else:
        # Launch background asynchronous pipeline locally
        background_tasks.add_task(
            run_course_generation_pipeline,
            job.id,
            new_course.id,
            request.prompt,
            request.number_of_sections
        )

    return job

@router.get("/jobs/{job_id}", response_model=GenerationJobResponse)
def get_job_status(job_id: str, db: Session = Depends(get_db)):
    job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Generation job not found")
    return job

def _set_unpublished_changes(course: Course, flag: bool) -> None:
    """Track unpublished edits on an already-published course inside syllabus_outline_json without altering DB schema."""
    outline = dict(course.syllabus_outline_json or {})
    outline["has_unpublished_changes"] = bool(flag)
    course.syllabus_outline_json = outline
    flag_modified(course, "syllabus_outline_json")


def _notify_course_audience(db: Session, course: Course, title: str, message: str, link_url: str, enrolled_only: bool = False) -> None:
    """Create non-blocking notifications for students when a course is published or updated."""
    try:
        if enrolled_only:
            student_ids = [
                row[0]
                for row in db.query(Enrollment.student_id).filter(Enrollment.course_id == course.id).all()
            ]
        else:
            student_ids = [
                row[0]
                for row in db.query(User.id)
                .filter(
                    User.institution_id == course.institution_id,
                    User.role == "student",
                    User.is_active == True,
                )
                .limit(50)
                .all()
            ]
        for sid in student_ids:
            db.add(
                Notification(
                    user_id=sid,
                    title=title,
                    message=message,
                    type="success",
                    link_url=link_url,
                )
            )
        db.commit()
    except Exception as exc:
        logger.warning("Failed to dispatch course notification: %s", exc)
        db.rollback()


@router.get("/", response_model=List[CourseResponse])
def list_courses(
    is_published: Optional[bool] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Course)
    # Multi-tenancy isolation
    if current_user.institution_id:
        query = query.filter(Course.institution_id == current_user.institution_id)

    if current_user.role == "teacher":
        query = query.filter(Course.teacher_id == current_user.id)
    elif current_user.role == "student":
        # Students only see published courses or enrolled courses
        query = query.filter(Course.is_published == True)
    
    if is_published is not None:
        query = query.filter(Course.is_published == is_published)

    courses = query.order_by(Course.created_at.desc()).all()
    
    result = []
    for c in courses:
        enrolled_count = db.query(Enrollment).filter(Enrollment.course_id == c.id).count()
        teacher_name = c.teacher.full_name if c.teacher else "Faculty Member"
        result.append(CourseResponse(
            id=c.id,
            institution_id=c.institution_id,
            department_id=c.department_id,
            teacher_id=c.teacher_id,
            title=c.title,
            description=c.description,
            subject_domain=c.subject_domain,
            target_audience=c.target_audience,
            academic_level=c.academic_level,
            semester_or_year=c.semester_or_year,
            teaching_style=c.teaching_style,
            language=c.language,
            duration_hours=c.duration_hours,
            is_published=c.is_published,
            approval_status=c.approval_status,
            approval_comment=c.approval_comment,
            has_unpublished_changes=bool((c.syllabus_outline_json or {}).get("has_unpublished_changes", False)),
            pedagogical_objectives=c.pedagogical_objectives,
            topics_list_json=c.topics_list_json,
            difficulty_preference=c.difficulty_preference,
            assessment_preferences=c.assessment_preferences,
            additional_instructions=c.additional_instructions,
            syllabus_outline_json=c.syllabus_outline_json,
            created_at=c.created_at,
            updated_at=c.updated_at,
            teacher_name=teacher_name,
            sections_count=len(c.sections),
            enrolled_count=enrolled_count
        ))
    return result

@router.get("/{course_id}", response_model=CourseResponse)
def get_course_detail(course_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if current_user.role == "student" and not course.is_published:
        enrolled = db.query(Enrollment).filter(Enrollment.course_id == course.id, Enrollment.student_id == current_user.id).first()
        if not enrolled:
            raise HTTPException(status_code=403, detail="This course is not published yet")

    sections_res = []
    for s in course.sections:
        artifacts_list = []
        for a in s.artifacts:
            artifacts_list.append({
                "id": a.id,
                "artifact_type": a.artifact_type,
                "file_url": a.file_url,
                "status": a.status,
                "content_json": a.content_json,
                "updated_at": a.updated_at,
            })
        sections_res.append(SectionResponse(
            id=s.id,
            course_id=s.course_id,
            section_number=s.section_number,
            module_title=s.module_title,
            title=s.title,
            duration_minutes=s.duration_minutes,
            bloom_level=s.bloom_level,
            exam_importance=s.exam_importance,
            is_unlocked_by_default=s.is_unlocked_by_default,
            generation_status=s.generation_status or "completed",
            generation_error=s.generation_error,
            word_count=s.word_count or 0,
            created_at=s.created_at,
            artifacts=artifacts_list
        ))

    enrolled_count = db.query(Enrollment).filter(Enrollment.course_id == course.id).count()
    teacher_name = course.teacher.full_name if course.teacher else "Faculty Member"

    return CourseResponse(
        id=course.id,
        institution_id=course.institution_id,
        department_id=course.department_id,
        teacher_id=course.teacher_id,
        title=course.title,
        description=course.description,
        subject_domain=course.subject_domain,
        target_audience=course.target_audience,
        academic_level=course.academic_level,
        semester_or_year=course.semester_or_year,
        teaching_style=course.teaching_style,
        language=course.language,
        duration_hours=course.duration_hours,
        is_published=course.is_published,
        approval_status=course.approval_status,
        approval_comment=course.approval_comment,
        has_unpublished_changes=bool((course.syllabus_outline_json or {}).get("has_unpublished_changes", False)),
        pedagogical_objectives=course.pedagogical_objectives,
        topics_list_json=course.topics_list_json,
        difficulty_preference=course.difficulty_preference,
        assessment_preferences=course.assessment_preferences,
        additional_instructions=course.additional_instructions,
        syllabus_outline_json=course.syllabus_outline_json,
        created_at=course.created_at,
        updated_at=course.updated_at,
        teacher_name=teacher_name,
        sections_count=len(course.sections),
        enrolled_count=enrolled_count,
        sections=sections_res
    )


@router.patch("/{course_id}")
def update_course_details(
    course_id: str,
    payload: CourseUpdateRequest,
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not permitted to edit another instructor's course")

    update_fields = payload.model_dump(exclude_unset=True)
    for k, v in update_fields.items():
        if hasattr(course, k):
            setattr(course, k, v)
    if course.is_published:
        _set_unpublished_changes(course, True)
    db.commit()
    db.refresh(course)
    return {
        "message": "Course details updated successfully",
        "course_id": course.id,
        "title": course.title,
        "has_unpublished_changes": bool((course.syllabus_outline_json or {}).get("has_unpublished_changes", False)),
    }


@router.post("/{course_id}/retry-failed")
async def retry_failed_course_chapters(
    course_id: str,
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not permitted to modify another instructor's course")
    return await retry_failed_sections_pipeline(course_id)

@router.post("/{course_id}/materials")
async def upload_course_materials(
    course_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    safe_name = f"{course_id[:8]}_{file.filename}"
    file_path = os.path.join(settings.UPLOADS_DIR, safe_name)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(file_path)
    storage_service.upload_file(file_path, f"uploads/{safe_name}", file.content_type or "application/octet-stream")

    # Extract text if PDF or text
    extracted_text = ""
    if file.filename.lower().endswith(".pdf"):
        try:
            reader = PdfReader(file_path)
            for page in reader.pages[:10]:
                extracted_text += page.extract_text() or ""
        except Exception as e:
            logger.warning(f"Failed to extract PDF text: {e}")
    else:
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                extracted_text = f.read(50000)
        except Exception:
            pass

    material = CourseSourceMaterial(
        course_id=course.id,
        filename=file.filename,
        file_path=file_path,
        file_size=file_size,
        mime_type=file.content_type,
        extracted_text=extracted_text
    )
    db.add(material)
    db.commit()
    db.refresh(material)

    return {
        "id": material.id,
        "filename": material.filename,
        "size": material.file_size,
        "extracted_chars": len(extracted_text)
    }

@router.post("/{course_id}/publish")
def publish_course_endpoint(
    course_id: str,
    direct: bool = False,
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not permitted to publish another faculty member's course")

    # If Admin or explicit direct publish by teacher, publish immediately to students.
    # Default teacher call (direct=False) preserves HOD review submission flow.
    if current_user.role == "admin" or direct:
        if len(course.sections) == 0:
            raise HTTPException(status_code=400, detail="Add at least one chapter before publishing the course.")
        course.is_published = True
        course.approval_status = "approved"
        _set_unpublished_changes(course, False)
        db.commit()
        _notify_course_audience(
            db,
            course,
            title=f"New Course Available: {course.title}",
            message=f"{course.teacher.full_name if course.teacher else 'Faculty'} published '{course.title}' ({len(course.sections)} chapters).",
            link_url=f"/courses/{course.id}",
            enrolled_only=False,
        )
    else:
        course.approval_status = "pending_approval"
        db.commit()

    return {
        "status": course.approval_status,
        "is_published": course.is_published,
        "has_unpublished_changes": bool((course.syllabus_outline_json or {}).get("has_unpublished_changes", False)),
        "message": "Course submitted to Department Head for review." if course.approval_status == "pending_approval" else "Course published live to students.",
    }


@router.post("/{course_id}/publish-updates")
def publish_course_updates_endpoint(
    course_id: str,
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    """Publish faculty edits made to an already-published course while preserving student progress & quiz attempts."""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not permitted to update another faculty member's course")
    if len(course.sections) == 0:
        raise HTTPException(status_code=400, detail="Course must contain at least one chapter.")

    course.is_published = True
    course.approval_status = "approved"
    _set_unpublished_changes(course, False)
    db.commit()

    # Sync PDF/DOCX notes files for all sections using current branding and edited content
    inst_name = (course.institution.name if course.institution else None) or "Demo University"
    subj_domain = course.subject_domain or ""
    from app.services.pdf_generator import generate_notes_pdf
    from app.services.docx_generator import generate_notes_docx

    for sec in course.sections:
        script_art = (
            db.query(GeneratedArtifact)
            .filter(GeneratedArtifact.section_id == sec.id, GeneratedArtifact.artifact_type == "script")
            .first()
        )
        if script_art and script_art.content_json:
            pdf_file = f"notes_{course.id[:8]}_sec_{sec.section_number}.pdf"
            docx_file = f"notes_{course.id[:8]}_sec_{sec.section_number}.docx"
            try:
                generate_notes_pdf(course.title, sec.title, script_art.content_json, pdf_file, inst_name, subj_domain)
                generate_notes_docx(course.title, sec.title, script_art.content_json, docx_file, inst_name, subj_domain)
            except Exception as note_err:
                logger.warning("Notes sync during publish-updates failed for sec %s: %s", sec.id, note_err)

    _notify_course_audience(
        db,
        course,
        title=f"Course Updated: {course.title}",
        message="Your instructor published new updates to syllabus notes, chapters, or assessments.",
        link_url=f"/courses/{course.id}",
        enrolled_only=True,
    )

    return {
        "status": course.approval_status,
        "is_published": course.is_published,
        "has_unpublished_changes": False,
        "message": "Updated published course is now live for students (existing progress preserved).",
    }

@router.post("/{course_id}/approve")
def approve_course_endpoint(
    course_id: str,
    request: CourseApprovalRequest,
    current_user: User = Depends(require_role(["hod", "admin"])),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == "hod" and current_user.institution_id != course.institution_id:
        raise HTTPException(status_code=403, detail="Cannot approve courses outside your institution")

    if request.status == "approved":
        course.is_published = True
        course.approval_status = "approved"
    else:
        course.is_published = False
        course.approval_status = "rejected"

    course.approval_comment = request.comment
    db.commit()
    return {
        "status": course.approval_status,
        "is_published": course.is_published,
        "comment": course.approval_comment
    }

@router.delete("/{course_id}")
def delete_course_endpoint(
    course_id: str,
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not permitted to delete another faculty member's course")
    db.delete(course)
    db.commit()
    return {"message": "Course deleted successfully"}

# Static file serving for notes and media
@router.get("/notes/{filename}")
def download_note_file(filename: str, inline: bool = False, db: Session = Depends(get_db)):
    safe_name = os.path.basename(filename)
    file_path = os.path.join(settings.NOTES_DIR, safe_name)
    art = db.query(GeneratedArtifact).filter(GeneratedArtifact.file_url.endswith(safe_name)).first()
    inst_name = "Demo University"
    subj_domain = ""
    needs_regen = not os.path.exists(file_path)

    if art and art.section and art.section.course:
        course = art.section.course
        inst_name = (course.institution.name if course.institution else None) or "Demo University"
        subj_domain = course.subject_domain or ""
        recorded_inst = (art.content_json or {}).get("institution_name") if isinstance(art.content_json, dict) else None
        if recorded_inst and recorded_inst != inst_name:
            needs_regen = True

    if needs_regen:
        # Attempt on-the-fly generation or refresh with current university branding
        if art and art.section:
            sec = art.section
            course = sec.course
            script_art = db.query(GeneratedArtifact).filter(
                GeneratedArtifact.section_id == sec.id,
                GeneratedArtifact.artifact_type == "script"
            ).first()
            s_data = (script_art.content_json if script_art and script_art.content_json else {
                "title": sec.title,
                "bloom_level": sec.bloom_level,
                "exam_importance": sec.exam_importance,
                "learning_objectives": ["Understand core mechanisms"],
                "concepts": [],
                "summary": "Core summary."
            })
            if safe_name.endswith(".pdf"):
                from app.services.pdf_generator import generate_notes_pdf
                generate_notes_pdf(course.title, sec.title, s_data, safe_name, inst_name, subj_domain)
            elif safe_name.endswith(".docx"):
                from app.services.docx_generator import generate_notes_docx
                generate_notes_docx(course.title, sec.title, s_data, safe_name, inst_name, subj_domain)
            art.content_json = {**(art.content_json or {}), "institution_name": inst_name, "filename": safe_name}
            db.commit()

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Note file not found")
    media_type = "application/pdf" if safe_name.endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if inline:
        return FileResponse(
            file_path,
            media_type=media_type,
            headers={"Content-Disposition": f'inline; filename="{safe_name}"'}
        )
    return FileResponse(file_path, media_type=media_type, filename=safe_name)

@router.get("/media/{filename}")
def stream_media_file(filename: str):
    safe_name = os.path.basename(filename)
    candidates = [
        (os.path.join(settings.MEDIA_DIR, safe_name), f"media/{safe_name}"),
        (os.path.join(settings.MEDIA_DIR, "slides", safe_name), f"media/slides/{safe_name}"),
        (os.path.join(settings.MEDIA_DIR, "voices", safe_name), f"media/voices/{safe_name}"),
        (os.path.join(settings.MEDIA_DIR, "portraits", safe_name), f"media/portraits/{safe_name}"),
    ]
    file_path = next((p for p, _ in candidates if os.path.exists(p)), None)
    if not file_path and storage_service.is_configured():
        for local_dest, s3_key in candidates:
            if storage_service.download_file(s3_key, local_dest):
                file_path = local_dest
                break
    if not file_path:
        raise HTTPException(status_code=404, detail="Media file not found")
    lower = safe_name.lower()
    if lower.endswith(".mp4"):
        media_type = "video/mp4"
    elif lower.endswith(".vtt"):
        media_type = "text/vtt"
    elif lower.endswith(".png"):
        media_type = "image/png"
    elif lower.endswith((".jpg", ".jpeg")):
        media_type = "image/jpeg"
    elif lower.endswith(".wav"):
        media_type = "audio/wav"
    else:
        media_type = "audio/mpeg"
    return FileResponse(file_path, media_type=media_type, filename=safe_name)
