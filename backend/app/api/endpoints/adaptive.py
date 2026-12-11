from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.ai.adaptive_engine import generate_adaptive_remediation
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import (
    AdaptiveLearningHistory,
    GeneratedArtifact,
    QuizAnswer,
    QuizAttempt,
    QuizQuestion,
    Section,
    User,
)
from app.services.feedback_events import trigger_feedback_event

router = APIRouter()


class MiniQuizSubmit(BaseModel):
    history_id: str
    answers: List[str]


def _compute_student_concept_accuracy(
    db: Session,
    student_id: str,
    section_id: str,
    concept_tag: str,
) -> tuple[float, List[Dict[str, Any]]]:
    """Compute real accuracy (0-100) and gather failed question records strictly for this student."""
    rows = (
        db.query(QuizAnswer, QuizQuestion)
        .join(QuizAttempt, QuizAnswer.attempt_id == QuizAttempt.id)
        .join(QuizQuestion, QuizAnswer.question_id == QuizQuestion.id)
        .filter(
            QuizAttempt.student_id == student_id,
            QuizQuestion.concept_tag == concept_tag,
        )
        .order_by(QuizAttempt.attempted_at.desc())
        .all()
    )

    if not rows:
        return 40.0, []

    total_possible = 0.0
    total_earned = 0.0
    failed_info: List[Dict[str, Any]] = []
    seen_q_ids = set()

    for ans, q in rows:
        q_quiz_total = len(q.quiz.questions) if q.quiz and q.quiz.questions else 1
        max_pct = (max(0.5, float(q.marks or 1.0)) / max(0.5, sum(max(0.5, float(qq.marks or 1.0)) for qq in (q.quiz.questions if q.quiz else [q])))) * 100.0 if q_quiz_total else 10.0
        total_possible += max_pct
        total_earned += float(ans.points_awarded or 0.0)

        if not ans.is_correct and q.id not in seen_q_ids:
            seen_q_ids.add(q.id)
            failed_info.append(
                {
                    "question_text": q.question_text,
                    "student_answer": ans.student_answer,
                    "correct_answer": q.correct_answer,
                    "model_answer": q.model_answer,
                    "video_timestamp_sec": q.video_timestamp_sec or 0,
                }
            )

    accuracy = round(min(100.0, max(0.0, (total_earned / max(0.01, total_possible)) * 100.0)), 1)
    return accuracy, failed_info[:5]


