from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from pydantic import BaseModel

from app.core.database import get_db
from app.models.entities import Section, AdaptiveLearningHistory, QuizAttempt, QuizAnswer, QuizQuestion, User
from app.api.deps import get_current_user
from app.ai.adaptive_engine import generate_adaptive_remediation

router = APIRouter()

class MiniQuizSubmit(BaseModel):
    history_id: str
    answers: List[str]

@router.get("/recommendation/{section_id}/{concept_tag}")
async def get_adaptive_recommendation(
    section_id: str,
    concept_tag: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if section_id == "sec-default":
        section = db.query(Section).first()
    else:
        section = db.query(Section).filter(Section.id == section_id).first()
    if not section:
        raise HTTPException(status_code=404, detail="Section not found")

    # Check if existing recommendation in DB
    existing = db.query(AdaptiveLearningHistory).filter(
        AdaptiveLearningHistory.student_id == current_user.id,
        AdaptiveLearningHistory.section_id == section.id,
        AdaptiveLearningHistory.concept_tag == concept_tag
    ).order_by(AdaptiveLearningHistory.created_at.desc()).first()

    if existing:
        return {
            "id": existing.id,
            "concept_tag": existing.concept_tag,
            "initial_score": existing.initial_score,
            "post_revision_score": existing.post_revision_score,
            "micro_lesson": existing.micro_lesson_text,
            "revision_note": existing.revision_note,
            "mini_quiz": existing.mini_quiz_json,
            "status": existing.status
        }

    # Gather failed questions for this concept
    failed_answers = db.query(QuizAnswer).join(QuizQuestion).filter(
        QuizAnswer.is_correct == False,
        QuizQuestion.concept_tag == concept_tag
    ).limit(5).all()

    failed_info = []
    for fa in failed_answers:
        q = db.query(QuizQuestion).filter(QuizQuestion.id == fa.question_id).first()
        if q:
            failed_info.append({"question_text": q.question_text, "student_answer": fa.student_answer})

    # Generate remediation via Adaptive Engine
    remediation = await generate_adaptive_remediation(concept_tag, section.title, failed_info)

    history = AdaptiveLearningHistory(
        student_id=current_user.id,
        section_id=section.id,
        concept_tag=concept_tag,
        initial_score=35.0, # Triggered below 50%
        micro_lesson_text=remediation["micro_lesson"],
        revision_note=remediation["revision_note"],
        mini_quiz_json=remediation["mini_quiz"],
        status="assigned"
    )
    db.add(history)
    db.commit()
    db.refresh(history)

    return {
        "id": history.id,
        "concept_tag": history.concept_tag,
        "initial_score": history.initial_score,
        "post_revision_score": history.post_revision_score,
        "micro_lesson": history.micro_lesson_text,
        "revision_note": history.revision_note,
        "mini_quiz": history.mini_quiz_json,
        "status": history.status
    }

@router.post("/submit-mini-quiz")
def submit_mini_quiz(
    data: MiniQuizSubmit,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    history = db.query(AdaptiveLearningHistory).filter(AdaptiveLearningHistory.id == data.history_id).first()
    if not history:
        raise HTTPException(status_code=404, detail="Adaptive record not found")

    mini_quiz = history.mini_quiz_json or []
    correct_count = 0
    total = len(mini_quiz)

    for idx, q in enumerate(mini_quiz):
        if idx < len(data.answers):
            student_a = data.answers[idx].strip().lower()
            correct_a = q.get("correct_answer", "").strip().lower()
            if student_a == correct_a:
                correct_count += 1

    post_score = round((correct_count / max(1, total)) * 100.0, 1)
    history.post_revision_score = post_score
    history.status = "completed"
    db.commit()

    improvement = round(post_score - history.initial_score, 1)

    return {
        "initial_score": history.initial_score,
        "post_revision_score": post_score,
        "improvement_percentage": improvement,
        "status": "Remediated Successfully" if post_score >= 70.0 else "Further Practice Recommended"
    }
