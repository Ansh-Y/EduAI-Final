import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.models.entities import Certificate, User, Course
from app.api.deps import get_current_user

router = APIRouter()

@router.get("/my")
def get_my_certificates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    certs = db.query(Certificate).filter(Certificate.student_id == current_user.id).all()
    results = []
    for c in certs:
        results.append({
            "id": c.id,
            "certificate_code": c.certificate_code,
            "course_title": c.course.title if c.course else "University Course",
            "issued_at": c.issued_at,
            "download_url": f"/api/v1/certificates/download/{c.certificate_code}",
            "verification_url": f"/verify-certificate/{c.certificate_code}"
        })
    return results

@router.get("/verify/{code}")
def verify_certificate_public(code: str, db: Session = Depends(get_db)):
    cert = db.query(Certificate).filter(Certificate.certificate_code == code.upper()).first()
    if not cert:
        return {
            "valid": False,
            "message": "Certificate record not found in the EduAI academic registry."
        }

    return {
        "valid": True,
        "certificate_code": cert.certificate_code,
        "student_name": cert.student.full_name if cert.student else "Enrolled Student",
        "course_title": cert.course.title if cert.course else "Accredited University Course",
        "institution_name": cert.course.institution.name if (cert.course and cert.course.institution) else "EduAI University",
        "issued_at": cert.issued_at,
        "verification_status": "Officially Verified & Accredited"
    }

@router.get("/download/{code}")
def download_certificate_pdf(code: str, db: Session = Depends(get_db)):
    cert = db.query(Certificate).filter(Certificate.certificate_code == code.upper()).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")

    filename = f"certificate_{cert.certificate_code}.pdf"
    pdf_path = os.path.join(settings.CERTIFICATES_DIR, filename)

    if not os.path.exists(pdf_path):
        from app.services.certificate_generator import generate_certificate_pdf
        student_name = cert.student.full_name if cert.student else "Enrolled Student"
        course_title = cert.course.title if cert.course else "Accredited University Course"
        inst_name = cert.course.institution.name if (cert.course and cert.course.institution) else "EduAI University"
        generate_certificate_pdf(
            student_name=student_name,
            course_title=course_title,
            institution_name=inst_name,
            certificate_code=cert.certificate_code,
            issued_at=cert.issued_at
        )

    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail="Certificate file not generated")

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=filename
    )
