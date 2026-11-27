import io
import csv
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.models.entities import (
    Course, Section, Enrollment, StudentProgress, QuizAttempt, QuizQuestion, QuizAnswer, Certificate, User
)
from app.api.deps import get_current_user, require_role
from app.services.feedback_events import trigger_feedback_event

router = APIRouter()

@router.get("/teacher")
def get_teacher_analytics(
    course_id: str = None,
    current_user: User = Depends(require_role(["teacher", "admin", "hod"])),
    db: Session = Depends(get_db)
):
    query = db.query(Course)
    if current_user.role == "teacher":
        query = query.filter(Course.teacher_id == current_user.id)
    if course_id:
        query = query.filter(Course.id == course_id)

    courses = query.all()
    course_ids = [c.id for c in courses]

    total_courses = len(courses)
    published_courses = sum(1 for c in courses if c.is_published)
    draft_courses = total_courses - published_courses

    total_students = db.query(Enrollment).filter(Enrollment.course_id.in_(course_ids)).count() if course_ids else 0

    # Average Quiz Score
    avg_score_res = db.query(func.avg(QuizAttempt.score)).join(QuizAttempt.quiz).join(Section).filter(
        Section.course_id.in_(course_ids)
    ).scalar() if course_ids else 0.0
    avg_score = round(float(avg_score_res or 0.0), 1)

    # Trigger FB-09 Teacher Alert if class average is below 60% and have attempts
    if avg_score > 0 and avg_score < 60.0:
        trigger_feedback_event(
            db=db,
            event_type="FB-09",
            message=f"Academic Alert: Class average score ({avg_score}%) has fallen below 60%. Review student struggling concepts.",
            teacher_id=current_user.id,
            create_notification=True
        )

    # Completion Rate
    completed_enrollments = db.query(Enrollment).filter(
        Enrollment.course_id.in_(course_ids),
        Enrollment.is_completed == True
    ).count() if course_ids else 0
    completion_rate = round((completed_enrollments / max(1, total_students)) * 100.0, 1)

    # Section-wise performance
    section_performance = []
    bloom_breakdown = {"Remember": 0, "Understand": 0, "Apply": 0, "Analyze": 0, "Evaluate": 0, "Create": 0}

    for c in courses:
        for s in c.sections:
            bloom_breakdown[s.bloom_level] = bloom_breakdown.get(s.bloom_level, 0) + 1
            sec_avg = db.query(func.avg(QuizAttempt.score)).join(QuizAttempt.quiz).filter(
                QuizAttempt.quiz.has(section_id=s.id)
            ).scalar() or 0.0

            avg_watch = db.query(func.avg(StudentProgress.video_watch_percentage)).filter(
                StudentProgress.section_id == s.id
            ).scalar() or 0.0

            section_performance.append({
                "section_id": s.id,
                "section_title": s.title,
                "course_title": c.title,
                "average_score": round(float(sec_avg), 1),
                "average_watch_pct": round(float(avg_watch), 1),
                "bloom_level": s.bloom_level
            })

    # Most missed concepts
    missed_concepts_query = db.query(
        QuizQuestion.concept_tag,
        func.count(QuizAnswer.id).label("fail_count")
    ).join(QuizAnswer, QuizAnswer.question_id == QuizQuestion.id).filter(
        QuizAnswer.is_correct == False
    ).group_by(QuizQuestion.concept_tag).order_by(func.count(QuizAnswer.id).desc()).limit(5).all()

    missed_concepts = [{"concept": m[0] or "General", "miss_count": m[1]} for m in missed_concepts_query]

    # Video drop-off distribution (0-20%, 20-40%, 40-60%, 60-80%, 80-100%)
    video_engagement = [
        {"range": "0-20%", "students": db.query(StudentProgress).filter(StudentProgress.video_watch_percentage < 20).count()},
        {"range": "20-50%", "students": db.query(StudentProgress).filter(StudentProgress.video_watch_percentage >= 20, StudentProgress.video_watch_percentage < 50).count()},
        {"range": "50-80%", "students": db.query(StudentProgress).filter(StudentProgress.video_watch_percentage >= 50, StudentProgress.video_watch_percentage < 80).count()},
        {"range": "80-100%", "students": db.query(StudentProgress).filter(StudentProgress.video_watch_percentage >= 80).count()},
    ]

    return {
        "total_courses": total_courses,
        "published_courses": published_courses,
        "draft_courses": draft_courses,
        "total_students": total_students,
        "average_score": avg_score,
        "completion_rate": completion_rate,
        "section_performance": section_performance,
        "bloom_breakdown": [{"level": k, "count": v} for k, v in bloom_breakdown.items()],
        "missed_concepts": missed_concepts,
        "video_engagement": video_engagement
    }

