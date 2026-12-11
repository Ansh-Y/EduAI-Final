from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# --- Auth & User ---
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]

class TokenData(BaseModel):
    user_id: Optional[str] = None
    role: Optional[str] = None
    institution_id: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = "student" # student, teacher, hod, admin
    institution_code: Optional[str] = "DEMO-UNIV"
    department_id: Optional[str] = None

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    institution_id: Optional[str] = None
    department_id: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

# --- Course Generation ---
class CourseGenerationRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = None
    subject_domain: str = "Computer Science & Engineering"
    target_audience: str = "Undergraduate Students"
    academic_level: str = "Undergraduate"
    semester_or_year: Optional[str] = "Semester 1 / Year 1"
    number_of_sections: int = Field(default=3, ge=1, le=12)
    preferred_teaching_style: str = "Rigorous, Practical & Exam-Oriented"
    language: str = "English"
    course_duration_hours: float = 6.0
    prompt: str = Field(..., min_length=10)
    learning_objectives: Optional[List[str]] = None
    topics_list: Optional[List[str]] = None
    difficulty_preference: Optional[str] = "Intermediate"
    assessment_preferences: Optional[str] = "MCQ, True/False, Fill-in-Blank, Short Answer"
    additional_instructions: Optional[str] = None

class CourseUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = None
    subject_domain: Optional[str] = None
    target_audience: Optional[str] = None
    academic_level: Optional[str] = None
    semester_or_year: Optional[str] = None
    teaching_style: Optional[str] = None
    language: Optional[str] = None
    duration_hours: Optional[float] = None
    pedagogical_objectives: Optional[str] = None
    topics_list_json: Optional[List[str]] = None
    difficulty_preference: Optional[str] = None
    assessment_preferences: Optional[str] = None
    additional_instructions: Optional[str] = None

class SectionCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    module_title: Optional[str] = None
    duration_minutes: int = Field(default=20, ge=5, le=240)
    bloom_level: str = "Understand"
    exam_importance: int = Field(default=8, ge=1, le=10)
    insert_after_section_number: Optional[int] = None
    generate_ai_content: bool = True

class SectionReorderRequest(BaseModel):
    ordered_section_ids: List[str]

class GenerationJobResponse(BaseModel):
    id: str
    course_id: str
    section_id: Optional[str] = None
    status: str
    progress_percent: int
    current_task: str
    error_details: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# --- Course & Sections ---
class SectionResponse(BaseModel):
    id: str
    course_id: str
    section_number: int
    title: str
    module_title: Optional[str] = None
    duration_minutes: int
    bloom_level: str
    exam_importance: int
    is_unlocked_by_default: bool
    generation_status: Optional[str] = "completed"
    generation_error: Optional[str] = None
    word_count: Optional[int] = 0
    created_at: datetime
    artifacts: List[Dict[str, Any]] = []

    model_config = ConfigDict(from_attributes=True)

class CourseResponse(BaseModel):
    id: str
    institution_id: str
    department_id: str
    teacher_id: str
    title: str
    description: Optional[str] = None
    subject_domain: Optional[str] = None
    target_audience: Optional[str] = None
    academic_level: str
    semester_or_year: Optional[str] = None
    teaching_style: str
    language: str
    duration_hours: float
    is_published: bool
    approval_status: str
    approval_comment: Optional[str] = None
    has_unpublished_changes: bool = False
    pedagogical_objectives: Optional[str] = None
    topics_list_json: Optional[List[str]] = None
    difficulty_preference: Optional[str] = None
    assessment_preferences: Optional[str] = None
    additional_instructions: Optional[str] = None
    syllabus_outline_json: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    teacher_name: Optional[str] = None
    sections_count: int = 0
    enrolled_count: int = 0
    sections: Optional[List[SectionResponse]] = None

    model_config = ConfigDict(from_attributes=True)

class CourseApprovalRequest(BaseModel):
    status: str # "approved" or "rejected"
    comment: Optional[str] = None

# --- Quiz ---
class QuizQuestionResponse(BaseModel):
    id: str
    quiz_id: str
    question_type: str
    question_text: str
    options: Optional[List[str]] = None
    # correct_answer is hidden until submission!
    explanation: Optional[str] = None
    concept_tag: Optional[str] = None
    bloom_level: str
    exam_importance: int
    difficulty: Optional[str] = "medium"
    marks: Optional[float] = 1.0
    source_reference: Optional[str] = None
    video_timestamp_sec: int

class QuizResponse(BaseModel):
    id: str
    section_id: str
    title: str
    pass_percentage: int
    time_limit_minutes: int
    questions: List[QuizQuestionResponse]

class QuizAnswerSubmit(BaseModel):
    question_id: str
    student_answer: str

class QuizSubmissionRequest(BaseModel):
    quiz_id: str
    answers: List[QuizAnswerSubmit]

class QuizSubmissionResponse(BaseModel):
    attempt_id: str
    score: float
    total_points: float
    passed: bool
    feedback_message: str
    concept_breakdown: Dict[str, Any]
    weak_concepts: List[str]
    question_results: List[Dict[str, Any]]
    unlocked_next_section: bool

# --- Progress ---
class VideoProgressUpdate(BaseModel):
    section_id: str
    watched_seconds: float
    duration_seconds: float

class StudentProgressResponse(BaseModel):
    section_id: str
    video_watched_seconds: float
    video_duration_seconds: float
    video_watch_percentage: float
    is_video_completed: bool
    is_quiz_passed: bool
    is_unlocked: bool

# --- Ask Anything (RAG) ---
class ChatMessageRequest(BaseModel):
    course_id: str
    section_id: Optional[str] = None
    conversation_id: Optional[str] = None
    lesson_title: Optional[str] = None
    message: str
    history: Optional[List[Dict[str, str]]] = []

class ChatMessageResponse(BaseModel):
    conversation_id: Optional[str] = None
    message_id: Optional[str] = None
    reply: str
    sources: List[Dict[str, Any]]
    grounded_in_course: bool
    provider: Optional[str] = None
    model: Optional[str] = None
    retrieval_mode: Optional[str] = None
    error: Optional[str] = None

# --- Adaptive Learning ---
class AdaptiveRecommendation(BaseModel):
    concept_tag: str
    initial_score: float
    video_timestamp_sec: int
    micro_lesson: str
    revision_note: str
    mini_quiz: List[Dict[str, Any]]
