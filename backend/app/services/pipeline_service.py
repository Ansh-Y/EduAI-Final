import os
import asyncio
import logging
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.entities import Course, Section, GenerationJob, GeneratedArtifact, Quiz, QuizQuestion
from app.ai.course_generator import generate_course_curriculum
from app.ai.quiz_generator import generate_section_quiz
from app.services.pdf_generator import generate_notes_pdf
from app.services.docx_generator import generate_notes_docx
from app.services.video_generator import generate_lesson_video

logger = logging.getLogger(__name__)

async def run_course_generation_pipeline(job_id: str, course_id: str, prompt: str, number_of_sections: int):
    """
    Asynchronous background pipeline executing the full 6-artifact generation process.
    Tracks state in DB and handles resilient generation of scripts, video, notes, and quizzes.
    """
    db = SessionLocal()
    try:
        job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
        course = db.query(Course).filter(Course.id == course_id).first()
        if not job or not course:
            logger.error(f"Job {job_id} or Course {course_id} not found")
            return

        job.status = "processing"
        job.progress_percent = 10
        job.current_task = "Generating academic curriculum and structured scripts"
        db.commit()

        # Step 1: Generate Curriculum & Section Scripts
        extracted_text = ""
        for m in course.materials:
            if m.extracted_text:
                extracted_text += f"\n{m.extracted_text[:1500]}"

        sections_data = await generate_course_curriculum(
            title=course.title,
            prompt=prompt,
            subject_domain=course.subject_domain or "Computer Science",
            academic_level=course.academic_level or "Undergraduate",
            number_of_sections=number_of_sections,
            extracted_materials=extracted_text if extracted_text else None
        )

        job.progress_percent = 30
        job.current_task = "Creating sections and initializing artifacts"
        db.commit()

        # Step 2: Create Section records in DB
        created_sections = []
        for s_data in sections_data:
            sec_num = s_data.get("section_number", 1)
            # Check if section exists
            section = db.query(Section).filter(
                Section.course_id == course.id,
                Section.section_number == sec_num
            ).first()

            if not section:
                section = Section(
                    course_id=course.id,
                    section_number=sec_num,
                    title=s_data.get("title", f"Section {sec_num}"),
                    duration_minutes=s_data.get("duration_minutes", 15),
                    bloom_level=s_data.get("bloom_level", "Understand"),
                    exam_importance=s_data.get("exam_importance", 8),
                    is_unlocked_by_default=(sec_num == 1)
                )
                db.add(section)
                db.commit()
                db.refresh(section)
            
            created_sections.append((section, s_data))

        total_sections = len(created_sections)

        # Step 3: For each section, generate the 6 learning artifacts
        for idx, (section, s_data) in enumerate(created_sections):
            base_progress = 30 + int((idx / max(1, total_sections)) * 60)
            
            # --- Artifact 1: Section Script ---
            job.current_task = f"Generating Section {section.section_number} Script"
            job.progress_percent = base_progress + 2
            db.commit()

            art_script = db.query(GeneratedArtifact).filter(
                GeneratedArtifact.section_id == section.id,
                GeneratedArtifact.artifact_type == "script"
            ).first()
            if not art_script:
                art_script = GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="script",
                    content_json=s_data,
                    status="completed"
                )
                db.add(art_script)
            else:
                art_script.content_json = s_data
                art_script.status = "completed"
            db.commit()

            # --- Artifact 4 & 5: Notes PDF & DOCX ---
            job.current_task = f"Generating Section {section.section_number} Smart Notes (PDF & DOCX)"
            job.progress_percent = base_progress + 4
            db.commit()

            pdf_filename = f"notes_{course.id[:8]}_sec_{section.section_number}.pdf"
            docx_filename = f"notes_{course.id[:8]}_sec_{section.section_number}.docx"

            try:
                generate_notes_pdf(course.title, section.title, s_data, pdf_filename)
                pdf_status = "completed"
            except Exception as e:
                logger.error(f"PDF gen error: {e}")
                pdf_status = "failed"

            try:
                generate_notes_docx(course.title, section.title, s_data, docx_filename)
                docx_status = "completed"
            except Exception as e:
                logger.error(f"DOCX gen error: {e}")
                docx_status = "failed"

            art_pdf = db.query(GeneratedArtifact).filter(
                GeneratedArtifact.section_id == section.id,
                GeneratedArtifact.artifact_type == "notes_pdf"
            ).first()
            if not art_pdf:
                art_pdf = GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="notes_pdf",
                    file_url=f"/api/v1/courses/notes/{pdf_filename}",
                    status=pdf_status
                )
                db.add(art_pdf)
            else:
                art_pdf.file_url = f"/api/v1/courses/notes/{pdf_filename}"
                art_pdf.status = pdf_status

            art_docx = db.query(GeneratedArtifact).filter(
                GeneratedArtifact.section_id == section.id,
                GeneratedArtifact.artifact_type == "notes_docx"
            ).first()
            if not art_docx:
                art_docx = GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="notes_docx",
                    file_url=f"/api/v1/courses/notes/{docx_filename}",
                    status=docx_status
                )
                db.add(art_docx)
            else:
                art_docx.file_url = f"/api/v1/courses/notes/{docx_filename}"
                art_docx.status = docx_status
            db.commit()

            # --- Artifact 6: Quiz ---
            job.current_task = f"Generating Section {section.section_number} Assessment Quiz"
            job.progress_percent = base_progress + 6
            db.commit()

            quiz_questions = await generate_section_quiz(section.title, s_data)
            
            # Check or create Quiz
            quiz = db.query(Quiz).filter(Quiz.section_id == section.id).first()
            if not quiz:
                quiz = Quiz(
                    section_id=section.id,
                    title=f"{section.title} Mastery Assessment",
                    pass_percentage=70,
                    time_limit_minutes=15
                )
                db.add(quiz)
                db.commit()
                db.refresh(quiz)

            # Clear old questions if any on regenerate
            db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).delete()
            for q in quiz_questions:
                q_rec = QuizQuestion(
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
                )
                db.add(q_rec)

            art_quiz = db.query(GeneratedArtifact).filter(
                GeneratedArtifact.section_id == section.id,
                GeneratedArtifact.artifact_type == "quiz"
            ).first()
            if not art_quiz:
                art_quiz = GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="quiz",
                    content_json={"question_count": len(quiz_questions)},
                    status="completed"
                )
                db.add(art_quiz)
            else:
                art_quiz.status = "completed"
            db.commit()

            # --- Artifact 2 & 3: Main Video & Summary Video ---
            job.current_task = f"Rendering Section {section.section_number} Lesson and Summary Videos"
            job.progress_percent = base_progress + 8
            db.commit()

            import shutil
            ffmpeg_available = bool(shutil.which("ffmpeg") or os.path.exists("/opt/homebrew/bin/ffmpeg")) and not os.getenv("VERCEL")

            key_points = [c.get("title", "") for c in s_data.get("concepts", [])]
            if not key_points:
                key_points = s_data.get("learning_objectives", ["Core Principles", "Empirical Evaluation"])

            main_video_file = f"video_{course.id[:8]}_sec_{section.section_number}_main.mp4"
            summary_video_file = f"video_{course.id[:8]}_sec_{section.section_number}_summary.mp4"

            main_vid_url = None
            sum_vid_url = None
            vid_error = None

            if ffmpeg_available:
                try:
                    generate_lesson_video(
                        course_title=course.title,
                        section_title=section.title,
                        narration_script=s_data.get("narration_script", ""),
                        key_points=key_points,
                        output_filename=main_video_file,
                        is_summary=False
                    )
                    main_vid_status = "completed"
                    main_vid_url = f"/api/v1/courses/media/{main_video_file}"
                except Exception as e:
                    logger.error(f"Main video gen error: {e}")
                    main_vid_status = "failed"
                    vid_error = str(e)

                try:
                    generate_lesson_video(
                        course_title=course.title,
                        section_title=f"Summary: {section.title}",
                        narration_script=s_data.get("summary", "Key takeaway points from this lecture."),
                        key_points=key_points[:3],
                        output_filename=summary_video_file,
                        is_summary=True
                    )
                    summary_vid_status = "completed"
                    sum_vid_url = f"/api/v1/courses/media/{summary_video_file}"
                except Exception as e:
                    logger.error(f"Summary video gen error: {e}")
                    summary_vid_status = "failed"
                    vid_error = str(e)
            else:
                main_vid_status = "unavailable"
                summary_vid_status = "unavailable"
                vid_error = "FFmpeg binary unavailable in serverless runtime; interactive slide lecture active."

            art_main_vid = db.query(GeneratedArtifact).filter(
                GeneratedArtifact.section_id == section.id,
                GeneratedArtifact.artifact_type == "main_video"
            ).first()
            if not art_main_vid:
                art_main_vid = GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="main_video",
                    file_url=main_vid_url,
                    status=main_vid_status,
                    error_message=vid_error
                )
                db.add(art_main_vid)
            else:
                art_main_vid.file_url = main_vid_url
                art_main_vid.status = main_vid_status
                art_main_vid.error_message = vid_error

            art_sum_vid = db.query(GeneratedArtifact).filter(
                GeneratedArtifact.section_id == section.id,
                GeneratedArtifact.artifact_type == "summary_video"
            ).first()
            if not art_sum_vid:
                art_sum_vid = GeneratedArtifact(
                    section_id=section.id,
                    artifact_type="summary_video",
                    file_url=sum_vid_url,
                    status=summary_vid_status,
                    error_message=vid_error
                )
                db.add(art_sum_vid)
            else:
                art_sum_vid.file_url = sum_vid_url
                art_sum_vid.status = summary_vid_status
                art_sum_vid.error_message = vid_error
            db.commit()

        # Step 4: Finalize Job
        job.status = "completed"
        job.progress_percent = 100
        job.current_task = "All course artifacts generated successfully"
        db.commit()
        logger.info(f"Course generation pipeline {job_id} completed successfully!")

    except Exception as exc:
        logger.exception(f"Pipeline {job_id} encountered critical failure: {exc}")
        job.status = "failed"
        job.error_details = str(exc)
        db.commit()
    finally:
        db.close()
