from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _login(email: str, password: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login_success_and_invalid():
    data = _login("student1@eduai.edu", "student123")
    assert "access_token" in data
    assert data["user"]["role"] == "student"

    res_invalid = client.post("/api/v1/auth/login", json={"email": "student1@eduai.edu", "password": "wrongpassword"})
    assert res_invalid.status_code == 401


def test_register_and_me():
    email = "newscholar.test@eduai.edu"
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "password123",
            "full_name": "New Scholar Test",
            "role": "student",
            "institution_code": "DEMO-UNIV",
        },
    )
    if res.status_code == 400:
        data = _login(email, "password123")
    else:
        assert res.status_code == 200
        data = res.json()
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_role_based_access_control():
    student_token = _login("student1@eduai.edu", "student123")["access_token"]
    headers = {"Authorization": f"Bearer {student_token}"}

    assert client.get("/api/v1/admin/system-health", headers=headers).status_code == 403
    assert client.get("/api/v1/analytics/teacher", headers=headers).status_code == 403

    admin_token = _login("admin@eduai.edu", "admin123")["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    res_admin_ok = client.get("/api/v1/admin/system-health", headers=admin_headers)
    assert res_admin_ok.status_code == 200
    assert res_admin_ok.json()["api_status"] == "healthy"


def test_student_courses_notes_chat_and_adaptive():
    student_token = _login("student1@eduai.edu", "student123")["access_token"]
    headers = {"Authorization": f"Bearer {student_token}"}

    # List & Detail
    res_courses = client.get("/api/v1/courses/?is_published=true", headers=headers)
    assert res_courses.status_code == 200
    courses = res_courses.json()
    assert len(courses) >= 3
    course_id = courses[0]["id"]

    detail = client.get(f"/api/v1/courses/{course_id}", headers=headers).json()
    sec_id = detail["sections"][0]["id"]

    # Section details & artifacts
    sec_res = client.get(f"/api/v1/sections/{sec_id}", headers=headers)
    assert sec_res.status_code == 200
    artifacts = sec_res.json()["artifacts"]
    assert "script" in artifacts
    assert "notes_pdf" in artifacts
    assert "notes_docx" in artifacts

    # PDF & DOCX downloads
    pdf_url = artifacts["notes_pdf"]["file_url"]
    docx_url = artifacts["notes_docx"]["file_url"]
    assert client.get(pdf_url).status_code == 200
    assert client.get(docx_url).status_code == 200

    # Ask Anything RAG
    chat_res = client.post(
        "/api/v1/chat/ask",
        json={"course_id": course_id, "section_id": sec_id, "message": "Explain gradient descent"},
        headers=headers,
    )
    assert chat_res.status_code == 200
    assert len(chat_res.json()["reply"]) > 20

    # Adaptive Learning Recommendation & Mini-Quiz
    ad_res = client.get(f"/api/v1/adaptive/recommendation/{sec_id}/Regularization", headers=headers)
    assert ad_res.status_code == 200
    ad_data = ad_res.json()
    assert len(ad_data["mini_quiz"]) == 3

    mini_ans = [q["correct_answer"] for q in ad_data["mini_quiz"]]
    sub_ad = client.post(
        "/api/v1/adaptive/submit-mini-quiz",
        json={"history_id": ad_data["id"], "answers": mini_ans},
        headers=headers,
    )
    assert sub_ad.status_code == 200
    assert sub_ad.json()["post_revision_score"] == 100.0


def test_certificate_public_verification_and_download():
    res = client.get("/api/v1/certificates/verify/EDU-DEMO-2026")
    assert res.status_code == 200
    data = res.json()
    assert data["valid"] is True
    assert "Student Scholar #1" in data["student_name"]

    dl = client.get("/api/v1/certificates/download/EDU-DEMO-2026")
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"

    res_fake = client.get("/api/v1/certificates/verify/FAKE-NON-EXISTENT-CODE")
    assert res_fake.status_code == 200
    assert res_fake.json()["valid"] is False


def test_quiz_scoring_and_evaluation():
    student_token = _login("student2@eduai.edu", "student123")["access_token"]
    headers = {"Authorization": f"Bearer {student_token}"}

    res_courses = client.get("/api/v1/courses/?is_published=true", headers=headers)
    course_id = res_courses.json()[0]["id"]
    course_detail = client.get(f"/api/v1/courses/{course_id}", headers=headers).json()
    sec_id = course_detail["sections"][0]["id"]

    quiz_res = client.get(f"/api/v1/quizzes/{sec_id}", headers=headers)
    assert quiz_res.status_code == 200
    quiz_data = quiz_res.json()
    assert len(quiz_data["questions"]) > 0

    answers = []
    for q in quiz_data["questions"]:
        if q["question_type"] == "mcq":
            answers.append({"question_id": q["id"], "student_answer": q["options"][0]})
        elif q["question_type"] == "true_false":
            answers.append({"question_id": q["id"], "student_answer": "True"})
        elif q["question_type"] == "fill_blank":
            answers.append({"question_id": q["id"], "student_answer": "ridge"})
        else:
            answers.append({"question_id": q["id"], "student_answer": "Regularization balances variance and bias."})

    sub_res = client.post(
        f"/api/v1/quizzes/{quiz_data['id']}/submit",
        json={"quiz_id": quiz_data["id"], "answers": answers},
        headers=headers,
    )
    assert sub_res.status_code == 200
    res_data = sub_res.json()
    assert "score" in res_data
    assert "concept_breakdown" in res_data


def test_video_progress_and_feedback_fb06():
    student_token = _login("student3@eduai.edu", "student123")["access_token"]
    headers = {"Authorization": f"Bearer {student_token}"}

    res_courses = client.get("/api/v1/courses/?is_published=true", headers=headers)
    course_id = res_courses.json()[0]["id"]
    course_detail = client.get(f"/api/v1/courses/{course_id}", headers=headers).json()
    sec_id = course_detail["sections"][0]["id"]

    prog_res = client.post(
        "/api/v1/progress/video",
        json={"section_id": sec_id, "watched_seconds": 510.0, "duration_seconds": 600.0},
        headers=headers,
    )
    assert prog_res.status_code == 200
    data = prog_res.json()
    assert data["watch_percentage"] >= 80.0
    assert data["is_video_completed"] is True


def test_teacher_course_generation_and_hod_approval_and_delete():
    teacher_token = _login("teacher.alan@eduai.edu", "teacher123")["access_token"]
    t_headers = {"Authorization": f"Bearer {teacher_token}"}

    # Generate course (use 1 section for quick test)
    gen_res = client.post(
        "/api/v1/courses/generate",
        json={
            "title": "Pytest Automated Test Course",
            "prompt": "Generate a concise university course on Automated Software Verification.",
            "subject_domain": "Computer Science",
            "academic_level": "Undergraduate",
            "number_of_sections": 1,
        },
        headers=t_headers,
    )
    assert gen_res.status_code == 200
    job = gen_res.json()
    course_id = job["course_id"]

    # Check teacher analytics & CSV export
    assert client.get("/api/v1/analytics/teacher", headers=t_headers).status_code == 200
    csv_res = client.get("/api/v1/analytics/export/csv", headers=t_headers)
    assert csv_res.status_code == 200
    assert "Course ID,Course Title" in csv_res.text

    # Submit for HOD approval
    pub_res = client.post(f"/api/v1/courses/{course_id}/publish", headers=t_headers)
    assert pub_res.status_code == 200
    assert pub_res.json()["status"] == "pending_approval"

    # HOD rejects (so it stays draft/rejected and teacher can delete)
    hod_token = _login("hod.cs@eduai.edu", "hod123")["access_token"]
    h_headers = {"Authorization": f"Bearer {hod_token}"}
    rej_res = client.post(
        f"/api/v1/courses/{course_id}/approve",
        json={"status": "rejected", "comment": "Cleanup test course"},
        headers=h_headers,
    )
    assert rej_res.status_code == 200
    assert rej_res.json()["status"] == "rejected"

    # Delete test course
    del_res = client.delete(f"/api/v1/courses/{course_id}", headers=t_headers)
    assert del_res.status_code == 200


def test_admin_endpoints_and_integrations():
    admin_token = _login("admin@eduai.edu", "admin123")["access_token"]
    headers = {"Authorization": f"Bearer {admin_token}"}

    assert client.get("/api/v1/admin/institution", headers=headers).status_code == 200
    assert client.get("/api/v1/admin/departments", headers=headers).status_code == 200
    assert client.get("/api/v1/admin/users", headers=headers).status_code == 200
    assert client.get("/api/v1/integrations/", headers=headers).status_code == 200
    assert client.post("/api/v1/integrations/test/ffmpeg", headers=headers).status_code == 200
