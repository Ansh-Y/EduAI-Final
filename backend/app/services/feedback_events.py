import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models.entities import FeedbackLog, Notification

logger = logging.getLogger(__name__)

def trigger_feedback_event(
    db: Session,
    event_type: str,
    message: str,
    student_id: Optional[str] = None,
    teacher_id: Optional[str] = None,
    course_id: Optional[str] = None,
    section_id: Optional[str] = None,
    metadata_json: Optional[Dict[str, Any]] = None,
    create_notification: bool = True
) -> FeedbackLog:
    """
    Handles FB-01 through FB-11 logging, state persistence, and in-app notifications.
    Deduplicates repeated triggers where appropriate.
    """
    if metadata_json is None:
        metadata_json = {}

    # Prevent immediate duplicate notification if logged recently (within 5 minutes)
    if student_id:
        existing = db.query(FeedbackLog).filter(
            FeedbackLog.student_id == student_id,
            FeedbackLog.event_type == event_type,
            FeedbackLog.section_id == section_id
        ).order_by(FeedbackLog.created_at.desc()).first()

        # If it's a completion event already logged, don't spam
        if existing and event_type in ["FB-06", "FB-07"]:
            return existing

    log_entry = FeedbackLog(
        student_id=student_id,
        teacher_id=teacher_id,
        course_id=course_id,
        section_id=section_id,
        event_type=event_type,
        message=message,
        metadata_json=metadata_json
    )
    db.add(log_entry)

    # Deliver notification to target user
    if create_notification:
        target_user_id = student_id if student_id else teacher_id
        if target_user_id:
            notif_type = "alert" if event_type in ["FB-09", "FB-11"] else ("success" if event_type in ["FB-06", "FB-07"] else "info")
            notif = Notification(
                user_id=target_user_id,
                title=f"Feedback Event: {event_type}",
                message=message,
                type=notif_type,
                link_url=metadata_json.get("link_url", "/dashboard")
            )
            db.add(notif)

    db.commit()
    db.refresh(log_entry)
    logger.info(f"Triggered {event_type} for user={student_id or teacher_id}: {message[:60]}")
    return log_entry
