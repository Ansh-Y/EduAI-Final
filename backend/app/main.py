import os
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import Base, engine, SessionLocal
from app.api.api import api_router
from app.models.entities import GenerationJob

# Initialize tables
Base.metadata.create_all(bind=engine)

# Auto-seed on Vercel or fresh empty DB
if os.getenv("VERCEL"):
    try:
        from app.db.seed import seed_database
        seed_database()
    except Exception as e:
        print(f"Auto-seed warning: {e}")

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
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
