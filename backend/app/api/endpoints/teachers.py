import os
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.config import settings
from app.core.database import get_db
from app.models.entities import TeacherMediaProfile, User
from app.services.storage_service import storage_service

router = APIRouter()

ALLOWED_AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".webm"}
ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
MAX_VOICE_BYTES = 15 * 1024 * 1024
MAX_IMAGE_BYTES = 10 * 1024 * 1024


class ConsentUpdate(BaseModel):
    consent_given: bool


def _get_or_create_profile(db: Session, user_id: str) -> TeacherMediaProfile:
    profile = db.query(TeacherMediaProfile).filter(TeacherMediaProfile.user_id == user_id).first()
    if not profile:
        profile = TeacherMediaProfile(user_id=user_id, consent_given=False)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("/media-profile")
def get_media_profile(
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user.id)
    return {
        "user_id": profile.user_id,
        "voice_sample_url": profile.voice_sample_url,
        "portrait_image_url": profile.portrait_image_url,
        "consent_given": profile.consent_given,
        "consent_timestamp": profile.consent_timestamp,
        "tts_engine": "gTTS Neural Narration + Pillow Multi-Scene Engine (Active)",
    }


@router.post("/media-profile/consent")
def update_consent(
    update: ConsentUpdate,
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    profile = _get_or_create_profile(db, current_user.id)
    profile.consent_given = update.consent_given
    profile.consent_timestamp = datetime.now(timezone.utc) if update.consent_given else None
    db.commit()

    return {
        "message": "Consent updated successfully",
        "consent_given": profile.consent_given,
        "consent_timestamp": profile.consent_timestamp,
    }


@router.post("/media-profile/upload-voice")
async def upload_voice_sample(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_AUDIO_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_AUDIO_EXTS))}",
        )
    content = await file.read()
    if not content or len(content) > MAX_VOICE_BYTES:
        raise HTTPException(status_code=400, detail="Audio sample must be non-empty and under 15 MB.")

    voices_dir = os.path.join(settings.MEDIA_DIR, "voices")
    os.makedirs(voices_dir, exist_ok=True)
    fname = f"voice_{current_user.id[:8]}{ext}"
    fpath = os.path.join(voices_dir, fname)
    with open(fpath, "wb") as out:
        out.write(content)
    storage_service.upload_file(fpath, f"media/voices/{fname}", file.content_type or "audio/mpeg")

    profile = _get_or_create_profile(db, current_user.id)
    profile.voice_sample_url = f"/api/v1/courses/media/{fname}"
    db.commit()
    return {
        "message": "Voice reference sample uploaded successfully.",
        "voice_sample_url": profile.voice_sample_url,
        "size_bytes": len(content),
    }


@router.post("/media-profile/upload-portrait")
async def upload_portrait_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(["teacher", "admin"])),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_IMAGE_EXTS))}",
        )
    content = await file.read()
    if not content or len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="Portrait image must be non-empty and under 10 MB.")

    portraits_dir = os.path.join(settings.MEDIA_DIR, "portraits")
    os.makedirs(portraits_dir, exist_ok=True)
    fname = f"portrait_{current_user.id[:8]}{ext}"
    fpath = os.path.join(portraits_dir, fname)
    with open(fpath, "wb") as out:
        out.write(content)
    storage_service.upload_file(fpath, f"media/portraits/{fname}", file.content_type or "image/png")

    profile = _get_or_create_profile(db, current_user.id)
    profile.portrait_image_url = f"/api/v1/courses/media/{fname}"
    db.commit()
    return {
        "message": "Faculty portrait uploaded successfully.",
        "portrait_image_url": profile.portrait_image_url,
        "size_bytes": len(content),
    }
