import os
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from app.core.config import settings

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def generate_notes_docx(course_title: str, section_title: str, section_data: dict, filename: str) -> str:
    out_path = os.path.join(settings.NOTES_DIR, filename)
    doc = Document()

    # Base Margins (0.75 in)
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)

    # Document Header Title
    p_header = doc.add_paragraph()
    run_sub = p_header.add_run("EDUAI UNIVERSITY LEARNING MANAGEMENT PLATFORM\n")
    run_sub.font.name = 'Arial'
    run_sub.font.size = Pt(8.5)
    run_sub.font.bold = True
    run_sub.font.color.rgb = RGBColor(116, 122, 117) # graphite

    title_p = doc.add_paragraph()
    title_run = title_p.add_run(f"{section_title}\n")
    title_run.font.name = 'Georgia'
    title_run.font.size = Pt(22)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(36, 91, 73) # forest green

    meta_p = doc.add_paragraph()
    meta_run = meta_p.add_run(f"Course: {course_title} | Bloom's Level: {section_data.get('bloom_level', 'Understand')} | Exam Importance: {section_data.get('exam_importance', 8)}/10")
    meta_run.font.name = 'Arial'
    meta_run.font.size = Pt(9.5)
    meta_run.font.italic = True
    meta_run.font.color.rgb = RGBColor(116, 122, 117)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Section 1: Learning Objectives
    h1 = doc.add_heading(level=1)
    r1 = h1.add_run("1. Learning Objectives")
    r1.font.name = 'Georgia'
    r1.font.color.rgb = RGBColor(36, 91, 73)

    for obj in section_data.get("learning_objectives", []):
        bp = doc.add_paragraph(style='List Bullet')
        r = bp.add_run(obj)
        r.font.name = 'Arial'
        r.font.size = Pt(10)

    # Section 2: Key Concepts
    h2 = doc.add_heading(level=1)
    r2 = h2.add_run("2. Key Concepts & Academic Formulations")
    r2.font.name = 'Georgia'
    r2.font.color.rgb = RGBColor(36, 91, 73)

    for c in section_data.get("concepts", []):
        cp = doc.add_heading(level=2)
        cr = cp.add_run(c.get("title", "Concept"))
        cr.font.name = 'Georgia'
        cr.font.size = Pt(13)
        cr.font.color.rgb = RGBColor(50, 60, 55)

        def_p = doc.add_paragraph()
        dr1 = def_p.add_run("Formal Definition: ")
        dr1.font.bold = True
        dr1.font.name = 'Arial'
        dr1.font.size = Pt(10)
        dr2 = def_p.add_run(c.get("definition", ""))
        dr2.font.italic = True
        dr2.font.name = 'Arial'
        dr2.font.size = Pt(10)

        exp_p = doc.add_paragraph()
        er = exp_p.add_run(c.get("explanation", ""))
        er.font.name = 'Arial'
        er.font.size = Pt(10)

        if c.get("formula"):
            table = doc.add_table(rows=1, cols=1)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = table.cell(0, 0)
            set_cell_background(cell, "F7F6F2")
            fp = cell.paragraphs[0]
            fr1 = fp.add_run("Formula / Formal Notation:\n")
            fr1.font.bold = True
            fr1.font.size = Pt(9)
            fr1.font.color.rgb = RGBColor(216, 121, 74) # burnt orange
            fr2 = fp.add_run(c.get("formula"))
            fr2.font.name = 'Courier New'
            fr2.font.size = Pt(9.5)
            doc.add_paragraph()

        if c.get("practical_example"):
            pe_p = doc.add_paragraph()
            per1 = pe_p.add_run("Practical Application: ")
            per1.font.bold = True
            per1.font.name = 'Arial'
            per1.font.size = Pt(9.5)
            per2 = pe_p.add_run(c.get("practical_example"))
            per2.font.name = 'Arial'
            per2.font.size = Pt(9.5)

    # Section 3: Revision Checklist
    h3 = doc.add_heading(level=1)
    r3 = h3.add_run("3. Revision Checklist & Glossary")
    r3.font.name = 'Georgia'
    r3.font.color.rgb = RGBColor(36, 91, 73)

    chk1 = doc.add_paragraph(style='List Bullet')
    chk1.add_run("Can you reproduce the core formulas and asymptotic bounds without referencing notes?").font.size = Pt(10)
    chk2 = doc.add_paragraph(style='List Bullet')
    chk2.add_run("Can you distinguish between theoretical invariants and empirical error metrics?").font.size = Pt(10)
    chk3 = doc.add_paragraph(style='List Bullet')
    chk3.add_run("Have you completed the section diagnostic quiz and reviewed weak concept remediation?").font.size = Pt(10)

    doc.save(out_path)
    return out_path
