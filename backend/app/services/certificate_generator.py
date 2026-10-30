import os
import hashlib
from datetime import datetime, timezone
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from app.core.config import settings

def generate_certificate_pdf(
    student_name: str,
    course_title: str,
    institution_name: str,
    certificate_code: str,
    issued_at: datetime
) -> str:
    filename = f"certificate_{certificate_code}.pdf"
    out_path = os.path.join(settings.CERTIFICATES_DIR, filename)

    doc = SimpleDocTemplate(
        out_path,
        pagesize=landscape(letter), # 792 x 612
        leftMargin=40,
        rightMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    forest_green = colors.HexColor("#245B49")
    deep_ink = colors.HexColor("#202421")
    muted_graphite = colors.HexColor("#747A75")
    gold_border = colors.HexColor("#D8794A")

    cert_univ_style = ParagraphStyle(
        'CertUniv',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        alignment=1, # Center
        textColor=forest_green
    )

    cert_title_style = ParagraphStyle(
        'CertTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=28,
        leading=34,
        alignment=1,
        textColor=deep_ink,
        spaceBefore=10,
        spaceAfter=15
    )

    cert_sub_style = ParagraphStyle(
        'CertSub',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        leading=16,
        alignment=1,
        textColor=muted_graphite
    )

    student_name_style = ParagraphStyle(
        'StudentName',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        alignment=1,
        textColor=forest_green,
        spaceBefore=10,
        spaceAfter=10
    )

    course_title_style = ParagraphStyle(
        'CourseTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        alignment=1,
        textColor=deep_ink,
        spaceBefore=5,
        spaceAfter=15
    )

    cert_footer_style = ParagraphStyle(
        'CertFooter',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        alignment=1,
        textColor=muted_graphite
    )

    date_str = issued_at.strftime("%B %d, %Y")

    story = [
        Spacer(1, 15),
        Paragraph(institution_name.upper(), cert_univ_style),
        Paragraph("ACADEMIC COUNCIL ON ACCREDITATION & CURRICULAR EXCELLENCE", cert_sub_style),
        Spacer(1, 10),
        HRFlowable(width="80%", thickness=1.5, color=gold_border, spaceAfter=15),
        Paragraph("CERTIFICATE OF ACADEMIC COMPLETION", cert_title_style),
        Paragraph("This certifies that the candidate named below has satisfactorily completed all curricular modules,", cert_sub_style),
        Paragraph("laboratory assignments, and passed all requisite examinations with distinction:", cert_sub_style),
        Paragraph(student_name, student_name_style),
        Paragraph(f"<b>{course_title}</b>", course_title_style),
        Spacer(1, 15),
        Table([
            [
                Paragraph(f"<b>Date of Conferral:</b><br/>{date_str}", cert_sub_style),
                Paragraph(f"<b>Verification Identifier:</b><br/><code>{certificate_code}</code>", cert_sub_style),
                Paragraph("<b>Authorized Signature:</b><br/>Dean of Academic Affairs", cert_sub_style)
            ]
        ], colWidths=[240, 240, 240]),
        Spacer(1, 20),
        HRFlowable(width="80%", thickness=0.5, color=colors.HexColor("#E5E3DC"), spaceAfter=10),
        Paragraph(f"EduAI Digital Credential Service • Verify authenticity at /verify-certificate/{certificate_code}", cert_footer_style)
    ]

    doc.build(story)
    return out_path
