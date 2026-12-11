from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.rag import ask_course_assistant
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import (
    ChatConversation,
    ChatMessage,
    Course,
    Enrollment,
    Section,
    User,
    utc_now,
)
from app.schemas.schemas import ChatMessageRequest, ChatMessageResponse
from app.services.feedback_events import trigger_feedback_event

router = APIRouter()


def _verify_course_chat_access(db: Session, course: Course, user: User) -> None:
    if user.role == "student" and not course.is_published:
        enrolled = (
            db.query(Enrollment)
            .filter(Enrollment.course_id == course.id, Enrollment.student_id == user.id)
            .first()
        )
        if not enrolled:
            raise HTTPException(status_code=403, detail="Course not published or enrolled")
    elif user.role in ("teacher", "hod") and course.institution_id != user.institution_id:
        raise HTTPException(status_code=403, detail="Cross-institution course access denied")


@router.get("/conversations")
def list_conversations(
    course_id: Optional[str] = None,
    section_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ChatConversation).filter(ChatConversation.user_id == current_user.id)
    if course_id:
        q = q.filter(ChatConversation.course_id == course_id)
    if section_id:
        q = q.filter(ChatConversation.section_id == section_id)
    convs = q.order_by(ChatConversation.updated_at.desc()).limit(30).all()

    return [
        {
            "id": c.id,
            "course_id": c.course_id,
            "section_id": c.section_id,
            "lesson_title": c.lesson_title,
            "title": c.title,
            "message_count": len(c.messages),
            "created_at": c.created_at,
            "updated_at": c.updated_at,
        }
        for c in convs
    ]


@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(ChatConversation)
        .filter(
            ChatConversation.id == conversation_id,
            ChatConversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {
        "conversation": {
            "id": conv.id,
            "course_id": conv.course_id,
            "section_id": conv.section_id,
            "lesson_title": conv.lesson_title,
            "title": conv.title,
        },
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "sources": m.sources_json or [],
                "provider": m.provider,
                "model": m.model,
                "retrieval_mode": m.retrieval_mode,
                "error": m.error_message,
                "created_at": m.created_at,
            }
            for m in conv.messages
        ],
    }


@router.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(ChatConversation)
        .filter(
            ChatConversation.id == conversation_id,
            ChatConversation.user_id == current_user.id,
        )
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conv)
    db.commit()
    return {"message": "Conversation deleted cleanly"}


@router.post("/ask", response_model=ChatMessageResponse)
async def ask_course_assistant_endpoint(
    request: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == request.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    _verify_course_chat_access(db, course, current_user)

    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="Question message cannot be empty")

    # Resolve or create conversation
    conv: Optional[ChatConversation] = None
    if request.conversation_id:
        conv = (
            db.query(ChatConversation)
            .filter(
                ChatConversation.id == request.conversation_id,
                ChatConversation.user_id == current_user.id,
            )
            .first()
        )
    if not conv:
        title_clean = request.message.strip().replace("\n", " ")[:64]
        conv = ChatConversation(
            user_id=current_user.id,
            course_id=course.id,
            section_id=request.section_id,
            lesson_title=request.lesson_title,
            title=title_clean or f"{course.title} Q&A",
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
    else:
        if request.section_id:
            conv.section_id = request.section_id
        if request.lesson_title:
            conv.lesson_title = request.lesson_title

    # Use persisted DB history if available, otherwise fallback to client-supplied history
    persisted_history = [
        {"role": m.role, "content": m.content}
        for m in conv.messages[-10:]
    ]
    effective_history = persisted_history if persisted_history else (request.history or [])

    # Save user turn
    user_msg = ChatMessage(
        conversation_id=conv.id,
        role="user",
        content=request.message.strip(),
    )
    db.add(user_msg)
    db.commit()

    # Execute hierarchical RAG retrieval & synthesis
    res = await ask_course_assistant(
        course_title=course.title,
        message=request.message.strip(),
        history=effective_history,
        db=db,
        course=course,
        section_id=request.section_id,
        lesson_title=request.lesson_title,
    )

    # Save assistant turn
    assistant_msg = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=res["reply"],
        sources_json=res["sources"],
        provider=res.get("provider"),
        model=res.get("model"),
        retrieval_mode=res.get("retrieval_mode"),
        error_message=res.get("error"),
    )
    db.add(assistant_msg)
    conv.updated_at = utc_now()
    db.commit()
    db.refresh(assistant_msg)

    # Log student academic doubt for faculty analytics cleanly (do not notify instructor on every chat turn)
    if current_user.role == "student":
        trigger_feedback_event(
            db,
            event_type="chat_doubt",
            message=f"AI Tutor doubt asked in {course.title}: {request.message.strip()[:80]}",
            student_id=current_user.id,
            teacher_id=course.teacher_id,
            course_id=course.id,
            section_id=request.section_id,
            metadata_json={"retrieval_mode": res.get("retrieval_mode"), "grounded": res.get("grounded_in_course")},
            create_notification=False,
        )

    return ChatMessageResponse(
        conversation_id=conv.id,
        message_id=assistant_msg.id,
        reply=res["reply"],
        sources=res["sources"],
        grounded_in_course=res["grounded_in_course"],
        provider=res.get("provider"),
        model=res.get("model"),
        retrieval_mode=res.get("retrieval_mode"),
        error=res.get("error"),
    )
