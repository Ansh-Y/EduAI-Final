import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.entities import User, Course, Section, Quiz, QuizAttempt, Certificate, FeedbackLog

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_login_success_and_invalid():
    # Valid Student Login
    res_valid = client.post("/api/v1/auth/login", json={"email": "student1@eduai.edu", "password": "student123"})
    assert res_valid.status_code == 200
    data = res_valid.json()
    assert "access_token" in data
    assert data["user"]["role"] == "student"

    # Invalid Password
    res_invalid = client.post("/api/v1/auth/login", json={"email": "student1@eduai.edu", "password": "wrongpassword"})
    assert res_invalid.status_code == 401

def test_role_based_access_control():
    # Login as Student
    res_student = client.post("/api/v1/auth/login", json={"email": "student1@eduai.edu", "password": "student123"})
    student_token = res_student.json()["access_token"]
    headers = {"Authorization": f"Bearer {student_token}"}

    # Attempt to access Admin health endpoint -> Must return 403
    res_admin_forbidden = client.get("/api/v1/admin/system-health", headers=headers)
    assert res_admin_forbidden.status_code == 403

    # Login as Admin
    res_admin = client.post("/api/v1/auth/login", json={"email": "admin@eduai.edu", "password": "admin123"})
    admin_token = res_admin.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Admin access -> Must succeed
    res_admin_ok = client.get("/api/v1/admin/system-health", headers=admin_headers)
    assert res_admin_ok.status_code == 200
    assert res_admin_ok.json()["api_status"] == "healthy"

def test_courses_listing():
    res_student = client.post("/api/v1/auth/login", json={"email": "student1@eduai.edu", "password": "student123"})
    headers = {"Authorization": f"Bearer {res_student.json()['access_token']}"}

    res_courses = client.get("/api/v1/courses/?is_published=true", headers=headers)
    assert res_courses.status_code == 200
    courses = res_courses.json()
    assert len(courses) > 0
    assert courses[0]["is_published"] is True

def test_certificate_public_verification():
    # Test valid demo certificate
    res = client.get("/api/v1/certificates/verify/EDU-DEMO-2026")
    assert res.status_code == 200
    data = res.json()
    assert data["valid"] is True
    assert "Student Scholar #1" in data["student_name"]

    # Test non-existent certificate
    res_fake = client.get("/api/v1/certificates/verify/FAKE-NON-EXISTENT-CODE")
    assert res_fake.status_code == 200
    assert res_fake.json()["valid"] is False

def test_quiz_scoring_and_evaluation():
    # Login as Student
    res_student = client.post("/api/v1/auth/login", json={"email": "student2@eduai.edu", "password": "student123"})
    headers = {"Authorization": f"Bearer {res_student.json()['access_token']}"}

    # Get a course and quiz
    res_courses = client.get("/api/v1/courses/?is_published=true", headers=headers)
    course_id = res_courses.json()[0]["id"]
    course_detail = client.get(f"/api/v1/courses/{course_id}", headers=headers).json()
    sec_id = course_detail["sections"][0]["id"]

    quiz_res = client.get(f"/api/v1/quizzes/{sec_id}", headers=headers)
    assert quiz_res.status_code == 200
    quiz_data = quiz_res.json()
    assert len(quiz_data["questions"]) > 0

    # Submit answers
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
        headers=headers
    )
    assert sub_res.status_code == 200
    res_data = sub_res.json()
    assert "score" in res_data
    assert "concept_breakdown" in res_data

def test_video_progress_and_feedback_fb06():
    res_student = client.post("/api/v1/auth/login", json={"email": "student3@eduai.edu", "password": "student123"})
    headers = {"Authorization": f"Bearer {res_student.json()['access_token']}"}

    res_courses = client.get("/api/v1/courses/?is_published=true", headers=headers)
    course_id = res_courses.json()[0]["id"]
    course_detail = client.get(f"/api/v1/courses/{course_id}", headers=headers).json()
    sec_id = course_detail["sections"][0]["id"]

    # Post 85% watched seconds
    prog_res = client.post(
        "/api/v1/progress/video",
        json={"section_id": sec_id, "watched_seconds": 510.0, "duration_seconds": 600.0},
        headers=headers
    )
    assert prog_res.status_code == 200
    data = prog_res.json()
    assert data["watch_percentage"] >= 80.0
    assert data["is_video_completed"] is True
