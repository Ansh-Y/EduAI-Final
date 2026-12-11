"""Comprehensive integration test suite for Priority 1-9 fixes and new EduAI capabilities."""

import io
import os
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("AI_PROVIDER", "local")

from app.main import app  # noqa: E402
from app.services.video_generator import generate_lesson_video, validate_video_file, is_ffmpeg_available  # noqa: E402

client = TestClient(app)


def _login(email: str, password: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()


def test_public_register_blocks_privileged_roles_and_logout_revokes_token():
    # Cannot self-register as admin, hod, or teacher
    for role in ("admin", "hod", "teacher"):
        res = client.post(
            "/api/v1/auth/register",
            json={
                "email": f"attacker_{role}@eduai.edu",
                "password": "password123",
                "full_name": "Unauthorized Role Attacker",
                "role": role,
                "institution_code": "DEMO-UNIV",
            },
        )
        assert res.status_code == 403, f"Role {role} should be forbidden on public register"

    # Register/login valid student then logout and prove JWT revoked
    stu_data = _login("student2@eduai.edu", "student123")
    headers = {"Authorization": f"Bearer {stu_data['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    res_logout = client.post("/api/v1/auth/logout", headers=headers)
    assert res_logout.status_code == 200
    res_after = client.get("/api/v1/auth/me", headers=headers)
    assert res_after.status_code == 401


def test_fill_blank_empty_bug_fixed_and_weighted_short_answer():
    student = _login("student3@eduai.edu", "student123")
    headers = {"Authorization": f"Bearer {student['access_token']}"}

    # Find DBMS course & first quiz
    courses = client.get("/api/v1/courses/?is_published=true", headers=headers).json()
    dbms = next((c for c in courses if "Database Management Systems" in c["title"]), None)
    assert dbms is not None, "DBMS course should exist in seeded catalog"

    detail = client.get(f"/api/v1/courses/{dbms['id']}", headers=headers).json()
    sec1_id = detail["sections"][0]["id"]
    quiz = client.get(f"/api/v1/quizzes/{sec1_id}", headers=headers).json()
    assert len(quiz["questions"]) >= 4

    # Submit EMPTY string for fill_blank & short_answer -> MUST be incorrect with 0 marks!
    blank_submission = {
        "quiz_id": quiz["id"],
        "answers": [{"question_id": q["id"], "student_answer": ""} for q in quiz["questions"]],
    }
    sub_res = client.post(f"/api/v1/quizzes/{quiz['id']}/submit", json=blank_submission, headers=headers)
    assert sub_res.status_code == 200, sub_res.text
    body = sub_res.json()
    assert body["score"] == 0.0
    assert body["passed"] is False
    for qr in body["question_results"]:
        assert qr["is_correct"] is False
        assert qr["points_awarded"] == 0.0
    assert "relational_normalization" in body["weak_concepts"]


def test_adaptive_remediation_grounded_in_real_accuracy_and_domain():
    student = _login("student3@eduai.edu", "student123")
    headers = {"Authorization": f"Bearer {student['access_token']}"}

    courses = client.get("/api/v1/courses/?is_published=true", headers=headers).json()
    dbms = next(c for c in courses if "Database Management Systems" in c["title"])
    detail = client.get(f"/api/v1/courses/{dbms['id']}", headers=headers).json()
    sec1_id = detail["sections"][0]["id"]

    rem = client.get(
        f"/api/v1/adaptive/recommendation/{sec1_id}/relational_normalization?force_refresh=true",
        headers=headers,
    )
    assert rem.status_code == 200, rem.text
    data = rem.json()
    assert data["initial_score"] < 50.0
    # Ensure NO Machine Learning L2 Regularization boilerplate leaks into DBMS remediation!
    assert "l2 regularization" not in data["micro_lesson"].lower()
    assert len(data["mini_quiz"]) == 3

    # Another student cannot submit student3's adaptive mini-quiz
    other = _login("student4@eduai.edu", "student123")
    forbidden_res = client.post(
        "/api/v1/adaptive/submit-mini-quiz",
        json={"history_id": data["id"], "answers": ["A", "True", "A"]},
        headers={"Authorization": f"Bearer {other['access_token']}"},
    )
    assert forbidden_res.status_code == 403

    # Student 3 submits valid answers
    correct_answers = [q["correct_answer"] for q in data["mini_quiz"]]
    submit_rem = client.post(
        "/api/v1/adaptive/submit-mini-quiz",
        json={"history_id": data["id"], "answers": correct_answers},
        headers=headers,
    )
    assert submit_rem.status_code == 200
    assert submit_rem.json()["post_revision_score"] == 100.0


def test_teacher_course_and_chapter_crud_reorder_and_edit():
    teacher = _login("teacher.alan@eduai.edu", "teacher123")
    headers = {"Authorization": f"Bearer {teacher['access_token']}"}

    # Create course quickly in offline fallback mode
    job_res = client.post(
        "/api/v1/courses/generate",
        json={
            "title": "Operating Systems Internals Test",
            "subject_domain": "Computer Systems",
            "academic_level": "Undergraduate",
            "semester_or_year": "Semester 5",
            "number_of_sections": 2,
            "prompt": "Cover process scheduling algorithms, virtual memory paging, and file systems.",
            "topics_list": ["CPU Scheduling", "Virtual Memory & Paging"],
            "difficulty_preference": "Intermediate",
        },
        headers=headers,
    )
    assert job_res.status_code == 200, job_res.text
    course_id = job_res.json()["course_id"]

    # Update course metadata
    patch_c = client.patch(
        f"/api/v1/courses/{course_id}",
        json={"title": "Operating Systems Internals (Updated)", "semester_or_year": "Semester 6"},
        headers=headers,
    )
    assert patch_c.status_code == 200

    # Add a 3rd chapter cleanly (without slow video regen inside this fast test -> generate_ai_content=False)
    add_sec = client.post(
        f"/api/v1/sections/courses/{course_id}/sections",
        json={"title": "Deadlock Avoidance & Banker Algorithm", "module_title": "Module 2", "generate_ai_content": False},
        headers=headers,
    )
    assert add_sec.status_code == 200, add_sec.text
    sec3_id = add_sec.json()["section"]["id"]

    # Edit hierarchical lessons + topics inside sec3
    patch_sec = client.patch(
        f"/api/v1/sections/{sec3_id}/script",
        json={
            "title": "Deadlock Handling & Safe States",
            "introduction": "Resource allocation graphs detect deadlocks under single-instance cycles.",
            "lessons": [
                {
                    "lesson_number": 1,
                    "lesson_title": "Banker Safety Algorithm",
                    "topics": [
                        {
                            "topic_title": "Safe Sequence Verification",
                            "definition": "A state is safe if there exists an execution ordering allowing all processes to finish.",
                            "detailed_explanation": "Maintain Work and Finish vectors to test claim satisfiability iteratively across processes.",
                            "step_by_step": ["Initialize Work = Available", "Find i with Finish[i]==False and Need[i]<=Work"],
                        }
                    ],
                }
            ],
        },
        headers=headers,
    )
    assert patch_sec.status_code == 200
    assert patch_sec.json()["word_count"] > 20

    # Reorder sections (put sec3 first)
    detail = client.get(f"/api/v1/courses/{course_id}", headers=headers).json()
    sec_ids = [s["id"] for s in detail["sections"]]
    assert sec3_id in sec_ids
    reordered = [sec3_id] + [sid for sid in sec_ids if sid != sec3_id]
    reorder_res = client.post(
        f"/api/v1/sections/courses/{course_id}/sections/reorder",
        json={"ordered_section_ids": reordered},
        headers=headers,
    )
    assert reorder_res.status_code == 200

    # Delete added chapter
    del_sec = client.delete(f"/api/v1/sections/{sec3_id}", headers=headers)
    assert del_sec.status_code == 200

    # Cleanup test course
    assert client.delete(f"/api/v1/courses/{course_id}", headers=headers).status_code == 200


def test_chat_conversation_persistence_and_history_management():
    student = _login("student1@eduai.edu", "student123")
    headers = {"Authorization": f"Bearer {student['access_token']}"}
    courses = client.get("/api/v1/courses/?is_published=true", headers=headers).json()
    ml_course = next(c for c in courses if "Machine Learning" in c["title"])
    detail = client.get(f"/api/v1/courses/{ml_course['id']}", headers=headers).json()
    sec1_id = detail["sections"][0]["id"]

    # Turn 1 creates DB conversation
    r1 = client.post(
        "/api/v1/chat/ask",
        json={"course_id": ml_course["id"], "section_id": sec1_id, "message": "What is gradient descent?"},
        headers=headers,
    )
    assert r1.status_code == 200, r1.text
    conv_id = r1.json()["conversation_id"]
    assert conv_id

    # Turn 2 appends to same DB conversation
    r2 = client.post(
        "/api/v1/chat/ask",
        json={
            "course_id": ml_course["id"],
            "section_id": sec1_id,
            "conversation_id": conv_id,
            "message": "What happens if alpha is too large?",
        },
        headers=headers,
    )
    assert r2.status_code == 200
    assert r2.json()["conversation_id"] == conv_id

    hist = client.get(f"/api/v1/chat/conversations/{conv_id}/messages", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()["messages"]) == 4  # 2 user + 2 assistant turns

    assert client.delete(f"/api/v1/chat/conversations/{conv_id}", headers=headers).status_code == 200


def test_hod_analytics_and_teacher_media_upload():
    import base64
    from app.core.config import settings
    from app.core.database import SessionLocal
    from app.models.entities import TeacherMediaProfile

    hod = _login("hod.cs@eduai.edu", "hod123")
    hod_res = client.get("/api/v1/analytics/hod", headers={"Authorization": f"Bearer {hod['access_token']}"})
    assert hod_res.status_code == 200
    hdata = hod_res.json()
    assert hdata["faculty_count"] >= 2
    assert len(hdata["departments"]) >= 1

    teacher = _login("teacher.alan@eduai.edu", "teacher123")
    teacher_id = teacher["user"]["id"]
    t_headers = {"Authorization": f"Bearer {teacher['access_token']}"}

    # Preserve pre-existing profile state cleanly
    db = SessionLocal()
    prev_prof = db.query(TeacherMediaProfile).filter(TeacherMediaProfile.user_id == teacher_id).first()
    prev_portrait_url = prev_prof.portrait_image_url if prev_prof else None
    db.close()

    valid_png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII="
    )
    up = client.post(
        "/api/v1/teachers/media-profile/upload-portrait",
        files={"file": ("avatar.png", io.BytesIO(valid_png), "image/png")},
        headers=t_headers,
    )
    assert up.status_code == 200, up.text
    assert "/api/v1/courses/media/portrait_" in up.json()["portrait_image_url"]

    # Reject invalid upload extension
    bad = client.post(
        "/api/v1/teachers/media-profile/upload-voice",
        files={"file": ("malware.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
        headers=t_headers,
    )
    assert bad.status_code == 400

    # Restore previous clean portrait state if test created temporary file
    if prev_portrait_url is None:
        fname = up.json()["portrait_image_url"].split("/")[-1]
        fpath = os.path.join(settings.MEDIA_DIR, "portraits", fname)
        if os.path.exists(fpath):
            os.remove(fpath)
        db = SessionLocal()
        prof = db.query(TeacherMediaProfile).filter(TeacherMediaProfile.user_id == teacher_id).first()
        if prof:
            prof.portrait_image_url = None
            db.commit()
        db.close()


def test_multi_scene_video_generation_pipeline():
    if not is_ffmpeg_available():
        pytest.skip("FFmpeg unavailable in test environment")

    res = generate_lesson_video(
        course_title="Algorithms & Complexity",
        section_title="Dynamic Programming",
        narration_script="Dynamic programming solves overlapping subproblems with optimal substructure.",
        key_points=["Optimal Substructure", "Memoization", "Bottom-Up Tabulation"],
        output_filename="_pytest_video_check.mp4",
        is_summary=False,
        section_data={
            "introduction": "DP transforms exponential branching into polynomial time.",
            "learning_objectives": ["Formulate recurrences", "Choose memoization vs tabulation"],
            "lessons": [
                {
                    "lesson_title": "Core DP Principle",
                    "topics": [
                        {
                            "topic_title": "Optimal Substructure",
                            "definition": "Global optimal solution builds on optimal subsolutions.",
                            "detailed_explanation": "Subproblems repeat across recursive paths and fit DAG evaluation order.",
                            "step_by_step": ["Define state", "Write recurrence", "Evaluate DAG"],
                            "technical_detail": "dp[i] = min(dp[i], dp[i-coin] + 1)",
                            "worked_example": "Coin change for amount 6 using coins [1, 3, 4] solves greedily wrong vs DP optimal [3, 3].",
                        }
                    ],
                }
            ],
            "important_points": ["Identify overlapping subproblems"],
            "summary": "DP balances memory and runtime cleanly.",
        },
    )
    assert res["scene_count"] >= 5
    assert res["duration_sec"] > 3.0
    val = validate_video_file(res["video_path"])
    assert val["valid"] is True
    for p in (res["video_path"], res["vtt_path"]):
        if p and os.path.exists(p):
            os.remove(p)


def test_direct_publish_and_published_editing_preserves_student_progress():
    import time
    from pypdf import PdfReader

    teacher = _login("teacher.alan@eduai.edu", "teacher123")
    t_headers = {"Authorization": f"Bearer {teacher['access_token']}"}
    student = _login("student1@eduai.edu", "student123")
    s_headers = {"Authorization": f"Bearer {student['access_token']}"}

    # 1. Create a course and wait cleanly for synthesis
    gen = client.post(
        "/api/v1/courses/generate",
        json={
            "title": "Compiler Design & Parsing Test Course",
            "prompt": "Cover lexical analysis, finite automata, and LR parsing with examples.",
            "subject_domain": "Computer Science",
            "number_of_sections": 1,
        },
        headers=t_headers,
    )
    assert gen.status_code == 200, gen.text
    job = gen.json()
    course_id = job["course_id"]

    try:
        # Poll up to 45s for background synthesis (local fallback or Ollama)
        for _ in range(45):
            st = client.get(f"/api/v1/courses/jobs/{job['id']}", headers=t_headers).json()
            if st["status"] in ("completed", "failed"):
                break
            time.sleep(1)

        c_detail = client.get(f"/api/v1/courses/{course_id}", headers=t_headers).json()
        assert len(c_detail["sections"]) >= 1
        sec1 = c_detail["sections"][0]

        # 2. Publish directly to students
        pub = client.post(f"/api/v1/courses/{course_id}/publish?direct=true", headers=t_headers)
        assert pub.status_code == 200, pub.text
        assert pub.json()["is_published"] is True

        # 3. Verify immediately visible in Student's published courses list without re-login
        s_courses = client.get("/api/v1/courses/?is_published=true", headers=s_headers).json()
        assert any(c["id"] == course_id for c in s_courses), "Directly published course must appear immediately for students"

        # 4. Student enrolls, watches 90% video, and completes quiz
        enr = client.post(f"/api/v1/enrollments/enroll/{course_id}", headers=s_headers)
        assert enr.status_code == 200
        vp = client.post(
            "/api/v1/progress/video",
            json={"section_id": sec1["id"], "watched_seconds": 90.0, "duration_seconds": 100.0},
            headers=s_headers,
        )
        assert vp.status_code == 200
        assert vp.json()["watch_percentage"] == 90.0

        # 5. Teacher edits published course title & chapter script
        upd = client.patch(
            f"/api/v1/courses/{course_id}",
            json={"title": "Compiler Design & LR Parsing Updated"},
            headers=t_headers,
        )
        assert upd.status_code == 200
        assert upd.json()["has_unpublished_changes"] is True

        script_res = client.get(f"/api/v1/sections/{sec1['id']}", headers=t_headers).json()
        script_payload = dict(script_res["artifacts"]["script"]["content_json"])
        script_payload["summary"] = "Updated Compiler Summary Marker Verified in PDF & DOCX."
        sc_upd = client.patch(
            f"/api/v1/sections/{sec1['id']}/script",
            json=script_payload,
            headers=t_headers,
        )
        assert sc_upd.status_code == 200
        assert sc_upd.json()["has_unpublished_changes"] is True

        # 6. Teacher clicks Publish Updates -> student sees changes & progress stays 90%
        pub_upd = client.post(f"/api/v1/courses/{course_id}/publish-updates", headers=t_headers)
        assert pub_upd.status_code == 200
        assert pub_upd.json()["has_unpublished_changes"] is False

        s_detail_after = client.get(f"/api/v1/courses/{course_id}", headers=s_headers).json()
        assert s_detail_after["title"] == "Compiler Design & LR Parsing Updated"

        s_prog_after = client.get(f"/api/v1/progress/course/{course_id}", headers=s_headers).json()
        assert s_prog_after[sec1["id"]]["video_watch_percentage"] == 90.0
        assert s_prog_after[sec1["id"]]["is_video_completed"] is True

        # 7. Verify PDF notes contain updated text + Demo University branding on every page
        pdf_res = client.get(f"/api/v1/courses/notes/notes_{course_id[:8]}_sec_1.pdf")
        assert pdf_res.status_code == 200
        reader = PdfReader(io.BytesIO(pdf_res.content))
        assert len(reader.pages) >= 1
        full_pdf_text = "\n".join(p.extract_text() or "" for p in reader.pages)
        assert "Demo University" in full_pdf_text
        assert "Page 1 of" in full_pdf_text
        assert "Updated Compiler Summary Marker" in full_pdf_text

        docx_res = client.get(f"/api/v1/courses/notes/notes_{course_id[:8]}_sec_1.docx")
        assert docx_res.status_code == 200
        assert len(docx_res.content) > 5000
    finally:
        client.delete(f"/api/v1/courses/{course_id}", headers=t_headers)


def test_configurable_institution_branding_endpoints():
    import docx as python_docx
    from pypdf import PdfReader
    from app.services.pdf_generator import generate_notes_pdf
    from app.services.docx_generator import generate_notes_docx

    pub_brand = client.get("/api/v1/auth/institution")
    assert pub_brand.status_code == 200
    orig_name = pub_brand.json()["name"]
    assert orig_name == "Demo University"

    admin = _login("admin@eduai.edu", "admin123")
    a_headers = {"Authorization": f"Bearer {admin['access_token']}"}

    try:
        patch_res = client.patch(
            "/api/v1/admin/institution",
            json={"name": "Springfield Tech University"},
            headers=a_headers,
        )
        assert patch_res.status_code == 200
        assert client.get("/api/v1/auth/institution").json()["name"] == "Springfield Tech University"

        p = generate_notes_pdf(
            "Operating Systems",
            "Process Scheduling",
            {"introduction": "CPU scheduling overview " * 30, "lessons": []},
            "_pytest_brand_check.pdf",
            institution_name="Springfield Tech University",
            subject_domain="Systems",
        )
        d = generate_notes_docx(
            "Operating Systems",
            "Process Scheduling",
            {"introduction": "CPU scheduling overview", "lessons": []},
            "_pytest_brand_check.docx",
            institution_name="Springfield Tech University",
            subject_domain="Systems",
        )
        try:
            reader = PdfReader(p)
            for idx, page in enumerate(reader.pages):
                txt = page.extract_text() or ""
                assert "Springfield Tech University" in txt
                assert f"Page {idx + 1} of {len(reader.pages)}" in txt

            doc = python_docx.Document(d)
            hdr = "\n".join(c.text for tbl in doc.sections[0].header.tables for row in tbl.rows for c in row.cells)
            ftr = doc.sections[0].footer.paragraphs[0].text
            assert "Springfield Tech University" in hdr
            assert "Springfield Tech University" in ftr
        finally:
            for f in (p, d):
                if f and os.path.exists(f):
                    os.remove(f)
    finally:
        client.patch("/api/v1/admin/institution", json={"name": orig_name}, headers=a_headers)
