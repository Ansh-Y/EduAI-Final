import os
from html import escape
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import settings


class _BrandedNumberedCanvas(canvas.Canvas):
    """Draw consistent university header, course/chapter banner, and Page X of Y footer on every PDF page."""

    def __init__(
        self,
        *args,
        institution_name: str = "Demo University",
        course_title: str = "",
        section_title: str = "",
        subject_domain: str = "",
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self._saved_page_states: List[dict] = []
        self.institution_name = (institution_name or "Demo University").strip()
        self.course_title = (course_title or "").strip()
        self.section_title = (section_title or "").strip()
        self.subject_domain = (subject_domain or "").strip()

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_page_chrome(total_pages)
            super().showPage()
        super().save()

    def _draw_page_chrome(self, total_pages: int) -> None:
        page_w, page_h = letter
        margin_x = 0.7 * inch

        self.saveState()
        # Top Header Band: College Name (top-left) and EduAI Branding (top-right)
        self.setFont("Helvetica-Bold", 9.5)
        self.setFillColor(colors.HexColor("#245B49"))
        self.drawString(margin_x, page_h - 30, self.institution_name[:60])

        self.setFont("Helvetica-Bold", 9.5)
        self.setFillColor(colors.HexColor("#D8794A"))
        self.drawRightString(page_w - margin_x, page_h - 30, "EduAI Academic Notes")

        # Sub-header context line
        left_sub = self.course_title[:50]
        if self.subject_domain:
            left_sub = f"{left_sub}  |  {self.subject_domain[:24]}"
        self.setFont("Helvetica", 7.8)
        self.setFillColor(colors.HexColor("#525E56"))
        self.drawString(margin_x, page_h - 43, left_sub)
        self.drawRightString(page_w - margin_x, page_h - 43, f"Chapter: {self.section_title[:42]}")

        # Header separator line
        self.setStrokeColor(colors.HexColor("#D5D2C8"))
        self.setLineWidth(0.6)
        self.line(margin_x, page_h - 50, page_w - margin_x, page_h - 50)

        # Bottom Footer Band: University & Page X of Y on every page
        self.line(margin_x, 42, page_w - margin_x, 42)
        self.setFont("Helvetica", 7.8)
        self.setFillColor(colors.HexColor("#747A75"))
        self.drawString(margin_x, 28, f"{self.institution_name[:45]}  •  EduAI University LMS")

        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#245B49"))
        self.drawRightString(page_w - margin_x, 28, f"Page {self._pageNumber} of {total_pages}")
        self.restoreState()


def _safe_p(text: Any) -> str:
    """Escape XML/HTML special characters cleanly for ReportLab Paragraph markup."""
    if text is None:
        return ""
    s = str(text).strip()
    return escape(s).replace("\n", "<br/>")


def generate_notes_pdf(
    course_title: str,
    section_title: str,
    section_data: dict,
    filename: str,
    institution_name: str = "Demo University",
    subject_domain: str = "",
) -> str:
    """Generate comprehensive, structured multi-page university study notes PDF with institution branding."""
    safe_name = os.path.basename(filename)
    filepath = os.path.join(settings.NOTES_DIR, safe_name)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    inst_label = (institution_name or "Demo University").strip()
    subj_label = (subject_domain or section_data.get("subject_domain") or "").strip()

    doc = SimpleDocTemplate(
        filepath,
        pagesize=letter,
        rightMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        topMargin=0.95 * inch,
        bottomMargin=0.75 * inch,
        title=f"{course_title} - {section_title}",
        author=f"{inst_label} / EduAI",
    )

    styles = getSampleStyleSheet()
    style_title = ParagraphStyle(
        "EduTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1B4332"),
        spaceAfter=4,
    )
    style_subtitle = ParagraphStyle(
        "EduSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=10.5,
        textColor=colors.HexColor("#525E56"),
        spaceAfter=10,
    )
    style_h2 = ParagraphStyle(
        "EduH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13.5,
        leading=18,
        textColor=colors.HexColor("#245B49"),
        spaceBefore=12,
        spaceAfter=5,
        keepWithNext=True,
    )
    style_h3 = ParagraphStyle(
        "EduH3",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=11.5,
        leading=15,
        textColor=colors.HexColor("#1D2420"),
        spaceBefore=8,
        spaceAfter=3,
        keepWithNext=True,
    )
    style_body = ParagraphStyle(
        "EduBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14.5,
        textColor=colors.HexColor("#202421"),
        spaceAfter=5,
    )
    style_code = ParagraphStyle(
        "EduCode",
        parent=styles["Code"],
        fontName="Courier",
        fontSize=8.8,
        leading=12.5,
        backColor=colors.HexColor("#F4F3EE"),
        borderColor=colors.HexColor("#D8D5CC"),
        borderWidth=0.6,
        borderPadding=6,
        textColor=colors.HexColor("#1C221E"),
        spaceBefore=3,
        spaceAfter=6,
    )
    style_box = ParagraphStyle(
        "EduBox",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.6,
        leading=14,
        backColor=colors.HexColor("#EEF4EF"),
        borderColor=colors.HexColor("#B7CEBF"),
        borderWidth=0.7,
        borderPadding=7,
        textColor=colors.HexColor("#1B3B2D"),
        spaceBefore=4,
        spaceAfter=7,
    )

    story: List[Any] = []

    # Header & Metadata Banner
    module_label = section_data.get("module_title") or "Course Chapter"
    subj_prefix = f"{subj_label}  •  " if subj_label else ""
    story.append(Paragraph(_safe_p(f"{inst_label}  •  {subj_prefix}{course_title}"), style_subtitle))
    story.append(Paragraph(_safe_p(section_title), style_title))

    meta_text = (
        f"Module: {_safe_p(module_label)} &nbsp;|&nbsp; "
        f"Subject: {_safe_p(subj_label or 'Academic Core')} &nbsp;|&nbsp; "
        f"Bloom Level: {_safe_p(section_data.get('bloom_level', 'Analyze'))} &nbsp;|&nbsp; "
        f"Exam Weight: {_safe_p(section_data.get('exam_importance', 8))}/10 &nbsp;|&nbsp; "
        f"~{_safe_p(section_data.get('duration_minutes', 20))} mins"
    )
    meta_table = Table([[Paragraph(meta_text, style_body)]], colWidths=[7.1 * inch])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0EFEA")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#D5D2C8")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 10))

    # 1. Learning Objectives
    objectives = section_data.get("learning_objectives") or []
    if objectives:
        story.append(Paragraph("1. Learning Objectives", style_h2))
        items = [ListItem(Paragraph(_safe_p(obj), style_body)) for obj in objectives]
        story.append(ListFlowable(items, bulletType="bullet", leftIndent=14))
        story.append(Spacer(1, 6))

    # 2. Introduction
    intro = section_data.get("introduction")
    if intro:
        story.append(Paragraph("2. Chapter Introduction & Motivation", style_h2))
        story.append(Paragraph(_safe_p(intro), style_body))

    # 3. Structured Lessons & Topics (or Concepts fallback)
    lessons = section_data.get("lessons") or []
    concepts = section_data.get("concepts") or []
    story.append(Paragraph("3. Structured Lessons & Technical Deep Dive", style_h2))

    if lessons:
        for l_idx, lsn in enumerate(lessons, start=1):
            if not isinstance(lsn, dict):
                continue
            story.append(
                Paragraph(
                    _safe_p(f"Lesson {l_idx}: {lsn.get('lesson_title', f'Lesson {l_idx}')}"),
                    style_h2,
                )
            )
            if lsn.get("lesson_overview"):
                story.append(Paragraph(_safe_p(lsn["lesson_overview"]), style_body))

            for t_idx, topic in enumerate(lsn.get("topics", []) or [], start=1):
                if not isinstance(topic, dict):
                    continue
                story.append(
                    Paragraph(
                        _safe_p(f"{l_idx}.{t_idx} {topic.get('topic_title', 'Topic')}"),
                        style_h3,
                    )
                )
                if topic.get("definition"):
                    story.append(
                        Paragraph(
                            f"<b>Definition:</b> {_safe_p(topic['definition'])}",
                            style_box,
                        )
                    )
                if topic.get("detailed_explanation"):
                    story.append(Paragraph(_safe_p(topic["detailed_explanation"]), style_body))
                steps = topic.get("step_by_step") or []
                if steps:
                    story.append(Paragraph("<b>Step-by-Step Walkthrough:</b>", style_body))
                    step_items = [ListItem(Paragraph(_safe_p(st), style_body)) for st in steps]
                    story.append(ListFlowable(step_items, bulletType="1", leftIndent=16))
                tech = topic.get("technical_detail") or topic.get("formula") or topic.get("code_example")
                if tech:
                    story.append(Paragraph(_safe_p(tech), style_code))
                if topic.get("worked_example"):
                    story.append(
                        Paragraph(
                            f"<b>Worked Example:</b> {_safe_p(topic['worked_example'])}",
                            style_body,
                        )
                    )
                if topic.get("practical_application"):
                    story.append(
                        Paragraph(
                            f"<b>Practical Application:</b> {_safe_p(topic['practical_application'])}",
                            style_body,
                        )
                    )
    elif concepts:
        for c_idx, c in enumerate(concepts, start=1):
            if not isinstance(c, dict):
                continue
            story.append(Paragraph(_safe_p(f"3.{c_idx} {c.get('title', 'Concept')}"), style_h3))
            if c.get("definition"):
                story.append(Paragraph(f"<b>Definition:</b> {_safe_p(c['definition'])}", style_box))
            if c.get("detailed_explanation") or c.get("explanation"):
                story.append(Paragraph(_safe_p(c.get("detailed_explanation") or c.get("explanation")), style_body))
            if c.get("formula") or c.get("code_example"):
                story.append(Paragraph(_safe_p(c.get("formula") or c.get("code_example")), style_code))
            if c.get("practical_example"):
                story.append(Paragraph(f"<b>Worked Example:</b> {_safe_p(c['practical_example'])}", style_body))

    # 4. Practical Applications
    apps = section_data.get("practical_applications") or []
    if apps:
        story.append(Paragraph("4. Real-World Applications", style_h2))
        story.append(
            ListFlowable(
                [ListItem(Paragraph(_safe_p(a), style_body)) for a in apps],
                bulletType="bullet",
                leftIndent=14,
            )
        )

    # 5. High-Yield Exam Insights & Important Points
    imp_pts = section_data.get("important_points") or []
    exam_topics = section_data.get("exam_important_topics") or []
    if imp_pts or exam_topics:
        story.append(Paragraph("5. High-Yield Exam Insights & Key Points", style_h2))
        if exam_topics:
            story.append(
                Paragraph(
                    f"<b>Exam-Important Focus Topics:</b> {_safe_p(', '.join(str(x) for x in exam_topics))}",
                    style_box,
                )
            )
        if imp_pts:
            story.append(
                ListFlowable(
                    [ListItem(Paragraph(_safe_p(p), style_body)) for p in imp_pts],
                    bulletType="bullet",
                    leftIndent=14,
                )
            )

    # 6. Summary
    if section_data.get("summary") or section_data.get("narration_script"):
        story.append(Paragraph("6. Chapter Summary", style_h2))
        story.append(Paragraph(_safe_p(section_data.get("summary") or section_data.get("short_summary")), style_body))

    # 7. Practice Questions
    pqs = section_data.get("practice_questions") or []
    if pqs:
        story.append(Paragraph("7. Self-Check Practice Questions", style_h2))
        for idx, pq in enumerate(pqs, start=1):
            if isinstance(pq, dict):
                story.append(Paragraph(f"<b>Q{idx}.</b> {_safe_p(pq.get('question'))}", style_body))
                if pq.get("hint"):
                    story.append(Paragraph(f"<i>Hint: {_safe_p(pq['hint'])}</i>", style_subtitle))
                if pq.get("answer_outline"):
                    story.append(Paragraph(f"Answer Outline: {_safe_p(pq['answer_outline'])}", style_body))
            else:
                story.append(Paragraph(f"<b>Q{idx}.</b> {_safe_p(pq)}", style_body))

    # 8. References
    refs = section_data.get("references") or []
    if refs:
        story.append(Paragraph("8. References & Further Reading", style_h2))
        story.append(
            ListFlowable(
                [ListItem(Paragraph(_safe_p(r), style_body)) for r in refs],
                bulletType="1",
                leftIndent=14,
            )
        )

    story.append(Spacer(1, 14))
    story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#CCCCCC")))
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            _safe_p(f"Official Study Notes  •  {inst_label}  •  Generated by EduAI University Learning Platform"),
            style_subtitle,
        )
    )

    doc.build(
        story,
        canvasmaker=lambda *args, **kwargs: _BrandedNumberedCanvas(
            *args,
            institution_name=inst_label,
            course_title=course_title,
            section_title=section_title,
            subject_domain=subj_label,
            **kwargs,
        ),
    )
    return filepath
