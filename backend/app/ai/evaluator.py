import logging
import re
from typing import Any, Dict, List

from app.ai.provider import ai_provider

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "the", "and", "that", "this", "with", "from", "into", "have", "been",
    "were", "they", "their", "which", "where", "when", "what", "will", "would",
    "could", "should", "about", "there", "these", "those", "because", "while",
    "being", "such", "only", "also", "very", "more", "most", "some", "than",
}


def _heuristic_grade_short_answer(
    model_answer: str,
    student_answer: str,
    concept_tag: str,
) -> Dict[str, Any]:
    """Deterministic keyword & concept coverage rubric scorer when live LLM is unavailable."""
    clean_stud = (student_answer or "").strip()
    if len(clean_stud) < 4:
        return {
            "score": 0.0,
            "score_band": "Poor",
            "matched_concepts": [],
            "missing_concepts": [concept_tag],
            "comparison": "Submitted response is too brief or empty to evaluate mastery.",
            "improvement_suggestions": f"Write a complete explanation defining key aspects of {concept_tag}.",
            "is_correct": False,
        }

    model_words = [
        w
        for w in re.findall(r"[a-z0-9_+#-]+", (model_answer or "").lower())
        if len(w) >= 4 and w not in _STOPWORDS
    ]
    stud_words = set(re.findall(r"[a-z0-9_+#-]+", clean_stud.lower()))

    unique_model_kw = list(dict.fromkeys(model_words))
    if not unique_model_kw:
        # Rare edge case if model_answer is missing/tiny
        base_score = min(7.0, round((len(clean_stud.split()) / 12.0) * 6.5, 1))
        return {
            "score": base_score,
            "score_band": "Partial" if base_score >= 5.0 else "Needs Improvement",
            "matched_concepts": [],
            "missing_concepts": [],
            "comparison": "Evaluated using response completeness heuristic (AI rubric grader offline).",
            "improvement_suggestions": "Ensure your answer covers formal definitions and concrete examples.",
            "is_correct": base_score >= 6.0,
        }

    matched = [kw for kw in unique_model_kw if kw in stud_words]
    missed = [kw for kw in unique_model_kw if kw not in stud_words]
    kw_ratio = len(matched) / max(1, len(unique_model_kw))

    # Scale smoothly 0..10 with mild length sufficiency factor so shallow 2-word guesses cannot score high
    len_factor = min(1.0, len(clean_stud.split()) / max(6, min(18, len(unique_model_kw) * 2)))
    raw_score = round(min(10.0, (kw_ratio * 8.5) + (len_factor * 1.5 if kw_ratio > 0.1 else 0.0)), 1)

    if raw_score >= 8.0:
        band = "Excellent"
    elif raw_score >= 6.0:
        band = "Good"
    elif raw_score >= 3.5:
        band = "Partial"
    else:
        band = "Needs Improvement"

    return {
        "score": raw_score,
        "score_band": band,
        "matched_concepts": matched[:6],
        "missing_concepts": missed[:5] or ([] if raw_score >= 6.0 else [concept_tag]),
        "comparison": (
            f"Covered {len(matched)}/{len(unique_model_kw)} core rubric keywords for {concept_tag} "
            f"(evaluated deterministically while live AI grader offline)."
        ),
        "improvement_suggestions": (
            f"Include key ideas related to: {', '.join(missed[:4])}."
            if missed
            else "Well articulated explanation covering core rubric concepts."
        ),
        "is_correct": raw_score >= 6.0,
    }


async def evaluate_short_answer(
    question_text: str,
    model_answer: str,
    student_answer: str,
    concept_tag: str,
) -> Dict[str, Any]:
    """Evaluate open-ended short answer with partial marks (0-10) using AI rubric or keyword fallback."""
    clean_stud = (student_answer or "").strip()
    if len(clean_stud) < 4:
        return {
            "score": 0.0,
            "score_band": "Poor",
            "matched_concepts": [],
            "missing_concepts": [concept_tag],
            "comparison": "No substantive answer submitted.",
            "improvement_suggestions": f"Provide an explanation addressing {concept_tag}.",
            "is_correct": False,
        }

    system_prompt = (
        "You are an impartial university professor grading short-answer exam responses fairly with partial credit (0.0 to 10.0). "
        "Award 8-10 for accurate thorough mastery, 6-7.5 for solid partial mastery, 3-5.5 for incomplete understanding, and 0-2.5 for off-topic/wrong answers."
    )

    user_prompt = f"""
Question: {question_text}
Core Concept: {concept_tag}
Model Rubric Answer: {model_answer}
Student Submitted Answer: {clean_stud}

Return strict JSON ONLY:
{{
  "score": 7.5,
  "score_band": "Good",
  "matched_concepts": ["concept covered 1"],
  "missing_concepts": ["key concept missed if any"],
  "comparison": "1-2 sentences comparing student answer against the rubric honestly.",
  "improvement_suggestions": "Specific actionable study advice."
}}
"""

    res = await ai_provider.generate_json_with_meta(
        prompt=user_prompt,
        system_prompt=system_prompt,
        temperature=0.15,
        max_tokens=700,
        timeout=60.0,
    )
    data = res.get("data")
    if isinstance(data, dict) and "score" in data:
        try:
            score = round(min(10.0, max(0.0, float(data.get("score", 0.0)))), 1)
            band = str(data.get("score_band") or ("Good" if score >= 6.0 else "Partial"))
            missing = data.get("missing_concepts") if isinstance(data.get("missing_concepts"), list) else []
            matched = data.get("matched_concepts") if isinstance(data.get("matched_concepts"), list) else []
            return {
                "score": score,
                "score_band": band,
                "matched_concepts": [str(x) for x in matched],
                "missing_concepts": [str(x) for x in missing],
                "comparison": str(data.get("comparison") or "").strip(),
                "improvement_suggestions": str(data.get("improvement_suggestions") or "").strip(),
                "is_correct": score >= 6.0,
            }
        except Exception as exc:
            logger.warning("Short-answer AI score parse error: %s", exc)

    return _heuristic_grade_short_answer(model_answer, clean_stud, concept_tag)
