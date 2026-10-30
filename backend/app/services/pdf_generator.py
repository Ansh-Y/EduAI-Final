import os
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.pdfgen import canvas
from app.core.config import settings

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#747A75"))
        
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, 750, "EduAI Academic Platform • Course Notes")
            self.setStrokeColor(colors.HexColor("#E5E3DC"))
            self.setLineWidth(0.5)
            self.line(54, 742, 558, 742)

        # Footer
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 40, page_text)
        self.drawString(54, 40, "Confidential & Proprietary — For Enrolled Students Only")
        self.setStrokeColor(colors.HexColor("#E5E3DC"))
        self.setLineWidth(0.5)
        self.line(54, 52, 558, 52)
        self.restoreState()

def generate_notes_pdf(course_title: str, section_title: str, section_data: dict, filename: str) -> str:
    out_path = os.path.join(settings.NOTES_DIR, filename)
    doc = SimpleDocTemplate(
        out_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom Editorial Styles
    primary_color = colors.HexColor("#245B49") # Forest green
    ink_color = colors.HexColor("#202421")
    graphite_color = colors.HexColor("#747A75")
    accent_orange = colors.HexColor("#D8794A")

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=primary_color,
        spaceAfter=6
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=13,
        leading=16,
        textColor=graphite_color,
        spaceAfter=15
    )

    h1_style = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=18,
        textColor=primary_color,
        spaceBefore=14,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=ink_color,
        spaceAfter=8
    )

    highlight_style = ParagraphStyle(
        'Highlight',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=9.5,
        leading=13,
        textColor=accent_orange
    )

    code_style = ParagraphStyle(
        'CodeSnippet',
        parent=styles['Code'],
        fontName='Courier',
        fontSize=8.5,
        leading=11,
        textColor=ink_color
    )

    story = []

    # Title & Header
    story.append(Paragraph(f"EduAI University Study Notes", subtitle_style))
    story.append(Paragraph(f"{section_title}", title_style))
    story.append(Paragraph(f"<b>Course:</b> {course_title} | <b>Bloom's Classification:</b> {section_data.get('bloom_level', 'Understand')} | <b>Exam Weight:</b> {section_data.get('exam_importance', 8)}/10", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=primary_color, spaceAfter=14))

    # Learning Objectives
    objectives = section_data.get("learning_objectives", [])
    if objectives:
        story.append(Paragraph("1. Learning Objectives", h1_style))
        for obj in objectives:
            story.append(Paragraph(f"• {obj}", body_style))
        story.append(Spacer(1, 10))

    # Key Concepts & Worked Content
    concepts = section_data.get("concepts", [])
    if concepts:
        story.append(Paragraph("2. Conceptual Formulations & Detailed Explanations", h1_style))
        for c in concepts:
            story.append(Paragraph(f"<b>{c.get('title', 'Concept')}</b>", ParagraphStyle('CTitle', parent=body_style, fontName='Helvetica-Bold', fontSize=11, textColor=primary_color)))
            story.append(Paragraph(f"<i>Formal Definition:</i> {c.get('definition', '')}", body_style))
            story.append(Paragraph(c.get('explanation', ''), body_style))
            
            if c.get("formula"):
                f_data = [[Paragraph("<b>Key Formula / Notation:</b>", highlight_style)], [Paragraph(f"<code>{c.get('formula')}</code>", code_style)]]
                f_table = Table(f_data, colWidths=[490])
                f_table.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F7F6F2")),
                    ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#E5E3DC")),
                    ('PADDING', (0,0), (-1,-1), 6)
                ]))
                story.append(f_table)
                story.append(Spacer(1, 8))

            if c.get("code_example"):
                c_data = [[Paragraph("<b>Implementation Reference:</b>", highlight_style)], [Paragraph(f"<pre>{c.get('code_example')}</pre>", code_style)]]
                c_table = Table(c_data, colWidths=[490])
                c_table.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#F1F0E9")),
                    ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor("#E5E3DC")),
                    ('PADDING', (0,0), (-1,-1), 6)
                ]))
                story.append(c_table)
                story.append(Spacer(1, 8))

            if c.get("practical_example"):
                story.append(Paragraph(f"<b>Practical Application:</b> {c.get('practical_example')}", body_style))
            story.append(Spacer(1, 10))

    # Exam Highlights
    story.append(Paragraph("3. Examination Preparation & Critical Insights", h1_style))
    summary_text = section_data.get("summary", "Review all key definitions and mathematical formulations prior to university examination.")
    story.append(Paragraph(f"<b>Core Summary:</b> {summary_text}", body_style))
    story.append(Paragraph("<b>Exam Checklist:</b>", body_style))
    story.append(Paragraph("✓ Ensure you can state formal definitions and invariance guarantees from memory.", body_style))
    story.append(Paragraph("✓ Be prepared to compute asymptotic upper bounds and metric trade-offs.", body_style))
    story.append(Paragraph("✓ Review the corresponding section lecture video and complete all practice questions.", body_style))

    doc.build(story, canvasmaker=NumberedCanvas)
    return out_path
