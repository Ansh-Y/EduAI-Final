from locust import HttpUser, task, between
import random

class StudentCohortUser(HttpUser):
    wait_time = between(1, 3)
    token = None
    course_id = None
    section_id = None
    quiz_id = None

    def on_start(self):
        # Authenticate simulated student from seed cohort (student1 to student10)
        idx = random.randint(1, 10)
        res = self.client.post("/api/v1/auth/login", json={
            "email": f"student{idx}@eduai.edu",
            "password": "student123"
        })
        if res.status_code == 200:
            self.token = res.json()["access_token"]
            headers = {"Authorization": f"Bearer {self.token}"}
            courses_res = self.client.get("/api/v1/courses/?is_published=true", headers=headers)
            if courses_res.status_code == 200 and len(courses_res.json()) > 0:
                first_course = courses_res.json()[0]
                self.course_id = first_course["id"]
                detail = self.client.get(f"/api/v1/courses/{self.course_id}", headers=headers).json()
                if detail.get("sections") and len(detail["sections"]) > 0:
                    self.section_id = detail["sections"][0]["id"]
                    q_res = self.client.get(f"/api/v1/quizzes/{self.section_id}", headers=headers)
                    if q_res.status_code == 200:
                        self.quiz_id = q_res.json()["id"]

    @task(4)
    def browse_courses(self):
        if not self.token:
            return
        headers = {"Authorization": f"Bearer {self.token}"}
        self.client.get("/api/v1/courses/?is_published=true", headers=headers)

    @task(3)
    def view_course_detail(self):
        if not self.token or not self.course_id:
            return
        headers = {"Authorization": f"Bearer {self.token}"}
        self.client.get(f"/api/v1/courses/{self.course_id}", headers=headers)

    @task(3)
    def stream_video_progress(self):
        if not self.token or not self.section_id:
            return
        headers = {"Authorization": f"Bearer {self.token}"}
        self.client.post("/api/v1/progress/video", json={
            "section_id": self.section_id,
            "watched_seconds": random.uniform(10.0, 580.0),
            "duration_seconds": 600.0
        }, headers=headers)

    @task(2)
    def submit_quiz_answer(self):
        if not self.token or not self.quiz_id:
            return
        headers = {"Authorization": f"Bearer {self.token}"}
        self.client.post(f"/api/v1/quizzes/{self.quiz_id}/submit", json={
            "quiz_id": self.quiz_id,
            "answers": []
        }, headers=headers)

    @task(1)
    def check_notifications(self):
        if not self.token:
            return
        headers = {"Authorization": f"Bearer {self.token}"}
        self.client.get("/api/v1/notifications/", headers=headers)
