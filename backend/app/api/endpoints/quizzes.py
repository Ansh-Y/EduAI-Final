import re
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.evaluator import evaluate_short_answer
from app.api.deps import get_current_user, require_role
from app.core.database import get_db
from app.models.entities import (
    Course,
    Enrollment,
    Quiz,
    QuizAnswer,
    QuizAttempt,
    QuizQuestion,
    Section,
    StudentProgress,
    User,
)
from app.schemas.schemas import (
    QuizQuestionResponse,
    QuizResponse,
    QuizSubmissionRequest,
    QuizSubmissionResponse,
)
from app.services.feedback_events import trigger_feedback_event

router = APIRouter()


def _norm_answer(text: str) -> str:
    clean = re.sub(r"[\s]+", " ", (text or "").strip().lower())
    return clean.strip(".,;:!?\"'")


def _check_mcq(student_ans: str, correct_ans: str, options: List[str]) -> bool:
    s_norm = _norm_answer(student_ans)
    c_norm = _norm_answer(correct_ans)
    if not s_norm or not c_norm:
        return False
    if s_norm == c_norm:
        return True
    # Support single-letter option choice if client submits "A" / "b"
    if len(s_norm) == 1 and s_norm in "abcd" and options:
        idx = "abcd".index(s_norm)
        if 0 <= idx < len(options) and _norm_answer(options[idx]) == c_norm:
            return True
    return False


def _check_true_false(student_ans: str, correct_ans: str) -> bool:
    s_norm = _norm_answer(student_ans)
    c_norm = _norm_answer(correct_ans)
    if not s_norm or not c_norm:
        return False
    truthy = {"true", "t", "yes", "1"}
    falsy = {"false", "f", "no", "0"}
    if c_norm in truthy:
        return s_norm in truthy
    if c_norm in falsy:
        return s_norm in falsy
    return s_norm == c_norm


def _check_fill_blank(student_ans: str, correct_ans: str) -> bool:
    s_norm = _norm_answer(student_ans)
    if not s_norm or len(s_norm) < 1:
        return False
    raw_variants = [v.strip() for v in re.split(r"[|;/]", correct_ans or "") if v.strip()]
    for variant in raw_variants:
        v_norm = _norm_answer(variant)
        if not v_norm:
            continue
        if s_norm == v_norm:
            return True
        # Whole-phrase equivalence when student wrote slightly extra words containing the full answer term
        if len(v_norm) >= 3 and re.search(rf"(?<!\w){re.escape(v_norm)}(?!\w)", s_norm):
            return True
    return False


