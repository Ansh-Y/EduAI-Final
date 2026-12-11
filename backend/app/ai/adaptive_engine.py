import logging
from typing import Any, Dict, List, Optional

from app.ai.provider import ai_provider

logger = logging.getLogger(__name__)


def _extract_concept_snippet(concept_tag: str, section_data: Optional[Dict[str, Any]]) -> str:
    if not section_data:
        return ""
    tag_clean = concept_tag.lower().replace("_", " ").strip()
    matches: List[str] = []

    for lsn in section_data.get("lessons") or []:
        if not isinstance(lsn, dict):
            continue
        for tp in lsn.get("topics") or []:
            if not isinstance(tp, dict):
                continue
            tp_tag = str(tp.get("tag") or "").lower()
            tp_title = str(tp.get("topic_title") or "").lower()
            if tag_clean in tp_tag or tag_clean in tp_title or tp_tag == concept_tag.lower():
                matches.append(
                    f"Topic: {tp.get('topic_title')}\n"
                    f"Definition: {tp.get('definition', '')}\n"
                    f"Explanation: {tp.get('detailed_explanation', '')}\n"
                    f"Worked Example: {tp.get('worked_example', '')}"
                )

    if not matches:
        for c in section_data.get("concepts") or []:
            if not isinstance(c, dict):
                continue
            c_tag = str(c.get("tag") or "").lower()
            c_title = str(c.get("title") or "").lower()
            if tag_clean in c_tag or tag_clean in c_title or c_tag == concept_tag.lower():
                matches.append(
                    f"Concept: {c.get('title')}\n"
                    f"Definition: {c.get('definition', '')}\n"
                    f"Explanation: {c.get('explanation', '')}\n"
                    f"Example: {c.get('practical_example', '')}"
                )

    if not matches and section_data.get("summary"):
        matches.append(f"Chapter Overview: {section_data.get('summary')}")
    return "\n\n".join(matches)[:2200]


def _build_topic_grounded_fallback_remediation(
    concept_tag: str,
    section_title: str,
    failed_questions: List[Dict[str, Any]],
    section_data: Optional[Dict[str, Any]],
    concept_snippet: str,
) -> Dict[str, Any]:
    """Generate a domain-accurate remediation pack derived from the actual concept & missed items."""
    readable_concept = concept_tag.replace("_", " ").strip().title()
    first_fq = failed_questions[0] if failed_questions else {}
    q_txt = str(first_fq.get("question_text") or f"Core principle of {readable_concept}").strip()
    correct_ref = str(
        first_fq.get("correct_answer")
        or first_fq.get("model_answer")
        or concept_snippet[:240]
        or f"Formal principles and verified invariants of {readable_concept}."
    ).strip()

    micro_lesson = (
        f"Let's clarify '{readable_concept}' from the chapter '{section_title}'.\n\n"
        f"{concept_snippet[:600] if concept_snippet else f'{readable_concept} governs key rules and correctness guarantees in {section_title}.'}\n\n"
        f"Why mistakes happen: Students often overlook boundary assumptions or confuse terminology when answering questions like: "
        f"\"{q_txt[:140]}\". Focus on verifying preconditions step by step before selecting or writing your final answer."
    )

    revision_note = (
        f"• Core Concept: {readable_concept} ({section_title})\n"
        f"• Key Focus Point: {correct_ref[:220]}\n"
        f"• Verification Rule: Check input constraints, state transitions, and concrete examples against chapter notes."
    )

    mini_quiz = [
        {
            "question": f"Which statement accurately characterizes {readable_concept} within {section_title}?",
            "options": [
                correct_ref[:130] if len(correct_ref) >= 12 else f"Enforces formal guarantees defining {readable_concept}",
                "Assumes constraints can be ignored without side effects",
                "Eliminates the need for verification or structured analysis",
                "Applies identically to unrelated non-academic topics",
            ],
            "correct_answer": correct_ref[:130] if len(correct_ref) >= 12 else f"Enforces formal guarantees defining {readable_concept}",
        },
        {
            "question": f"True or False: When solving problems involving {readable_concept}, checking preconditions before computation helps avoid errors.",
            "options": ["True", "False"],
            "correct_answer": "True",
        },
        {
            "question": f"What is the best strategy to master '{readable_concept}' before retaking the assessment?",
            "options": [
                f"Review the formal definition, trace a worked example, and verify edge cases for {readable_concept}",
                "Memorize option letters without reading explanations",
                "Skip worked examples completely",
                "Avoid checking rubric feedback",
            ],
            "correct_answer": f"Review the formal definition, trace a worked example, and verify edge cases for {readable_concept}",
        },
    ]

    return {
        "micro_lesson": micro_lesson,
        "revision_note": revision_note,
        "mini_quiz": mini_quiz,
    }


