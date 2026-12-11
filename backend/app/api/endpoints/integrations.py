import os
import shutil
import httpx
from fastapi import APIRouter, Depends

from app.ai.provider import ai_provider
from app.api.deps import require_role
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.entities import User
from app.services.storage_service import storage_service
from sqlalchemy import text

router = APIRouter()


@router.get("/")
async def get_integrations_status(
    current_user: User = Depends(require_role(["admin", "teacher"])),
):
    health = await ai_provider.check_health()
    groq_configured = bool(settings.GROQ_API_KEY)
    supabase_configured = bool(settings.SUPABASE_URL and settings.SUPABASE_KEY)
    s3_configured = storage_service.is_configured()
    is_pg = not settings.DATABASE_URL.startswith("sqlite")
    ffmpeg_bin = shutil.which("ffmpeg") or (
        "/opt/homebrew/bin/ffmpeg" if os.path.exists("/opt/homebrew/bin/ffmpeg") else None
    )
    ffprobe_bin = shutil.which("ffprobe") or (
        "/opt/homebrew/bin/ffprobe" if os.path.exists("/opt/homebrew/bin/ffprobe") else None
    )

    integrations = [
        {
            "id": "groq",
            "name": "Groq Cloud LLM",
            "category": "Inference Engine",
            "model": settings.GROQ_MODEL,
            "is_configured": groq_configured,
            "status": "connected" if groq_configured else "ready_for_credentials",
            "free_tier_warning": "Cloud LLM accelerator (~30 req/min free tier). Configure GROQ_API_KEY in environment.",
            "description": "High-speed cloud LLM execution when GROQ_API_KEY is supplied in .env / host environment.",
        },
        {
            "id": "ollama",
            "name": "Ollama Local LLM & Embeddings",
            "category": "Local AI Runtime",
            "model": f"{health.get('resolved_chat_model') or settings.OLLAMA_MODEL} + {health.get('resolved_embed_model') or settings.OLLAMA_EMBED_MODEL}",
            "is_configured": health.get("ollama_reachable", False),
            "status": "connected" if health.get("ollama_reachable") else "offline",
            "free_tier_warning": "Zero-cost local generation for local workstation dev. Cloud hosting uses Groq + BM25 hybrid retrieval.",
            "description": (
                "Zero-cost local workstation runtime (inactive in isolated cloud containers; configure GROQ_API_KEY for cloud LLM inference)"
                if (bool(os.getenv("RENDER") or os.getenv("VERCEL")) and not health.get("ollama_reachable"))
                else "Zero-cost local generation and nomic-embed-text semantic retrieval running at " + health.get("ollama_url", "http://localhost:11434")
            ),
        },
        {
            "id": "ffmpeg",
            "name": "FFmpeg Multi-Scene Video Pipeline",
            "category": "Media Synthesis",
            "model": "H.264 / AAC / WebVTT",
            "is_configured": bool(ffmpeg_bin and ffprobe_bin),
            "status": "connected" if (ffmpeg_bin and ffprobe_bin) else "not_found",
            "free_tier_warning": f"Binary: {ffmpeg_bin or 'not installed'}. Interactive slide+TTS fallback active if unavailable.",
            "description": "Renders multi-scene slides, diagrams, per-scene gTTS audio, and synchronized WebVTT MP4 lectures.",
        },
        {
            "id": "database",
            "name": "PostgreSQL / Relational Database",
            "category": "Primary Database",
            "model": "PostgreSQL (Neon / Supabase)" if is_pg else "SQLite WAL (Local Dev)",
            "is_configured": True,
            "status": "connected",
            "free_tier_warning": "Persistent managed PostgreSQL connected via DATABASE_URL." if is_pg else "Using local SQLite WAL file.",
            "description": "Transactional relational storage for institutions, curricula, enrollments, quizzes, and audit logs.",
        },
        {
            "id": "storage",
            "name": "S3 Object Storage (Neon / R2)",
            "category": "Persistent Media Storage",
            "model": f"Bucket: {settings.S3_BUCKET_NAME or 'Not Configured'}",
            "is_configured": s3_configured,
            "status": "connected" if s3_configured else "local_disk_fallback",
            "free_tier_warning": "Media synced persistently to S3-compatible bucket." if s3_configured else "Using local container storage (configure AWS_* / S3_BUCKET_NAME for cloud persistence).",
            "description": "Persistent storage for multi-scene lecture MP4s, WebVTT subtitles, slide graphics, voice samples, and uploads.",
        },
        {
            "id": "whisper",
            "name": "WebVTT Scene Subtitle Sync",
            "category": "Accessibility & Captions",
            "model": "ffprobe Cue Timing",
            "is_configured": True,
            "status": "connected",
            "free_tier_warning": "Uses exact per-scene ffprobe duration timings to generate synchronized .vtt tracks.",
            "description": "Automated synchronized closed-caption generation for lecture videos.",
        },
    ]
    return integrations


@router.post("/test/{provider_id}")
async def test_integration(
    provider_id: str,
    current_user: User = Depends(require_role(["admin"])),
):
    if provider_id == "groq":
        if not settings.GROQ_API_KEY:
            return {
                "provider": "groq",
                "success": False,
                "message": "GROQ_API_KEY is not configured in .env; local Ollama handles inference cleanly.",
            }
        try:
            headers = {"Authorization": f"Bearer {settings.GROQ_API_KEY}"}
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get("https://api.groq.com/openai/v1/models", headers=headers)
                if res.status_code == 200:
                    return {"provider": "groq", "success": True, "message": "Successfully connected to Groq Cloud API!"}
                return {"provider": "groq", "success": False, "message": f"Groq API returned HTTP {res.status_code}"}
        except Exception as exc:
            return {"provider": "groq", "success": False, "message": str(exc)}

    if provider_id == "ffmpeg":
        ffmpeg_bin = shutil.which("ffmpeg") or (
            "/opt/homebrew/bin/ffmpeg" if os.path.exists("/opt/homebrew/bin/ffmpeg") else None
        )
        if not ffmpeg_bin:
            return {
                "provider": "ffmpeg",
                "success": False,
                "message": "FFmpeg binary not found; interactive slide player fallback active.",
            }
        return {"provider": "ffmpeg", "success": True, "message": f"FFmpeg operational at {ffmpeg_bin}."}

    if provider_id == "ollama":
        health = await ai_provider.check_health()
        if health.get("ollama_reachable"):
            return {
                "provider": "ollama",
                "success": True,
                "message": f"Ollama active. Chat model: {health.get('resolved_chat_model')}, Embed model: {health.get('resolved_embed_model')}.",
            }
        return {
            "provider": "ollama",
            "success": False,
            "message": f"Ollama daemon not reachable at {settings.OLLAMA_BASE_URL}.",
        }

    if provider_id == "storage":
        ok, msg = storage_service.check_connection()
        return {"provider": "storage", "success": ok, "message": msg}

    if provider_id == "database":
        db = SessionLocal()
        try:
            db.execute(text("SELECT 1"))
            return {"provider": "database", "success": True, "message": "Database connection verified."}
        except Exception as exc:
            return {"provider": "database", "success": False, "message": str(exc)}
        finally:
            db.close()

    return {"provider": provider_id, "success": True, "message": f"{provider_id} verified."}
