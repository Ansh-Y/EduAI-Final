from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from app.core.database import get_db
from app.models.entities import Course, Section, CourseSourceMaterial, GeneratedArtifact, User
from app.schemas.schemas import ChatMessageRequest, ChatMessageResponse
from app.api.deps import get_current_user
from app.ai.rag import ask_course_assistant

router = APIRouter()

@router.post("/ask", response_model=ChatMessageResponse)
async def ask_course_assistant_endpoint(
    request: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(Course.id == request.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    section = None
    if request.section_id:
        section = db.query(Section).filter(Section.id == request.section_id).first()

    context_chunks = []

    # 1. Add Section script / concepts if section provided
    if section:
        art_script = db.query(GeneratedArtifact).filter(
            GeneratedArtifact.section_id == section.id,
            GeneratedArtifact.artifact_type == "script"
        ).first()
        if art_script and art_script.content_json:
            s_data = art_script.content_json
            script_text = f"Section Title: {s_data.get('title')}\n"
            for c in s_data.get("concepts", []):
                script_text += f"Concept: {c.get('title')}\nDefinition: {c.get('definition')}\nExplanation: {c.get('explanation')}\nFormula: {c.get('formula')}\n"
            script_text += f"Summary: {s_data.get('summary')}\n"
            context_chunks.append({
                "source": f"Section {section.section_number}: {section.title} Lecture Notes",
                "text": script_text
            })

    # 2. Add Course uploaded materials
    for mat in course.materials:
        if mat.extracted_text:
            context_chunks.append({
                "source": f"Uploaded Reference: {mat.filename}",
                "text": mat.extracted_text[:2000]
            })

    # Call RAG Assistant
    res = await ask_course_assistant(
        course_title=course.title,
        section_title=section.title if section else None,
        student_query=request.message,
        context_chunks=context_chunks,
        conversation_history=request.history
    )

    return ChatMessageResponse(
        reply=res["reply"],
        sources=res["sources"],
        grounded_in_course=res["grounded_in_course"]
    )
