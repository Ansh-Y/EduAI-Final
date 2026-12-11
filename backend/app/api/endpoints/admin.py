import os
import csv
import io
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional, Dict, Any
from pydantic import BaseModel

from app.core.database import get_db
from app.core.config import settings
from app.models.entities import Institution, Department, User, Course, Enrollment, AuditLog
from app.api.deps import get_current_user, require_role
from app.services.storage_service import storage_service

router = APIRouter()

class UserRoleUpdate(BaseModel):
    role: str

class InstitutionUpdate(BaseModel):
    name: Optional[str] = None
    domain: Optional[str] = None
    primary_color: Optional[str] = None

class DepartmentCreate(BaseModel):
    name: str
    code: str
    hod_id: Optional[str] = None

@router.get("/institution")
def get_current_institution(current_user: User = Depends(require_role(["admin", "hod"])), db: Session = Depends(get_db)):
    inst = db.query(Institution).filter(Institution.id == current_user.institution_id).first()
    if not inst:
        inst = db.query(Institution).first()
    return inst

@router.patch("/institution")
def update_institution(update: InstitutionUpdate, current_user: User = Depends(require_role(["admin"])), db: Session = Depends(get_db)):
    inst = db.query(Institution).filter(Institution.id == current_user.institution_id).first()
    if not inst:
        inst = db.query(Institution).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Institution not found")
    name_changed = bool(update.name and update.name.strip() != inst.name)
    if update.name:
        inst.name = update.name.strip()
    if update.domain:
        inst.domain = update.domain.strip()
    if update.primary_color:
        inst.primary_color = update.primary_color
    db.commit()
    db.refresh(inst)

    # Clear cached notes files when university branding changes so next download regenerates with new college name
    if name_changed and os.path.exists(settings.NOTES_DIR):
        for fname in os.listdir(settings.NOTES_DIR):
            if fname.lower().endswith((".pdf", ".docx")):
                try:
                    os.remove(os.path.join(settings.NOTES_DIR, fname))
                except OSError:
                    pass

    return inst

@router.get("/departments")
def list_departments(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    depts = db.query(Department).filter(Department.institution_id == current_user.institution_id).all()
    res = []
    for d in depts:
        faculty_count = db.query(User).filter(User.department_id == d.id, User.role.in_(["teacher", "hod"])).count()
        courses_count = db.query(Course).filter(Course.department_id == d.id).count()
        hod = db.query(User).filter(User.id == d.hod_id).first() if d.hod_id else None
        res.append({
            "id": d.id,
            "name": d.name,
            "code": d.code,
            "hod_name": hod.full_name if hod else "Unassigned",
            "faculty_count": faculty_count,
            "courses_count": courses_count
        })
    return res

@router.post("/departments")
def create_department(dept_in: DepartmentCreate, current_user: User = Depends(require_role(["admin"])), db: Session = Depends(get_db)):
    new_dept = Department(
        institution_id=current_user.institution_id,
        name=dept_in.name,
        code=dept_in.code,
        hod_id=dept_in.hod_id
    )
    db.add(new_dept)
    db.commit()
    db.refresh(new_dept)
    return new_dept

@router.get("/users")
def list_users(
    role: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_role(["admin", "hod"])),
    db: Session = Depends(get_db)
):
    query = db.query(User).filter(User.institution_id == current_user.institution_id)
    if role:
        query = query.filter(User.role == role)
    if search:
        query = query.filter(User.full_name.ilike(f"%{search}%") | User.email.ilike(f"%{search}%"))
    
    users = query.order_by(User.created_at.desc()).all()
    return [{
        "id": u.id,
        "email": u.email,
        "full_name": u.full_name,
        "role": u.role,
        "department_id": u.department_id,
        "is_active": u.is_active,
        "created_at": u.created_at,
        "last_login": u.last_login
    } for u in users]

