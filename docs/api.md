# EduAI REST & WebSocket API Reference

Base Endpoint: `/api/v1`

---

## 1. Authentication (`/auth`)
- `POST /auth/login`: Authenticates with email and password. Returns JWT access token, refresh token, and user profile with roles.
- `POST /auth/register`: Creates an account for student, teacher, HOD, or admin under an institution code.
- `GET /auth/me`: Returns the authenticated user record.
- `POST /auth/refresh`: Issues a new access token given a valid refresh token.

---

## 2. Courses (`/courses`)
- `POST /courses/generate`: Initiates prompt-driven AI course generation. Spawns asynchronous 6-artifact pipeline and returns `job_id`.
- `GET /courses/jobs/{job_id}`: Polls generation progress percentage, active task name, and status.
- `GET /courses/`: Lists courses (filtered by institution, role, and publication status).
- `GET /courses/{id}`: Returns complete course hierarchy, modules, and artifacts.
- `POST /courses/{id}/materials`: Uploads reference PDF or text files; extracts text for RAG indexing.
- `POST /courses/{id}/publish`: Submits course for HOD review or publishes directly if administrator.
- `POST /courses/{id}/approve`: HOD endpoint to approve or reject a course with audit comments.
- `GET /courses/notes/{filename}`: Downloads or previews ReportLab PDF and python-docx files.
- `GET /courses/media/{filename}`: Streams playable MP4 lecture and summary video files.

---

## 3. Sections & Script Editing (`/sections`)
- `GET /sections/{id}`: Returns module details and current status of all 6 learning artifacts.
- `PATCH /sections/{id}/script`: Edits section script before media compilation.
- `POST /sections/{id}/regenerate-artifact`: Triggers independent regeneration of single artifacts (`notes_pdf`, `notes_docx`, `main_video`, `summary_video`, `quiz`).

---

## 4. Quizzes & Assessments (`/quizzes`)
- `GET /quizzes/{id}`: Fetches assessment questions (correct answers remain strictly hidden).
- `POST /quizzes/{id}/submit`: Evaluates answers across all 4 question types (MCQ, True/False, Fill in blanks, Short Answer). Evaluates short answers via LLM semantic comparison. Calculates weak concepts, triggers FB-01..FB-05, and checks section unlocking rules.

---

## 5. Progress & Telemetry (`/progress`)
- `POST /progress/video`: Logs watched seconds and watch percentage. When >= 80%, triggers FB-06 and unlocks subsequent module if quiz is also passed.
- `GET /progress/course/{course_id}`: Returns student's progression matrix across all sections.

---

## 6. Ask Anything Conversational Assistant (`/chat`)
- `POST /chat/ask`: Contextual RAG query answering grounded in section lecture transcripts and uploaded course documents. Returns grounded answer and citations.

---

## 7. Adaptive Learning (`/adaptive`)
- `GET /adaptive/recommendation/{section_id}/{concept_tag}`: Generates or retrieves micro-lesson, 5-point cheat sheet, and 3-question mini-quiz when student scores < 50% on a concept.
- `POST /adaptive/submit-mini-quiz`: Scores mini-quiz and measures pre vs post improvement metrics.

---

## 8. Certificates (`/certificates`)
- `GET /certificates/my`: Returns student's earned accredited certificates.
- `GET /certificates/verify/{code}`: Public verification endpoint confirming validity and conferral date.
- `GET /certificates/download/{code}`: Downloads the official PDF certificate.

---

## 9. University Administration (`/admin`)
- `GET /admin/institution`: Returns institutional configuration and branding.
- `GET /admin/departments`: Lists academic divisions and assigned HODs.
- `GET /admin/users`: Searchable and filterable user directory.
- `PATCH /admin/users/{id}/role`: Updates user privileges.
- `POST /admin/bulk-enroll`: Processes cohort CSV upload with validation and error audit report.
- `GET /admin/system-health`: Returns live telemetry for API, PostgreSQL database, storage, and queue.

---

## 10. WebSockets (`/ws`)
- `WS /ws/pipeline/{job_id}`: Real-time bi-directional streaming of course generation pipeline progress percentage, current task, and artifact completion notifications.
