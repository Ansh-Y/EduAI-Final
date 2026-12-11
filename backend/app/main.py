import os
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import engine, ensure_schema_migrations, SessionLocal
from app.api.api import api_router
from app.models.entities import GenerationJob, Institution

logger = logging.getLogger(__name__)
logging.getLogger("app").setLevel(logging.INFO)

# Initialize tables and apply non-destructive additive migrations cleanly
ensure_schema_migrations(engine)


def _bootstrap_initial_data() -> None:
    """Seed baseline institution, departments, demo accounts & rich courses automatically on fresh DB."""
    db = SessionLocal()
    try:
        has_inst = db.query(Institution).first() is not None
    finally:
        db.close()

    if not has_inst or os.getenv("VERCEL"):
        try:
            from app.db.seed import seed_database
            seed_database(generate_videos=False)
        except Exception as exc:
            logger.warning("Auto-seed warning: %s", exc)


async def _hydrate_cloud_videos_in_background() -> None:
    """When running in cloud (Render / PostgreSQL + S3), pre-render & upload seeded videos non-blockingly."""
    try:
        from app.services.video_generator import is_ffmpeg_available
        from app.db.seed import seed_database
        if is_ffmpeg_available() and (os.getenv("RENDER") or not settings.DATABASE_URL.startswith("sqlite")):
            await asyncio.to_thread(seed_database, True)
    except Exception as exc:
        logger.warning("Background cloud media hydration warning: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    _bootstrap_initial_data()
    bg_task = None
    if os.getenv("AUTO_HYDRATE_VIDEOS", "false").lower() == "true":
        bg_task = asyncio.create_task(_hydrate_cloud_videos_in_background())
    yield
    if bg_task and not bg_task.done():
        bg_task.cancel()


app = FastAPI(
    title=settings.PROJECT_NAME,
    debug=settings.DEBUG,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
)

# CORS configuration (supports explicit CORS_ORIGINS / FRONTEND_URL plus optional preview regex)
cors_regex = os.getenv("CORS_ORIGIN_REGEX") or None
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_origin_regex=cors_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static file storage for videos, PDFs, and certificates
app.mount("/static", StaticFiles(directory=settings.STORAGE_DIR), name="static")

# Mount API v1 router
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "EduAI Backend API", "version": "1.0.0"}

# WebSocket for real-time course generation pipeline updates
@app.websocket("/api/v1/ws/pipeline/{job_id}")
async def pipeline_websocket(websocket: WebSocket, job_id: str):
    await websocket.accept()
    try:
        while True:
            db = SessionLocal()
            try:
                job = db.query(GenerationJob).filter(GenerationJob.id == job_id).first()
                if job:
                    await websocket.send_json({
                        "job_id": job.id,
                        "status": job.status,
                        "progress_percent": job.progress_percent,
                        "current_task": job.current_task,
                        "error_details": job.error_details
                    })
                    if job.status in ["completed", "failed"]:
                        break
            finally:
                db.close()
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
