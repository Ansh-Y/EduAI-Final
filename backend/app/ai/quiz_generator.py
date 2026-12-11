import logging
import re
from typing import Any, Dict, List

from app.ai.provider import ai_provider

logger = logging.getLogger(__name__)


def _extract_section_context(section_title: str, section_data: Dict[str, Any]) -> str:
    parts: List[str] = [f"Chapter Title: {section_title}"]
    if section_data.get("introduction"):
        parts.append(f"Introduction: {str(section_data['introduction'])[:600]}")

    for lsn in (section_data.get("lessons") or [])[:4]:
        if not isinstance(lsn, dict):
            continue
        parts.append(f"Lesson: {lsn.get('lesson_title', '')}")
        for tp in (lsn.get("topics") or [])[:3]:
            if not isinstance(tp, dict):
                continue
            parts.append(
                f"  Topic [{tp.get('tag', '')}] {tp.get('topic_title', '')}: "
                f"Def={str(tp.get('definition', ''))[:240]} | "
                f"Expl={str(tp.get('detailed_explanation', ''))[:320]} | "
                f"Tech={str(tp.get('technical_detail', tp.get('formula', '')))[:200]}"
            )

    if not section_data.get("lessons"):
        for c in (section_data.get("concepts") or [])[:6]:
            if isinstance(c, dict):
                parts.append(
                    f"Concept [{c.get('tag', '')}] {c.get('title', '')}: "
                    f"{str(c.get('definition', ''))[:200]} {str(c.get('explanation', ''))[:280]}"
                )

    if section_data.get("important_points"):
        parts.append("Important Exam Points: " + "; ".join(str(x) for x in section_data["important_points"][:4]))
    if section_data.get("summary"):
        parts.append(f"Summary: {str(section_data['summary'])[:500]}")

    return "\n".join(parts)[:3800]


def _normalize_question(raw_q: Dict[str, Any], default_tag: str, section_title: str) -> Dict[str, Any]:
    qtype = str(raw_q.get("question_type") or "mcq").lower().strip()
    if qtype not in ("mcq", "true_false", "fill_blank", "short_answer"):
        qtype = "mcq"

    q_text = str(raw_q.get("question_text") or "").strip()
    options = raw_q.get("options") if isinstance(raw_q.get("options"), list) else []
    options = [str(o).strip() for o in options if str(o).strip()]
    correct = str(raw_q.get("correct_answer") or "").strip()
    model_ans = str(raw_q.get("model_answer") or "").strip()

    if qtype == "mcq":
        if len(options) < 2:
            options = [
                correct or f"Core principle of {section_title}",
                "Unrelated architectural pattern",
                "Deprecated legacy assumption",
                "None of the above",
            ]
        # Ensure correct matches one of the options cleanly
        if correct and correct not in options:
            matched = next((o for o in options if o.lower() == correct.lower() or correct.lower() in o.lower()), None)
            if matched:
                correct = matched
            else:
                options[0] = correct
        if not correct and options:
            correct = options[0]
    elif qtype == "true_false":
        options = ["True", "False"]
        correct = "True" if correct.lower().startswith("t") else "False"
    elif qtype == "fill_blank":
        options = []
        if not correct:
            correct = model_ans.split(".")[0][:60].strip() or section_title.split()[0]
    else:  # short_answer
        options = []
        if not model_ans:
            model_ans = correct or str(raw_q.get("explanation") or f"Explain core mechanisms of {section_title}.")

    diff = str(raw_q.get("difficulty") or "medium").lower().strip()
    if diff not in ("easy", "medium", "hard"):
        diff = "medium"

    default_marks = 2.0 if qtype == "short_answer" else 1.0
    try:
        marks = float(raw_q.get("marks") or default_marks)
    except Exception:
        marks = default_marks

    return {
        "question_type": qtype,
        "question_text": q_text,
        "options": options if qtype in ("mcq", "true_false") else None,
        "correct_answer": "" if qtype == "short_answer" else correct,
        "model_answer": model_ans if qtype == "short_answer" else (model_ans or None),
        "explanation": str(raw_q.get("explanation") or f"Grounded in {section_title}.").strip(),
        "concept_tag": str(raw_q.get("concept_tag") or default_tag).strip() or default_tag,
        "bloom_level": str(raw_q.get("bloom_level") or "Understand").strip(),
        "difficulty": diff,
        "marks": marks,
        "source_reference": str(raw_q.get("source_reference") or section_title).strip(),
        "exam_importance": min(10, max(1, int(raw_q.get("exam_importance") or 8))),
        "video_timestamp_sec": int(raw_q.get("video_timestamp_sec") or 0),
    }


