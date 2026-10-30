from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.models.entities import TeacherMediaProfile, User
from app.api.deps import require_role

router = APIRouter()

class ConsentUpdate(BaseModel):
    consent_given: bool

@router.get("/media-profile")
def get_media_profile(current_user: User = Depends(require_role(["teacher", "admin"])), db: Session = Depends(get_db)):
    profile = db.query(TeacherMediaProfile).filter(TeacherMediaProfile.user_id == current_user.id).first()
    if not profile:
        profile = TeacherMediaProfile(user_id=current_user.id, consent_given=False)
        db.add(profile)
        db.commit()
        db.refresh(profile)

    return {
        "user_id": profile.user_id,
        "voice_sample_url": profile.voice_sample_url,
        "portrait_image_url": profile.portrait_image_url,
        "consent_given": profile.consent_given,
        "consent_timestamp": profile.consent_timestamp
    }

@router.post("/media-profile/consent")
def update_consent(
    update: ConsentUpdate,
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db)
):
    profile = db.query(TeacherMediaProfile).filter(TeacherMediaProfile.user_id == current_user.id).first()
    if not profile:
        profile = TeacherMediaProfile(user_id=current_user.id)
        db.add(profile)

    profile.consent_given = update.consent_given
    profile.consent_timestamp = datetime.now(timezone.utc) if update.consent_given else None
    db.commit()

    return {
        "message": "Consent updated successfully",
        "consent_given": profile.consent_given,
        "consent_timestamp": profile.consent_timestamp
    }
