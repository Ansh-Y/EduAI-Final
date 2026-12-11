import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root directory (/Users/.../EduAI-Final locally, or / inside /app container)
_ABS_THIS = os.path.abspath(__file__)
BACKEND_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(_ABS_THIS)))
_PARENT_DIR = os.path.dirname(BACKEND_ROOT)
PROJECT_ROOT = BACKEND_ROOT if _PARENT_DIR == "/" else _PARENT_DIR


def _default_database_url() -> str:
    if os.getenv("VERCEL"):
        return "sqlite:////tmp/eduai.db"
    return f"sqlite:///{os.path.join(BACKEND_ROOT, 'eduai.db')}"


def _normalize_db_url(raw: str) -> str:
    url = (raw or "").strip()
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    return url


def _default_storage_dir() -> str:
    if os.getenv("STORAGE_DIR"):
        return os.getenv("STORAGE_DIR", "").strip()
    if os.getenv("VERCEL"):
        return "/tmp/storage"
    root_storage = os.path.join(PROJECT_ROOT, "storage")
    if PROJECT_ROOT == "/" or os.path.basename(BACKEND_ROOT) == "app":
        return os.path.join(BACKEND_ROOT, "storage")
    return root_storage


def _parse_cors_origins() -> List[str]:
    origins = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "http://localhost:4173",
    ]
    raw_cors = os.getenv("CORS_ORIGINS", "")
    frontend_url = os.getenv("FRONTEND_URL", "")
    extra = [x.strip().rstrip("/") for x in raw_cors.replace("[", "").replace("]", "").replace('"', "").split(",") if x.strip()]
    if frontend_url.strip():
        extra.append(frontend_url.strip().rstrip("/"))
    for o in extra:
        if o and o not in origins:
            origins.append(o)
    return origins


class Settings(BaseSettings):
    PROJECT_NAME: str = "EduAI University LMS"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = os.getenv("DEBUG", "false").lower() in {"1", "true", "yes"}
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY",
        "eduai-dev-secret-super-safe-key-change-in-prod-1234567890",
    )
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = _normalize_db_url(os.getenv("DATABASE_URL", _default_database_url()))

    # URLs & Deployment metadata
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "")
    BACKEND_URL: str = os.getenv("BACKEND_URL", os.getenv("RENDER_EXTERNAL_URL", ""))

    # Supabase (Optional external integration)
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")

    # S3-Compatible Persistent Object Storage (Neon Object Storage, Cloudflare R2, or AWS S3)
    S3_BUCKET_NAME: str = os.getenv("S3_BUCKET_NAME", os.getenv("AWS_BUCKET_NAME", ""))
    AWS_ACCESS_KEY_ID: str = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY: str = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    AWS_ENDPOINT_URL_S3: str = os.getenv("AWS_ENDPOINT_URL_S3", os.getenv("S3_ENDPOINT_URL", ""))
    AWS_REGION: str = os.getenv("AWS_REGION", "ap-southeast-1")

    # AI Providers
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "auto")  # 'auto', 'groq', 'ollama', or 'local'
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2:latest")
    OLLAMA_EMBED_MODEL: str = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text:latest")
    AI_TIMEOUT_SECONDS: float = float(os.getenv("AI_TIMEOUT_SECONDS", "180"))

    # Demo / Auth flags
    ALLOW_DEMO_AUTOLOGIN: bool = os.getenv("ALLOW_DEMO_AUTOLOGIN", "true").lower() in {
        "1",
        "true",
        "yes",
    }

    # Storage paths
    STORAGE_DIR: str = _default_storage_dir()
    MEDIA_DIR: str = os.path.join(STORAGE_DIR, "media")
    UPLOADS_DIR: str = os.path.join(STORAGE_DIR, "uploads")
    NOTES_DIR: str = os.path.join(STORAGE_DIR, "notes")
    CERTIFICATES_DIR: str = os.path.join(STORAGE_DIR, "certificates")

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = _parse_cors_origins()

    model_config = SettingsConfigDict(
        env_file=(
            os.path.join(PROJECT_ROOT, ".env"),
            os.path.join(BACKEND_ROOT, ".env"),
            ".env",
        ),
        extra="ignore",
        case_sensitive=True,
    )


settings = Settings()
settings.DATABASE_URL = _normalize_db_url(settings.DATABASE_URL)

# Normalize relative sqlite:///./backend/eduai.db if started inside backend/
if (
    settings.DATABASE_URL.startswith("sqlite:///./backend/")
    and not os.path.exists(os.path.join(os.getcwd(), "backend"))
    and os.path.exists(BACKEND_ROOT)
):
    settings.DATABASE_URL = f"sqlite:///{os.path.join(BACKEND_ROOT, settings.DATABASE_URL.replace('sqlite:///./backend/', ''))}"

# Ensure storage directories exist
for path in [
    settings.STORAGE_DIR,
    settings.MEDIA_DIR,
    settings.UPLOADS_DIR,
    settings.NOTES_DIR,
    settings.CERTIFICATES_DIR,
    os.path.join(settings.MEDIA_DIR, "slides"),
    os.path.join(settings.MEDIA_DIR, "portraits"),
    os.path.join(settings.MEDIA_DIR, "voices"),
]:
    os.makedirs(path, exist_ok=True)
