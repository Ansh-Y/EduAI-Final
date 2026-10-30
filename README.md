# EduAI — Production-Minded AI-Powered University Learning Management Platform

EduAI is a full-stack, production-engineered university learning management system designed with a **Modern Editorial Academic** visual identity (Swiss-inspired editorial design, deep ink typography, warm ivory/deep charcoal palette, forest green and burnt orange accents).

It automates the complete lifecycle of university courses: single-prompt curricular generation, 6-artifact compilation per section (videos, notes, assessments), student learning progress telemetry, adaptive remediation, and accredited certificate conferral.

---

## Key Platform Capabilities

### 1. Modern Editorial Academic UI/UX
- **Visual Aesthetic**: Tailored for higher education workspaces — no generic SaaS gradients or floating AI blobs.
- **Color System**: Warm ivory (`#F7F6F2`), paper white (`#FFFFFF`), deep ink (`#202421`), forest green (`#245B49`), burnt orange (`#D8794A`), and soft sage (`#E3EAE2`).
- **Dark Mode**: Seamless toggle with zero-flash persistence via CSS variables and `localStorage`.
- **Typography**: Editorial serifs, Manrope/Inter for interface, JetBrains Mono for technical formulas.

### 2. Four Dedicated Academic Roles (RBAC)
- **University Administrator**: Institutional branding, departmental governance, user directory, bulk CSV cohort enrollment, live system health telemetry.
- **Department Head (HOD)**: Course review queue, approve/reject workflow with comments and audit trail, faculty roster.
- **Teacher / Faculty**: Single-prompt AI course generator, section script editor, 6-artifact regeneration controls, real-time teaching analytics, voice/face profile consent.
- **Student**: 5-tab module portal (Main Lesson, Summary Video, Smart Notes, Quiz, Ask Anything RAG), strict progression rules (80% watch + pass quiz to unlock next module), adaptive remediation, accredited diploma downloads.

### 3. Six-Artifact Generation Pipeline
Every course section automatically compiles:
1. **Section Script**: Structured JSON with learning objectives, formulas, definitions, Bloom's taxonomy level, and lecture narration.
2. **Main Lesson Video**: High-definition MP4 synthesized via FFmpeg, with vocal audio and synchronized WebVTT subtitles.
3. **Summary Video**: 2-3 minute recap MP4 highlighting core takeaways.
4. **Smart Notes PDF**: Formatted with ReportLab including university headers, footers, page numbering, and exam highlights.
5. **Smart Notes DOCX**: Editable Word document generated via `python-docx`.
6. **Per-Section Quiz**: 8-12 questions spanning MCQ, True/False, Fill in blanks, and Short Answer evaluated via LLM semantics.

### 4. Adaptive Learning Engine
When a student scores < 50% on any conceptual tag:
- Automatically diagnoses the deficiency.
- Synthesizes a targeted 200-word micro-lesson.
- Produces a 5-point rapid revision cheat sheet.
- Generates a 3-question diagnostic mini-quiz.
- Compares pre-revision vs post-revision scores to measure concrete academic improvement.

### 5. Eleven Automated Feedback Events (FB-01 to FB-11)
Fully wired and logged in the database:
- `FB-01`: MCQ feedback
- `FB-02`: True/False feedback
- `FB-03`: Fill-in-the-blank feedback
- `FB-04`: Short-answer feedback
- `FB-05`: Post-quiz summary
- `FB-06`: Section completion acknowledgement (when video watch >= 80%)
- `FB-07`: Course completion acknowledgement & accredited certificate issue
- `FB-08`: Re-engagement notification after inactivity
- `FB-09`: Teacher alert when class average drops below 60%
- `FB-10`: Weekly teacher performance digest
- `FB-11`: Escalation alert after 3 consecutive failures on the same concept

---

## Quickstart Guide

### 1. Backend Setup
```bash
# Set up Python virtual environment
python3.11 -m venv backend/venv
source backend/venv/bin/activate
pip install -r backend/requirements.txt email-validator

# Seed database with sample institution, courses, artifacts, and users
PYTHONPATH=backend python backend/app/db/seed.py

# Start FastAPI server on port 8000
PYTHONPATH=backend uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive API Documentation: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Access the application at: [http://localhost:5173](http://localhost:5173)

---

## Pre-Seeded Academic Credentials

| Role | Email | Password |
| :--- | :--- | :--- |
| **University Admin** | `admin@eduai.edu` | `admin123` |
| **Department Head (HOD)** | `hod.cs@eduai.edu` | `hod123` |
| **Teacher (Faculty)** | `teacher.alan@eduai.edu` | `teacher123` |
| **Teacher (Faculty)** | `teacher.ada@eduai.edu` | `teacher123` |
| **Student** | `student1@eduai.edu` | `student123` |

*(A quick role switcher pill is also embedded directly in the top header for testing).*

---

## Automated Test Suites

### Backend Unit & Integration Tests (Pytest)
```bash
PYTHONPATH=backend pytest backend/tests/test_eduai.py -v
```
*Result: 7/7 tests passed.*

### Load Testing (Locust)
Simulating 50 concurrent students:
```bash
backend/venv/bin/locust -f backend/tests/locustfile.py --headless -u 50 -r 10 --run-time 10s --host http://127.0.0.1:8000
```
*Result: 367 requests, 0 failures (0.00% error rate), average latency 69 ms, median latency 29 ms.*

---

## Containerized Deployment (Docker)
```bash
docker compose up -d --build
```
Orchestrates:
- `db`: PostgreSQL 15 database
- `redis`: Redis 7 task queue broker
- `backend`: FastAPI Python 3.11 with FFmpeg and ReportLab
- `frontend`: Multi-stage build served via Nginx on port 80

---

## Documentation Directory
- [Architecture & Design System](file:///Users/ansh/Desktop/EduAI-Final/docs/architecture.md)
- [Database Schema & RLS Policies](file:///Users/ansh/Desktop/EduAI-Final/docs/database.md)
- [API & WebSocket Specification](file:///Users/ansh/Desktop/EduAI-Final/docs/api.md)
- [Environment Setup & Installation](file:///Users/ansh/Desktop/EduAI-Final/docs/setup.md)
- [QA Testing & Load Test Report](file:///Users/ansh/Desktop/EduAI-Final/docs/testing.md)
- [Deployment & Infrastructure Guide](file:///Users/ansh/Desktop/EduAI-Final/docs/deployment.md)
