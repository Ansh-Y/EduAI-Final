import logging
import math
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sqlalchemy.orm import Session

from app.ai.provider import ai_provider
from app.models.entities import Course, CourseSourceMaterial, GeneratedArtifact, Section

logger = logging.getLogger(__name__)

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "is", "are", "was", "were", "be", "been", "being",
    "this", "that", "these", "those", "it", "its", "as", "how", "what", "why",
    "when", "where", "which", "who", "can", "could", "should", "would", "do",
    "does", "did", "me", "explain", "tell", "give", "please", "about", "into",
}


def _tokenize(text: str) -> List[str]:
    return [
        t
        for t in re.findall(r"[a-z0-9_+#.-]+", (text or "").lower())
        if len(t) > 1 and t not in _STOPWORDS
    ]


def _lexical_score(query_tokens: List[str], doc_text: str) -> float:
    if not query_tokens or not doc_text:
        return 0.0
    doc_lower = doc_text.lower()
    doc_tokens = _tokenize(doc_lower)
    if not doc_tokens:
        return 0.0
    doc_set = set(doc_tokens)
    hits = sum(1 for qt in query_tokens if qt in doc_set)
    # Term frequency bonus
    tf_bonus = sum(min(3, doc_lower.count(qt)) for qt in set(query_tokens)) / max(1, len(set(query_tokens)) * 3.0)
    coverage = hits / max(1, len(set(query_tokens)))
    return min(1.0, 0.7 * coverage + 0.3 * tf_bonus)