def _build_content_grounded_fallback_quiz(
    section_title: str,
    section_data: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Construct subject-accurate fallback questions from actual chapter concepts when AI is offline."""
    concepts = [c for c in (section_data.get("concepts") or []) if isinstance(c, dict) and c.get("title")]
    imp_points = [str(p) for p in (section_data.get("important_points") or []) if p]
    summary = str(section_data.get("summary") or f"Core principles of {section_title}.")

    c1 = concepts[0] if len(concepts) > 0 else {"tag": "core_concept", "title": section_title, "definition": summary, "explanation": summary}
    c2 = concepts[1] if len(concepts) > 1 else c1
    c3 = concepts[2] if len(concepts) > 2 else c1

    tag1 = c1.get("tag") or "core_concept"
    tag2 = c2.get("tag") or tag1
    tag3 = c3.get("tag") or tag1

    def1 = str(c1.get("definition") or c1.get("explanation") or summary).strip()[:180]
    def2 = str(c2.get("definition") or c2.get("explanation") or summary).strip()[:180]

    questions = [
        {
            "question_type": "mcq",
            "question_text": f"Which statement best defines '{c1.get('title', section_title)}' in {section_title}?",
            "options": [
                def1 or f"Core formal mechanism defining {c1.get('title')}",
                "It eliminates the need to verify system preconditions or inputs",
                "It applies exclusively to graphical user interface styling",
                "It guarantees constant zero memory usage under any workload",
            ],
            "correct_answer": def1 or f"Core formal mechanism defining {c1.get('title')}",
            "explanation": f"{c1.get('title')} specifically addresses: {def1}",
            "concept_tag": tag1,
            "bloom_level": "Understand",
            "difficulty": "easy",
            "marks": 1.0,
            "source_reference": section_title,
            "exam_importance": 9,
            "video_timestamp_sec": 30,
        },
        {
            "question_type": "mcq",
            "question_text": f"In the study of {c2.get('title', section_title)}, what is the primary goal emphasized in this chapter?",
            "options": [
                def2 or f"Rigorous analysis and structured problem solving for {c2.get('title')}",
                "Randomizing state outputs without invariant validation",
                "Bypassing structured design decompositions altogether",
                "Storing redundant unverified state across unrelated modules",
            ],
            "correct_answer": def2 or f"Rigorous analysis and structured problem solving for {c2.get('title')}",
            "explanation": f"As detailed in this chapter, {c2.get('title')} focuses on: {def2}",
            "concept_tag": tag2,
            "bloom_level": "Analyze",
            "difficulty": "medium",
            "marks": 1.0,
            "source_reference": section_title,
            "exam_importance": 8,
            "video_timestamp_sec": 75,
        },
        {
            "question_type": "mcq",
            "question_text": f"Which of the following is highlighted as a key takeaway or practical invariant in {section_title}?",
            "options": [
                imp_points[0][:140] if imp_points else f"Checking boundary conditions and invariants in {section_title}",
                "Preconditions only matter after deployment fails",
                "Conceptual definitions never influence practical design trade-offs",
                "None of the chapter concepts affect implementation reliability",
            ],
            "correct_answer": imp_points[0][:140] if imp_points else f"Checking boundary conditions and invariants in {section_title}",
            "explanation": f"High-yield takeaway: {imp_points[0] if imp_points else summary[:150]}",
            "concept_tag": tag3,
            "bloom_level": "Apply",
            "difficulty": "medium",
            "marks": 1.0,
            "source_reference": section_title,
            "exam_importance": 8,
            "video_timestamp_sec": 110,
        },
        {
            "question_type": "true_false",
            "question_text": f"True or False: Verifying preconditions and structural invariants is essential when applying {c1.get('title', section_title)}.",
            "options": ["True", "False"],
            "correct_answer": "True",
            "explanation": f"Preconditions and invariants ensure correctness and reliability in {section_title}.",
            "concept_tag": tag1,
            "bloom_level": "Understand",
            "difficulty": "easy",
            "marks": 1.0,
            "source_reference": section_title,
            "exam_importance": 7,
            "video_timestamp_sec": 45,
        },
        {
            "question_type": "true_false",
            "question_text": f"True or False: In {section_title}, design trade-offs and edge cases can safely be ignored once basic syntax is written.",
            "options": ["True", "False"],
            "correct_answer": "False",
            "explanation": f"{section_title} emphasizes explicit analysis of trade-offs, invariants, and edge cases.",
            "concept_tag": tag2,
            "bloom_level": "Evaluate",
            "difficulty": "easy",
            "marks": 1.0,
            "source_reference": section_title,
            "exam_importance": 7,
            "video_timestamp_sec": 90,
        },
        {
            "question_type": "fill_blank",
            "question_text": f"Complete the concept title from this module: '________' addresses {def1[:110]}...",
            "correct_answer": str(c1.get("title") or section_title).strip(),
            "explanation": f"The correct concept is {c1.get('title', section_title)}.",
            "concept_tag": tag1,
            "bloom_level": "Remember",
            "difficulty": "medium",
            "marks": 1.0,
            "source_reference": section_title,
            "exam_importance": 8,
            "video_timestamp_sec": 55,
        },
        {
            "question_type": "fill_blank",
            "question_text": f"A central topic covered in {section_title} alongside {c1.get('title', 'theory')} is ________.",
            "correct_answer": str(c2.get("title") or section_title).strip(),
            "explanation": f"{c2.get('title', section_title)} is a key pillar of this chapter.",
            "concept_tag": tag2,
            "bloom_level": "Remember",
            "difficulty": "medium",
            "marks": 1.0,
            "source_reference": section_title,
            "exam_importance": 7,
            "video_timestamp_sec": 100,
        },
        {
            "question_type": "short_answer",
            "question_text": f"Explain {c1.get('title', section_title)} and describe how it applies to solve a practical problem in {section_title}.",
            "correct_answer": "",
            "model_answer": (
                f"{c1.get('title', section_title)}: {def1} "
                f"{str(c1.get('practical_example') or c1.get('explanation') or summary)[:240]}"
            ).strip(),
            "explanation": "Evaluated against key conceptual terminology, invariant clarity, and practical illustration.",
            "concept_tag": tag1,
            "bloom_level": "Evaluate",
            "difficulty": "hard",
            "marks": 2.0,
            "source_reference": section_title,
            "exam_importance": 10,
            "video_timestamp_sec": 125,
        },
    ]
    return [_normalize_question(q, tag1, section_title) for q in questions]


async def generate_section_quiz(
    section_title: str,
    section_data: Dict[str, Any],
    difficulty_preference: str = "Intermediate",
) -> List[Dict[str, Any]]:
    """Generate an 8-question mixed-format assessment grounded strictly in chapter content."""
    context_text = _extract_section_context(section_title, section_data)
    concepts = section_data.get("concepts") or []
    concept_tags = [c.get("tag", "core_concept") for c in concepts if isinstance(c, dict) and c.get("tag")] or [
        re.sub(r"[^a-z0-9_]+", "_", section_title.lower()).strip("_")[:40] or "core_concept"
    ]

    system_prompt = (
        "You are an academic Examination Board Chair. Generate strictly grounded, high-rigor university questions "
        "covering ONLY the facts, algorithms, formulas, and concepts present in the provided Chapter Content."
    )

    user_prompt = f"""
Chapter Title: {section_title}
Difficulty Level: {difficulty_preference}
Available Concept Tags (use these exact tags in `concept_tag`): {concept_tags}

CHAPTER CONTENT:
{context_text}

Generate EXACTLY 8 assessment questions strictly grounded in the chapter above:
- 3 `"mcq"` questions (each with 4 distinct plausible options and ONE exact matching `correct_answer`)
- 2 `"true_false"` questions (`options`: ["True", "False"], `correct_answer`: "True" or "False")
- 2 `"fill_blank"` questions (sentence with `____` and concise exact term `correct_answer`)
- 1 `"short_answer"` question (substantive conceptual/applied prompt with 2-3 sentence `model_answer` rubric and `marks`: 2.0)

Return strict JSON ONLY matching:
{{
  "questions": [
    {{
      "question_type": "mcq",
      "question_text": "...",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Option A",
      "model_answer": null,
      "explanation": "Clear justification citing the chapter concept.",
      "concept_tag": "{concept_tags[0]}",
      "bloom_level": "Apply",
      "difficulty": "medium",
      "marks": 1.0,
      "source_reference": "{section_title}",
      "exam_importance": 9,
      "video_timestamp_sec": 60
    }}
  ]
}}
CRITICAL:
- `correct_answer` MUST NOT be empty for mcq/true_false/fill_blank.
- Every MCQ `correct_answer` MUST match one element of `options` verbatim.
"""

    res = await ai_provider.generate_json_with_meta(
        prompt=user_prompt,
        system_prompt=system_prompt,
        temperature=0.25,
        max_tokens=2400,
        timeout=110.0,
    )
    data = res.get("data")
    if isinstance(data, dict) and isinstance(data.get("questions"), list) and len(data["questions"]) >= 4:
        cleaned = [
            _normalize_question(q, concept_tags[0], section_title)
            for q in data["questions"]
            if isinstance(q, dict) and q.get("question_text")
        ]
        if len(cleaned) >= 4:
            return cleaned

    logger.warning("Quiz generator falling back cleanly for '%s': %s", section_title, res.get("error"))
    return _build_content_grounded_fallback_quiz(section_title, section_data)
