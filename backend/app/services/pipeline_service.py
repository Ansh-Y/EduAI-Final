import asyncio
import logging
import os
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.ai.course_generator import (
    compute_chapter_word_count,
    generate_course_outline,
    generate_detailed_chapter,
)
from app.ai.quiz_generator import generate_section_quiz
from app.core.database import SessionLocal
from app.models.entities import (
    Course,
    GeneratedArtifact,
    GenerationJob,
    Quiz,
    QuizQuestion,
    Section,
)
from app.services.docx_generator import generate_notes_docx
from app.services.pdf_generator import generate_notes_pdf
from app.services.video_generator import generate_lesson_video, is_ffmpeg_available

logger = logging.getLogger(__name__)


def _upsert_artifact(
    db: Session,
    section_id: str,
    artifact_type: str,
    status: str,
    content_json: Optional[Dict[str, Any]] = None,
    file_url: Optional[str] = None,
    error_message: Optional[str] = None,
) -> GeneratedArtifact:
    art = (
        db.query(GeneratedArtifact)
        .filter(
            GeneratedArtifact.section_id == section_id,
            GeneratedArtifact.artifact_type == artifact_type,
        )
        .first()
    )
    if not art:
        art = GeneratedArtifact(section_id=section_id, artifact_type=artifact_type)
        db.add(art)
    art.status = status
    if content_json is not None:
        art.content_json = content_json
    if file_url is not None:
        art.file_url = file_url
    art.error_message = error_message
    db.commit()
    return art


def _build_course_meta(course: Course, prompt_override: Optional[str] = None) -> Dict[str, Any]:
    objectives: List[str] = []
    if course.pedagogical_objectives:
        objectives = [ln.strip() for ln in course.pedagogical_objectives.splitlines() if ln.strip()]
    return {
        "title": course.title,
        "prompt": prompt_override or course.description or course.title,
        "subject_domain": course.subject_domain or "Computer Science & Engineering",
        "target_audience": course.target_audience or "University Students",
        "academic_level": course.academic_level or "Undergraduate",
        "semester_or_year": course.semester_or_year or "Semester 1",
        "course_duration_hours": course.duration_hours or 6.0,
        "preferred_teaching_style": course.teaching_style or "Rigorous & Practical",
        "learning_objectives": objectives,
        "topics_list": course.topics_list_json or [],
        "difficulty_preference": course.difficulty_preference or "Intermediate",
        "assessment_preferences": course.assessment_preferences or "",
        "additional_instructions": course.additional_instructions or "",
    }


def _extract_course_materials_text(course: Course, max_chars: int = 4000) -> str:
    chunks: List[str] = []
    for m in course.materials:
        if m.extracted_text:
            chunks.append(m.extracted_text[:2000])
    return "\n\n".join(chunks)[:max_chars]


