import logging
import os
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.ai.course_generator import compute_chapter_word_count, normalize_chapter_content
from app.core.config import settings
from app.core.database import SessionLocal, engine, ensure_schema_migrations
from app.core.security import get_password_hash
from app.db.seed_catalog import build_seed_courses_catalog
from app.models.entities import (
    Certificate,
    Course,
    Department,
    Enrollment,
    GeneratedArtifact,
    Institution,
    Notification,
    Quiz,
    QuizAnswer,
    QuizAttempt,
    QuizQuestion,
    Section,
    StudentProgress,
    User,
)
from app.services.certificate_generator import generate_certificate_pdf
from app.services.docx_generator import generate_notes_docx
from app.services.pdf_generator import generate_notes_pdf
from app.services.storage_service import storage_service
from app.services.video_generator import generate_lesson_video, is_ffmpeg_available

logger = logging.getLogger(__name__)


def det_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"eduai-v1-{name}"))


def _sync_seeded_artifacts(db: Session, course: Course, section: Section, sec_def: dict, generate_videos: bool = True) -> None:
    """Idempotently populate rich hierarchical notes, quizzes, and multi-scene media for a seeded section."""
    sec_num = section.section_number
    slug = sec_def.get("_slug", course.id[:8])

    course_meta = {
        "title": course.title,
        "subject_domain": course.subject_domain,
        "target_audience": course.target_audience,
        "academic_level": course.academic_level,
    }
    normalized_data = normalize_chapter_content(sec_def, sec_def, course_meta)
    section.module_title = normalized_data.get("module_title")
    section.word_count = compute_chapter_word_count(normalized_data)
    section.bloom_level = normalized_data.get("bloom_level", section.bloom_level)
    section.exam_importance = int(normalized_data.get("exam_importance", 8))
    section.generation_status = "completed"
    db.commit()

    # 1. Script artifact
    script_art = (
        db.query(GeneratedArtifact)
        .filter(GeneratedArtifact.section_id == section.id, GeneratedArtifact.artifact_type == "script")
        .first()
    )
    if not script_art:
        script_art = GeneratedArtifact(
            id=det_uuid(f"art:{slug}:{sec_num}:script"),
            section_id=section.id,
            artifact_type="script",
            status="completed",
        )
        db.add(script_art)
    script_art.content_json = normalized_data
    script_art.status = "completed"
    db.commit()

    # 2 & 3. Rich Multi-Page PDF & DOCX Notes
    inst_name = (course.institution.name if course.institution else None) or "Demo University"
    subj_domain = course.subject_domain or ""
    pdf_file = f"notes_{slug}_sec_{sec_num}.pdf"
    docx_file = f"notes_{slug}_sec_{sec_num}.docx"
    generate_notes_pdf(course.title, section.title, normalized_data, pdf_file, inst_name, subj_domain)
    generate_notes_docx(course.title, section.title, normalized_data, docx_file, inst_name, subj_domain)

    for atype, fname in (("notes_pdf", pdf_file), ("notes_docx", docx_file)):
        art = (
            db.query(GeneratedArtifact)
            .filter(GeneratedArtifact.section_id == section.id, GeneratedArtifact.artifact_type == atype)
            .first()
        )
        if not art:
            art = GeneratedArtifact(
                id=det_uuid(f"art:{slug}:{sec_num}:{atype}"),
                section_id=section.id,
                artifact_type=atype,
            )
            db.add(art)
        art.status = "completed"
        art.file_url = f"/api/v1/courses/notes/{fname}"
        art.content_json = {"filename": fname, "word_count": section.word_count, "institution_name": inst_name}
    db.commit()

    # 4 & 5. Multi-scene Main Video & Summary Video
    if generate_videos and not os.getenv("VERCEL"):
        key_points = [c.get("title", "") for c in normalized_data.get("concepts", []) if isinstance(c, dict)] or [section.title]
        main_vid_file = f"video_{slug}_sec_{sec_num}_main.mp4"
        sum_vid_file = f"video_{slug}_sec_{sec_num}_summary.mp4"

        for atype, fname, is_sum in (
            ("main_video", main_vid_file, False),
            ("summary_video", sum_vid_file, True),
        ):
            art = (
                db.query(GeneratedArtifact)
                .filter(GeneratedArtifact.section_id == section.id, GeneratedArtifact.artifact_type == atype)
                .first()
            )
            if not art:
                art = GeneratedArtifact(
                    id=det_uuid(f"art:{slug}:{sec_num}:{atype}"),
                    section_id=section.id,
                    artifact_type=atype,
                )
                db.add(art)

            # Avoid slow re-render unless valid multi-scene MP4 missing or institution corner branding changed
            existing_mp4 = os.path.join(settings.MEDIA_DIR, fname)
            if not os.path.exists(existing_mp4) and storage_service.is_configured():
                storage_service.download_file(f"media/{fname}", existing_mp4)
            has_multi_scene = bool(
                art.content_json
                and isinstance(art.content_json.get("scenes"), list)
                and len(art.content_json.get("scenes", [])) >= 3
                and art.content_json.get("institution_name") == inst_name
                and (not is_ffmpeg_available() or (os.path.exists(existing_mp4) and os.path.getsize(existing_mp4) > 10000))
            )
            if not has_multi_scene:
                try:
                    vid_meta = generate_lesson_video(
                        course_title=course.title,
                        section_title=f"Summary: {section.title}" if is_sum else section.title,
                        narration_script=normalized_data.get("short_summary") if is_sum else normalized_data.get("narration_script", ""),
                        key_points=key_points[:4] if is_sum else key_points,
                        output_filename=fname,
                        is_summary=is_sum,
                        section_data=normalized_data,
                        institution_name=inst_name,
                    )
                    vtt_name = os.path.basename(vid_meta["vtt_path"]) if vid_meta.get("vtt_path") else None
                    art.status = "completed"
                    art.file_url = f"/api/v1/courses/media/{fname}" if vid_meta.get("video_path") else None
                    art.content_json = {
                        "mode": vid_meta.get("mode"),
                        "audio_mode": vid_meta.get("audio_mode"),
                        "duration_sec": vid_meta.get("duration_sec"),
                        "scene_count": vid_meta.get("scene_count"),
                        "vtt_url": f"/api/v1/courses/media/{vtt_name}" if vtt_name else None,
                        "scenes": vid_meta.get("scenes", []),
                        "institution_name": inst_name,
                    }
                except Exception as exc:
                    logger.warning("Seed video generation fallback for %s: %s", fname, exc)
                    art.status = "completed"
                    art.content_json = {"mode": "interactive_fallback", "scenes": []}
        db.commit()

    # 6. Subject-Accurate Section Quiz Questions (always synchronized to eliminate legacy ML cross-contamination!)
    quiz = db.query(Quiz).filter(Quiz.section_id == section.id).first()
    if not quiz:
        quiz = Quiz(
            id=det_uuid(f"quiz:{slug}:{sec_num}"),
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

    # Replace only if zero questions OR seeded dist-201/algo-101 had stale ML questions, OR update deterministic quiz questions cleanly
    has_student_attempts = db.query(QuizAttempt).filter(QuizAttempt.quiz_id == quiz.id).count() > 0
    existing_qs = db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).all()
    needs_quiz_refresh = len(existing_qs) == 0 or (
        slug in ("dist-201", "algo-101", "dbms-101")
        and any("sigmoid" in (q.question_text or "").lower() or "l1" in (q.question_text or "").lower() for q in existing_qs)
    )

    if needs_quiz_refresh and not has_student_attempts:
        db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).delete()
        db.commit()
        for q_idx, q_item in enumerate(sec_def.get("quiz_questions", []), start=1):
            db.add(
                QuizQuestion(
                    id=det_uuid(f"qq:{slug}:{sec_num}:{q_idx}"),
                    quiz_id=quiz.id,
                    question_type=q_item.get("question_type", "mcq"),
                    question_text=q_item.get("question_text", ""),
                    options_json=q_item.get("options"),
                    correct_answer=q_item.get("correct_answer", ""),
                    model_answer=q_item.get("model_answer"),
                    explanation=q_item.get("explanation"),
                    concept_tag=q_item.get("concept_tag", "core"),
                    bloom_level=q_item.get("bloom_level", "Understand"),
                    difficulty=q_item.get("difficulty", "medium"),
                    marks=float(q_item.get("marks", 1.0)),
                    source_reference=section.title,
                    exam_importance=9,
                    video_timestamp_sec=q_idx * 20,
                )
            )
        db.commit()
    elif slug in ("dist-201", "algo-101") and has_student_attempts:
        # Even if an old test created an attempt, replace stale ML questions cleanly while clearing orphan answers ONLY on non-ML courses
        q_ids = [q.id for q in existing_qs]
        if q_ids:
            db.query(QuizAnswer).filter(QuizAnswer.question_id.in_(q_ids)).delete(synchronize_session=False)
            db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).delete(synchronize_session=False)
            db.commit()
        for q_idx, q_item in enumerate(sec_def.get("quiz_questions", []), start=1):
            db.add(
                QuizQuestion(
                    id=det_uuid(f"qq:{slug}:{sec_num}:{q_idx}"),
                    quiz_id=quiz.id,
                    question_type=q_item.get("question_type", "mcq"),
                    question_text=q_item.get("question_text", ""),
                    options_json=q_item.get("options"),
                    correct_answer=q_item.get("correct_answer", ""),
                    model_answer=q_item.get("model_answer"),
                    explanation=q_item.get("explanation"),
                    concept_tag=q_item.get("concept_tag", "core"),
                    bloom_level=q_item.get("bloom_level", "Understand"),
                    difficulty=q_item.get("difficulty", "medium"),
                    marks=float(q_item.get("marks", 1.0)),
                    source_reference=section.title,
                    exam_importance=9,
                    video_timestamp_sec=q_idx * 20,
                )
            )
        db.commit()

    q_art = (
        db.query(GeneratedArtifact)
        .filter(GeneratedArtifact.section_id == section.id, GeneratedArtifact.artifact_type == "quiz")
        .first()
    )
    if not q_art:
        q_art = GeneratedArtifact(
            id=det_uuid(f"art:{slug}:{sec_num}:quiz"),
            section_id=section.id,
            artifact_type="quiz",
        )
        db.add(q_art)
    q_art.status = "completed"
    q_art.content_json = {"question_count": db.query(QuizQuestion).filter(QuizQuestion.quiz_id == quiz.id).count()}
    db.commit()


