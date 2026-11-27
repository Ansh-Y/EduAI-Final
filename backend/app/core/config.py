import os
from typing import List
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "EduAI University LMS"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "eduai-dev-secret-super-safe-key-change-in-prod-1234567890")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "sqlite:////tmp/eduai.db" if os.getenv("VERCEL") else "sqlite:///./backend/eduai.db"
    )

    # Supabase (Optional external integration)
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")

    # AI Providers
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "groq") # 'groq', 'ollama', or 'local'
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")

    # Storage paths
    STORAGE_DIR: str = "/tmp/storage" if os.getenv("VERCEL") else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "storage")
    MEDIA_DIR: str = os.path.join(STORAGE_DIR, "media")
    UPLOADS_DIR: str = os.path.join(STORAGE_DIR, "uploads")
    NOTES_DIR: str = os.path.join(STORAGE_DIR, "notes")
    CERTIFICATES_DIR: str = os.path.join(STORAGE_DIR, "certificates")

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()

# Ensure directories exist
for path in [settings.STORAGE_DIR, settings.MEDIA_DIR, settings.UPLOADS_DIR, settings.NOTES_DIR, settings.CERTIFICATES_DIR]:
    os.makedirs(path, exist_ok=True)
