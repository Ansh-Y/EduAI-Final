import os
import shutil
import asyncio
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pypdf import PdfReader

from app.core.database import get_db
from app.core.config import settings
from app.models.entities import (
    Course, Section, CourseSourceMaterial, GenerationJob, GeneratedArtifact,
    Department, Institution, User, Enrollment
)
from app.schemas.schemas import (
    CourseGenerationRequest, CourseResponse, SectionResponse,
    GenerationJobResponse, CourseApprovalRequest
)
from app.api.deps import get_current_user, require_role
from app.services.pipeline_service import run_course_generation_pipeline
from app.services.feedback_events import trigger_feedback_event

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
    new_course = Course(
        institution_id=inst_id,
        department_id=dept_id,
        teacher_id=current_user.id,
        title=request.title,
        description=request.description or request.prompt[:300],
        subject_domain=request.subject_domain,
        target_audience=request.target_audience,
        academic_level=request.academic_level,
        teaching_style=request.preferred_teaching_style,
        language=request.language,
        duration_hours=request.course_duration_hours,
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
            academic_level=c.academic_level,
            teaching_style=c.teaching_style,
            language=c.language,
            duration_hours=c.duration_hours,
            is_published=c.is_published,
            approval_status=c.approval_status,
            approval_comment=c.approval_comment,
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

    sections_res = []
    for s in course.sections:
        artifacts_list = []
        for a in s.artifacts:
            artifacts_list.append({
                "id": a.id,
                "artifact_type": a.artifact_type,
                "file_url": a.file_url,
                "status": a.status,
                "content_json": a.content_json
            })
        sections_res.append(SectionResponse(
            id=s.id,
            course_id=s.course_id,
            section_number=s.section_number,
            title=s.title,
            duration_minutes=s.duration_minutes,
            bloom_level=s.bloom_level,
            exam_importance=s.exam_importance,
            is_unlocked_by_default=s.is_unlocked_by_default,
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
        academic_level=course.academic_level,
        teaching_style=course.teaching_style,
        language=course.language,
        duration_hours=course.duration_hours,
        is_published=course.is_published,
        approval_status=course.approval_status,
        approval_comment=course.approval_comment,
        created_at=course.created_at,
        updated_at=course.updated_at,
        teacher_name=teacher_name,
        sections_count=len(course.sections),
        enrolled_count=enrolled_count,
        sections=sections_res
    )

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
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # If Admin, publish directly. If Teacher, submit for HOD approval
    if current_user.role == "admin":
        course.is_published = True
        course.approval_status = "approved"
    else:
        course.approval_status = "pending_approval"

    db.commit()
    return {
        "status": course.approval_status,
        "is_published": course.is_published,
        "message": "Course submitted to Department Head for review." if course.approval_status == "pending_approval" else "Course published successfully."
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
    file_path = os.path.join(settings.NOTES_DIR, filename)
    if not os.path.exists(file_path):
        # Attempt on-the-fly generation from DB if file missing on ephemeral /tmp storage
        art = db.query(GeneratedArtifact).filter(GeneratedArtifact.file_url.endswith(filename)).first()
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
            if filename.endswith(".pdf"):
                from app.services.pdf_generator import generate_notes_pdf
                generate_notes_pdf(course.title, sec.title, s_data, filename)
            elif filename.endswith(".docx"):
                from app.services.docx_generator import generate_notes_docx
                generate_notes_docx(course.title, sec.title, s_data, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Note file not found")
    media_type = "application/pdf" if filename.endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if inline:
        return FileResponse(
            file_path,
            media_type=media_type,
            headers={"Content-Disposition": f'inline; filename="{filename}"'}
        )
    return FileResponse(file_path, media_type=media_type, filename=filename)

@router.get("/media/{filename}")
def stream_media_file(filename: str):
    file_path = os.path.join(settings.MEDIA_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Media file not found")
    media_type = "video/mp4" if filename.endswith(".mp4") else ("text/vtt" if filename.endswith(".vtt") else "audio/mpeg")
    return FileResponse(file_path, media_type=media_type, filename=filename)