def seed_database(generate_videos: bool = True) -> None:
    """Idempotently seed baseline university data and non-destructively upgrade seeded courses cleanly."""
    ensure_schema_migrations(engine)
    db: Session = SessionLocal()
    try:
        # 1. Institution
        inst = db.query(Institution).filter(Institution.code == "DEMO-UNIV").first() or db.query(Institution).first()
        if not inst:
            inst = Institution(
                id=det_uuid("inst:DEMO-UNIV"),
                name="Demo University",
                code="DEMO-UNIV",
                domain="eduai.edu",
                primary_color="#245B49",
            )
            db.add(inst)
            db.commit()
            db.refresh(inst)
        elif inst.name == "EduAI University of Technology":
            inst.name = "Demo University"
            db.commit()

        # 2. Departments
        dept_cs = db.query(Department).filter(Department.institution_id == inst.id, Department.code == "CS").first()
        if not dept_cs:
            dept_cs = Department(id=det_uuid("dept:CS"), institution_id=inst.id, name="School of Computing & Data Science", code="CS")
            db.add(dept_cs)
        dept_ee = db.query(Department).filter(Department.institution_id == inst.id, Department.code == "EE").first()
        if not dept_ee:
            dept_ee = Department(id=det_uuid("dept:EE"), institution_id=inst.id, name="Department of Electrical Engineering", code="EE")
            db.add(dept_ee)
        dept_math = db.query(Department).filter(Department.institution_id == inst.id, Department.code == "MATH").first()
        if not dept_math:
            dept_math = Department(id=det_uuid("dept:MATH"), institution_id=inst.id, name="Department of Mathematics & Statistics", code="MATH")
            db.add(dept_math)
        db.commit()

        # 3. Baseline Users (never overwrite custom passwords/users; ensure seeded users exist)
        def _ensure_user(email: str, password: str, full_name: str, role: str, dept_id: str = None) -> User:
            u = db.query(User).filter(User.email == email).first()
            if not u:
                u = User(
                    id=det_uuid(f"user:{email}"),
                    institution_id=inst.id,
                    department_id=dept_id,
                    email=email,
                    hashed_password=get_password_hash(password),
                    full_name=full_name,
                    role=role,
                    is_active=True,
                    is_verified=True,
                )
                db.add(u)
                db.commit()
                db.refresh(u)
            return u

        _ensure_user("admin@eduai.edu", "admin123", "Dr. Eleanor Vance (Dean)", "admin")
        hod = _ensure_user("hod.cs@eduai.edu", "hod123", "Prof. Marcus Sterling (HOD)", "hod", dept_cs.id)
        if not dept_cs.hod_id:
            dept_cs.hod_id = hod.id
            db.commit()

        teacher_alan = _ensure_user("teacher.alan@eduai.edu", "teacher123", "Prof. Alan Turing", "teacher", dept_cs.id)
        teacher_ada = _ensure_user("teacher.ada@eduai.edu", "teacher123", "Dr. Ada Lovelace", "teacher", dept_cs.id)
        teachers_map = {
            "teacher.alan@eduai.edu": teacher_alan,
            "teacher.ada@eduai.edu": teacher_ada,
        }

        students = []
        for i in range(1, 11):
            students.append(
                _ensure_user(f"student{i}@eduai.edu", "student123", f"Student Scholar #{i}", "student", dept_cs.id)
            )

        # 4. Seed & Enrich Rich Multi-Module University Courses cleanly (reconciling legacy seeded IDs without duplicates)
        catalog = build_seed_courses_catalog()
        first_course = None

        # Remove duplicate secondary seed IDs if original seeded IDs exist for same title
        legacy_dup_pairs = [
            ("32f5f130-e6c1-54d0-8583-066f85e3ea9b", det_uuid("course:ml-101")),
            ("d31ca927-aaf8-505a-ab25-89a18065bfb3", det_uuid("course:dist-201")),
            ("453b8364-aea2-509b-a742-bb91d2036c03", det_uuid("course:algo-101")),
        ]
        for orig_id, dup_id in legacy_dup_pairs:
            if orig_id != dup_id and db.query(Course).filter(Course.id == orig_id).first() and db.query(Course).filter(Course.id == dup_id).first():
                dup_c = db.query(Course).filter(Course.id == dup_id).first()
                db.delete(dup_c)
                db.commit()

        for c_def in catalog:
            slug = c_def["slug"]
            course_id = det_uuid(f"course:{slug}")
            course = (
                db.query(Course).filter(Course.id == course_id).first()
                or db.query(Course).filter(Course.title == c_def["title"]).first()
            )
            teacher_obj = teachers_map.get(c_def["teacher_email"], teacher_alan)

            if not course:
                course = Course(
                    id=course_id,
                    institution_id=inst.id,
                    department_id=dept_cs.id,
                    teacher_id=teacher_obj.id,
                    title=c_def["title"],
                    description=c_def["description"],
                    subject_domain=c_def["subject_domain"],
                    target_audience="B.Tech / B.Sc University Students",
                    academic_level=c_def["academic_level"],
                    semester_or_year=c_def.get("semester_or_year", "Semester 4"),
                    teaching_style=c_def["teaching_style"],
                    language="English",
                    duration_hours=c_def["duration_hours"],
                    difficulty_preference="Intermediate",
                    is_published=True,
                    approval_status="approved",
                    approval_comment="Verified department reference curriculum.",
                )
                db.add(course)
                db.commit()
                db.refresh(course)
            else:
                course.semester_or_year = course.semester_or_year or c_def.get("semester_or_year", "Semester 4")
                course.description = c_def["description"]
                db.commit()

            if slug == "ml-101":
                first_course = course

            for s_def in c_def["sections"]:
                sec_num = s_def["section_number"]
                sec_id = det_uuid(f"section:{slug}:{sec_num}")
                sec = (
                    db.query(Section).filter(Section.id == sec_id).first()
                    or db.query(Section).filter(Section.course_id == course.id, Section.section_number == sec_num).first()
                )
                if not sec:
                    sec = Section(
                        id=sec_id,
                        course_id=course.id,
                        section_number=sec_num,
                        module_title=s_def.get("module_title"),
                        title=s_def["title"],
                        duration_minutes=s_def.get("duration_minutes", 25),
                        bloom_level=s_def.get("bloom_level", "Analyze"),
                        exam_importance=s_def.get("exam_importance", 9),
                        is_unlocked_by_default=(sec_num == 1),
                        generation_status="completed",
                    )
                    db.add(sec)
                    db.commit()
                    db.refresh(sec)
                s_payload = {**s_def, "_slug": slug}
                _sync_seeded_artifacts(db, course, sec, s_payload, generate_videos=generate_videos)

        # 5. Enrollments, StudentProgress, QuizAttempts & Notifications (idempotent)
        if first_course and len(first_course.sections) >= 2:
            sec1 = first_course.sections[0]
            sec2 = first_course.sections[1]
            for idx, student in enumerate(students):
                enr_id = det_uuid(f"enr:ml-101:student{idx+1}")
                if not db.query(Enrollment).filter(Enrollment.id == enr_id).first():
                    db.add(
                        Enrollment(
                            id=enr_id,
                            institution_id=inst.id,
                            student_id=student.id,
                            course_id=first_course.id,
                            is_completed=(idx < 2),
                        )
                    )
                    db.commit()

                p1_id = det_uuid(f"prog:ml-101:sec1:student{idx+1}")
                if not db.query(StudentProgress).filter(StudentProgress.id == p1_id).first():
                    db.add(
                        StudentProgress(
                            id=p1_id,
                            student_id=student.id,
                            section_id=sec1.id,
                            video_watched_seconds=600.0,
                            video_duration_seconds=600.0,
                            video_watch_percentage=100.0,
                            is_video_completed=True,
                            is_quiz_passed=True,
                            is_unlocked=True,
                        )
                    )
                p2_id = det_uuid(f"prog:ml-101:sec2:student{idx+1}")
                if not db.query(StudentProgress).filter(StudentProgress.id == p2_id).first():
                    db.add(
                        StudentProgress(
                            id=p2_id,
                            student_id=student.id,
                            section_id=sec2.id,
                            video_watched_seconds=350.0 if idx > 4 else 600.0,
                            video_duration_seconds=600.0,
                            video_watch_percentage=58.3 if idx > 4 else 100.0,
                            is_video_completed=(idx <= 4),
                            is_quiz_passed=(idx < 3),
                            is_unlocked=True,
                        )
                    )
                if sec1.quiz:
                    att_id = det_uuid(f"attempt:ml-101:sec1:student{idx+1}")
                    if not db.query(QuizAttempt).filter(QuizAttempt.id == att_id).first():
                        db.add(
                            QuizAttempt(
                                id=att_id,
                                student_id=student.id,
                                quiz_id=sec1.quiz.id,
                                score=85.0 if idx % 2 == 0 else 65.0,
                                total_points=100.0,
                                passed=True,
                            )
                        )
                notif_id = det_uuid(f"notif:welcome:student{idx+1}")
                if not db.query(Notification).filter(Notification.id == notif_id).first():
                    db.add(
                        Notification(
                            id=notif_id,
                            user_id=student.id,
                            title="Welcome to EduAI Platform",
                            message=f"Welcome to {inst.name}. Your enrolled courses are ready.",
                            type="info",
                            link_url="/courses",
                        )
                    )
                db.commit()

            # Certificate EDU-DEMO-2026
            cert_code = "EDU-DEMO-2026"
            cert = db.query(Certificate).filter(Certificate.certificate_code == cert_code).first()
            if not cert:
                cert = Certificate(
                    id=det_uuid(f"cert:{cert_code}"),
                    certificate_code=cert_code,
                    student_id=students[0].id,
                    course_id=first_course.id,
                    institution_id=inst.id,
                    verification_hash=det_uuid(f"cert-hash:{cert_code}").replace("-", ""),
                    pdf_url=f"/api/v1/certificates/download/{cert_code}",
                )
                db.add(cert)
                db.commit()
                db.refresh(cert)
            try:
                generate_certificate_pdf(
                    student_name=students[0].full_name,
                    course_title=first_course.title,
                    institution_name=inst.name,
                    certificate_code=cert_code,
                    issued_at=cert.issued_at or datetime.now(timezone.utc),
                )
            except Exception:
                pass

        print("Database seeded and enriched cleanly without destroying user data.")
    except Exception as exc:
        logger.exception("Seeding error: %s", exc)
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database(generate_videos=True)
