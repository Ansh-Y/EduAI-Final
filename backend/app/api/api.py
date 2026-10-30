from fastapi import APIRouter
from app.api.endpoints import (
    auth,
    courses,
    sections,
    quizzes,
    progress,
    analytics,
    chat,
    adaptive,
    certificates,
    admin,
    integrations,
    notifications,
    teachers,
    enrollments,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(courses.router, prefix="/courses", tags=["Courses"])
api_router.include_router(sections.router, prefix="/sections", tags=["Sections"])
api_router.include_router(quizzes.router, prefix="/quizzes", tags=["Quizzes"])
api_router.include_router(progress.router, prefix="/progress", tags=["Progress"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(chat.router, prefix="/chat", tags=["Ask Anything RAG"])
api_router.include_router(adaptive.router, prefix="/adaptive", tags=["Adaptive Learning"])
api_router.include_router(certificates.router, prefix="/certificates", tags=["Certificates"])
api_router.include_router(admin.router, prefix="/admin", tags=["University Administration"])
api_router.include_router(integrations.router, prefix="/integrations", tags=["Integrations"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
api_router.include_router(teachers.router, prefix="/teachers", tags=["Teachers"])
api_router.include_router(enrollments.router, prefix="/enrollments", tags=["Enrollments"])
