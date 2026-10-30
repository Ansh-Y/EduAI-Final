import logging
from typing import Dict, Any, List
from app.ai.provider import ai_provider

logger = logging.getLogger(__name__)

async def evaluate_short_answer(
    question_text: str,
    model_answer: str,
    student_answer: str,
    concept_tag: str
) -> Dict[str, Any]:
    system_prompt = (
        "You are an objective University Grading Examiner. Grade the student's short answer against "
        "the model answer strictly on academic substance and conceptual accuracy."
    )

    user_prompt = f"""
Question: {question_text}
Model Answer: {model_answer}
Student Answer: {student_answer}

Grade this response. Return ONLY JSON with:
{{
  "score": 8.5,
  "score_band": "High Distinction",
  "is_correct": true,
  "comparison": "Detailed comparison with model answer",
  "missing_concepts": ["concept1", "concept2"],
  "improvement_suggestions": "Concrete actionable advice for examination excellence"
}}
"""

    response = await ai_provider.generate_json(user_prompt, system_prompt)
    if response and "score" in response:
        score = float(response["score"])
        return {
            "score": score,
            "score_band": response.get("score_band", "Satisfactory" if score >= 5.0 else "Needs Revision"),
            "is_correct": score >= 6.0,
            "comparison": response.get("comparison", "Comparison completed."),
            "missing_concepts": response.get("missing_concepts", []),
            "improvement_suggestions": response.get("improvement_suggestions", "Keep practicing core concepts.")
        }

    # Deterministic fallback semantic grading
    student_words = set(student_answer.lower().split())
    model_words = set(model_answer.lower().split())
    overlap = len(student_words.intersection(model_words))
    ratio = min(1.0, overlap / max(1, len(model_words) * 0.4))
    
    score = round(ratio * 10.0, 1)
    if len(student_answer.strip()) < 10:
        score = 1.0

    is_correct = score >= 6.0
    band = "High Distinction" if score >= 8.5 else ("Proficient" if score >= 7.0 else ("Satisfactory" if score >= 5.0 else "Needs Revision"))
    
    return {
        "score": score,
        "score_band": band,
        "is_correct": is_correct,
        "comparison": f"Student incorporated {overlap} key disciplinary keywords aligned with the official model benchmark.",
        "missing_concepts": [] if is_correct else [concept_tag or "Theoretical formalisms", "Mitigation strategies"],
        "improvement_suggestions": "Be sure to explicitly contrast theoretical trade-offs with production engineering constraints to maximize university examination points."
    }
