import io
import csv
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.models.entities import (
    Course, Section, Enrollment, StudentProgress, QuizAttempt, QuizQuestion, QuizAnswer, Certificate, User, Department, Quiz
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
    elif current_user.role == "hod":
        query = query.filter(Course.institution_id == current_user.institution_id)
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

    # Most missed concepts (strictly scoped to teacher's/filtered courses)
    missed_concepts_query = (
        db.query(
            QuizQuestion.concept_tag,
            func.count(QuizAnswer.id).label("fail_count")
        )
        .join(QuizAnswer, QuizAnswer.question_id == QuizQuestion.id)
        .join(Quiz, QuizQuestion.quiz_id == Quiz.id)
        .join(Section, Quiz.section_id == Section.id)
        .filter(
            Section.course_id.in_(course_ids),
            QuizAnswer.is_correct == False,
        )
        .group_by(QuizQuestion.concept_tag)
        .order_by(func.count(QuizAnswer.id).desc())
        .limit(5)
        .all()
        if course_ids
        else []
    )

    missed_concepts = [{"concept": m[0] or "General", "miss_count": m[1]} for m in missed_concepts_query]

    # Video drop-off distribution (scoped strictly to filtered courses)
    section_ids_all = [
        row[0]
        for row in db.query(Section.id).filter(Section.course_id.in_(course_ids)).all()
    ] if course_ids else []

    if section_ids_all:
        video_engagement = [
            {"range": "0-20%", "students": db.query(StudentProgress).filter(StudentProgress.section_id.in_(section_ids_all), StudentProgress.video_watch_percentage < 20).count()},
            {"range": "20-50%", "students": db.query(StudentProgress).filter(StudentProgress.section_id.in_(section_ids_all), StudentProgress.video_watch_percentage >= 20, StudentProgress.video_watch_percentage < 50).count()},
            {"range": "50-80%", "students": db.query(StudentProgress).filter(StudentProgress.section_id.in_(section_ids_all), StudentProgress.video_watch_percentage >= 50, StudentProgress.video_watch_percentage < 80).count()},
            {"range": "80-100%", "students": db.query(StudentProgress).filter(StudentProgress.section_id.in_(section_ids_all), StudentProgress.video_watch_percentage >= 80).count()},
        ]
    else:
        video_engagement = [
            {"range": "0-20%", "students": 0},
            {"range": "20-50%", "students": 0},
            {"range": "50-80%", "students": 0},
            {"range": "80-100%", "students": 0},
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

    # Real active learning streak (consecutive distinct active days ending today/yesterday, or count of active days in past 14d)
    activity_dates = set()
    for (dt,) in db.query(StudentProgress.last_accessed_at).filter(StudentProgress.student_id == current_user.id).all():
        if dt:
            activity_dates.add(dt.date())
    for (dt,) in db.query(QuizAttempt.attempted_at).filter(QuizAttempt.student_id == current_user.id).all():
        if dt:
            activity_dates.add(dt.date())

    streak_days = 0
    if activity_dates:
        today = datetime.now(timezone.utc).date()
        cursor = today if today in activity_dates else (today - timedelta(days=1))
        while cursor in activity_dates:
            streak_days += 1
            cursor = cursor - timedelta(days=1)
        if streak_days == 0:
            # Count unique recent active days in past 30 days cleanly if older seeded data
            recent_cutoff = today - timedelta(days=30)
            streak_days = sum(1 for d in activity_dates if d >= recent_cutoff)

    # Weak concepts for this student (include section_id for direct remediation)
    weak_answers = db.query(QuizQuestion.concept_tag, Quiz.section_id).join(
        Quiz, QuizQuestion.quiz_id == Quiz.id
    ).join(QuizAnswer, QuizAnswer.question_id == QuizQuestion.id).join(
        QuizAttempt, QuizAnswer.attempt_id == QuizAttempt.id
    ).filter(
        QuizAttempt.student_id == current_user.id,
        QuizAnswer.is_correct == False
    ).distinct().limit(6).all()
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
            "course_id": s.course_id,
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


@router.get("/hod")
def get_hod_department_analytics(
    current_user: User = Depends(require_role(["hod", "admin"])),
    db: Session = Depends(get_db),
):
    """Live HOD & Department Chair metrics calculated cleanly from institutional DB records."""
    departments = (
        db.query(Department)
        .filter(Department.institution_id == current_user.institution_id)
        .all()
    )
    faculty = (
        db.query(User)
        .filter(
            User.institution_id == current_user.institution_id,
            User.role == "teacher",
            User.is_active == True,
        )
        .all()
    )
    courses = (
        db.query(Course)
        .filter(Course.institution_id == current_user.institution_id)
        .all()
    )

    dept_stats = []
    for d in departments:
        d_courses = [c for c in courses if c.department_id == d.id]
        d_course_ids = [c.id for c in d_courses]
        d_faculty = [f for f in faculty if f.department_id == d.id]
        d_students = (
            db.query(Enrollment).filter(Enrollment.course_id.in_(d_course_ids)).count()
            if d_course_ids
            else 0
        )
        d_avg = (
            db.query(func.avg(QuizAttempt.score))
            .join(QuizAttempt.quiz)
            .join(Section)
            .filter(Section.course_id.in_(d_course_ids))
            .scalar()
            if d_course_ids
            else 0.0
        )
        dept_stats.append(
            {
                "id": d.id,
                "name": d.name,
                "code": d.code,
                "faculty_count": len(d_faculty),
                "faculty_names": [f.full_name for f in d_faculty],
                "courses_count": len(d_courses),
                "published_count": sum(1 for c in d_courses if c.is_published),
                "pending_count": sum(1 for c in d_courses if c.approval_status == "pending_approval"),
                "enrollments_count": d_students,
                "average_score": round(float(d_avg or 0.0), 1),
            }
        )

    return {
        "faculty_count": len(faculty),
        "faculty_roster": [
            {
                "id": f.id,
                "full_name": f.full_name,
                "email": f.email,
                "department_id": f.department_id,
                "courses_count": sum(1 for c in courses if c.teacher_id == f.id),
            }
            for f in faculty
        ],
        "total_courses": len(courses),
        "pending_approvals": sum(1 for c in courses if c.approval_status == "pending_approval"),
        "approved_courses": sum(1 for c in courses if c.approval_status == "approved"),
        "rejected_courses": sum(1 for c in courses if c.approval_status == "rejected"),
        "departments": dept_stats,
    }