@router.patch("/users/{user_id}/role")
def update_user_role(
    user_id: str,
    role_update: UserRoleUpdate,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.institution_id == current_user.institution_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = role_update.role
    db.commit()
    return {"message": "Role updated", "user_id": user.id, "new_role": user.role}

@router.patch("/users/{user_id}/toggle-status")
def toggle_user_status(
    user_id: str,
    current_user: User = Depends(require_role(["admin"])),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.id == user_id, User.institution_id == current_user.institution_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = not user.is_active
    db.commit()
    return {"message": "Status updated", "user_id": user.id, "is_active": user.is_active}

@router.post("/bulk-enroll")
async def bulk_enroll_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(["admin", "hod"])),
    db: Session = Depends(get_db)
):
    content = await file.read()
    decoded = content.decode("utf-8", errors="ignore")
    reader = csv.DictReader(io.StringIO(decoded))

    total = 0
    success = 0
    failed = 0
    duplicates = 0
    errors = []

    for idx, row in enumerate(reader):
        if idx >= 1000:
            errors.append("Row limit reached (max 1000 rows per upload)")
            break
        total += 1
        email = row.get("email", "").strip().lower()
        course_id = row.get("course_id", "").strip()

        if not email or not course_id:
            failed += 1
            errors.append(f"Row {idx+1}: Missing email or course_id")
            continue

        student = db.query(User).filter(User.email == email).first()
        if not student:
            failed += 1
            errors.append(f"Row {idx+1}: Student email '{email}' does not exist in registry")
            continue
        if student.institution_id and current_user.institution_id and student.institution_id != current_user.institution_id:
            failed += 1
            errors.append(f"Row {idx+1}: Student '{email}' belongs to a different institution")
            continue

        course = db.query(Course).filter(Course.id == course_id).first()
        if not course:
            failed += 1
            errors.append(f"Row {idx+1}: Course ID '{course_id}' not found")
            continue
        if current_user.institution_id and course.institution_id != current_user.institution_id:
            failed += 1
            errors.append(f"Row {idx+1}: Course ID '{course_id}' is outside your institution")
            continue

        existing = db.query(Enrollment).filter(
            Enrollment.student_id == student.id,
            Enrollment.course_id == course.id
        ).first()

        if existing:
            duplicates += 1
            continue

        new_enr = Enrollment(
            institution_id=current_user.institution_id or course.institution_id,
            student_id=student.id,
            course_id=course.id
        )
        db.add(new_enr)
        success += 1

    db.commit()

    return {
        "total_records": total,
        "successful_enrollments": success,
        "failed_enrollments": failed,
        "duplicate_records": duplicates,
        "detailed_errors": errors
    }

@router.get("/system-health")
def get_system_health(current_user: User = Depends(require_role(["admin"])), db: Session = Depends(get_db)):
    # 1. Database check
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass

    # 2. Storage check (use persistent S3 bucket total when configured)
    storage_size_bytes = 0
    if storage_service.is_configured():
        s3_bytes = storage_service.total_bucket_bytes()
        if s3_bytes >= 0:
            storage_size_bytes = s3_bytes
    if storage_size_bytes == 0:
        for root, dirs, files in os.walk(settings.STORAGE_DIR):
            for f in files:
                fp = os.path.join(root, f)
                if not os.path.islink(fp):
                    storage_size_bytes += os.path.getsize(fp)

    storage_mb = round(storage_size_bytes / (1024 * 1024), 2)

    # 3. Active users
    active_users_count = db.query(User).filter(User.is_active == True).count()

    is_vercel = bool(os.getenv("VERCEL"))
    is_sqlite = settings.DATABASE_URL.startswith("sqlite")

    return {
        "api_status": "healthy",
        "database_connected": db_ok,
        "database_mode": "postgresql" if not is_sqlite else ("serverless_ephemeral_sqlite" if is_vercel else "local_sqlite_wal"),
        "storage_mode": "s3_object_storage" if storage_service.is_configured() else "local_disk",
        "storage_consumed_mb": storage_mb,
        "active_users": active_users_count,
        "background_queue_status": "serverless_inline" if is_vercel else "async_background_worker",
        "redis_status": "local_memory_fallback" if not os.getenv("REDIS_URL") else "configured"
    }