@router.get("/recommendation/{section_id}/{concept_tag}")
async def get_adaptive_recommendation(
    section_id: str,
    concept_tag: str,
    force_refresh: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if section_id == "sec-default":
        section = db.query(Section).first()
    else:
        section = db.query(Section).filter(Section.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    actual_accuracy, failed_info = _compute_student_concept_accuracy(
        db, current_user.id, section.id, concept_tag
    )
    video_ts = int(failed_info[0].get("video_timestamp_sec", 0)) if failed_info else 0

    existing = (
        db.query(AdaptiveLearningHistory)
        .filter(
            AdaptiveLearningHistory.student_id == current_user.id,
            AdaptiveLearningHistory.section_id == section.id,
            AdaptiveLearningHistory.concept_tag == concept_tag,
        )
        .order_by(AdaptiveLearningHistory.created_at.desc())
        .first()
    )

    # Refresh automatically if previously contaminated by unrelated ML L2 boilerplate on non-ML topics
    is_stale_boilerplate = bool(
        existing
        and "l2 regularization" in (existing.micro_lesson_text or "").lower()
        and "regularization" not in (concept_tag + section.title).lower()
    )

    if existing and not force_refresh and not is_stale_boilerplate:
        return {
            "id": existing.id,
            "concept_tag": existing.concept_tag,
            "initial_score": existing.initial_score,
            "post_revision_score": existing.post_revision_score,
            "video_timestamp_sec": video_ts,
            "micro_lesson": existing.micro_lesson_text,
            "revision_note": existing.revision_note,
            "mini_quiz": existing.mini_quiz_json,
            "status": existing.status,
        }

    # Fetch rich chapter notes to ground adaptive remediation in actual curriculum content
    script_art = (
        db.query(GeneratedArtifact)
        .filter(
            GeneratedArtifact.section_id == section.id,
            GeneratedArtifact.artifact_type == "script",
        )
        .first()
    )
    section_data = script_art.content_json if script_art and script_art.content_json else {}
    course_title = section.course.title if section.course else "University Course"

    remediation = await generate_adaptive_remediation(
        concept_tag=concept_tag,
        section_title=section.title,
        failed_questions=failed_info,
        section_data=section_data,
        course_title=course_title,
    )

    if existing and (force_refresh or is_stale_boilerplate):
        existing.initial_score = actual_accuracy
        existing.micro_lesson_text = remediation["micro_lesson"]
        existing.revision_note = remediation["revision_note"]
        existing.mini_quiz_json = remediation["mini_quiz"]
        existing.status = "assigned"
        db.commit()
        db.refresh(existing)
        history = existing
    else:
        history = AdaptiveLearningHistory(
            student_id=current_user.id,
            section_id=section.id,
            concept_tag=concept_tag,
            initial_score=actual_accuracy,
            micro_lesson_text=remediation["micro_lesson"],
            revision_note=remediation["revision_note"],
            mini_quiz_json=remediation["mini_quiz"],
            status="assigned",
        )
        db.add(history)
        db.commit()
        db.refresh(history)

    return {
        "id": history.id,
        "concept_tag": history.concept_tag,
        "initial_score": history.initial_score,
        "post_revision_score": history.post_revision_score,
        "video_timestamp_sec": video_ts,
        "micro_lesson": history.micro_lesson_text,
        "revision_note": history.revision_note,
        "mini_quiz": history.mini_quiz_json,
        "status": history.status,
    }


@router.get("/history")
def list_my_adaptive_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(AdaptiveLearningHistory)
        .filter(AdaptiveLearningHistory.student_id == current_user.id)
        .order_by(AdaptiveLearningHistory.created_at.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": r.id,
            "section_id": r.section_id,
            "concept_tag": r.concept_tag,
            "initial_score": r.initial_score,
            "post_revision_score": r.post_revision_score,
            "status": r.status,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/submit-mini-quiz")
def submit_mini_quiz(
    data: MiniQuizSubmit,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    history = (
        db.query(AdaptiveLearningHistory)
        .filter(AdaptiveLearningHistory.id == data.history_id)
        .first()
    )
    if not history:
        raise HTTPException(status_code=404, detail="Adaptive record not found")
    if history.student_id != current_user.id and current_user.role not in ("admin", "teacher"):
        raise HTTPException(status_code=403, detail="Not permitted to submit another student's adaptive remediation")

    mini_quiz = history.mini_quiz_json or []
    correct_count = 0
    total = len(mini_quiz)
    question_breakdown = []

    for idx, q in enumerate(mini_quiz):
        student_a = data.answers[idx].strip() if idx < len(data.answers) and data.answers[idx] else ""
        correct_a = str(q.get("correct_answer") or "").strip()
        is_right = bool(student_a and student_a.lower() == correct_a.lower())
        if is_right:
            correct_count += 1
        question_breakdown.append(
            {
                "question": q.get("question", ""),
                "student_answer": student_a,
                "correct_answer": correct_a,
                "is_correct": is_right,
            }
        )

    post_score = round((correct_count / max(1, total)) * 100.0, 1)
    history.post_revision_score = post_score
    history.status = "completed"
    db.commit()

    section = db.query(Section).filter(Section.id == history.section_id).first()
    improvement = round(post_score - (history.initial_score or 0.0), 1)
    remediated = post_score >= 66.0

    if section:
        trigger_feedback_event(
            db=db,
            event_type="FB-12",
            message=f"Adaptive Remediation {'Passed' if remediated else 'Completed'} for '{history.concept_tag}': {post_score}% (improvement: {'+' if improvement >= 0 else ''}{improvement}%).",
            student_id=current_user.id,
            course_id=section.course_id,
            section_id=section.id,
            metadata_json={
                "concept_tag": history.concept_tag,
                "initial_score": history.initial_score,
                "post_revision_score": post_score,
                "improvement": improvement,
            },
            create_notification=True,
        )

    return {
        "initial_score": history.initial_score,
        "post_revision_score": post_score,
        "improvement_percentage": improvement,
        "question_breakdown": question_breakdown,
        "status": "Remediated Successfully" if remediated else "Further Practice Recommended",
    }
