import asyncio
import logging
import os
from typing import Any, Dict, List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.ai.course_generator import (
    compute_chapter_word_count,
    generate_detailed_chapter,
    normalize_chapter_content,
)
from app.ai.quiz_generator import generate_section_quiz
from app.api.deps import get_current_user, require_role
from app.core.database import get_db
from app.models.entities import (
    Course,
    GeneratedArtifact,
    Quiz,
    QuizAnswer,
    QuizAttempt,
    QuizQuestion,
    Section,
)
from app.schemas.schemas import SectionCreateRequest, SectionReorderRequest
from app.services.docx_generator import generate_notes_docx
from app.services.pipeline_service import (
    _build_course_meta,
    _extract_course_materials_text,
    build_section_artifacts,
    regenerate_single_chapter,
)
from app.services.pdf_generator import generate_notes_pdf
from app.services.video_generator import generate_lesson_video

logger = logging.getLogger(__name__)
router = APIRouter()


def _verify_section_access(section: Section, current_user) -> None:
    course = section.course
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to modify another instructor's section")
    if current_user.role == "hod" and current_user.institution_id != course.institution_id:
        raise HTTPException(status_code=403, detail="Cross-institution section access denied")


def _mark_published_course_edited(course: Course) -> None:
    if course and course.is_published:
        outline = dict(course.syllabus_outline_json or {})
        outline["has_unpublished_changes"] = True
        course.syllabus_outline_json = outline
        flag_modified(course, "syllabus_outline_json")


def _renumber_sections(db: Session, course_id: str) -> None:
    ordered = (
        db.query(Section)
        .filter(Section.course_id == course_id)
        .order_by(Section.section_number.asc(), Section.created_at.asc())
        .all()
    )
    for idx, sec in enumerate(ordered, start=1):
        sec.section_number = idx
    db.commit()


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
            "updated_at": a.updated_at,
        }

    return {
        "id": section.id,
        "course_id": section.course_id,
        "section_number": section.section_number,
        "module_title": section.module_title,
        "title": section.title,
        "duration_minutes": section.duration_minutes,
        "bloom_level": section.bloom_level,
        "exam_importance": section.exam_importance,
        "is_unlocked_by_default": section.is_unlocked_by_default,
        "generation_status": section.generation_status or "completed",
        "generation_error": section.generation_error,
        "word_count": section.word_count or 0,
        "artifacts": artifacts,
    }