async def generate_adaptive_remediation(
    concept_tag: str,
    section_title: str,
    failed_questions: List[Dict[str, Any]],
    section_data: Optional[Dict[str, Any]] = None,
    course_title: str = "",
) -> Dict[str, Any]:
    """Generate targeted adaptive remediation (micro-lesson, revision note, 3-Q diagnostic quiz) grounded in chapter & failures."""
    concept_snippet = _extract_concept_snippet(concept_tag, section_data)
    readable_concept = concept_tag.replace("_", " ").strip()

    failures_summary = "\n".join(
        f"- Question: {fq.get('question_text', '')}\n  Student Answered: {fq.get('student_answer', '')}\n  Expected: {fq.get('correct_answer') or fq.get('model_answer', '')}"
        for fq in failed_questions[:4]
    ) or f"Student scored below 50% on questions tagged '{concept_tag}'."

    system_prompt = (
        "You are an empathetic, expert AI university tutor providing personalized adaptive remediation. "
        "Focus strictly on the exact weak concept and course subject below—never inject unrelated subject material."
    )

    user_prompt = f"""
Course: {course_title or 'University Course'}
Chapter: {section_title}
Weak Concept (<50% mastery): {readable_concept} (tag: {concept_tag})

CHAPTER REFERENCE NOTES ON THIS CONCEPT:
{concept_snippet if concept_snippet else 'Reconstruct clearly from academic principles of this chapter title.'}

SPECIFIC MISTAKES THE STUDENT MADE:
{failures_summary}

Create a focused remediation package as strict JSON ONLY matching:
{{
  "micro_lesson": "2-3 concise instructional paragraphs clarifying WHY the misconception occurs, the accurate intuitive + formal explanation, and one concrete step-by-step example.",
  "revision_note": "3-5 crisp high-yield bullet points summarizing definitions, rules, and pitfalls to avoid.",
  "mini_quiz": [
    {{
      "question": "Conceptual check on {readable_concept}?",
      "options": ["Accurate answer", "Distractor 1", "Distractor 2", "Distractor 3"],
      "correct_answer": "Accurate answer"
    }},
    {{
      "question": "True/False diagnostic check on {readable_concept}?",
      "options": ["True", "False"],
      "correct_answer": "True"
    }},
    {{
      "question": "Applied check involving {readable_concept}?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Option A"
    }}
  ]
}}
CRITICAL: Each mini_quiz `correct_answer` MUST match one element in its `options` array verbatim.
"""

    res = await ai_provider.generate_json_with_meta(
        prompt=user_prompt,
        system_prompt=system_prompt,
        temperature=0.3,
        max_tokens=1600,
        timeout=90.0,
    )
    data = res.get("data")
    if isinstance(data, dict) and data.get("micro_lesson") and isinstance(data.get("mini_quiz"), list) and data["mini_quiz"]:
        cleaned_mq = []
        for q in data["mini_quiz"][:3]:
            if not isinstance(q, dict) or not q.get("question"):
                continue
            opts = [str(o).strip() for o in (q.get("options") or []) if str(o).strip()]
            corr = str(q.get("correct_answer") or "").strip()
            if len(opts) >= 2:
                if corr not in opts:
                    matched = next((o for o in opts if o.lower() == corr.lower()), None)
                    corr = matched or opts[0]
                cleaned_mq.append({"question": str(q["question"]).strip(), "options": opts, "correct_answer": corr})
        if cleaned_mq:
            rev = data.get("revision_note", "")
            if isinstance(rev, list):
                rev = "\n".join(f"• {r}" for r in rev)
            return {
                "micro_lesson": str(data["micro_lesson"]).strip(),
                "revision_note": str(rev).strip(),
                "mini_quiz": cleaned_mq,
                "provider": res.get("provider"),
                "model": res.get("model"),
                "is_fallback": False,
            }

    logger.warning("Adaptive remediation fallback for '%s': %s", concept_tag, res.get("error"))
    fb = _build_topic_grounded_fallback_remediation(
        concept_tag, section_title, failed_questions, section_data, concept_snippet
    )
    fb["provider"] = None
    fb["model"] = None
    fb["is_fallback"] = True
    return fb
