# EduAI Database & Schema Specification

## Relational Entity-Relationship Diagram

```mermaid
erDiagram
    institutions ||--o{ departments : "contains"
    institutions ||--o{ users : "governs"
    institutions ||--o{ courses : "offers"
    departments ||--o{ users : "employs"
    departments ||--o{ courses : "hosts"
    users ||--o{ courses : "authors"
    users ||--o{ enrollments : "registers"
    users ||--o{ student_progress : "tracks"
    users ||--o{ quiz_attempts : "attempts"
    users ||--o{ certificates : "earns"
    users ||--o{ notifications : "receives"
    courses ||--o{ sections : "structured_into"
    courses ||--o{ course_source_materials : "references"
    courses ||--o{ enrollments : "enrolled_by"
    sections ||--o{ generated_artifacts : "produces"
    sections ||--o| quizzes : "assesses"
    sections ||--o{ student_progress : "monitors"
    quizzes ||--o{ quiz_questions : "contains"
    quizzes ||--o{ quiz_attempts : "evaluated_by"
    quiz_attempts ||--o{ quiz_answers : "records"
```

---

## Database Tables

### 1. `institutions`
- `id` (UUID Primary Key)
- `name` (String, e.g. "EduAI University of Technology")
- `code` (String Unique Index, e.g. "DEMO-UNIV")
- `domain` (String)
- `logo_url` (String)
- `primary_color` (String, default "#245B49")
- `settings_json` (JSON)
- `created_at`, `updated_at` (Timestamps)

### 2. `departments`
- `id` (UUID Primary Key)
- `institution_id` (UUID FK -> institutions.id ON DELETE CASCADE)
- `name` (String)
- `code` (String)
- `hod_id` (UUID FK -> users.id)
- `created_at` (Timestamp)

### 3. `users`
- `id` (UUID Primary Key)
- `institution_id` (UUID FK -> institutions.id)
- `department_id` (UUID FK -> departments.id)
- `email` (String Unique Index)
- `hashed_password` (String, bcrypt 12-round salt)
- `full_name` (String)
- `role` (String: "admin", "hod", "teacher", "student")
- `avatar_url` (String)
- `is_active` (Boolean)
- `is_verified` (Boolean)
- `created_at`, `last_login` (Timestamps)

### 4. `courses`
- `id` (UUID Primary Key)
- `institution_id` (UUID FK)
- `department_id` (UUID FK)
- `teacher_id` (UUID FK -> users.id)
- `title`, `description`, `subject_domain`, `target_audience`, `academic_level`
- `teaching_style`, `language`, `duration_hours`
- `is_published` (Boolean)
- `approval_status` (String: "draft", "pending_approval", "approved", "rejected")
- `approval_comment` (Text)
- `created_at`, `updated_at` (Timestamps)

### 5. `sections`
- `id` (UUID Primary Key)
- `course_id` (UUID FK -> courses.id ON DELETE CASCADE)
- `section_number` (Integer)
- `title` (String)
- `duration_minutes` (Integer)
- `bloom_level` (String: Remember, Understand, Apply, Analyze, Evaluate, Create)
- `exam_importance` (Integer: 1-10)
- `is_unlocked_by_default` (Boolean)

### 6. `generated_artifacts`
- `id` (UUID Primary Key)
- `section_id` (UUID FK -> sections.id ON DELETE CASCADE)
- `artifact_type` (String: script, main_video, summary_video, notes_pdf, notes_docx, quiz)
- `content_json` (JSON)
- `file_url` (String)
- `status` (String: pending, queued, processing, completed, failed)
- `error_message` (Text)
- `updated_at` (Timestamp)

### 7. `quizzes` & `quiz_questions`
- `quizzes`: `id`, `section_id`, `title`, `pass_percentage`, `time_limit_minutes`
- `quiz_questions`: `id`, `quiz_id`, `question_type` (mcq, true_false, fill_blank, short_answer), `question_text`, `options_json`, `correct_answer`, `model_answer`, `explanation`, `concept_tag`, `bloom_level`, `exam_importance`, `video_timestamp_sec`

### 8. `student_progress`
- `id` (UUID Primary Key)
- `student_id` (UUID FK -> users.id)
- `section_id` (UUID FK -> sections.id)
- `video_watched_seconds` (Float)
- `video_duration_seconds` (Float)
- `video_watch_percentage` (Float)
- `is_video_completed` (Boolean, true when watch_percentage >= 80%)
- `is_quiz_passed` (Boolean)
- `is_unlocked` (Boolean)

### 9. `feedback_logs` & `notifications`
- Logs all 11 feedback events (`FB-01` to `FB-11`) with audit trail and delivery.

### 10. `certificates`
- `id`, `certificate_code` (Unique Index), `student_id`, `course_id`, `institution_id`, `issued_at`, `pdf_url`, `verification_hash`

---

## Row Level Security (RLS) Policies
For Supabase PostgreSQL deployment:
1. `users`: Users can read their own profile; Administrators can manage users within their institution (`institution_id = auth.jwt()->>'institution_id'`).
2. `courses`: Students can read published courses; Faculty can read/write their authored courses; HODs can read/approve departmental courses.
3. `student_progress`: Students can only access and update their own progress records (`student_id = auth.uid()`).
