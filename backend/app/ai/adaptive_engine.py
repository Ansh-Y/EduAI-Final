import logging
from typing import Dict, Any, List
from app.ai.provider import ai_provider

logger = logging.getLogger(__name__)

async def generate_adaptive_remediation(
    concept_tag: str,
    section_title: str,
    failed_questions: List[Dict[str, Any]]
) -> Dict[str, Any]:
    system_prompt = (
        "You are an Adaptive Learning Specialist at EduAI. A student has demonstrated conceptual "
        "deficiencies on a specific topic. Generate a highly focused micro-lesson, concise revision notes, "
        "and a 3-question diagnostic mini-quiz to remediate their understanding."
    )

    failed_summary = "\n".join([f"- Question: {q.get('question_text')} | Student gave: {q.get('student_answer')}" for q in failed_questions])

    user_prompt = f"""
Target Concept: {concept_tag}
Section: {section_title}
Failed Questions Summary:
{failed_summary}

Generate targeted remediation in JSON:
{{
  "micro_lesson": "A crisp, engaging 200-word explanation that directly resolves common misconceptions.",
  "revision_note": "A 5-point cheat sheet with formulas or definitions for quick mastery.",
  "mini_quiz": [
    {{
      "question_text": "Diagnostic Question 1",
      "options": ["A", "B", "C", "D"],
      "correct_answer": "A",
      "explanation": "Why A clarifies the concept"
    }},
    {{
      "question_text": "Diagnostic Question 2",
      "options": ["A", "B", "C", "D"],
      "correct_answer": "B",
      "explanation": "Why B is correct"
    }},
    {{
      "question_text": "Diagnostic Question 3",
      "options": ["True", "False"],
      "correct_answer": "True",
      "explanation": "True/False diagnostic explanation"
    }}
  ]
}}
"""

    response = await ai_provider.generate_json(user_prompt, system_prompt)
    if response and "micro_lesson" in response and "mini_quiz" in response:
        return response

    # Fallback adaptive remediation
    logger.info("Using built-in deterministic adaptive remediation generator")
    return {
        "micro_lesson": (
            f"### Targeted Remediation: {concept_tag}\n\n"
            f"The core principle behind **{concept_tag}** requires distinguishing theoretical invariants from operational artifacts. "
            f"When evaluating models or algorithmic bounds, remember that error metrics must be decoupled into bias and variance. "
            f"Applying regularization bounds the hypothesis space, preventing overfitting and stabilizing test-time predictions."
        ),
        "revision_note": (
            f"**Key Revision Points for {concept_tag}**:\n"
            f"1. Invariant Preservation: Always maintain deterministic state convergence.\n"
            f"2. Complexity: Binary logarithmic bounds $O(\\log N)$ vs polynomial $O(N^2)$.\n"
            f"3. Metric Hygiene: Precision handles false alarms; Recall handles missed detections.\n"
            f"4. Regularization: Penalizes parameter norms to suppress excessive variance.\n"
            f"5. Validation: Cross-validation guarantees generalization beyond training samples."
        ),
        "mini_quiz": [
            {
                "question_text": f"What is the immediate effect of applying L2 regularization on {concept_tag}?",
                "options": [
                    "Decreases variance by penalizing large parameter weights",
                    "Causes the algorithm to run in non-deterministic time",
                    "Guarantees 100% training accuracy unconditionally",
                    "Permanently deletes half the feature dimensions"
                ],
                "correct_answer": "Decreases variance by penalizing large parameter weights",
                "explanation": "L2 regularization shrinks parameter weights towards zero, mitigating model variance."
            },
            {
                "question_text": "If Precision is 1.0 but Recall is 0.1, what does this indicate?",
                "options": [
                    "Every positive prediction was correct, but 90% of actual positive instances were missed",
                    "The model has zero error across all instances",
                    "The model predicted positive for every single instance",
                    "The metric calculations are mathematically impossible"
                ],
                "correct_answer": "Every positive prediction was correct, but 90% of actual positive instances were missed",
                "explanation": "High precision means low false positives; low recall means high false negatives."
            },
            {
                "question_text": "True or False: Regularization should be completely removed if a model exhibits high bias (underfitting).",
                "options": ["True", "False"],
                "correct_answer": "True",
                "explanation": "Removing or decreasing regularization increases capacity, helping an underfitting model fit the data better."
            }
        ]
    }