def build_course_knowledge_chunks(
    db: Session,
    course: Course,
    active_section_id: Optional[str] = None,
    active_lesson_title: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Build hierarchical, cited knowledge chunks (lesson -> chapter -> course -> uploaded materials)."""
    chunks: List[Dict[str, Any]] = []

    # Level 4: Course overview & pedagogical objectives
    overview_text = (
        f"Course Title: {course.title}. Domain: {course.subject_domain or ''}. "
        f"Description: {course.description or ''}. "
        f"Learning Objectives: {course.pedagogical_objectives or ''}"
    ).strip()
    if overview_text:
        chunks.append(
            {
                "id": f"course:{course.id}",
                "source_type": "Course Overview",
                "section_id": None,
                "section_number": 0,
                "section_title": course.title,
                "lesson_title": None,
                "topic_title": "Course Syllabus Overview",
                "priority_boost": 0.05,
                "text": overview_text[:1400],
            }
        )

    sections = (
        db.query(Section)
        .filter(Section.course_id == course.id)
        .order_by(Section.section_number.asc())
        .all()
    )

    for sec in sections:
        is_curr_sec = active_section_id is not None and sec.id == active_section_id
        sec_boost = 0.16 if is_curr_sec else 0.02

        script_art = (
            db.query(GeneratedArtifact)
            .filter(
                GeneratedArtifact.section_id == sec.id,
                GeneratedArtifact.artifact_type == "script",
            )
            .first()
        )
        s_data = (script_art.content_json or {}) if script_art else {}

        # Chapter intro + objectives + summary + important points chunk
        intro_parts = []
        if s_data.get("introduction"):
            intro_parts.append(f"Introduction: {s_data['introduction']}")
        if s_data.get("learning_objectives"):
            intro_parts.append("Learning Objectives: " + "; ".join(str(x) for x in s_data["learning_objectives"]))
        if s_data.get("important_points"):
            intro_parts.append("Important Points & Exam Pitfalls: " + "; ".join(str(x) for x in s_data["important_points"]))
        if s_data.get("summary"):
            intro_parts.append(f"Summary: {s_data['summary']}")
        elif s_data.get("narration_script"):
            intro_parts.append(f"Lecture Script: {s_data['narration_script'][:900]}")

        if intro_parts:
            chunks.append(
                {
                    "id": f"sec_overview:{sec.id}",
                    "source_type": "Current Chapter" if is_curr_sec else f"Chapter {sec.section_number}",
                    "section_id": sec.id,
                    "section_number": sec.section_number,
                    "section_title": sec.title,
                    "lesson_title": s_data.get("module_title"),
                    "topic_title": f"Ch {sec.section_number}: Overview & Key Takeaways",
                    "priority_boost": sec_boost + 0.03,
                    "text": f"Chapter {sec.section_number}: {sec.title}\n" + "\n".join(intro_parts)[:1600],
                }
            )

        # Level 1 & 2: Structured Lessons -> Topics
        lessons = s_data.get("lessons") if isinstance(s_data.get("lessons"), list) else []
        if lessons:
            for lsn in lessons:
                if not isinstance(lsn, dict):
                    continue
                l_title = str(lsn.get("lesson_title") or "")
                lesson_match = bool(
                    active_lesson_title
                    and l_title
                    and active_lesson_title.lower() in l_title.lower()
                )
                l_boost = sec_boost + (0.14 if lesson_match else 0.04)

                for tp in lsn.get("topics") or []:
                    if not isinstance(tp, dict):
                        continue
                    t_title = str(tp.get("topic_title") or "Topic")
                    parts = [
                        f"Chapter {sec.section_number} ({sec.title}) > Lesson: {l_title} > Topic: {t_title}",
                    ]
                    if tp.get("definition"):
                        parts.append(f"Definition: {tp['definition']}")
                    if tp.get("detailed_explanation"):
                        parts.append(f"Explanation: {tp['detailed_explanation']}")
                    if tp.get("step_by_step"):
                        parts.append("Steps: " + " | ".join(str(x) for x in tp["step_by_step"]))
                    if tp.get("technical_detail") or tp.get("formula") or tp.get("code_example"):
                        tech = tp.get("technical_detail") or tp.get("formula") or tp.get("code_example")
                        parts.append(f"Technical Detail / Formula / Code: {tech}")
                    if tp.get("worked_example"):
                        parts.append(f"Worked Example: {tp['worked_example']}")
                    if tp.get("practical_application"):
                        parts.append(f"Application: {tp['practical_application']}")

                    chunks.append(
                        {
                            "id": f"topic:{sec.id}:{t_title[:30]}",
                            "source_type": "Current Lesson" if lesson_match else ("Current Chapter" if is_curr_sec else f"Chapter {sec.section_number}"),
                            "section_id": sec.id,
                            "section_number": sec.section_number,
                            "section_title": sec.title,
                            "lesson_title": l_title,
                            "topic_title": t_title,
                            "priority_boost": l_boost,
                            "text": "\n".join(parts)[:1800],
                        }
                    )
        else:
            # Compatibility with flat concepts list
            for c in s_data.get("concepts") or []:
                if not isinstance(c, dict):
                    continue
                c_title = str(c.get("title") or "Concept")
                parts = [f"Chapter {sec.section_number} ({sec.title}) > Concept: {c_title}"]
                for key in ("definition", "detailed_explanation", "explanation", "formula", "code_example", "practical_example"):
                    if c.get(key):
                        parts.append(f"{key.replace('_', ' ').title()}: {c[key]}")
                chunks.append(
                    {
                        "id": f"concept:{sec.id}:{c_title[:30]}",
                        "source_type": "Current Chapter" if is_curr_sec else f"Chapter {sec.section_number}",
                        "section_id": sec.id,
                        "section_number": sec.section_number,
                        "section_title": sec.title,
                        "lesson_title": c.get("lesson_title"),
                        "topic_title": c_title,
                        "priority_boost": sec_boost + 0.04,
                        "text": "\n".join(parts)[:1800],
                    }
                )

    # Level 5: Uploaded course source materials
    materials = db.query(CourseSourceMaterial).filter(CourseSourceMaterial.course_id == course.id).all()
    for m in materials:
        if not m.extracted_text:
            continue
        raw_txt = m.extracted_text.strip()
        step = 650
        for idx in range(0, min(len(raw_txt), 4500), step):
            snippet = raw_txt[idx : idx + 750].strip()
            if snippet:
                chunks.append(
                    {
                        "id": f"material:{m.id}:{idx}",
                        "source_type": "Reference Material",
                        "section_id": None,
                        "section_number": 99,
                        "section_title": m.filename,
                        "lesson_title": None,
                        "topic_title": f"Uploaded Document: {m.filename}",
                        "priority_boost": 0.03,
                        "text": f"Reference Material ({m.filename}):\n{snippet}",
                    }
                )

    return chunks


async def retrieve_relevant_chunks(
    query: str,
    chunks: List[Dict[str, Any]],
    top_k: int = 5,
    history: Optional[List[Dict[str, str]]] = None,
) -> Tuple[List[Dict[str, Any]], str]:
    """Retrieve highest-relevance chunks via semantic embeddings + lexical BM25 hybrid scoring."""
    if not chunks:
        return [], "none"

    # Enrich short follow-up queries ("explain example", "why?") with recent topic tokens
    effective_query = query.strip()
    if history and len(effective_query.split()) <= 6:
        prev_context = " ".join(m.get("content", "")[:160] for m in history[-2:] if m.get("content"))
        effective_query = f"{effective_query} {prev_context}".strip()

    query_tokens = _tokenize(effective_query)

    # Lexical pass first across all chunks
    for ch in chunks:
        lex = _lexical_score(query_tokens, ch["text"])
        ch["_lex"] = lex

    # Pre-select up to 10 candidate chunks for fast embedding similarity ranking (<150ms)
    sorted_by_pre = sorted(
        chunks,
        key=lambda c: c["_lex"] + c.get("priority_boost", 0.0),
        reverse=True,
    )
    candidates = sorted_by_pre[:10]

    retrieval_mode = "keyword_bm25"
    embs = await ai_provider.embed_texts([effective_query] + [c["text"][:550] for c in candidates])

    if embs and len(embs) == len(candidates) + 1:
        q_vec = np.asarray(embs[0], dtype=np.float32)
        q_norm = float(np.linalg.norm(q_vec)) or 1.0
        retrieval_mode = "semantic_hybrid"
        for idx, ch in enumerate(candidates):
            d_vec = np.asarray(embs[idx + 1], dtype=np.float32)
            d_norm = float(np.linalg.norm(d_vec)) or 1.0
            cos_sim = float(np.dot(q_vec, d_vec) / (q_norm * d_norm))
            cos_clamped = max(0.0, min(1.0, cos_sim))
            ch["_score"] = (0.62 * cos_clamped) + (0.28 * ch["_lex"]) + ch.get("priority_boost", 0.0)
            ch["_sim"] = round(cos_clamped, 3)
    else:
        for ch in candidates:
            ch["_score"] = (0.80 * ch["_lex"]) + ch.get("priority_boost", 0.0)
            ch["_sim"] = round(ch["_lex"], 3)

    ranked = sorted(candidates, key=lambda c: c["_score"], reverse=True)
    top = ranked[:top_k]
    return top, retrieval_mode


def _format_grounded_excerpt_fallback(
    message: str,
    retrieved: List[Dict[str, Any]],
    error_detail: str,
) -> str:
    """Honest fallback when live AI model is unreachable: shows retrieved course excerpts without fabricating answers."""
    if retrieved:
        bullets = []
        for ch in retrieved[:3]:
            label = ch.get("topic_title") or ch.get("section_title") or "Course Notes"
            excerpt = re.sub(r"\s+", " ", ch["text"]).strip()[:360]
            bullets.append(f"- **{label}** ({ch.get('section_title', 'Chapter')}): {excerpt}...")
        excerpts_md = "\n".join(bullets)
        return (
            f"**AI Tutor Model Unavailable** (`{error_detail}`).\n\n"
            f"I cannot synthesize a custom explanation right now without inventing content, "
            f"but here are the closest verbatim sections from your course notes for **\"{message.strip()[:80]}\"**:\n\n"
            f"{excerpts_md}\n\n"
            f"*Please ensure Ollama (`llama3.2`) or Groq API is active, then click **Retry**.*"
        )
    return (
        f"**AI Tutor Model Unavailable** (`{error_detail}`).\n\n"
        f"No matching chapter excerpts were found for your query. Please verify your AI provider settings and click **Retry**."
    )


async def ask_course_assistant(
    course_title: str,
    context_str: str = "",
    message: Optional[str] = None,
    history: Optional[List[Dict[str, str]]] = None,
    db: Optional[Session] = None,
    course: Optional[Course] = None,
    section_id: Optional[str] = None,
    lesson_title: Optional[str] = None,
    # Backwards-compatible legacy aliases:
    section_title: Optional[str] = None,
    student_query: Optional[str] = None,
    context_chunks: Optional[List[Dict[str, str]]] = None,
    conversation_history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Course-grounded multi-turn AI tutor using hierarchical semantic/lexical RAG."""
    actual_message = (message if message is not None else student_query) or ""
    actual_history = history if history is not None else (conversation_history or [])
    retrieved_chunks: List[Dict[str, Any]] = []
    retrieval_mode = "direct_context"

    if db is not None and course is not None:
        all_chunks = build_course_knowledge_chunks(
            db,
            course,
            active_section_id=section_id,
            active_lesson_title=lesson_title,
        )
        retrieved_chunks, retrieval_mode = await retrieve_relevant_chunks(
            actual_message,
            all_chunks,
            top_k=4,
            history=actual_history,
        )
        effective_context = "\n\n---\n\n".join(
            f"[Source: {c['source_type']} | {c['section_title']} > {c.get('topic_title') or ''}]\n{c['text'][:900]}"
            for c in retrieved_chunks
        )
    elif context_chunks:
        synth_chunks = [
            {
                "id": f"chunk:{idx}",
                "source_type": c.get("source", "Course Notes"),
                "section_id": section_id or "",
                "section_number": idx + 1,
                "section_title": c.get("source", section_title or course_title),
                "lesson_title": lesson_title or "",
                "topic_title": c.get("source", ""),
                "priority_boost": 0.05,
                "text": c.get("text", ""),
            }
            for idx, c in enumerate(context_chunks)
        ]
        retrieved_chunks, retrieval_mode = await retrieve_relevant_chunks(
            actual_message,
            synth_chunks,
            top_k=4,
            history=actual_history,
        )
        effective_context = "\n\n---\n\n".join(
            f"[Source: {c['source_type']}]\n{c['text'][:900]}" for c in retrieved_chunks
        )
    else:
        effective_context = (context_str or "")[:3600]

    grounded = bool(retrieved_chunks and max(c.get("_lex", 0.0) for c in retrieved_chunks) > 0.08) or bool(
        effective_context.strip()
    )

    system_prompt = (
        f"You are EduAI, an authoritative university AI tutor for the course \"{course_title}\".\n"
        "Teaching Rules:\n"
        "1. Anchor your explanation in the Retrieved Course Context below whenever relevant, and cite the chapter/lesson name.\n"
        "2. Respond in clean, well-structured Markdown (clear headings or bullets, step-by-step reasoning, concrete example, and fenced code or formulas if technical).\n"
        "3. Use the Conversation History to resolve follow-up pronouns ('that', 'it', 'next step', 'example').\n"
        "4. If the student asks something outside the Retrieved Course Context, answer accurately as an academic professor AND clearly label that it extends beyond the current chapter notes.\n"
        "5. Never fabricate citations or claim sources that are not present."
    )

    history_lines = []
    for h in (actual_history or [])[-10:]:
        role_lbl = "Student" if h.get("role") == "user" else "EduAI Tutor"
        content_snip = (h.get("content") or "").strip()[:500]
        if content_snip:
            history_lines.append(f"{role_lbl}: {content_snip}")
    history_str = "\n".join(history_lines) if history_lines else "No prior messages in this conversation."

    user_prompt = f"""
RETRIEVED COURSE CONTEXT ({retrieval_mode}):
{effective_context if effective_context.strip() else "No specific chapter context indexed."}

RECENT CONVERSATION HISTORY:
{history_str}

CURRENT STUDENT QUESTION:
{actual_message}

Provide a clear, pedagogical, thoroughly structured academic answer:
"""

    llm_res = await ai_provider.generate_text_with_meta(
        prompt=user_prompt,
        system_prompt=system_prompt + "\nKeep explanations focused, clear, and concise (roughly 180-320 words) unless the student asks for exhaustive depth.",
        temperature=0.35,
        max_tokens=550,
        timeout=90.0,
    )

    sources_out = [
        {
            "type": c.get("source_type", "Course Content"),
            "title": f"{c.get('section_title', course_title)} — {c.get('topic_title') or ''}".strip(" —"),
            "section_id": str(c.get("section_id") or ""),
            "lesson_title": str(c.get("lesson_title") or ""),
            "relevance_score": str(c.get("_sim", "")),
        }
        for c in retrieved_chunks[:4]
    ]
    if not sources_out:
        sources_out = [{"type": "Course Knowledge", "title": course_title}]

    if llm_res.get("text"):
        return {
            "reply": llm_res["text"],
            "sources": sources_out,
            "grounded_in_course": grounded,
            "provider": llm_res.get("provider"),
            "model": llm_res.get("model"),
            "retrieval_mode": retrieval_mode,
            "error": None,
        }

    err_msg = llm_res.get("error") or "No LLM provider responded"
    logger.error("RAG tutor generation failed: %s", err_msg)
    return {
        "reply": _format_grounded_excerpt_fallback(actual_message, retrieved_chunks, err_msg),
        "sources": sources_out,
        "grounded_in_course": bool(retrieved_chunks),
        "provider": None,
        "model": None,
        "retrieval_mode": retrieval_mode,
        "error": err_msg,
    }
