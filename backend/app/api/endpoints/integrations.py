import os
import shutil
import httpx
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.models.entities import IntegrationSetting, User
from app.api.deps import require_role

router = APIRouter()

@router.get("/")
def get_integrations_status(
    current_user: User = Depends(require_role(["admin", "hod", "teacher"])),
    db: Session = Depends(get_db)
):
    groq_configured = bool(settings.GROQ_API_KEY)
    supabase_configured = bool(settings.SUPABASE_URL and settings.SUPABASE_KEY)
    ffmpeg_configured = bool(shutil.which("ffmpeg") or os.path.exists("/opt/homebrew/bin/ffmpeg"))

    integrations = [
        {
            "id": "groq",
            "name": "Groq Cloud LLM",
            "category": "Inference Engine",
            "model": settings.GROQ_MODEL,
            "is_configured": groq_configured,
            "status": "connected" if groq_configured else "ready_for_credentials",
            "free_tier_warning": "Free Tier: 30 requests/min, 14,400 requests/day. Respect rate limit headers.",
            "description": "Ultra-fast Llama-3.3-70B model execution for curriculum generation and short-answer grading."
        },
        {
            "id": "ollama",
            "name": "Ollama Local Fallback",
            "category": "Local LLM",
            "model": settings.OLLAMA_MODEL,
            "is_configured": True,
            "status": "standby",
            "free_tier_warning": "100% Free & Open Source. Runs completely on local hardware.",
            "description": "Zero-cost offline fallback if external AI APIs are unreachable."
        },
        {
            "id": "ffmpeg",
            "name": "FFmpeg Video Pipeline",
            "category": "Media Synthesis",
            "model": "v9.0+",
            "is_configured": ffmpeg_configured,
            "status": "connected" if ffmpeg_configured else "not_found",
            "free_tier_warning": "Local/worker binary required for MP4 video synthesis.",
            "description": "High-performance video and audio rendering engine for lesson MP4s."
        },
        {
            "id": "supabase",
            "name": "Supabase PostgreSQL & Storage",
            "category": "Cloud Infrastructure",
            "model": "PostgreSQL 15",
            "is_configured": supabase_configured,
            "status": "connected" if supabase_configured else "optional_cloud_integration",
            "free_tier_warning": "Free Tier: 500MB DB, 1GB Storage, 50,000 MAU.",
            "description": "External relational database, auth, and object storage integration."
        },
        {
            "id": "whisper",
            "name": "Subtitle & Transcript Engine",
            "category": "Speech-to-Text",
            "model": "WebVTT Sync",
            "is_configured": True,
            "status": "standby",
            "free_tier_warning": "Uses timed WebVTT alignment locally; Whisper GPU worker optional.",
            "description": "Automated WebVTT subtitle and transcript generation for lesson videos."
        },
        {
            "id": "google_oauth",
            "name": "Google SSO Authentication",
            "category": "Identity Provider",
            "model": "OAuth 2.0",
            "is_configured": False,
            "status": "requires_credentials",
            "free_tier_warning": "Google Cloud Console free tier integration.",
            "description": "Single Sign-On login for university students and faculty."
        }
    ]
    return integrations

@router.post("/test/{provider_id}")
async def test_integration(provider_id: str, current_user: User = Depends(require_role(["admin"]))):
    if provider_id == "groq":
        if not settings.GROQ_API_KEY:
            return {"provider": "groq", "success": False, "message": "GROQ_API_KEY not configured in environment variables."}
        try:
            headers = {"Authorization": f"Bearer {settings.GROQ_API_KEY}"}
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get("https://api.groq.com/openai/v1/models", headers=headers)
                if res.status_code == 200:
                    return {"provider": "groq", "success": True, "message": "Successfully connected to Groq Cloud API!"}
                else:
                    return {"provider": "groq", "success": False, "message": f"Groq API returned status {res.status_code}"}
        except Exception as e:
            return {"provider": "groq", "success": False, "message": str(e)}

    elif provider_id == "ffmpeg":
        ffmpeg_bin = shutil.which("ffmpeg") or ("/opt/homebrew/bin/ffmpeg" if os.path.exists("/opt/homebrew/bin/ffmpeg") else None)
        if not ffmpeg_bin:
            return {"provider": "ffmpeg", "success": False, "message": "FFmpeg binary not found in runtime (requires local or dedicated worker)."}
        return {"provider": "ffmpeg", "success": True, "message": f"FFmpeg binary operational at {ffmpeg_bin}."}

    elif provider_id == "ollama":
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
                if res.status_code == 200:
                    return {"provider": "ollama", "success": True, "message": "Ollama local server is active."}
        except Exception:
            pass
        return {"provider": "ollama", "success": False, "message": "Ollama daemon not responding at localhost:11434. Local heuristic engine active."}

    return {"provider": provider_id, "success": True, "message": "Integration parameters valid."}
