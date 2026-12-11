import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

from app.ai.provider import ai_provider

logger = logging.getLogger(__name__)


def _to_text(val: Any) -> str:
    """Safely coerce LLM field (string, dict, or list) into clean readable prose."""
    if val is None:
        return ""
    if isinstance(val, str):
        return val.strip()
    if isinstance(val, dict):
        parts = []
        for k in ("description", "text", "summary", "content", "explanation", "overview"):
            if val.get(k):
                parts.append(_to_text(val[k]))
        if parts:
            return " ".join(p for p in parts if p).strip()
        return " ".join(f"{k}: {_to_text(v)}" for k, v in val.items() if v).strip()
    if isinstance(val, list):
        return "\n".join(_to_text(x) for x in val if x).strip()
    return str(val).strip()


def _to_str_list(val: Any, fallback: Optional[List[str]] = None) -> List[str]:
    if isinstance(val, list):
        out = [_to_text(x) for x in val]
        out = [x for x in out if x]
        if out:
            return out
    elif isinstance(val, str) and val.strip():
        lines = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", ln).strip() for ln in val.splitlines()]
        out = [ln for ln in lines if ln]
        if out:
            return out
    return list(fallback or [])


def compute_chapter_word_count(chapter: Dict[str, Any]) -> int:
    """Count total instructional words across all hierarchical fields of a chapter."""
    chunks: List[str] = []
    for key in ("title", "module_title", "introduction", "summary", "short_summary", "narration_script"):
        if chapter.get(key):
            chunks.append(_to_text(chapter[key]))
    for key in (
        "learning_objectives",
        "practical_applications",
        "important_points",
        "exam_important_topics",
        "references",
    ):
        for item in chapter.get(key, []) or []:
            chunks.append(_to_text(item))

    for lesson in chapter.get("lessons", []) or []:
        if not isinstance(lesson, dict):
            chunks.append(_to_text(lesson))
            continue
        chunks.append(_to_text(lesson.get("lesson_title")))
        chunks.append(_to_text(lesson.get("lesson_overview")))
        for topic in lesson.get("topics", []) or []:
            if isinstance(topic, dict):
                for tk in (
                    "topic_title",
                    "definition",
                    "detailed_explanation",
                    "technical_detail",
                    "formula",
                    "code_example",
                    "worked_example",
                    "practical_application",
                ):
                    chunks.append(_to_text(topic.get(tk)))
                for st in topic.get("step_by_step", []) or []:
                    chunks.append(_to_text(st))
            else:
                chunks.append(_to_text(topic))

    if not chapter.get("lessons"):
        for concept in chapter.get("concepts", []) or []:
            if isinstance(concept, dict):
                for ck in (
                    "title",
                    "definition",
                    "explanation",
                    "detailed_explanation",
                    "formula",
                    "code_example",
                    "practical_example",
                    "technical_detail",
                ):
                    chunks.append(_to_text(concept.get(ck)))
                for st in concept.get("step_by_step", []) or []:
                    chunks.append(_to_text(st))

    for pq in chapter.get("practice_questions", []) or []:
        if isinstance(pq, dict):
            chunks.append(_to_text(pq.get("question")))
            chunks.append(_to_text(pq.get("hint")))
            chunks.append(_to_text(pq.get("answer_outline")))
        else:
            chunks.append(_to_text(pq))

    joined = " ".join(c for c in chunks if c)
    return len(re.findall(r"\S+", joined))


