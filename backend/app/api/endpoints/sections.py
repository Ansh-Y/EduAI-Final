from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict, Any

from app.core.database import get_db
from app.models.entities import Section, GeneratedArtifact, Course
from app.schemas.schemas import SectionResponse
from app.api.deps import get_current_user, require_role
from app.services.pdf_generator import generate_notes_pdf
from app.services.docx_generator import generate_notes_docx
from app.services.video_generator import generate_lesson_video
from app.ai.quiz_generator import generate_section_quiz
from app.models.entities import Quiz, QuizQuestion

router = APIRouter()

@router.get("/{section_id}")
def get_section_details(section_id: str, db: Session = Depends(get_db)):
    section = db.query(Section).filter(Section.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    artifacts = {}
    for a in section.artifacts:
        artifacts[a.artifact_type] = {
            "id": a.id,
            "status": a.status,
            "file_url": a.file_url,
            "content_json": a.content_json,
            "error_message": a.error_message,
            "updated_at": a.updated_at
        }

    return {
        "id": section.id,
        "course_id": section.course_id,
        "section_number": section.section_number,
        "title": section.title,
        "duration_minutes": section.duration_minutes,
        "bloom_level": section.bloom_level,
        "exam_importance": section.exam_importance,
        "is_unlocked_by_default": section.is_unlocked_by_default,
        "artifacts": artifacts
    }

@router.patch("/{section_id}/script")
def update_section_script(
    section_id: str,
    script_data: Dict[str, Any],
    current_user = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    section = db.query(Section).filter(Section.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    art_script = db.query(GeneratedArtifact).filter(
        GeneratedArtifact.section_id == section.id,
        GeneratedArtifact.artifact_type == "script"
    ).first()

    if not art_script:
        art_script = GeneratedArtifact(section_id=section.id, artifact_type="script", status="completed")
        db.add(art_script)

    art_script.content_json = script_data
    if "title" in script_data:
        section.title = script_data["title"]

    db.commit()
    return {"message": "Script updated successfully", "script": art_script.content_json}

@router.post("/{section_id}/regenerate-artifact")
async def regenerate_artifact(
    section_id: str,
    artifact_type: str, # script, notes_pdf, notes_docx, main_video, summary_video, quiz
    current_user = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    section = db.query(Section).filter(Section.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    course = section.course
    art_script = db.query(GeneratedArtifact).filter(
        GeneratedArtifact.section_id == section.id,
        GeneratedArtifact.artifact_type == "script"
    ).first()

    s_data = art_script.content_json if art_script and art_script.content_json else {
        "title": section.title,
        "bloom_level": section.bloom_level,
        "exam_importance": section.exam_importance,
        "learning_objectives": ["Understand core operational mechanisms"],
        "concepts": [{"title": section.title, "definition": "Axiomatic baseline", "explanation": "Detailed explanation"}],
        "narration_script": f"Lecture narration for {section.title}.",
        "summary": "Key summary points."
    }

    def _upsert_artifact(atype: str, status_val: str, url: str = None, content: dict = None, err: str = None):
        art = db.query(GeneratedArtifact).filter(
            GeneratedArtifact.section_id == section.id,
            GeneratedArtifact.artifact_type == atype
        ).first()
        if not art:
            art = GeneratedArtifact(section_id=section.id, artifact_type=atype)
            db.add(art)
        art.status = status_val
        if url is not None:
            art.file_url = url
        if content is not None:
            art.content_json = content
        art.error_message = err
        db.commit()

    import os, shutil
    ffmpeg_ok = bool(shutil.which("ffmpeg") or os.path.exists("/opt/homebrew/bin/ffmpeg")) and not os.getenv("VERCEL")

    if artifact_type == "notes_pdf":
        fname = f"notes_{course.id[:8]}_sec_{section.section_number}.pdf"
        generate_notes_pdf(course.title, section.title, s_data, fname)
        url = f"/api/v1/courses/notes/{fname}"
        _upsert_artifact("notes_pdf", "completed", url=url)
        return {"status": "completed", "file_url": url}

    elif artifact_type == "notes_docx":
        fname = f"notes_{course.id[:8]}_sec_{section.section_number}.docx"
        generate_notes_docx(course.title, section.title, s_data, fname)
        url = f"/api/v1/courses/notes/{fname}"
        _upsert_artifact("notes_docx", "completed", url=url)
        return {"status": "completed", "file_url": url}

    elif artifact_type == "main_video":
        if not ffmpeg_ok:
            raise HTTPException(status_code=400, detail="FFmpeg video rendering is unavailable in the serverless environment.")
        key_points = [c.get("title", "") for c in s_data.get("concepts", [])]
        fname = f"video_{course.id[:8]}_sec_{section.section_number}_main.mp4"
        generate_lesson_video(course.title, section.title, s_data.get("narration_script", ""), key_points, fname, is_summary=False)
        url = f"/api/v1/courses/media/{fname}"
        _upsert_artifact("main_video", "completed", url=url)
        return {"status": "completed", "file_url": url}

    elif artifact_type == "summary_video":
        if not ffmpeg_ok:
            raise HTTPException(status_code=400, detail="FFmpeg video rendering is unavailable in the serverless environment.")
        key_points = [c.get("title", "") for c in s_data.get("concepts", [])]
        fname = f"video_{course.id[:8]}_sec_{section.section_number}_summary.mp4"
        generate_lesson_video(course.title, f"Summary: {section.title}", s_data.get("summary", "Summary narration"), key_points[:3], fname, is_summary=True)
        url = f"/api/v1/courses/media/{fname}"
        _upsert_artifact("summary_video", "completed", url=url)
        return {"status": "completed", "file_url": url}

    elif artifact_type == "quiz":
        questions = await generate_section_quiz(section.title, s_data)
        quiz = db.query(Quiz).filter(Quiz.section_id == section.id).first()
        if not quiz:
            quiz = Quiz(section_id=section.id, title=f"{section.title} Assessment")
            db.add(quiz)
            db.commit()
            db.refresh(quiz)

        db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).delete()
        for q in questions:
            db.add(QuizQuestion(
                quiz_id=quiz.id,
                question_type=q.get("question_type", "mcq"),
                question_text=q.get("question_text", ""),
                options_json=q.get("options"),
                correct_answer=q.get("correct_answer"),
                model_answer=q.get("model_answer"),
                explanation=q.get("explanation"),
                concept_tag=q.get("concept_tag"),
                bloom_level=q.get("bloom_level", "Apply"),
                exam_importance=q.get("exam_importance", 8),
                video_timestamp_sec=q.get("video_timestamp_sec", 60)
            ))
        db.commit()
        _upsert_artifact("quiz", "completed", content={"question_count": len(questions)})
        return {"status": "completed", "question_count": len(questions)}

    raise HTTPException(status_code=400, detail=f"Unsupported artifact type: {artifact_type}")
