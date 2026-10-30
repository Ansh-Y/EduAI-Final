from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from app.core.database import get_db
from app.models.entities import (
    Quiz, QuizQuestion, QuizAttempt, QuizAnswer, StudentProgress, Section, Course, User, AdaptiveLearningHistory
)
from app.schemas.schemas import QuizResponse, QuizQuestionResponse, QuizSubmissionRequest, QuizSubmissionResponse
from app.api.deps import get_current_user
from app.ai.evaluator import evaluate_short_answer
from app.services.feedback_events import trigger_feedback_event

router = APIRouter()

@router.get("/{quiz_id}", response_model=QuizResponse)
def get_quiz_by_id(quiz_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter((Quiz.id == quiz_id) | (Quiz.section_id == quiz_id)).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    questions_res = []
    for q in quiz.questions:
        questions_res.append(QuizQuestionResponse(
            id=q.id,
            quiz_id=q.quiz_id,
            question_type=q.question_type,
            question_text=q.question_text,
            options=q.options_json if q.options_json else [],
            explanation=None, # Hidden until submission
            concept_tag=q.concept_tag,
            bloom_level=q.bloom_level,
            exam_importance=q.exam_importance,
            video_timestamp_sec=q.video_timestamp_sec
        ))

    return QuizResponse(
        id=quiz.id,
        section_id=quiz.section_id,
        title=quiz.title,
        pass_percentage=quiz.pass_percentage,
        time_limit_minutes=quiz.time_limit_minutes,
        questions=questions_res
    )

@router.post("/{quiz_id}/submit", response_model=QuizSubmissionResponse)
async def submit_quiz(
    quiz_id: str,
    submission: QuizSubmissionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    quiz = db.query(Quiz).filter((Quiz.id == quiz_id) | (Quiz.section_id == quiz_id)).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    section = quiz.section
    course = section.course

    # Map submission answers by question_id
    answers_map = {ans.question_id: ans.student_answer.strip() for ans in submission.answers}

    total_questions = len(quiz.questions)
    if total_questions == 0:
        raise HTTPException(status_code=400, detail="Quiz has no questions")

    points_earned = 0.0
    question_results = []
    concept_stats = {}
    weak_concepts = []

    # Create Attempt Record
    attempt = QuizAttempt(
        student_id=current_user.id,
        quiz_id=quiz.id,
        score=0.0,
        total_points=100.0,
        passed=False
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    weight_per_q = 100.0 / total_questions

    for q in quiz.questions:
        c_tag = q.concept_tag or "GeneralKnowledge"
        if c_tag not in concept_stats:
            concept_stats[c_tag] = {"total": 0, "correct": 0}
        concept_stats[c_tag]["total"] += 1

        student_ans = answers_map.get(q.id, "")
        is_correct = False
        awarded = 0.0
        feedback_text = q.explanation or ""
        missing_concepts = []

        if q.question_type == "mcq":
            is_correct = (student_ans.lower() == (q.correct_answer or "").strip().lower())
            awarded = weight_per_q if is_correct else 0.0
            trigger_feedback_event(
                db=db,
                event_type="FB-01",
                message=f"MCQ Result: {'Correct' if is_correct else 'Incorrect'}. {feedback_text}",
                student_id=current_user.id,
                course_id=course.id,
                section_id=section.id,
                create_notification=False
            )

        elif q.question_type == "true_false":
            is_correct = (student_ans.lower() == (q.correct_answer or "").strip().lower())
            awarded = weight_per_q if is_correct else 0.0
            trigger_feedback_event(
                db=db,
                event_type="FB-02",
                message=f"True/False Result: {'Correct' if is_correct else 'Incorrect'}. {feedback_text}",
                student_id=current_user.id,
                course_id=course.id,
                section_id=section.id,
                create_notification=False
            )

        elif q.question_type == "fill_blank":
            clean_correct = (q.correct_answer or "").strip().lower()
            clean_student = student_ans.strip().lower()
            is_correct = (clean_student == clean_correct or clean_student in clean_correct)
            awarded = weight_per_q if is_correct else 0.0
            trigger_feedback_event(
                db=db,
                event_type="FB-03",
                message=f"Fill-in-the-blank: {'Correct' if is_correct else 'Incorrect'}. Expected: '{q.correct_answer}'.",
                student_id=current_user.id,
                course_id=course.id,
                section_id=section.id,
                create_notification=False
            )

        elif q.question_type == "short_answer":
            # Semantic evaluation via LLM
            eval_res = await evaluate_short_answer(
                question_text=q.question_text,
                model_answer=q.model_answer or "",
                student_answer=student_ans,
                concept_tag=c_tag
            )
            score_ratio = eval_res["score"] / 10.0
            awarded = weight_per_q * score_ratio
            is_correct = eval_res["is_correct"]
            feedback_text = f"Score: {eval_res['score']}/10 ({eval_res['score_band']}). {eval_res['comparison']}. {eval_res['improvement_suggestions']}"
            missing_concepts = eval_res.get("missing_concepts", [])

            trigger_feedback_event(
                db=db,
                event_type="FB-04",
                message=f"Short Answer Graded: {eval_res['score']}/10 ({eval_res['score_band']}).",
                student_id=current_user.id,
                course_id=course.id,
                section_id=section.id,
                create_notification=False
            )

        if is_correct:
            concept_stats[c_tag]["correct"] += 1
        else:
            # Check for FB-11 escalation alert (3 consecutive failures on same concept)
            past_fails = db.query(QuizAnswer).filter(
                QuizAnswer.is_correct == False,
                QuizAnswer.question_id == q.id
            ).count()
            if past_fails >= 2:
                trigger_feedback_event(
                    db=db,
                    event_type="FB-11",
                    message=f"Escalation Alert: Student has struggled 3+ times with concept '{c_tag}'. Adaptive micro-lesson recommended.",
                    student_id=current_user.id,
                    teacher_id=course.teacher_id,
                    course_id=course.id,
                    section_id=section.id,
                    create_notification=True
                )

        points_earned += awarded

        # Save Answer Record
        ans_record = QuizAnswer(
            attempt_id=attempt.id,
            question_id=q.id,
            student_answer=student_ans,
            is_correct=is_correct,
            points_awarded=awarded,
            feedback_text=feedback_text,
            missing_concepts=missing_concepts
        )
        db.add(ans_record)

        question_results.append({
            "question_id": q.id,
            "question_text": q.question_text,
            "question_type": q.question_type,
            "student_answer": student_ans,
            "correct_answer": q.correct_answer or q.model_answer,
            "is_correct": is_correct,
            "points_awarded": round(awarded, 1),
            "explanation": feedback_text,
            "concept_tag": c_tag,
            "video_timestamp_sec": q.video_timestamp_sec
        })

    final_score = round(points_earned, 1)
    passed = final_score >= quiz.pass_percentage

    attempt.score = final_score
    attempt.passed = passed
    db.commit()

    # Identify Weak Concepts (< 50% accuracy)
    for c_tag, stats in concept_stats.items():
        accuracy = (stats["correct"] / max(1, stats["total"])) * 100
        stats["accuracy_percent"] = round(accuracy, 1)
        if accuracy < 50:
            weak_concepts.append(c_tag)

    # Post-Quiz Summary Feedback Event FB-05
    trigger_feedback_event(
        db=db,
        event_type="FB-05",
        message=f"Post-quiz Summary: Score {final_score}% ({'Passed' if passed else 'Failed'}). Pass mark: {quiz.pass_percentage}%.",
        student_id=current_user.id,
        course_id=course.id,
        section_id=section.id,
        metadata_json={"score": final_score, "passed": passed, "weak_concepts": weak_concepts},
        create_notification=True
    )

    # Update StudentProgress & Section Unlocking Rules
    unlocked_next = False
    progress = db.query(StudentProgress).filter(
        StudentProgress.student_id == current_user.id,
        StudentProgress.section_id == section.id
    ).first()

    if not progress:
        progress = StudentProgress(
            student_id=current_user.id,
            section_id=section.id,
            is_quiz_passed=passed,
            is_unlocked=True
        )
        db.add(progress)
    else:
        if passed:
            progress.is_quiz_passed = True

    db.commit()

    # Section Unlocking Condition:
    # 1. Watched at least 80% of video
    # 2. Passed section quiz
    if progress.is_quiz_passed and progress.video_watch_percentage >= 80.0:
        # Unlock next section!
        next_sec = db.query(Section).filter(
            Section.course_id == course.id,
            Section.section_number == section.section_number + 1
        ).first()

        if next_sec:
            next_prog = db.query(StudentProgress).filter(
                StudentProgress.student_id == current_user.id,
                StudentProgress.section_id == next_sec.id
            ).first()
            if not next_prog:
                next_prog = StudentProgress(
                    student_id=current_user.id,
                    section_id=next_sec.id,
                    is_unlocked=True
                )
                db.add(next_prog)
            else:
                next_prog.is_unlocked = True
            db.commit()
            unlocked_next = True

    return QuizSubmissionResponse(
        attempt_id=attempt.id,
        score=final_score,
        total_points=100.0,
        passed=passed,
        feedback_message="Congratulations! You passed the section assessment." if passed else f"You scored {final_score}%. A minimum of {quiz.pass_percentage}% is required to advance. Review weak concepts and retry.",
        concept_breakdown=concept_stats,
        weak_concepts=weak_concepts,
        question_results=question_results,
        unlocked_next_section=unlocked_next
    )