def _sanitize_for_speech(text: str) -> str:
    """Clean markdown, symbols, and raw code fences for natural text-to-speech narration."""
    clean = re.sub(r"```[\s\S]*?```", " Review the accompanying code slide for exact syntax. ", text)
    clean = re.sub(r"[#*_`~>|]", " ", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean


def _build_narration_from_chapter(chapter: Dict[str, Any]) -> str:
    """Construct a cohesive multi-scene spoken narration script from chapter lessons."""
    parts = [
        f"Welcome to {chapter.get('title', 'this module')}.",
        _sanitize_for_speech(_to_text(chapter.get("introduction", ""))),
    ]
    for idx, lesson in enumerate(chapter.get("lessons", []) or [], start=1):
        if not isinstance(lesson, dict):
            continue
        parts.append(f"Lesson {idx}: {lesson.get('lesson_title', '')}.")
        if lesson.get("lesson_overview"):
            parts.append(_sanitize_for_speech(_to_text(lesson["lesson_overview"])))
        for topic in lesson.get("topics", []) or []:
            if not isinstance(topic, dict):
                continue
            parts.append(
                f"Let us examine {topic.get('topic_title', 'this topic')}. "
                f"{_sanitize_for_speech(_to_text(topic.get('definition', '')))} "
                f"{_sanitize_for_speech(_to_text(topic.get('detailed_explanation', '')))}"
            )
            if topic.get("worked_example"):
                parts.append(
                    f"Consider a worked example: {_sanitize_for_speech(_to_text(topic.get('worked_example')))}"
                )
    if chapter.get("important_points"):
        pts = ". ".join(_sanitize_for_speech(p) for p in chapter["important_points"][:3])
        parts.append(f"Key takeaways to remember for examinations: {pts}.")
    if chapter.get("summary"):
        parts.append(f"To summarize: {_sanitize_for_speech(_to_text(chapter['summary']))}")

    full = " ".join(p for p in parts if p).strip()
    # Keep spoken narration concise (~350-550 words -> ~2.5-4 min multi-scene video)
    words = full.split()
    if len(words) > 520:
        full = " ".join(words[:520]) + "."
    return full


def normalize_chapter_content(raw: Dict[str, Any], chapter_outline: Dict[str, Any], course_meta: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize arbitrary LLM output into EduAI's canonical hierarchical chapter dictionary."""
    title = _to_text(raw.get("title") or raw.get("chapter") or chapter_outline.get("title") or "Untitled Chapter")
    module_title = _to_text(raw.get("module_title") or chapter_outline.get("module_title") or f"Module {chapter_outline.get('section_number', 1)}")

    introduction = _to_text(raw.get("introduction"))
    if not introduction:
        introduction = (
            f"This chapter on {title} examines core theoretical principles, analytical frameworks, and "
            f"practical workflows within {course_meta.get('subject_domain', 'the discipline')}."
        )

    learning_objectives = _to_str_list(
        raw.get("learning_objectives") or chapter_outline.get("learning_objectives"),
        fallback=[
            f"Explain the foundational concepts and formal definitions underlying {title}.",
            f"Analyze step-by-step mechanisms and design trade-offs in {title}.",
            f"Apply {title} methods to solve representative university-level problems.",
        ],
    )

    raw_lessons = raw.get("lessons") if isinstance(raw.get("lessons"), list) else []
    lessons: List[Dict[str, Any]] = []

    if raw_lessons:
        for l_idx, raw_l in enumerate(raw_lessons, start=1):
            if not isinstance(raw_l, dict):
                continue
            l_title = _to_text(raw_l.get("lesson_title") or raw_l.get("title") or f"Lesson {l_idx}")
            l_overview = _to_text(raw_l.get("lesson_overview") or raw_l.get("overview") or "")
            raw_topics = raw_l.get("topics") if isinstance(raw_l.get("topics"), list) else []
            norm_topics: List[Dict[str, Any]] = []
            for t_idx, raw_t in enumerate(raw_topics, start=1):
                if not isinstance(raw_t, dict):
                    continue
                t_title = _to_text(raw_t.get("topic_title") or raw_t.get("title") or f"Topic {l_idx}.{t_idx}")
                tag = re.sub(r"[^a-z0-9_]+", "_", t_title.lower()).strip("_")[:48] or f"topic_{l_idx}_{t_idx}"
                norm_topics.append(
                    {
                        "tag": tag,
                        "topic_title": t_title,
                        "definition": _to_text(raw_t.get("definition")),
                        "detailed_explanation": _to_text(
                            raw_t.get("detailed_explanation") or raw_t.get("explanation")
                        ),
                        "step_by_step": _to_str_list(raw_t.get("step_by_step")),
                        "technical_detail": _to_text(
                            raw_t.get("technical_detail") or raw_t.get("formula") or raw_t.get("code_example")
                        ),
                        "formula": _to_text(raw_t.get("formula")),
                        "code_example": _to_text(raw_t.get("code_example")),
                        "worked_example": _to_text(raw_t.get("worked_example") or raw_t.get("practical_example")),
                        "practical_application": _to_text(raw_t.get("practical_application")),
                    }
                )
            if norm_topics or l_overview:
                lessons.append(
                    {
                        "lesson_number": int(raw_l.get("lesson_number") or l_idx),
                        "lesson_title": l_title,
                        "lesson_overview": l_overview,
                        "topics": norm_topics,
                    }
                )

    # Backwards-compatible flattened concepts array + upgrade legacy concepts->lessons
    concepts: List[Dict[str, Any]] = []
    for lsn in lessons:
        for topic in lsn.get("topics", []):
            concepts.append(
                {
                    "tag": topic["tag"],
                    "title": topic["topic_title"],
                    "lesson_title": lsn["lesson_title"],
                    "definition": topic["definition"],
                    "explanation": topic["detailed_explanation"] or topic["definition"],
                    "detailed_explanation": topic["detailed_explanation"],
                    "step_by_step": topic["step_by_step"],
                    "formula": topic["formula"] or topic["technical_detail"],
                    "code_example": topic["code_example"],
                    "practical_example": topic["worked_example"],
                    "practical_application": topic["practical_application"],
                }
            )

    if not concepts and isinstance(raw.get("concepts"), list):
        for c_idx, raw_c in enumerate(raw["concepts"], start=1):
            if not isinstance(raw_c, dict):
                continue
            c_title = _to_text(raw_c.get("title") or f"Concept {c_idx}")
            tag = _to_text(raw_c.get("tag")) or re.sub(r"[^a-z0-9_]+", "_", c_title.lower()).strip("_")[:48]
            expl = _to_text(raw_c.get("detailed_explanation") or raw_c.get("explanation"))
            c_norm = {
                "tag": tag,
                "title": c_title,
                "lesson_title": _to_text(raw_c.get("lesson_title") or f"Lesson {c_idx}"),
                "definition": _to_text(raw_c.get("definition")),
                "explanation": expl,
                "detailed_explanation": expl,
                "step_by_step": _to_str_list(raw_c.get("step_by_step")),
                "formula": _to_text(raw_c.get("formula")),
                "code_example": _to_text(raw_c.get("code_example")),
                "practical_example": _to_text(raw_c.get("practical_example") or raw_c.get("worked_example")),
                "practical_application": _to_text(raw_c.get("practical_application")),
            }
            concepts.append(c_norm)
            lessons.append(
                {
                    "lesson_number": c_idx,
                    "lesson_title": c_norm["lesson_title"],
                    "lesson_overview": f"Core study unit covering {c_title}.",
                    "topics": [
                        {
                            "tag": tag,
                            "topic_title": c_title,
                            "definition": c_norm["definition"],
                            "detailed_explanation": expl,
                            "step_by_step": c_norm["step_by_step"],
                            "technical_detail": c_norm["formula"] or c_norm["code_example"],
                            "formula": c_norm["formula"],
                            "code_example": c_norm["code_example"],
                            "worked_example": c_norm["practical_example"],
                            "practical_application": c_norm["practical_application"],
                        }
                    ],
                }
            )

    practical_applications = _to_str_list(raw.get("practical_applications"))
    important_points = _to_str_list(raw.get("important_points"))
    exam_topics = _to_str_list(
        raw.get("exam_important_topics"),
        fallback=[c["title"] for c in concepts[:4]] or [title],
    )
    references = _to_str_list(raw.get("references"))

    raw_pq = raw.get("practice_questions") if isinstance(raw.get("practice_questions"), list) else []
    practice_questions: List[Dict[str, str]] = []
    for pq in raw_pq:
        if isinstance(pq, dict) and pq.get("question"):
            practice_questions.append(
                {
                    "question": _to_text(pq.get("question")),
                    "hint": _to_text(pq.get("hint")),
                    "answer_outline": _to_text(pq.get("answer_outline") or pq.get("answer")),
                }
            )
        elif isinstance(pq, str) and pq.strip():
            practice_questions.append({"question": pq.strip(), "hint": "", "answer_outline": ""})

    summary = _to_text(raw.get("summary"))
    if not summary:
        summary = (
            f"In summary, {title} connects core definitions, analytical procedures, and real-world engineering applications "
            f"to equip {course_meta.get('target_audience', 'students')} for advanced coursework and assessment."
        )

    short_summary = _to_text(raw.get("short_summary")) or (
        summary.split(".")[0].strip() + "."
        if "." in summary
        else summary[:240]
    )

    normalized: Dict[str, Any] = {
        "section_number": int(chapter_outline.get("section_number") or raw.get("section_number") or 1),
        "module_title": module_title,
        "title": title,
        "duration_minutes": int(chapter_outline.get("duration_minutes") or raw.get("duration_minutes") or 20),
        "bloom_level": _to_text(chapter_outline.get("bloom_level") or raw.get("bloom_level") or "Analyze"),
        "exam_importance": int(chapter_outline.get("exam_importance") or raw.get("exam_importance") or 8),
        "learning_objectives": learning_objectives,
        "introduction": introduction,
        "lessons": lessons,
        "concepts": concepts,
        "practical_applications": practical_applications,
        "important_points": important_points,
        "summary": summary,
        "short_summary": short_summary,
        "practice_questions": practice_questions,
        "references": references,
        "exam_important_topics": exam_topics,
    }

    narration_raw = _to_text(raw.get("narration_script"))
    if len(narration_raw.split()) >= 120:
        normalized["narration_script"] = _sanitize_for_speech(narration_raw)
    else:
        normalized["narration_script"] = _build_narration_from_chapter(normalized)

    normalized["word_count"] = compute_chapter_word_count(normalized)
    return normalized


def _build_structured_outline_fallback(
    course_meta: Dict[str, Any],
    number_of_sections: int,
) -> Dict[str, Any]:
    """Build a subject-aware structured outline when LLM outline generation is unavailable."""
    title = course_meta.get("title", "University Course")
    domain = course_meta.get("subject_domain", "Computer Science")
    topics = [t.strip() for t in (course_meta.get("topics_list") or []) if isinstance(t, str) and t.strip()]
    prompt_words = [
        w.strip(".,;:()")
        for w in (course_meta.get("prompt") or "").split()
        if len(w.strip(".,;:()")) > 3
    ]
    focus_phrase = " ".join(prompt_words[:8]) or title

    bloom_cycle = ["Understand", "Apply", "Analyze", "Evaluate", "Create"]
    chapters: List[Dict[str, Any]] = []
    for i in range(1, number_of_sections + 1):
        topic_hint = topics[i - 1] if i - 1 < len(topics) else None
        if topic_hint:
            ch_title = topic_hint
        elif i == 1:
            ch_title = f"Foundations and Core Principles of {title}"
        elif i == number_of_sections and number_of_sections > 2:
            ch_title = f"Applied Case Studies, Optimization, and Systems Integration in {title}"
        else:
            ch_title = f"{title}: Analytical Models and Implementation Techniques (Part {i})"

        chapters.append(
            {
                "section_number": i,
                "module_title": f"Module {((i - 1) // 2) + 1}: {domain} Core",
                "title": ch_title,
                "duration_minutes": max(15, int((course_meta.get("course_duration_hours", 6.0) * 60) / max(1, number_of_sections))),
                "bloom_level": bloom_cycle[(i - 1) % len(bloom_cycle)],
                "exam_importance": min(10, 7 + (i % 4)),
                "learning_objectives": [
                    f"Define and formalize the central abstractions within {ch_title}.",
                    f"Construct step-by-step analytical derivations or workflows for {ch_title}.",
                    f"Evaluate real-world performance constraints and pitfalls in {domain}.",
                ],
                "lesson_topics": [
                    f"Core Terminology & Theoretical Foundations of {ch_title}",
                    f"Methodologies, Design Trade-offs, and Worked Examples",
                    f"Practical Implementation & Exam Problem Patterns",
                ],
            }
        )

    return {
        "course_overview": (
            f"Comprehensive university curriculum for {title} ({course_meta.get('academic_level', 'Undergraduate')}) "
            f"designed around: {focus_phrase}."
        ),
        "chapters": chapters,
        "ai_metadata": {
            "provider": None,
            "model": None,
            "is_fallback": True,
            "warning": "AI provider offline or returned invalid JSON; used structured syllabus generator.",
        },
    }


def _build_structured_chapter_fallback(
    course_meta: Dict[str, Any],
    chapter_outline: Dict[str, Any],
    material_context: str = "",
    error_reason: str = "",
) -> Dict[str, Any]:
    """Generate a rich, subject-specific structured offline chapter without generic ML boilerplate."""
    ch_title = chapter_outline.get("title", "Core Chapter")
    mod_title = chapter_outline.get("module_title", "Module 1")
    domain = course_meta.get("subject_domain", "Computer Science")
    level = course_meta.get("academic_level", "Undergraduate")
    lesson_topics = chapter_outline.get("lesson_topics") or [
        f"Fundamental Concepts in {ch_title}",
        f"Algorithms, Architecture & Step-by-Step Analysis",
        f"Applied Design & Comparative Evaluation",
    ]
    excerpt_snippet = material_context.strip()[:280] if material_context.strip() else ""

    lessons: List[Dict[str, Any]] = []
    for l_idx, l_topic in enumerate(lesson_topics[:3], start=1):
        tag_a = re.sub(r"[^a-z0-9_]+", "_", l_topic.lower()).strip("_")[:40]
        lessons.append(
            {
                "lesson_number": l_idx,
                "lesson_title": l_topic,
                "lesson_overview": (
                    f"Lesson {l_idx} breaks down {l_topic} at the {level} level in {domain}, moving from first principles "
                    f"and precise definitions to concrete problem-solving workflows."
                ),
                "topics": [
                    {
                        "tag": tag_a,
                        "topic_title": f"{l_topic}: Principles and Structure",
                        "definition": (
                            f"{l_topic} establishes the formal rules, invariants, and operational semantics required "
                            f"to reason rigorously about {ch_title} in {domain}."
                        ),
                        "detailed_explanation": (
                            f"Within {course_meta.get('title', ch_title)}, {l_topic} bridges high-level conceptual architecture "
                            f"with rigorous execution guarantees. Engineers and students must first identify system boundaries, "
                            f"state representations, and invariant assumptions before selecting an implementation strategy. "
                            f"Analyzing worst-case complexity, failure modes, and maintainability trade-offs prevents brittle "
                            f"designs in production and provides clarity during formal examinations. "
                            + (f"Reference excerpt alignment: {excerpt_snippet}" if excerpt_snippet else "")
                        ).strip(),
                        "step_by_step": [
                            f"Identify inputs, constraints, and target invariants for {l_topic}.",
                            f"Decompose {l_topic} into verifiable sub-components or canonical stages.",
                            "Trace edge cases and verify correctness criteria against specification.",
                            "Measure resource cost, scalability, and practical trade-offs.",
                        ],
                        "technical_detail": (
                            f"# Structured Workflow Skeleton for {l_topic}\n"
                            f"def analyze_workflow(inputs, constraints):\n"
                            f"    state = validate_preconditions(inputs, constraints)\n"
                            f"    result = execute_core_transform(state)\n"
                            f"    assert verify_invariant(result)\n"
                            f"    return result"
                        ),
                        "worked_example": (
                            f"Given a representative scenario in {ch_title}, begin by stating the preconditions explicitly, "
                            f"applying each transformation step while checking state invariants, and validating the final output "
                            f"against performance and correctness bounds."
                        ),
                        "practical_application": (
                            f"Widely applied across modern {domain} systems to enforce reliability, modularity, "
                            f"and predictable operational behavior under varying workloads."
                        ),
                    }
                ],
            }
        )

    raw_fallback = {
        "title": ch_title,
        "module_title": mod_title,
        "introduction": (
            f"Welcome to {ch_title}, a core unit of {course_meta.get('title', 'this course')} designed for "
            f"{course_meta.get('target_audience', 'university students')}. Understanding {ch_title} equips learners with "
            f"structured reasoning tools in {domain}. In this chapter, you will examine foundational terminology, "
            f"analyze systematic procedures step by step, inspect worked scenarios, and test mastery with targeted practice."
        ),
        "learning_objectives": chapter_outline.get("learning_objectives")
        or [
            f"Define core principles and structural invariants of {ch_title}.",
            f"Trace step-by-step analytical procedures for {ch_title}.",
            f"Compare design alternatives and identify practical constraints in {domain}.",
        ],
        "lessons": lessons,
        "practical_applications": [
            f"Designing resilient enterprise systems grounded in {ch_title}.",
            f"Diagnosing correctness and scalability bottlenecks using {domain} best practices.",
            f"Translating theoretical specifications of {ch_title} into verifiable software artifacts.",
        ],
        "important_points": [
            f"Always verify preconditions and boundary cases before applying {ch_title} rules.",
            "Distinguish conceptual invariants from specific implementation optimizations.",
            "Trace concrete inputs through every step when answering examination proofs or design questions.",
        ],
        "summary": (
            f"This chapter explored {ch_title} across theory, structured procedures, and applied scenarios in {domain}. "
            f"By combining precise definitions with step-by-step analysis and verification habits, students build durable "
            f"command of both examination fundamentals and engineering practice."
        ),
        "practice_questions": [
            {
                "question": f"Explain the core purpose and structural invariants of {ch_title} in your own words.",
                "hint": "Focus on problem motivation, state rules, and guarantees.",
                "answer_outline": "State formal definition, list key invariants, and illustrate with one concrete case.",
            },
            {
                "question": f"Walk through a step-by-step example applying principles from {lesson_topics[0]}.",
                "hint": "Trace input state through each step cleanly.",
                "answer_outline": "Show initial conditions, intermediate transitions, and final verification.",
            },
            {
                "question": f"What are two common pitfalls when implementing or analyzing {ch_title}, and how are they mitigated?",
                "hint": "Consider edge cases, assumptions, or scaling limits.",
                "answer_outline": "Identify assumption violations and describe systematic validation guards.",
            },
        ],
        "references": [
            f"Standard University Textbook Syllabus — {domain}: {ch_title}",
            "ACM / IEEE Computing Curricula Guidelines",
        ],
    }

    normalized = normalize_chapter_content(raw_fallback, chapter_outline, course_meta)
    normalized["ai_metadata"] = {
        "provider": None,
        "model": None,
        "is_fallback": True,
        "warning": error_reason or "AI provider unavailable; structured offline fallback chapter generated.",
    }
    return normalized


async def generate_course_outline(
    course_meta: Dict[str, Any],
    number_of_sections: int = 3,
    material_context: str = "",
) -> Dict[str, Any]:
    """Generate the top-level Course -> Module -> Chapter syllabus outline."""
    topics_str = ", ".join(course_meta.get("topics_list") or []) or "Not explicitly specified"
    objectives_str = "\n".join(f"- {o}" for o in (course_meta.get("learning_objectives") or [])) or "Infer appropriate Bloom-aligned objectives."
    material_snippet = material_context[:2500] if material_context else "No uploaded file excerpt."

    system_prompt = (
        "You are an expert senior university professor and curriculum architect. "
        "Design rigorous academic syllabi organized cleanly into Modules and Chapters."
    )

    user_prompt = f"""
Create a detailed syllabus outline for a university course with EXACTLY {number_of_sections} chapters.

COURSE METADATA:
- Course Title: {course_meta.get('title')}
- Subject Domain: {course_meta.get('subject_domain')}
- Target Audience: {course_meta.get('target_audience')}
- Academic Level: {course_meta.get('academic_level')}
- Semester / Year: {course_meta.get('semester_or_year', 'Semester 1')}
- Total Course Hours: {course_meta.get('course_duration_hours', 6.0)}
- Difficulty Preference: {course_meta.get('difficulty_preference', 'Intermediate')}
- Teaching Style: {course_meta.get('preferred_teaching_style')}
- Key Topics Requested: {topics_str}
- Learning Objectives:
{objectives_str}
- Additional Teacher Instructions: {course_meta.get('additional_instructions') or 'None'}
- Teacher Prompt:
{course_meta.get('prompt')}

REFERENCE MATERIAL EXCERPT:
{material_snippet}

Return strict JSON ONLY matching this exact schema:
{{
  "course_overview": "120-160 word rigorous academic course description.",
  "chapters": [
    {{
      "section_number": 1,
      "module_title": "Module 1: Descriptive Module Name",
      "title": "Chapter 1 Specific Descriptive Title",
      "duration_minutes": 25,
      "bloom_level": "Understand",
      "exam_importance": 9,
      "learning_objectives": ["Measureable LO 1", "Measureable LO 2", "Measureable LO 3"],
      "lesson_topics": [
        "Lesson 1.1: Specific Subtopic Title",
        "Lesson 1.2: Specific Subtopic Title",
        "Lesson 1.3: Specific Subtopic Title"
      ]
    }}
  ]
}}
CRITICAL RULES:
- `chapters` MUST have exactly {number_of_sections} items numbered 1..{number_of_sections}.
- Cover the specific subject domain deeply; never invent unrelated machine learning content for non-ML courses.
"""

    res = await ai_provider.generate_json_with_meta(
        prompt=user_prompt,
        system_prompt=system_prompt,
        temperature=0.25,
        max_tokens=2048,
        timeout=120.0,
    )
    data = res.get("data")
    if isinstance(data, dict) and isinstance(data.get("chapters"), list) and data["chapters"]:
        chapters_in = data["chapters"]
        normalized_chapters: List[Dict[str, Any]] = []
        fallback_outline = _build_structured_outline_fallback(course_meta, number_of_sections)
        for idx in range(1, number_of_sections + 1):
            src = chapters_in[idx - 1] if idx - 1 < len(chapters_in) and isinstance(chapters_in[idx - 1], dict) else fallback_outline["chapters"][idx - 1]
            normalized_chapters.append(
                {
                    "section_number": idx,
                    "module_title": _to_text(src.get("module_title") or f"Module {((idx - 1) // 2) + 1}"),
                    "title": _to_text(src.get("title") or fallback_outline["chapters"][idx - 1]["title"]),
                    "duration_minutes": int(src.get("duration_minutes") or 20),
                    "bloom_level": _to_text(src.get("bloom_level") or "Analyze"),
                    "exam_importance": min(10, max(1, int(src.get("exam_importance") or 8))),
                    "learning_objectives": _to_str_list(src.get("learning_objectives"), fallback_outline["chapters"][idx - 1]["learning_objectives"]),
                    "lesson_topics": _to_str_list(src.get("lesson_topics"), fallback_outline["chapters"][idx - 1]["lesson_topics"]),
                }
            )
        return {
            "course_overview": _to_text(data.get("course_overview") or fallback_outline["course_overview"]),
            "chapters": normalized_chapters,
            "ai_metadata": {
                "provider": res.get("provider"),
                "model": res.get("model"),
                "is_fallback": False,
                "warning": None,
            },
        }

    logger.warning("Syllabus outline fell back (%s)", res.get("error"))
    fb = _build_structured_outline_fallback(course_meta, number_of_sections)
    fb["ai_metadata"]["warning"] = res.get("error") or fb["ai_metadata"]["warning"]
    return fb


async def generate_detailed_chapter(
    course_meta: Dict[str, Any],
    chapter_outline: Dict[str, Any],
    material_context: str = "",
    on_stage: Optional[Any] = None,
) -> Dict[str, Any]:
    """Generate a single rich university chapter (~650-1400 words) with hierarchical lessons & topics."""
    ch_title = chapter_outline.get("title", "Chapter")
    lesson_topics = chapter_outline.get("lesson_topics") or [
        f"Foundations of {ch_title}",
        f"Core Mechanisms & Worked Analysis of {ch_title}",
        f"Applications, Design Trade-offs & Pitfalls",
    ]
    mat_excerpt = material_context[:1200] if material_context else "No uploaded textbook file."

    system_prompt = (
        "You are a distinguished university professor authoring comprehensive lecture chapters. "
        "Always write deeply technical, accurate, domain-grounded educational explanations with step-by-step derivations, "
        "formal definitions, worked examples, algorithms/pseudocode/code/math where helpful, and zero filler."
    )

    part1_prompt = f"""
Author PART 1 (Core Pedagogy & Lessons) for Chapter {chapter_outline.get('section_number', 1)} of course "{course_meta.get('title')}".

COURSE CONTEXT:
- Subject Domain: {course_meta.get('subject_domain')}
- Level: {course_meta.get('academic_level')} ({course_meta.get('semester_or_year', 'Semester 1')})
- Difficulty: {course_meta.get('difficulty_preference', 'Intermediate')}
- Teaching Style: {course_meta.get('preferred_teaching_style')}
- Additional Instructions: {course_meta.get('additional_instructions') or 'None'}

CHAPTER TARGET:
- Module: {chapter_outline.get('module_title')}
- Chapter Title: {ch_title}
- Bloom Level: {chapter_outline.get('bloom_level', 'Analyze')}
- Lessons to Cover:
  1) {lesson_topics[0] if len(lesson_topics) > 0 else ch_title + ' Part 1'}
  2) {lesson_topics[1] if len(lesson_topics) > 1 else ch_title + ' Part 2'}
  3) {lesson_topics[2] if len(lesson_topics) > 2 else ch_title + ' Part 3'}

REFERENCE MATERIAL EXCERPT:
{mat_excerpt}

Return strict JSON ONLY matching this exact schema (write 120-160 word explanations per topic):
{{
  "introduction": "100-140 word plain-string introduction explaining why this chapter matters, prerequisites, and roadmap.",
  "learning_objectives": ["Objective 1", "Objective 2", "Objective 3"],
  "lessons": [
    {{
      "lesson_number": 1,
      "lesson_title": "Title matching Lesson 1 above",
      "lesson_overview": "40-60 word overview of Lesson 1.",
      "topics": [
        {{
          "topic_title": "Specific Topic Name",
          "definition": "Clear formal academic definition (2 sentences).",
          "detailed_explanation": "Thorough 120-160 word university-level explanation covering intuition, mechanics, invariants, and edge cases.",
          "step_by_step": ["Step 1 ...", "Step 2 ...", "Step 3 ..."],
          "technical_detail": "Relevant formula, complexity bound, SQL/Python pseudocode, or formal rule.",
          "worked_example": "Concrete worked numerical or system trace showing input -> calculation/steps -> final output.",
          "practical_application": "Real engineering/research application."
        }}
      ]
    }}
  ]
}}
Generate ALL 3 lessons, with 1 deep rich topic (140-170 words each) inside EACH lesson (3 comprehensive multi-part lessons total). Ensure `introduction` is a plain string, NOT an object.
"""

    if on_stage:
        on_stage("lessons")

    res1 = await ai_provider.generate_json_with_meta(
        prompt=part1_prompt,
        system_prompt=system_prompt,
        temperature=0.3,
        max_tokens=1500,
        timeout=120.0,
    )
    data1 = res1.get("data")
    if not isinstance(data1, dict) or (not data1.get("lessons") and not data1.get("concepts")):
        logger.warning("Chapter Part 1 failed for '%s': %s", ch_title, res1.get("error"))
        return _build_structured_chapter_fallback(
            course_meta, chapter_outline, material_context, error_reason=res1.get("error") or ""
        )

    # Extract concise summary of Part 1 topics so Part 2 aligns cleanly
    part1_norm = normalize_chapter_content(data1, chapter_outline, course_meta)
    topic_names = [c["title"] for c in part1_norm.get("concepts", [])[:6]]

    if on_stage:
        on_stage("exam_and_script")

    part2_prompt = f"""
Author PART 2 (Applications, Exam Synthesis, Practice & Lecture Script) for Chapter "{ch_title}" in "{course_meta.get('title')}" ({course_meta.get('subject_domain')}).
Topics covered in Part 1: {', '.join(topic_names) or ch_title}

Return strict JSON ONLY matching this exact schema:
{{
  "practical_applications": [
    "Real-world application 1 with concrete system/industry details",
    "Real-world application 2 with architectural benefit",
    "Real-world application 3 with measurable outcome"
  ],
  "important_points": [
    "High-yield exam rule or invariant 1",
    "Common misconception / exam pitfall 2 and how to avoid it",
    "Key performance or correctness trade-off 3",
    "Design guideline 4"
  ],
  "summary": "130-180 word plain-string synthesis tying together all lessons and outcomes.",
  "short_summary": "2 concise sentences capturing the essence of the chapter.",
  "exam_important_topics": ["Topic A", "Topic B", "Topic C"],
  "practice_questions": [
    {{
      "question": "Substantive university practice problem 1",
      "hint": "Conceptual pointer",
      "answer_outline": "Key steps expected in full solution"
    }},
    {{
      "question": "Analytical / trace practice problem 2",
      "hint": "Watch boundary assumptions",
      "answer_outline": "Expected derivation or result"
    }},
    {{
      "question": "Design / comparison problem 3",
      "hint": "Compare trade-offs explicitly",
      "answer_outline": "Expected comparison criteria"
    }},
    {{
      "question": "Conceptual troubleshooting question 4",
      "hint": "Identify root invariant violation",
      "answer_outline": "Expected diagnosis and fix"
    }}
  ],
  "references": [
    "Authoritative textbook or primary standard 1 related to {ch_title}",
    "Academic paper, RFC, or official specification 2",
    "Recommended further study resource 3"
  ],
  "narration_script": "350-450 word clean conversational lecture script covering the intro, main topics, worked insight, and summary. Write plain spoken English with NO markdown symbols, NO asterisks, and NO raw brackets."
}}
"""

    res2 = await ai_provider.generate_json_with_meta(
        prompt=part2_prompt,
        system_prompt=system_prompt,
        temperature=0.3,
        max_tokens=1350,
        timeout=90.0,
    )
    data2 = res2.get("data") if isinstance(res2.get("data"), dict) else {}

    merged = {**data1, **data2}
    # Preserve Part 1 lessons/introduction cleanly if Part 2 omitted them
    merged["lessons"] = data1.get("lessons", [])
    merged["introduction"] = data1.get("introduction", "")
    merged["learning_objectives"] = data1.get("learning_objectives") or chapter_outline.get("learning_objectives")

    chapter = normalize_chapter_content(merged, chapter_outline, course_meta)

    # Expand only when chapter is materially thin (< 420 words)
    if chapter["word_count"] < 420:
        expand_prompt = f"""
The following draft chapter "{ch_title}" has {chapter['word_count']} words, which is below the university target of 800+ words.
Expand the explanations, worked examples, and step-by-step details for each lesson cleanly.

Current Lessons JSON:
{json.dumps(chapter.get('lessons', [])[:3], ensure_ascii=False)[:2600]}

Return strict JSON ONLY with an expanded `"lessons"` array following the exact same schema.
"""
        exp_res = await ai_provider.generate_json_with_meta(
            prompt=expand_prompt,
            system_prompt=system_prompt,
            temperature=0.3,
            max_tokens=2000,
            timeout=100.0,
        )
        exp_data = exp_res.get("data")
        if isinstance(exp_data, dict) and isinstance(exp_data.get("lessons"), list) and exp_data["lessons"]:
            merged["lessons"] = exp_data["lessons"]
            expanded = normalize_chapter_content(merged, chapter_outline, course_meta)
            if expanded["word_count"] > chapter["word_count"]:
                chapter = expanded

    chapter["ai_metadata"] = {
        "provider": res1.get("provider"),
        "model": res1.get("model"),
        "is_fallback": False,
        "warning": res2.get("error") if not data2 else None,
        "latency_ms": (res1.get("latency_ms", 0) or 0) + (res2.get("latency_ms", 0) or 0),
    }
    return chapter


async def generate_course_curriculum(
    title: str,
    prompt: str,
    subject_domain: str,
    academic_level: str,
    number_of_sections: int = 3,
    teaching_style: str = "Rigorous & Practical",
    material_context: str = "",
    target_audience: str = "Undergraduate Students",
    semester_or_year: str = "Semester 1",
    course_duration_hours: float = 6.0,
    learning_objectives: Optional[List[str]] = None,
    topics_list: Optional[List[str]] = None,
    difficulty_preference: str = "Intermediate",
    assessment_preferences: str = "",
    additional_instructions: str = "",
) -> List[Dict[str, Any]]:
    """Backwards-compatible full-curriculum generator using Stage A outline + Stage B batch-per-chapter."""
    course_meta = {
        "title": title,
        "prompt": prompt,
        "subject_domain": subject_domain,
        "academic_level": academic_level,
        "preferred_teaching_style": teaching_style,
        "target_audience": target_audience,
        "semester_or_year": semester_or_year,
        "course_duration_hours": course_duration_hours,
        "learning_objectives": learning_objectives or [],
        "topics_list": topics_list or [],
        "difficulty_preference": difficulty_preference,
        "assessment_preferences": assessment_preferences,
        "additional_instructions": additional_instructions,
    }
    outline = await generate_course_outline(course_meta, number_of_sections=number_of_sections, material_context=material_context)
    chapters: List[Dict[str, Any]] = []
    for ch_outline in outline.get("chapters", []):
        ch = await generate_detailed_chapter(course_meta, ch_outline, material_context=material_context)
        chapters.append(ch)
    return chapters