async def build_section_artifacts(
    db: Session,
    course: Course,
    section: Section,
    s_data: Dict[str, Any],
    job: Optional[GenerationJob] = None,
    base_progress: int = 20,
) -> Dict[str, Any]:
    """Build all 6 educational artifacts for one chapter cleanly and resiliently."""
    warnings: List[str] = []
    inst_name = (course.institution.name if course.institution else None) or "Demo University"
    subj_domain = course.subject_domain or ""
    key_points = [
        c.get("title", "")
        for c in (s_data.get("concepts") or [])
        if isinstance(c, dict) and c.get("title")
    ] or [section.title]

    # 1. Script artifact
    section.module_title = s_data.get("module_title") or section.module_title
    section.word_count = int(s_data.get("word_count") or compute_chapter_word_count(s_data))
    section.bloom_level = s_data.get("bloom_level") or section.bloom_level
    section.exam_importance = int(s_data.get("exam_importance") or section.exam_importance or 8)
    section.generation_status = "completed"
    section.generation_error = None
    _upsert_artifact(db, section.id, "script", "completed", content_json=s_data)

    # 2. Notes PDF
    if job:
        job.current_task = f"Generating Chapter {section.section_number} Study Notes (PDF & DOCX)"
        job.progress_percent = max(job.progress_percent or 0, min(95, base_progress + 20))
        db.commit()

    pdf_file = f"notes_{course.id[:8]}_sec_{section.section_number}.pdf"
    try:
        await asyncio.to_thread(
            generate_notes_pdf,
            course.title,
            section.title,
            s_data,
            pdf_file,
            inst_name,
            subj_domain,
        )
        _upsert_artifact(
            db,
            section.id,
            "notes_pdf",
            "completed",
            content_json={"word_count": section.word_count, "filename": pdf_file, "institution_name": inst_name},
            file_url=f"/api/v1/courses/notes/{pdf_file}",
        )
    except Exception as exc:
        logger.error("PDF generation failed for section %s: %s", section.id, exc)
        warnings.append(f"PDF: {exc}")
        _upsert_artifact(db, section.id, "notes_pdf", "failed", error_message=str(exc))

    # 3. Notes DOCX
    docx_file = f"notes_{course.id[:8]}_sec_{section.section_number}.docx"
    try:
        await asyncio.to_thread(
            generate_notes_docx,
            course.title,
            section.title,
            s_data,
            docx_file,
            inst_name,
            subj_domain,
        )
        _upsert_artifact(
            db,
            section.id,
            "notes_docx",
            "completed",
            content_json={"word_count": section.word_count, "filename": docx_file, "institution_name": inst_name},
            file_url=f"/api/v1/courses/notes/{docx_file}",
        )
    except Exception as exc:
        logger.error("DOCX generation failed for section %s: %s", section.id, exc)
        warnings.append(f"DOCX: {exc}")
        _upsert_artifact(db, section.id, "notes_docx", "failed", error_message=str(exc))

    # 4. Quiz Generation
    if job:
        job.current_task = f"Generating Chapter {section.section_number} Assessment Quiz"
        job.progress_percent = max(job.progress_percent or 0, min(95, base_progress + 32))
        db.commit()

    try:
        quiz_questions = await generate_section_quiz(
            section.title,
            s_data,
            difficulty_preference=course.difficulty_preference or "Intermediate",
        )
        quiz = db.query(Quiz).filter(Quiz.section_id == section.id).first()
        if not quiz:
            quiz = Quiz(
                section_id=section.id,
                title=f"{section.title} Assessment",
                pass_percentage=60,
                time_limit_minutes=15,
            )
            db.add(quiz)
            db.commit()
            db.refresh(quiz)
        else:
            quiz.title = f"{section.title} Assessment"
            db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).delete()

        for q_item in quiz_questions:
            qq = QuizQuestion(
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
            db.add(qq)
        db.commit()

        _upsert_artifact(
            db,
            section.id,
            "quiz",
            "completed",
            content_json={"question_count": len(quiz_questions)},
        )
    except Exception as exc:
        db.rollback()
        logger.error("Quiz generation failed for section %s: %s", section.id, exc)
        warnings.append(f"Quiz: {exc}")
        _upsert_artifact(db, section.id, "quiz", "failed", error_message=str(exc))

    # 5 & 6. Multi-scene Educational Main Video & Summary Video (with interactive scene manifest fallback)
    section_id_safe = str(section.id)
    if job:
        job.current_task = f"Rendering Chapter {section.section_number} Multi-Scene Lesson & Summary Videos"
        job.progress_percent = max(job.progress_percent or 0, min(96, base_progress + 42))
        db.commit()

    main_video_file = f"video_{course.id[:8]}_sec_{section.section_number}_main.mp4"
    summary_video_file = f"video_{course.id[:8]}_sec_{section.section_number}_summary.mp4"

    if not db.query(Section.id).filter(Section.id == section_id_safe).first():
        return {"warnings": ["Section deleted during pipeline"], "word_count": 0}

    try:
        main_meta = await asyncio.to_thread(
            generate_lesson_video,
            course_title=course.title,
            section_title=section.title,
            narration_script=s_data.get("narration_script", ""),
            key_points=key_points,
            output_filename=main_video_file,
            is_summary=False,
            section_data=s_data,
            institution_name=inst_name,
        )
        if not db.query(Section.id).filter(Section.id == section.id).first():
            return {"warnings": ["Section deleted during pipeline"], "word_count": 0}
        vtt_name = os.path.basename(main_meta["vtt_path"]) if main_meta.get("vtt_path") else None
        main_url = f"/api/v1/courses/media/{main_video_file}" if main_meta.get("video_path") else None
        _upsert_artifact(
            db,
            section.id,
            "main_video",
            "completed",
            file_url=main_url,
            content_json={
                "mode": main_meta.get("mode", "mp4_multi_scene"),
                "audio_mode": main_meta.get("audio_mode", "tts"),
                "duration_sec": main_meta.get("duration_sec", 0),
                "scene_count": main_meta.get("scene_count", 0),
                "vtt_url": f"/api/v1/courses/media/{vtt_name}" if vtt_name else None,
                "scenes": main_meta.get("scenes", []),
                "institution_name": inst_name,
            },
        )
    except Exception as exc:
        db.rollback()
        logger.error("Main video gen failed for section %s: %s", section_id_ref if 'section_id_ref' in locals() else section_id_safe, exc)
        warnings.append(f"Main Video: {exc}")
        if db.query(Section.id).filter(Section.id == section_id_safe).first():
            _upsert_artifact(db, section_id_safe, "main_video", "failed", error_message=str(exc))

    try:
        sum_meta = await asyncio.to_thread(
            generate_lesson_video,
            course_title=course.title,
            section_title=f"Summary: {section.title}",
            narration_script=s_data.get("short_summary") or s_data.get("summary") or "Key takeaway points.",
            key_points=key_points[:4],
            output_filename=summary_video_file,
            is_summary=True,
            section_data=s_data,
            institution_name=inst_name,
        )
        if not db.query(Section.id).filter(Section.id == section_id_safe).first():
            return {"warnings": ["Section deleted during pipeline"], "word_count": 0}
        sum_vtt_name = os.path.basename(sum_meta["vtt_path"]) if sum_meta.get("vtt_path") else None
        sum_url = f"/api/v1/courses/media/{summary_video_file}" if sum_meta.get("video_path") else None
        _upsert_artifact(
            db,
            section_id_safe,
            "summary_video",
            "completed",
            file_url=sum_url,
            content_json={
                "mode": sum_meta.get("mode", "mp4_multi_scene"),
                "audio_mode": sum_meta.get("audio_mode", "tts"),
                "duration_sec": sum_meta.get("duration_sec", 0),
                "scene_count": sum_meta.get("scene_count", 0),
                "vtt_url": f"/api/v1/courses/media/{sum_vtt_name}" if sum_vtt_name else None,
                "scenes": sum_meta.get("scenes", []),
                "institution_name": inst_name,
            },
        )
    except Exception as exc:
        db.rollback()
        logger.error("Summary video gen failed for section %s: %s", section_id_safe, exc)
        warnings.append(f"Summary Video: {exc}")
        if db.query(Section.id).filter(Section.id == section_id_safe).first():
            _upsert_artifact(db, section_id_safe, "summary_video", "failed", error_message=str(exc))

    return {"warnings": warnings, "word_count": section.word_count}


async def regenerate_single_chapter(course_id: str, section_id: str) -> Dict[str, Any]:
    """Re-synthesize a single chapter and rebuild all 6 of its artifacts."""
    db = SessionLocal()
    try:
        course = db.query(Course).filter(Course.id == course_id).first()
        section = db.query(Section).filter(Section.id == section_id, Section.course_id == course_id).first()
        if not course or not section:
            raise ValueError("Course or section not found")

        section.generation_status = "generating"
        section.generation_error = None
        db.commit()

        course_meta = _build_course_meta(course)
        extracted_text = _extract_course_materials_text(course)
        outline_chapters = (course.syllabus_outline_json or {}).get("chapters") or []
        matching_outline = next(
            (ch for ch in outline_chapters if int(ch.get("section_number", -1)) == int(section.section_number)),
            None,
        ) or {
            "section_number": section.section_number,
            "module_title": section.module_title or f"Module {section.section_number}",
            "title": section.title,
            "duration_minutes": section.duration_minutes or 20,
            "bloom_level": section.bloom_level or "Analyze",
            "exam_importance": section.exam_importance or 8,
        }

        s_data = await generate_detailed_chapter(course_meta, matching_outline, material_context=extracted_text)
        res = await build_section_artifacts(db, course, section, s_data)
        return {
            "status": "completed",
            "section_id": section.id,
            "word_count": res["word_count"],
            "warnings": res["warnings"],
            "ai_metadata": s_data.get("ai_metadata", {}),
        }
    except Exception as exc:
        logger.exception("Single chapter regeneration failed: %s", exc)
        sec = db.query(Section).filter(Section.id == section_id).first()
        if sec:
            sec.generation_status = "failed"
            sec.generation_error = str(exc)
            db.commit()
        raise
    finally:
        db.close()


async def retry_failed_sections_pipeline(course_id: str) -> Dict[str, Any]:
    """Retry generation for any failed or incomplete chapters in a course."""
    db = SessionLocal()
    try:
        sections = (
            db.query(Section)
            .filter(Section.course_id == course_id)
            .order_by(Section.section_number.asc())
            .all()
        )
        failed_ids = [s.id for s in sections if s.generation_status in ("failed", "partial", "pending")]
    finally:
        db.close()

    results = []
    for sid in failed_ids:
        try:
            r = await regenerate_single_chapter(course_id, sid)
            results.append({"section_id": sid, "status": "completed", "word_count": r.get("word_count", 0)})
        except Exception as exc:
            results.append({"section_id": sid, "status": "failed", "error": str(exc)})
    return {"retried_count": len(failed_ids), "results": results}


async def run_course_generation_pipeline(
    job_id: str,
    course_id: str,
    prompt: str,
    number_of_sections: int,
):
    """Per-chapter resilient course generation pipeline producing rich hierarchical chapters, notes, videos & quizzes."""
    db = SessionLocal()
    try:
        job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
        course = db.query(Course).filter(Course.id == course_id).first()
        if not job or not course:
            return

        job.status = "processing"
        job.progress_percent = 5
        job.current_task = "Analyzing prompt, syllabus preferences & uploaded materials"
        db.commit()

        extracted_text = _extract_course_materials_text(course)
        course_meta = _build_course_meta(course, prompt_override=prompt)

        # Stage 1: Generate Syllabus Outline (Course -> Modules -> Chapters)
        job.current_task = "Synthesizing Course -> Module -> Chapter Syllabus Outline"
        job.progress_percent = 12
        db.commit()

        outline = await generate_course_outline(
            course_meta,
            number_of_sections=number_of_sections,
            material_context=extracted_text,
        )
        course.syllabus_outline_json = outline
        if not course.description or len(course.description.strip()) < 40:
            course.description = outline.get("course_overview") or prompt
        db.commit()

        chapters_outline = outline.get("chapters", [])
        total_secs = max(1, len(chapters_outline))

        # Pre-create section records cleanly so partial progress is observable
        existing_secs = (
            db.query(Section)
            .filter(Section.course_id == course.id)
            .order_by(Section.section_number.asc())
            .all()
        )
        section_map: Dict[int, Section] = {s.section_number: s for s in existing_secs}
        for ch in chapters_outline:
            snum = int(ch.get("section_number", 1))
            if snum not in section_map:
                sec = Section(
                    course_id=course.id,
                    section_number=snum,
                    module_title=ch.get("module_title", f"Module {snum}"),
                    title=ch.get("title", f"Chapter {snum}"),
                    duration_minutes=int(ch.get("duration_minutes", 20)),
                    bloom_level=ch.get("bloom_level", "Understand"),
                    exam_importance=int(ch.get("exam_importance", 8)),
                    is_unlocked_by_default=(snum == 1),
                    generation_status="generating",
                )
                db.add(sec)
                db.commit()
                db.refresh(sec)
                section_map[snum] = sec

        # Stage 2: Batch generate chapter-by-chapter cleanly
        failed_notes: List[str] = []
        fallback_used = bool((outline.get("ai_metadata") or {}).get("is_fallback"))

        for idx, ch_outline in enumerate(chapters_outline):
            snum = int(ch_outline.get("section_number", idx + 1))
            section = section_map[snum]
            sec_id_val = str(section.id)
            base_prog = 15 + int((idx / total_secs) * 80)

            job.section_id = section.id
            job.current_task = f"Authoring Chapter {idx + 1}/{total_secs}: {section.title} (Lessons & Concepts)"
            job.progress_percent = base_prog
            db.commit()

            def _on_ch_stage(stage: str) -> None:
                if stage == "lessons":
                    job.current_task = f"Authoring Chapter {idx + 1}/{total_secs}: Synthesizing Core Lessons & Worked Examples"
                    job.progress_percent = min(94, base_prog + int(10 / total_secs))
                elif stage == "exam_and_script":
                    job.current_task = f"Authoring Chapter {idx + 1}/{total_secs}: Exam Takeaways, Practice & Lecture Script"
                    job.progress_percent = min(94, base_prog + int(22 / total_secs))
                db.commit()

            try:
                s_data = await generate_detailed_chapter(
                    course_meta,
                    ch_outline,
                    material_context=extracted_text,
                    on_stage=_on_ch_stage,
                )
                if (s_data.get("ai_metadata") or {}).get("is_fallback"):
                    fallback_used = True
                res = await build_section_artifacts(
                    db,
                    course,
                    section,
                    s_data,
                    job=job,
                    base_progress=min(94, base_prog + int(24 / total_secs)),
                )
                if res.get("warnings"):
                    failed_notes.extend([f"Ch {snum}: {w}" for w in res["warnings"]])
            except Exception as sec_exc:
                db.rollback()
                logger.exception("Chapter %d failed in pipeline: %s", snum, sec_exc)
                sec_row = db.query(Section).filter(Section.id == sec_id_val).first() if 'sec_id_val' in locals() else None
                if sec_row:
                    sec_row.generation_status = "failed"
                    sec_row.generation_error = str(sec_exc)
                    db.commit()
                failed_notes.append(f"Chapter {snum} failed: {sec_exc}")

        job.progress_percent = 100
        if len(failed_notes) >= total_secs:
            job.status = "failed"
            job.current_task = "Generation encountered critical errors"
        else:
            job.status = "completed"
            job.current_task = "All Chapters & Multimodal Assets Ready"

        notes_summary = []
        if fallback_used:
            notes_summary.append("AI provider offline/fallback triggered for one or more parts.")
        if not is_ffmpeg_available():
            notes_summary.append("FFmpeg unavailable; interactive multi-scene slide manifests generated.")
        if failed_notes:
            notes_summary.extend(failed_notes[:5])
        job.error_details = "; ".join(notes_summary) if notes_summary else None
        db.commit()

    except Exception as exc:
        logger.exception("Critical pipeline failure: %s", exc)
        if db:
            db.rollback()
            job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
            if job:
                job.status = "failed"
                job.error_details = str(exc)
                db.commit()
    finally:
        db.close()