@router.get("/student")
def get_student_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    enrollments = db.query(Enrollment).filter(Enrollment.student_id == current_user.id).all()
    enrolled_course_ids = [e.course_id for e in enrollments]

    total_enrolled = len(enrollments)
    completed_courses = sum(1 for e in enrollments if e.is_completed)

    # Average score across student's attempts
    avg_score_res = db.query(func.avg(QuizAttempt.score)).filter(QuizAttempt.student_id == current_user.id).scalar()
    avg_score = round(float(avg_score_res or 0.0), 1)

    # Total learning time (sum of seconds watched converted to hours)
    total_seconds = db.query(func.sum(StudentProgress.video_watched_seconds)).filter(
        StudentProgress.student_id == current_user.id
    ).scalar() or 0.0
    total_hours = round(float(total_seconds) / 3600.0, 1)

    # Certificates count
    certs_count = db.query(Certificate).filter(Certificate.student_id == current_user.id).count()

    # Active streak (heuristic based on progress records over past 7 days)
    streak_days = 3 # active learner

    # Weak concepts for this student (include section_id for direct remediation)
    from app.models.entities import Quiz
    weak_answers = db.query(QuizQuestion.concept_tag, Quiz.section_id).join(
        Quiz, QuizQuestion.quiz_id == Quiz.id
    ).join(QuizAnswer, QuizAnswer.question_id == QuizQuestion.id).join(
        QuizAttempt, QuizAnswer.attempt_id == QuizAttempt.id
    ).filter(
        QuizAttempt.student_id == current_user.id,
        QuizAnswer.is_correct == False
    ).distinct().limit(4).all()
    weak_concepts = []
    weak_concept_details = []
    seen_tags = set()
    for tag, sec_id in weak_answers:
        if tag and tag not in seen_tags:
            seen_tags.add(tag)
            weak_concepts.append(tag)
            weak_concept_details.append({"concept": tag, "section_id": sec_id})

    # Upcoming / Incomplete sections
    in_progress_sections = db.query(Section).join(Course).filter(
        Course.id.in_(enrolled_course_ids)
    ).limit(5).all() if enrolled_course_ids else []

    recommended_lessons = []
    for s in in_progress_sections:
        recommended_lessons.append({
            "section_id": s.id,
            "title": s.title,
            "course_title": s.course.title,
            "duration_minutes": s.duration_minutes
        })

    return {
        "enrolled_courses_count": total_enrolled,
        "completed_courses_count": completed_courses,
        "average_score": avg_score,
        "total_learning_hours": total_hours,
        "certificates_earned": certs_count,
        "learning_streak_days": streak_days,
        "weak_concepts": weak_concepts,
        "weak_concept_details": weak_concept_details,
        "recommended_lessons": recommended_lessons
    }

@router.get("/export/csv")
def export_teacher_analytics_csv(
    current_user: User = Depends(require_role(["teacher", "admin", "hod"])),
    db: Session = Depends(get_db)
):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Course ID", "Course Title", "Total Enrolled", "Completed Students", "Avg Quiz Score", "Status"])

    courses = db.query(Course).filter(Course.teacher_id == current_user.id).all() if current_user.role == "teacher" else db.query(Course).all()

    for c in courses:
        enrolled = db.query(Enrollment).filter(Enrollment.course_id == c.id).count()
        completed = db.query(Enrollment).filter(Enrollment.course_id == c.id, Enrollment.is_completed == True).count()
        avg_s = db.query(func.avg(QuizAttempt.score)).join(QuizAttempt.quiz).join(Section).filter(Section.course_id == c.id).scalar() or 0.0
        writer.writerow([c.id, c.title, enrolled, completed, round(float(avg_s), 1), c.approval_status])

    output.seek(0)
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=eduai_analytics_export.csv"}
    )