@router.get("/{quiz_id}", response_model=QuizResponse)
def get_quiz_by_id(
    quiz_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quiz = db.query(Quiz).filter((Quiz.id == quiz_id) | (Quiz.section_id == quiz_id)).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    course = quiz.section.course
    if current_user.role == "student" and not course.is_published:
        enrolled = (
            db.query(Enrollment)
            .filter(Enrollment.course_id == course.id, Enrollment.student_id == current_user.id)
            .first()
        )
        if not enrolled:
            raise HTTPException(status_code=403, detail="Quiz belongs to an unpublished course")

    questions_res = []
    for q in quiz.questions:
        questions_res.append(
            QuizQuestionResponse(
                id=q.id,
                quiz_id=q.quiz_id,
                question_type=q.question_type,
                question_text=q.question_text,
                options=q.options_json if q.options_json else [],
                explanation=None,  # Hidden until submission
                concept_tag=q.concept_tag,
                bloom_level=q.bloom_level or "Understand",
                exam_importance=q.exam_importance or 8,
                difficulty=q.difficulty or "medium",
                marks=float(q.marks or 1.0),
                source_reference=q.source_reference or quiz.section.title,
                video_timestamp_sec=q.video_timestamp_sec or 0,
            )
        )

    return QuizResponse(
        id=quiz.id,
        section_id=quiz.section_id,
        title=quiz.title,
        pass_percentage=quiz.pass_percentage,
        time_limit_minutes=quiz.time_limit_minutes,
        questions=questions_res,
    )


@router.patch("/questions/{question_id}")
def update_quiz_question(
    question_id: str,
    payload: Dict[str, Any],
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    q = db.query(QuizQuestion).filter(QuizQuestion.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quiz question not found")
    course = q.quiz.section.course
    if current_user.role == "teacher" and course.teacher_id != current_user.id:
        raise HTTPException(status_code=403, detail="Cannot edit another instructor's quiz")

    allowed = {
        "question_text",
        "options_json",
        "correct_answer",
        "model_answer",
        "explanation",
        "concept_tag",
        "bloom_level",
        "difficulty",
        "marks",
        "exam_importance",
    }
    for k, v in payload.items():
        if k == "options":
            q.options_json = v
        elif k in allowed:
            setattr(q, k, v)
    db.commit()
    return {"message": "Question updated cleanly", "question_id": q.id}


@router.post("/{quiz_id}/submit", response_model=QuizSubmissionResponse)
async def submit_quiz(
    quiz_id: str,
    submission: QuizSubmissionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quiz = db.query(Quiz).filter((Quiz.id == quiz_id) | (Quiz.section_id == quiz_id)).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    section = quiz.section
    course = section.course

    if current_user.role == "student" and not course.is_published:
        enrolled = (
            db.query(Enrollment)
            .filter(Enrollment.course_id == course.id, Enrollment.student_id == current_user.id)
            .first()
        )
        if not enrolled:
            raise HTTPException(status_code=403, detail="Not permitted to submit quiz for unpublished course")

    answers_map = {ans.question_id: (ans.student_answer or "").strip() for ans in submission.answers}
    total_questions = len(quiz.questions)
    if total_questions == 0:
        raise HTTPException(status_code=400, detail="Quiz has no questions")

    total_max_marks = sum(max(0.5, float(q.marks or 1.0)) for q in quiz.questions)
    earned_marks_total = 0.0
    question_results = []
    concept_stats: Dict[str, Dict[str, Any]] = {}
    weak_concepts: List[str] = []

    attempt = QuizAttempt(
        student_id=current_user.id,
        quiz_id=quiz.id,
        score=0.0,
        total_points=100.0,
        passed=False,
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    for q in quiz.questions:
        c_tag = q.concept_tag or "core_concept"
        q_max_mark = max(0.5, float(q.marks or 1.0))
        q_weight_pct = (q_max_mark / total_max_marks) * 100.0

        if c_tag not in concept_stats:
            concept_stats[c_tag] = {
                "total": 0,
                "correct": 0,
                "earned_marks": 0.0,
                "possible_marks": 0.0,
            }
        concept_stats[c_tag]["total"] += 1
        concept_stats[c_tag]["possible_marks"] += q_max_mark

        student_ans = answers_map.get(q.id, "")
        is_correct = False
        mark_awarded = 0.0
        pct_awarded = 0.0
        feedback_text = q.explanation or ""
        missing_concepts: List[str] = []

        if q.question_type == "mcq":
            is_correct = _check_mcq(student_ans, q.correct_answer or "", q.options_json or [])
            mark_awarded = q_max_mark if is_correct else 0.0
            pct_awarded = q_weight_pct if is_correct else 0.0
            trigger_feedback_event(
                db=db,
                event_type="FB-01",
                message=f"MCQ Result: {'Correct' if is_correct else 'Incorrect'}. {feedback_text}",
                student_id=current_user.id,
                course_id=course.id,
                section_id=section.id,
                create_notification=False,
            )

        elif q.question_type == "true_false":
            is_correct = _check_true_false(student_ans, q.correct_answer or "")
            mark_awarded = q_max_mark if is_correct else 0.0
            pct_awarded = q_weight_pct if is_correct else 0.0
            trigger_feedback_event(
                db=db,
                event_type="FB-02",
                message=f"True/False Result: {'Correct' if is_correct else 'Incorrect'}. {feedback_text}",
                student_id=current_user.id,
                course_id=course.id,
                section_id=section.id,
                create_notification=False,
            )

        elif q.question_type == "fill_blank":
            is_correct = _check_fill_blank(student_ans, q.correct_answer or "")
            mark_awarded = q_max_mark if is_correct else 0.0
            pct_awarded = q_weight_pct if is_correct else 0.0
            trigger_feedback_event(
                db=db,
                event_type="FB-03",
                message=f"Fill-in-the-blank: {'Correct' if is_correct else 'Incorrect'}. Expected: '{q.correct_answer}'.",
                student_id=current_user.id,
                course_id=course.id,
                section_id=section.id,
                create_notification=False,
            )

        elif q.question_type == "short_answer":
            eval_res = await evaluate_short_answer(
                question_text=q.question_text,
                model_answer=q.model_answer or q.explanation or "",
                student_answer=student_ans,
                concept_tag=c_tag,
            )
            ratio = eval_res["score"] / 10.0
            mark_awarded = round(q_max_mark * ratio, 2)
            pct_awarded = q_weight_pct * ratio
            is_correct = eval_res["is_correct"]
            feedback_text = (
                f"Score: {eval_res['score']}/10 ({eval_res['score_band']}). "
                f"{eval_res['comparison']} {eval_res['improvement_suggestions']}"
            ).strip()
            missing_concepts = eval_res.get("missing_concepts", [])

            trigger_feedback_event(
                db=db,
                event_type="FB-04",
                message=f"Short Answer Graded: {eval_res['score']}/10 ({eval_res['score_band']}).",
                student_id=current_user.id,
                course_id=course.id,
                section_id=section.id,
                create_notification=False,
            )

        if is_correct:
            concept_stats[c_tag]["correct"] += 1
        concept_stats[c_tag]["earned_marks"] += mark_awarded

        if not is_correct:
            # Scoped strictly to THIS student's historical failed attempts (fixes cross-student leakage bug!)
            past_fails = (
                db.query(QuizAnswer)
                .join(QuizAttempt, QuizAnswer.attempt_id == QuizAttempt.id)
                .filter(
                    QuizAttempt.student_id == current_user.id,
                    QuizAnswer.is_correct == False,
                    QuizAnswer.question_id == q.id,
                    QuizAttempt.id != attempt.id,
                )
                .count()
            )
            if past_fails >= 2:
                trigger_feedback_event(
                    db=db,
                    event_type="FB-11",
                    message=f"Escalation Alert: Student has struggled 3+ times with concept '{c_tag}'. Adaptive micro-lesson recommended.",
                    student_id=current_user.id,
                    teacher_id=course.teacher_id,
                    course_id=course.id,
                    section_id=section.id,
                    create_notification=True,
                )

        earned_marks_total += pct_awarded

        ans_record = QuizAnswer(
            attempt_id=attempt.id,
            question_id=q.id,
            student_answer=student_ans,
            is_correct=is_correct,
            points_awarded=round(pct_awarded, 2),
            feedback_text=feedback_text,
            missing_concepts=missing_concepts,
        )
        db.add(ans_record)

        question_results.append(
            {
                "question_id": q.id,
                "question_text": q.question_text,
                "question_type": q.question_type,
                "difficulty": q.difficulty or "medium",
                "marks": q_max_mark,
                "student_answer": student_ans,
                "correct_answer": q.correct_answer or q.model_answer,
                "is_correct": is_correct,
                "points_awarded": round(pct_awarded, 1),
                "marks_awarded": round(mark_awarded, 2),
                "explanation": feedback_text,
                "concept_tag": c_tag,
                "missing_concepts": missing_concepts,
                "video_timestamp_sec": q.video_timestamp_sec or 0,
            }
        )

    final_score = round(min(100.0, earned_marks_total), 1)
    passed = final_score >= quiz.pass_percentage
    attempt.score = final_score
    attempt.passed = passed
    db.commit()

    # Reconciled Weak Concept Detection (< 50% earned marks accuracy!)
    for c_tag, stats in concept_stats.items():
        accuracy = (stats["earned_marks"] / max(0.01, stats["possible_marks"])) * 100.0
        stats["accuracy_percent"] = round(accuracy, 1)
        if accuracy < 50.0:
            weak_concepts.append(c_tag)

    trigger_feedback_event(
        db=db,
        event_type="FB-05",
        message=f"Post-quiz Summary: Score {final_score}% ({'Passed' if passed else 'Failed'}). Pass mark: {quiz.pass_percentage}%.",
        student_id=current_user.id,
        course_id=course.id,
        section_id=section.id,
        metadata_json={"score": final_score, "passed": passed, "weak_concepts": weak_concepts},
        create_notification=True,
    )

    unlocked_next = False
    progress = (
        db.query(StudentProgress)
        .filter(
            StudentProgress.student_id == current_user.id,
            StudentProgress.section_id == section.id,
        )
        .first()
    )
    if not progress:
        progress = StudentProgress(
            student_id=current_user.id,
            section_id=section.id,
            is_quiz_passed=passed,
            is_unlocked=True,
        )
        db.add(progress)
    elif passed:
        progress.is_quiz_passed = True
    db.commit()

    # Unlock next section when video >= 80% AND quiz passed (or when section has no video artifact)
    if progress.is_quiz_passed and progress.video_watch_percentage >= 80.0:
        next_sec = (
            db.query(Section)
            .filter(
                Section.course_id == course.id,
                Section.section_number == section.section_number + 1,
            )
            .first()
        )
        if next_sec:
            next_prog = (
                db.query(StudentProgress)
                .filter(
                    StudentProgress.student_id == current_user.id,
                    StudentProgress.section_id == next_sec.id,
                )
                .first()
            )
            if not next_prog:
                next_prog = StudentProgress(
                    student_id=current_user.id,
                    section_id=next_sec.id,
                    is_unlocked=True,
                )
                db.add(next_prog)
            else:
                next_prog.is_unlocked = True
            unlocked_next = True
            db.commit()

    from app.api.endpoints.progress import check_and_issue_course_certificate
    check_and_issue_course_certificate(db, current_user, course)

    if passed:
        msg = (
            f"Congratulations! You passed with {final_score}%."
            + (" Next module unlocked!" if unlocked_next else " Watch at least 80% of the lecture video to unlock the next module.")
        )
    else:
        msg = (
            f"You scored {final_score}% (pass mark: {quiz.pass_percentage}%). "
            + (
                f"Review weak concepts ({', '.join(weak_concepts)}) via Adaptive Remediation and retry."
                if weak_concepts
                else "Review the chapter explanations and retry."
            )
        )

    return QuizSubmissionResponse(
        attempt_id=attempt.id,
        score=final_score,
        total_points=100.0,
        passed=passed,
        feedback_message=msg,
        concept_breakdown=concept_stats,
        weak_concepts=weak_concepts,
        question_results=question_results,
        unlocked_next_section=unlocked_next,
    )