@router.post("/courses/{course_id}/sections")
async def create_section_chapter(
    course_id: str,
    payload: SectionCreateRequest,
    current_user=Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not permitted to add chapters to another instructor's course")

    existing = (
        db.query(Section)
        .filter(Section.course_id == course_id)
        .order_by(Section.section_number.asc())
        .all()
    )
    target_num = (
        int(payload.insert_after_section_number) + 1
        if payload.insert_after_section_number is not None
        else len(existing) + 1
    )
    for sec in existing:
        if sec.section_number >= target_num:
            sec.section_number += 1

    new_section = Section(
        course_id=course.id,
        section_number=target_num,
        module_title=payload.module_title or f"Module {((target_num - 1) // 2) + 1}",
        title=payload.title,
        duration_minutes=payload.duration_minutes,
        bloom_level=payload.bloom_level,
        exam_importance=payload.exam_importance,
        is_unlocked_by_default=(target_num == 1),
        generation_status="generating" if payload.generate_ai_content else "completed",
    )
    db.add(new_section)
    _mark_published_course_edited(course)
    db.commit()
    db.refresh(new_section)

    if payload.generate_ai_content:
        course_meta = _build_course_meta(course)
        extracted_text = _extract_course_materials_text(course)
        ch_outline = {
            "section_number": new_section.section_number,
            "module_title": new_section.module_title,
            "title": new_section.title,
            "duration_minutes": new_section.duration_minutes,
            "bloom_level": new_section.bloom_level,
            "exam_importance": new_section.exam_importance,
        }
        s_data = await generate_detailed_chapter(course_meta, ch_outline, material_context=extracted_text)
        await build_section_artifacts(db, course, new_section, s_data)
    else:
        blank_data = normalize_chapter_content(
            {"title": new_section.title, "module_title": new_section.module_title, "lessons": []},
            {"section_number": new_section.section_number, "title": new_section.title},
            _build_course_meta(course),
        )
        new_section.word_count = blank_data["word_count"]
        art = GeneratedArtifact(
            section_id=new_section.id,
            artifact_type="script",
            status="completed",
            content_json=blank_data,
        )
        db.add(art)
        db.commit()

    db.refresh(new_section)
    return {
        "message": "Chapter added successfully",
        "section": {
            "id": new_section.id,
            "section_number": new_section.section_number,
            "module_title": new_section.module_title,
            "title": new_section.title,
            "word_count": new_section.word_count,
        },
    }


@router.post("/courses/{course_id}/sections/reorder")
def reorder_course_sections(
    course_id: str,
    payload: SectionReorderRequest,
    current_user=Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not permitted to reorder another instructor's chapters")

    sec_map = {s.id: s for s in course.sections}
    if not payload.ordered_section_ids or set(payload.ordered_section_ids) - set(sec_map.keys()):
        raise HTTPException(status_code=400, detail="Invalid section IDs in reorder payload")

    order_index = {sid: idx + 1 for idx, sid in enumerate(payload.ordered_section_ids)}
    next_num = len(payload.ordered_section_ids) + 1
    for sec in course.sections:
        if sec.id in order_index:
            sec.section_number = order_index[sec.id]
        else:
            sec.section_number = next_num
            next_num += 1
        sec.is_unlocked_by_default = sec.section_number == 1
    _mark_published_course_edited(course)
    db.commit()
    return {"message": "Chapters reordered cleanly", "ordered_ids": payload.ordered_section_ids}


@router.delete("/{section_id}")
def delete_section_chapter(
    section_id: str,
    current_user=Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    section = db.query(Section).filter(Section.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")
    _verify_section_access(section, current_user)
    course = section.course
    course_id = section.course_id
    db.delete(section)
    _mark_published_course_edited(course)
    db.commit()
    _renumber_sections(db, course_id)
    return {"message": "Chapter deleted successfully"}


@router.patch("/{section_id}/script")
def update_section_script(
    section_id: str,
    script_data: Dict[str, Any],
    current_user=Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    section = db.query(Section).filter(Section.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")
    _verify_section_access(section, current_user)

    art_script = (
        db.query(GeneratedArtifact)
        .filter(
            GeneratedArtifact.section_id == section.id,
            GeneratedArtifact.artifact_type == "script",
        )
        .first()
    )

    if not art_script:
        art_script = GeneratedArtifact(section_id=section.id, artifact_type="script", status="completed")
        db.add(art_script)

    existing = dict(art_script.content_json or {})
    merged = {**existing, **script_data}

    # Rebuild compatibility concepts array cleanly if lessons were edited in UI
    if "lessons" in script_data and isinstance(script_data["lessons"], list):
        flattened_concepts = []
        for lsn in script_data["lessons"]:
            if not isinstance(lsn, dict):
                continue
            for tp in lsn.get("topics") or []:
                if not isinstance(tp, dict):
                    continue
                flattened_concepts.append(
                    {
                        "tag": tp.get("tag") or tp.get("topic_title", "concept").lower().replace(" ", "_")[:40],
                        "title": tp.get("topic_title") or "Topic",
                        "lesson_title": lsn.get("lesson_title") or "",
                        "definition": tp.get("definition") or "",
                        "explanation": tp.get("detailed_explanation") or tp.get("definition") or "",
                        "detailed_explanation": tp.get("detailed_explanation") or "",
                        "step_by_step": tp.get("step_by_step") or [],
                        "formula": tp.get("formula") or tp.get("technical_detail") or "",
                        "code_example": tp.get("code_example") or "",
                        "practical_example": tp.get("worked_example") or "",
                        "practical_application": tp.get("practical_application") or "",
                    }
                )
        if flattened_concepts:
            merged["concepts"] = flattened_concepts

    if merged.get("title"):
        section.title = str(merged["title"])
    if merged.get("module_title"):
        section.module_title = str(merged["module_title"])
    if "duration_minutes" in merged and merged["duration_minutes"]:
        section.duration_minutes = int(merged["duration_minutes"])
    if merged.get("bloom_level"):
        section.bloom_level = str(merged["bloom_level"])
    if "exam_importance" in merged and merged["exam_importance"]:
        section.exam_importance = int(merged["exam_importance"])

    wc = compute_chapter_word_count(merged)
    merged["word_count"] = wc
    section.word_count = wc
    section.generation_status = "completed"
    art_script.content_json = merged
    art_script.status = "completed"

    course = section.course
    _mark_published_course_edited(course)
    db.commit()

    # Keep derivative PDF/DOCX notes synchronized immediately with manual chapter edits
    inst_name = (course.institution.name if course.institution else None) or "Demo University"
    subj_domain = course.subject_domain or ""
    pdf_fname = f"notes_{course.id[:8]}_sec_{section.section_number}.pdf"
    docx_fname = f"notes_{course.id[:8]}_sec_{section.section_number}.docx"
    try:
        generate_notes_pdf(course.title, section.title, merged, pdf_fname, inst_name, subj_domain)
        generate_notes_docx(course.title, section.title, merged, docx_fname, inst_name, subj_domain)
        for atype, fname in (("notes_pdf", pdf_fname), ("notes_docx", docx_fname)):
            n_art = (
                db.query(GeneratedArtifact)
                .filter(GeneratedArtifact.section_id == section.id, GeneratedArtifact.artifact_type == atype)
                .first()
            )
            if not n_art:
                n_art = GeneratedArtifact(section_id=section.id, artifact_type=atype)
                db.add(n_art)
            n_art.status = "completed"
            n_art.file_url = f"/api/v1/courses/notes/{fname}"
            n_art.content_json = {"filename": fname, "word_count": wc, "institution_name": inst_name}
        db.commit()
    except Exception as exc:
        logger.warning("Failed to auto-sync notes after chapter script update: %s", exc)

    return {
        "message": "Chapter content & study notes updated successfully",
        "word_count": wc,
        "has_unpublished_changes": bool((course.syllabus_outline_json or {}).get("has_unpublished_changes", False)),
        "script": art_script.content_json,
    }


@router.post("/{section_id}/regenerate-chapter")
async def regenerate_chapter_full(
    section_id: str,
    current_user=Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    section = db.query(Section).filter(Section.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")
    _verify_section_access(section, current_user)
    res = await regenerate_single_chapter(section.course_id, section.id)
    course = db.query(Course).filter(Course.id == section.course_id).first()
    _mark_published_course_edited(course)
    db.commit()
    return res


@router.post("/{section_id}/regenerate-artifact")
async def regenerate_artifact(
    section_id: str,
    artifact_type: str,  # notes_pdf, notes_docx, main_video, summary_video, quiz, script
    current_user=Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    section = db.query(Section).filter(Section.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")
    _verify_section_access(section, current_user)

    course = section.course
    script_art = (
        db.query(GeneratedArtifact)
        .filter(
            GeneratedArtifact.section_id == section.id,
            GeneratedArtifact.artifact_type == "script",
        )
        .first()
    )
    if not script_art or not script_art.content_json:
        raise HTTPException(status_code=400, detail="Chapter content must exist before regenerating derivative artifacts")

    s_data = script_art.content_json
    inst_name = (course.institution.name if course.institution else None) or "Demo University"
    subj_domain = course.subject_domain or ""

    def _upsert(atype: str, status: str, url: str = None, content: dict = None, err: str = None):
        art = (
            db.query(GeneratedArtifact)
            .filter(
                GeneratedArtifact.section_id == section.id,
                GeneratedArtifact.artifact_type == atype,
            )
            .first()
        )
        if not art:
            art = GeneratedArtifact(section_id=section.id, artifact_type=atype)
            db.add(art)
        art.status = status
        if url is not None:
            art.file_url = url
        if content is not None:
            art.content_json = content
        art.error_message = err
        _mark_published_course_edited(course)
        db.commit()
        return art

    if artifact_type == "script":
        res = await regenerate_single_chapter(course.id, section.id)
        db.refresh(course)
        _mark_published_course_edited(course)
        db.commit()
        return res

    if artifact_type == "notes_pdf":
        fname = f"notes_{course.id[:8]}_sec_{section.section_number}.pdf"
        generate_notes_pdf(course.title, section.title, s_data, fname, inst_name, subj_domain)
        url = f"/api/v1/courses/notes/{fname}"
        _upsert(
            "notes_pdf",
            "completed",
            url=url,
            content={"filename": fname, "word_count": section.word_count, "institution_name": inst_name},
        )
        return {"status": "completed", "file_url": url}

    if artifact_type == "notes_docx":
        fname = f"notes_{course.id[:8]}_sec_{section.section_number}.docx"
        generate_notes_docx(course.title, section.title, s_data, fname, inst_name, subj_domain)
        url = f"/api/v1/courses/notes/{fname}"
        _upsert(
            "notes_docx",
            "completed",
            url=url,
            content={"filename": fname, "word_count": section.word_count, "institution_name": inst_name},
        )
        return {"status": "completed", "file_url": url}

    key_points = [c.get("title", "") for c in s_data.get("concepts", []) if isinstance(c, dict)] or [section.title]

    if artifact_type == "main_video":
        fname = f"video_{course.id[:8]}_sec_{section.section_number}_main.mp4"
        meta = await asyncio.to_thread(
            generate_lesson_video,
            course.title,
            section.title,
            s_data.get("narration_script", ""),
            key_points,
            fname,
            is_summary=False,
            section_data=s_data,
            institution_name=inst_name,
        )
        url = f"/api/v1/courses/media/{fname}" if meta.get("video_path") else None

        vtt_name = os.path.basename(meta["vtt_path"]) if meta.get("vtt_path") else None
        _upsert(
            "main_video",
            "completed",
            url=url,
            content={
                "mode": meta.get("mode"),
                "audio_mode": meta.get("audio_mode"),
                "duration_sec": meta.get("duration_sec"),
                "scene_count": meta.get("scene_count"),
                "vtt_url": f"/api/v1/courses/media/{vtt_name}" if vtt_name else None,
                "scenes": meta.get("scenes", []),
                "institution_name": inst_name,
            },
        )
        return {"status": "completed", "file_url": url, "scene_count": meta.get("scene_count")}

    if artifact_type == "summary_video":
        fname = f"video_{course.id[:8]}_sec_{section.section_number}_summary.mp4"
        meta = await asyncio.to_thread(
            generate_lesson_video,
            course.title,
            f"Summary: {section.title}",
            s_data.get("short_summary") or s_data.get("summary", "Summary narration"),
            key_points[:4],
            fname,
            is_summary=True,
            section_data=s_data,
            institution_name=inst_name,
        )
        url = f"/api/v1/courses/media/{fname}" if meta.get("video_path") else None

        vtt_name = os.path.basename(meta["vtt_path"]) if meta.get("vtt_path") else None
        _upsert(
            "summary_video",
            "completed",
            url=url,
            content={
                "mode": meta.get("mode"),
                "audio_mode": meta.get("audio_mode"),
                "duration_sec": meta.get("duration_sec"),
                "scene_count": meta.get("scene_count"),
                "vtt_url": f"/api/v1/courses/media/{vtt_name}" if vtt_name else None,
                "scenes": meta.get("scenes", []),
                "institution_name": inst_name,
            },
        )
        return {"status": "completed", "file_url": url, "scene_count": meta.get("scene_count")}

    if artifact_type == "quiz":
        questions = await generate_section_quiz(
            section.title,
            s_data,
            difficulty_preference=course.difficulty_preference or "Intermediate",
        )
        quiz = db.query(Quiz).filter(Quiz.section_id == section.id).first()
        if not quiz:
            quiz = Quiz(section_id=section.id, title=f"{section.title} Assessment")
            db.add(quiz)
            db.commit()
            db.refresh(quiz)

        existing_qs = (
            db.query(QuizQuestion)
            .filter(QuizQuestion.quiz_id == quiz.id)
            .order_by(QuizQuestion.id.asc())
            .all()
        )
        answered_q_ids = (
            {
                row[0]
                for row in db.query(QuizAnswer.question_id)
                .filter(QuizAnswer.question_id.in_([q.id for q in existing_qs]))
                .all()
            }
            if existing_qs
            else set()
        )

        # Update existing question slots in place to preserve student QuizAttempt / QuizAnswer integrity
        for idx, q_item in enumerate(questions):
            if idx < len(existing_qs):
                qq = existing_qs[idx]
                qq.question_type = q_item.get("question_type", "mcq")
                qq.question_text = q_item.get("question_text", "")
                qq.options_json = q_item.get("options")
                qq.correct_answer = str(q_item.get("correct_answer", ""))
                qq.model_answer = q_item.get("model_answer")
                qq.explanation = q_item.get("explanation")
                qq.concept_tag = q_item.get("concept_tag", "core_concept")
                qq.bloom_level = q_item.get("bloom_level", "Understand")
                qq.exam_importance = int(q_item.get("exam_importance", 8))
                qq.difficulty = q_item.get("difficulty", "medium")
                qq.marks = float(q_item.get("marks", 1.0))
                qq.source_reference = q_item.get("source_reference") or section.title
                qq.video_timestamp_sec = int(q_item.get("video_timestamp_sec", 0))
            else:
                db.add(
                    QuizQuestion(
                        quiz_id=quiz.id,
                        question_type=q_item.get("question_type", "mcq"),
                        question_text=q_item.get("question_text", ""),
                        options_json=q_item.get("options"),
                        correct_answer=str(q_item.get("correct_answer", "")),
                        model_answer=q_item.get("model_answer"),
                        explanation=q_item.get("explanation"),
                        concept_tag=q_item.get("concept_tag", "core_concept"),
                        bloom_level=q_item.get("bloom_level", "Understand"),
                        exam_importance=int(q_item.get("exam_importance", 8)),
                        difficulty=q_item.get("difficulty", "medium"),
                        marks=float(q_item.get("marks", 1.0)),
                        source_reference=q_item.get("source_reference") or section.title,
                        video_timestamp_sec=int(q_item.get("video_timestamp_sec", 0)),
                    )
                )

        # Remove surplus old questions only if they have zero student QuizAnswer references
        for extra_q in existing_qs[len(questions):]:
            if extra_q.id not in answered_q_ids:
                db.delete(extra_q)

        _mark_published_course_edited(course)
        db.commit()
        total_qs = db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).count()
        _upsert("quiz", "completed", content={"question_count": total_qs})
        return {"status": "completed", "question_count": total_qs}

    raise HTTPException(status_code=400, detail=f"Unsupported artifact type: {artifact_type}")
