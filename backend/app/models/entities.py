import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

class Institution(Base):
    __tablename__ = "institutions"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    code = Column(String, unique=True, nullable=False, index=True)
    domain = Column(String, nullable=True)
    logo_url = Column(String, nullable=True)
    primary_color = Column(String, default="#245B49")
    settings_json = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    departments = relationship("Department", back_populates="institution", cascade="all, delete-orphan")
    users = relationship("User", back_populates="institution")
    courses = relationship("Course", back_populates="institution")


class Department(Base):
    __tablename__ = "departments"

    id = Column(String, primary_key=True, default=generate_uuid)
    institution_id = Column(String, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    code = Column(String, nullable=False)
    hod_id = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    institution = relationship("Institution", back_populates="departments")
    users = relationship("User", back_populates="department")
    courses = relationship("Course", back_populates="department")


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    institution_id = Column(String, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=True, index=True)
    department_id = Column(String, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String, nullable=False, default="student", index=True) # admin, hod, teacher, student
    avatar_url = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    last_login = Column(DateTime(timezone=True), nullable=True)

    institution = relationship("Institution", back_populates="users")
    department = relationship("Department", back_populates="users")
    media_profile = relationship("TeacherMediaProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    courses_created = relationship("Course", back_populates="teacher")
    enrollments = relationship("Enrollment", back_populates="student")
    progress = relationship("StudentProgress", back_populates="student")
    quiz_attempts = relationship("QuizAttempt", back_populates="student")
    certificates = relationship("Certificate", back_populates="student")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class TeacherMediaProfile(Base):
    __tablename__ = "teacher_media_profiles"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    voice_sample_url = Column(String, nullable=True)
    portrait_image_url = Column(String, nullable=True)
    consent_given = Column(Boolean, default=False)
    consent_timestamp = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="media_profile")


class Course(Base):
    __tablename__ = "courses"

    id = Column(String, primary_key=True, default=generate_uuid)
    institution_id = Column(String, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String, ForeignKey("departments.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    subject_domain = Column(String, nullable=True)
    target_audience = Column(String, nullable=True)
    academic_level = Column(String, default="Undergraduate") # Undergraduate, Postgraduate, Professional
    teaching_style = Column(String, default="Practical & Rigorous")
    language = Column(String, default="English")
    duration_hours = Column(Float, default=10.0)
    is_published = Column(Boolean, default=False)
    approval_status = Column(String, default="draft", index=True) # draft, pending_approval, approved, rejected
    approval_comment = Column(Text, nullable=True)
    semester_or_year = Column(String, default="Semester 1")
    pedagogical_objectives = Column(Text, nullable=True)
    topics_list_json = Column(JSON, nullable=True)
    difficulty_preference = Column(String, default="Intermediate")
    assessment_preferences = Column(String, nullable=True)
    additional_instructions = Column(Text, nullable=True)
    syllabus_outline_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    institution = relationship("Institution", back_populates="courses")
    department = relationship("Department", back_populates="courses")
    teacher = relationship("User", back_populates="courses_created")
    sections = relationship("Section", back_populates="course", order_by="Section.section_number", cascade="all, delete-orphan")
    materials = relationship("CourseSourceMaterial", back_populates="course", cascade="all, delete-orphan")
    enrollments = relationship("Enrollment", back_populates="course", cascade="all, delete-orphan")
    certificates = relationship("Certificate", back_populates="course")


class Section(Base):
    __tablename__ = "sections"

    id = Column(String, primary_key=True, default=generate_uuid)
    course_id = Column(String, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    section_number = Column(Integer, nullable=False)
    title = Column(String, nullable=False)
    duration_minutes = Column(Integer, default=15)
    bloom_level = Column(String, default="Understand") # Remember, Understand, Apply, Analyze, Evaluate, Create
    exam_importance = Column(Integer, default=8) # 1-10
    is_unlocked_by_default = Column(Boolean, default=False)
    module_title = Column(String, nullable=True)
    generation_status = Column(String, default="completed")
    generation_error = Column(Text, nullable=True)
    word_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    course = relationship("Course", back_populates="sections")
    artifacts = relationship("GeneratedArtifact", back_populates="section", cascade="all, delete-orphan")
    quiz = relationship("Quiz", back_populates="section", uselist=False, cascade="all, delete-orphan")
    student_progress = relationship("StudentProgress", back_populates="section", cascade="all, delete-orphan")


class CourseSourceMaterial(Base):
    __tablename__ = "course_source_materials"

    id = Column(String, primary_key=True, default=generate_uuid)
    course_id = Column(String, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer, default=0)
    mime_type = Column(String, nullable=True)
    extracted_text = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    course = relationship("Course", back_populates="materials")


class GenerationJob(Base):
    __tablename__ = "generation_jobs"

    id = Column(String, primary_key=True, default=generate_uuid)
    course_id = Column(String, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    section_id = Column(String, nullable=True)
    status = Column(String, default="pending", index=True) # pending, queued, processing, completed, failed
    progress_percent = Column(Integer, default=0)
    current_task = Column(String, default="Initializing generation")
    error_details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class GeneratedArtifact(Base):
    __tablename__ = "generated_artifacts"

    id = Column(String, primary_key=True, default=generate_uuid)
    section_id = Column(String, ForeignKey("sections.id", ondelete="CASCADE"), nullable=False, index=True)
    artifact_type = Column(String, nullable=False, index=True) # script, main_video, summary_video, notes_pdf, notes_docx, quiz
    content_json = Column(JSON, nullable=True)
    file_url = Column(String, nullable=True)
    status = Column(String, default="pending") # pending, queued, processing, completed, failed
    error_message = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    section = relationship("Section", back_populates="artifacts")


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(String, primary_key=True, default=generate_uuid)
    section_id = Column(String, ForeignKey("sections.id", ondelete="CASCADE"), unique=True, nullable=False)
    title = Column(String, nullable=False)
    pass_percentage = Column(Integer, default=70)
    time_limit_minutes = Column(Integer, default=15)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    section = relationship("Section", back_populates="quiz")
    questions = relationship("QuizQuestion", back_populates="quiz", cascade="all, delete-orphan")
    attempts = relationship("QuizAttempt", back_populates="quiz", cascade="all, delete-orphan")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id = Column(String, primary_key=True, default=generate_uuid)
    quiz_id = Column(String, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    question_type = Column(String, nullable=False) # mcq, true_false, fill_blank, short_answer
    question_text = Column(Text, nullable=False)
    options_json = Column(JSON, nullable=True) # list of options for MCQ
    correct_answer = Column(Text, nullable=True)
    model_answer = Column(Text, nullable=True) # for short answer
    explanation = Column(Text, nullable=True)
    concept_tag = Column(String, nullable=True, index=True)
    bloom_level = Column(String, default="Apply")
    exam_importance = Column(Integer, default=8)
    difficulty = Column(String, default="medium")
    marks = Column(Float, default=1.0)
    source_reference = Column(String, nullable=True)
    video_timestamp_sec = Column(Integer, default=0)

    quiz = relationship("Quiz", back_populates="questions")


class Enrollment(Base):
    __tablename__ = "enrollments"

    id = Column(String, primary_key=True, default=generate_uuid)
    institution_id = Column(String, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id = Column(String, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    enrolled_at = Column(DateTime(timezone=True), default=utc_now)
    is_completed = Column(Boolean, default=False)
    completion_date = Column(DateTime(timezone=True), nullable=True)

    student = relationship("User", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")


class StudentProgress(Base):
    __tablename__ = "student_progress"

    id = Column(String, primary_key=True, default=generate_uuid)
    student_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    section_id = Column(String, ForeignKey("sections.id", ondelete="CASCADE"), nullable=False, index=True)
    video_watched_seconds = Column(Float, default=0.0)
    video_duration_seconds = Column(Float, default=600.0)
    video_watch_percentage = Column(Float, default=0.0)
    is_video_completed = Column(Boolean, default=False)
    is_quiz_passed = Column(Boolean, default=False)
    is_unlocked = Column(Boolean, default=False)
    last_accessed_at = Column(DateTime(timezone=True), default=utc_now)

    student = relationship("User", back_populates="progress")
    section = relationship("Section", back_populates="student_progress")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(String, primary_key=True, default=generate_uuid)
    student_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    quiz_id = Column(String, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True)
    score = Column(Float, nullable=False) # percentage score
    total_points = Column(Float, default=100.0)
    passed = Column(Boolean, default=False)
    attempted_at = Column(DateTime(timezone=True), default=utc_now)

    student = relationship("User", back_populates="quiz_attempts")
    quiz = relationship("Quiz", back_populates="attempts")
    answers = relationship("QuizAnswer", back_populates="attempt", cascade="all, delete-orphan")


class QuizAnswer(Base):
    __tablename__ = "quiz_answers"

    id = Column(String, primary_key=True, default=generate_uuid)
    attempt_id = Column(String, ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id = Column(String, ForeignKey("quiz_questions.id", ondelete="CASCADE"), nullable=False)
    student_answer = Column(Text, nullable=False)
    is_correct = Column(Boolean, default=False)
    points_awarded = Column(Float, default=0.0)
    feedback_text = Column(Text, nullable=True)
    missing_concepts = Column(JSON, nullable=True)

    attempt = relationship("QuizAttempt", back_populates="answers")


class AdaptiveLearningHistory(Base):
    __tablename__ = "adaptive_learning_history"

    id = Column(String, primary_key=True, default=generate_uuid)
    student_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    section_id = Column(String, ForeignKey("sections.id", ondelete="CASCADE"), nullable=False, index=True)
    concept_tag = Column(String, nullable=False, index=True)
    initial_score = Column(Float, default=0.0)
    post_revision_score = Column(Float, nullable=True)
    micro_lesson_text = Column(Text, nullable=False)
    revision_note = Column(Text, nullable=False)
    mini_quiz_json = Column(JSON, nullable=False)
    status = Column(String, default="assigned") # assigned, in_progress, completed
    created_at = Column(DateTime(timezone=True), default=utc_now)


class FeedbackLog(Base):
    __tablename__ = "feedback_logs"

    id = Column(String, primary_key=True, default=generate_uuid)
    student_id = Column(String, nullable=True, index=True)
    teacher_id = Column(String, nullable=True, index=True)
    course_id = Column(String, nullable=True, index=True)
    section_id = Column(String, nullable=True)
    event_type = Column(String, nullable=False, index=True) # FB-01 to FB-11
    message = Column(Text, nullable=False)
    metadata_json = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), default=utc_now)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String, default="info") # info, success, warning, alert
    is_read = Column(Boolean, default=False)
    link_url = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="notifications")


class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(String, primary_key=True, default=generate_uuid)
    certificate_code = Column(String, unique=True, nullable=False, index=True)
    student_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id = Column(String, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    institution_id = Column(String, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False)
    issued_at = Column(DateTime(timezone=True), default=utc_now)
    pdf_url = Column(String, nullable=True)
    verification_hash = Column(String, nullable=False)

    student = relationship("User", back_populates="certificates")
    course = relationship("Course", back_populates="certificates")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=generate_uuid)
    institution_id = Column(String, nullable=False, index=True)
    user_id = Column(String, nullable=True, index=True)
    action = Column(String, nullable=False)
    resource_type = Column(String, nullable=False)
    resource_id = Column(String, nullable=True)
    details_json = Column(JSON, default={})
    created_at = Column(DateTime(timezone=True), default=utc_now)


class IntegrationSetting(Base):
    __tablename__ = "integration_settings"

    id = Column(String, primary_key=True, default=generate_uuid)
    institution_id = Column(String, nullable=True, index=True)
    provider_name = Column(String, nullable=False, index=True) # groq, ollama, supabase, cloudflare_r2, whisper, resend
    is_configured = Column(Boolean, default=False)
    is_active = Column(Boolean, default=False)
    status = Column(String, default="disconnected") # connected, disconnected, rate_limited, error
    last_tested_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    config_json = Column(JSON, default={})


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id = Column(String, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    section_id = Column(String, ForeignKey("sections.id", ondelete="SET NULL"), nullable=True, index=True)
    lesson_title = Column(String, nullable=True)
    title = Column(String, default="Course Q&A Session")
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    messages = relationship("ChatMessage", back_populates="conversation", cascade="all, delete-orphan", order_by="ChatMessage.created_at")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String, primary_key=True, default=generate_uuid)
    conversation_id = Column(String, ForeignKey("chat_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String, nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    sources_json = Column(JSON, default=list)
    provider = Column(String, nullable=True)
    model = Column(String, nullable=True)
    retrieval_mode = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    conversation = relationship("ChatConversation", back_populates="messages")


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    id = Column(String, primary_key=True, default=generate_uuid)
    token_jti = Column(String, nullable=False, unique=True, index=True)
    user_id = Column(String, nullable=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), default=utc_now)
