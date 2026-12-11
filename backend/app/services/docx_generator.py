import os
from typing import Any, Dict, List

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from app.core.config import settings


def set_cell_background(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def _set_header_table_bottom_border(table, color_hex: str = "D5D2C8") -> None:
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color_hex)
    borders.append(bottom)
    tblPr.append(borders)


def _append_word_field(paragraph, field_name: str, color: RGBColor, size_pt: float = 8.5, bold: bool = False) -> None:
    """Append native Word dynamic field (e.g. PAGE or NUMPAGES) for footer numbering."""
    for kind, text_val in (("begin", None), ("instr", f" {field_name} "), ("separate", None), ("end", None)):
        run = paragraph.add_run()
        run.font.name = "Calibri"
        run.font.size = Pt(size_pt)
        run.font.color.rgb = color
        run.bold = bold
        if kind in ("begin", "separate", "end"):
            fld = OxmlElement("w:fldChar")
            fld.set(qn("w:fldCharType"), kind)
            run._r.append(fld)
        else:
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = text_val
            run._r.append(instr)


def _add_heading_styled(doc: docx.Document, text: str, level: int = 1) -> None:
    p = doc.add_heading(text, level=level)
    if p.runs:
        run = p.runs[0]
        run.font.color.rgb = RGBColor(0x24, 0x5B, 0x49) if level <= 2 else RGBColor(0x20, 0x24, 0x21)


def generate_notes_docx(
    course_title: str,
    section_title: str,
    section_data: dict,
    filename: str,
    institution_name: str = "Demo University",
    subject_domain: str = "",
) -> str:
    """Generate comprehensive, editable Word (DOCX) lecture notes with institution header and page-numbered footer."""
    safe_name = os.path.basename(filename)
    filepath = os.path.join(settings.NOTES_DIR, safe_name)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    inst_label = (institution_name or "Demo University").strip()
    subj_label = (subject_domain or section_data.get("subject_domain") or "").strip()

    doc = docx.Document()
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)

    # Configure Section Page Margins, Branded Header, and Page-Numbered Footer
    sec0 = doc.sections[0]
    sec0.top_margin = Inches(0.85)
    sec0.bottom_margin = Inches(0.75)
    sec0.left_margin = Inches(0.75)
    sec0.right_margin = Inches(0.75)
    sec0.header_distance = Inches(0.35)
    sec0.footer_distance = Inches(0.35)

    header = sec0.header
    header.is_linked_to_previous = False
    if header.paragraphs:
        first_hp = header.paragraphs[0]._p
        first_hp.getparent().remove(first_hp)
    htbl = header.add_table(rows=1, cols=2, width=Inches(7.0))
    htbl.autofit = False
    _set_header_table_bottom_border(htbl)

    c_left = htbl.rows[0].cells[0]
    c_left.width = Inches(4.6)
    p_hl = c_left.paragraphs[0]
    p_hl.paragraph_format.space_after = Pt(2)
    r_inst = p_hl.add_run(inst_label)
    r_inst.bold = True
    r_inst.font.size = Pt(9.5)
    r_inst.font.color.rgb = RGBColor(0x24, 0x5B, 0x49)
    r_sub_l = p_hl.add_run(f"\nCourse: {course_title}" + (f"  •  {subj_label}" if subj_label else ""))
    r_sub_l.font.size = Pt(8)
    r_sub_l.font.color.rgb = RGBColor(0x52, 0x5E, 0x56)

    c_right = htbl.rows[0].cells[1]
    c_right.width = Inches(2.4)
    p_hr = c_right.paragraphs[0]
    p_hr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_hr.paragraph_format.space_after = Pt(2)
    r_brand = p_hr.add_run("EduAI Academic Notes")
    r_brand.bold = True
    r_brand.font.size = Pt(9.5)
    r_brand.font.color.rgb = RGBColor(0xD8, 0x79, 0x4A)
    r_sec_r = p_hr.add_run(f"\n{section_title[:44]}")
    r_sec_r.font.size = Pt(8)
    r_sec_r.font.color.rgb = RGBColor(0x52, 0x5E, 0x56)

    footer = sec0.footer
    footer.is_linked_to_previous = False
    p_ft = footer.paragraphs[0]
    p_ft.paragraph_format.tab_stops.add_tab_stop(Inches(7.0), WD_TAB_ALIGNMENT.RIGHT)
    r_ft_l = p_ft.add_run(f"{inst_label}  •  EduAI University Platform\tPage ")
    r_ft_l.font.size = Pt(8.5)
    r_ft_l.font.color.rgb = RGBColor(0x74, 0x7A, 0x75)
    _append_word_field(p_ft, "PAGE", RGBColor(0x24, 0x5B, 0x49), size_pt=8.5, bold=True)
    r_of = p_ft.add_run(" of ")
    r_of.font.size = Pt(8.5)
    r_of.font.color.rgb = RGBColor(0x74, 0x7A, 0x75)
    _append_word_field(p_ft, "NUMPAGES", RGBColor(0x24, 0x5B, 0x49), size_pt=8.5, bold=True)

    # Document Header Block
    p_course = doc.add_paragraph()
    r_course = p_course.add_run(f"{inst_label}  •  {course_title}" + (f" ({subj_label})" if subj_label else ""))
    r_course.italic = True
    r_course.font.size = Pt(11)
    r_course.font.color.rgb = RGBColor(0x52, 0x5E, 0x56)

    title_h = doc.add_heading(section_title, level=0)
    if title_h.runs:
        title_h.runs[0].font.color.rgb = RGBColor(0x1B, 0x43, 0x32)

    # Metadata box table
    tbl = doc.add_table(rows=1, cols=4)
    tbl.style = "Table Grid"
    meta_cells = [
        f"Module: {section_data.get('module_title') or 'Core Unit'}",
        f"Subject: {subj_label or 'Academic Core'}",
        f"Bloom Level: {section_data.get('bloom_level', 'Analyze')}",
        f"Exam Weight: {section_data.get('exam_importance', 8)}/10 (~{section_data.get('duration_minutes', 20)}m)",
    ]
    for idx, val in enumerate(meta_cells):
        cell = tbl.rows[0].cells[idx]
        set_cell_background(cell, "F0EFEA")
        cell.text = val

    doc.add_paragraph("")

    # 1. Learning Objectives
    objectives = section_data.get("learning_objectives") or []
    if objectives:
        _add_heading_styled(doc, "1. Learning Objectives", level=1)
        for obj in objectives:
            doc.add_paragraph(str(obj), style="List Bullet")

    # 2. Introduction
    if section_data.get("introduction"):
        _add_heading_styled(doc, "2. Chapter Introduction & Motivation", level=1)
        doc.add_paragraph(str(section_data["introduction"]))

    # 3. Lessons & Topics
    _add_heading_styled(doc, "3. Structured Lessons & Detailed Explanations", level=1)
    lessons = section_data.get("lessons") or []
    concepts = section_data.get("concepts") or []

    if lessons:
        for l_idx, lsn in enumerate(lessons, start=1):
            if not isinstance(lsn, dict):
                continue
            _add_heading_styled(doc, f"Lesson {l_idx}: {lsn.get('lesson_title', f'Lesson {l_idx}')}", level=2)
            if lsn.get("lesson_overview"):
                doc.add_paragraph(str(lsn["lesson_overview"]))

            for t_idx, topic in enumerate(lsn.get("topics", []) or [], start=1):
                if not isinstance(topic, dict):
                    continue
                _add_heading_styled(doc, f"{l_idx}.{t_idx} {topic.get('topic_title', 'Topic')}", level=3)
                if topic.get("definition"):
                    p_def = doc.add_paragraph()
                    r_lbl = p_def.add_run("Definition: ")
                    r_lbl.bold = True
                    p_def.add_run(str(topic["definition"]))
                if topic.get("detailed_explanation"):
                    doc.add_paragraph(str(topic["detailed_explanation"]))
                for step in topic.get("step_by_step") or []:
                    doc.add_paragraph(str(step), style="List Number")
                tech = topic.get("technical_detail") or topic.get("formula") or topic.get("code_example")
                if tech:
                    p_code = doc.add_paragraph()
                    r_code = p_code.add_run(str(tech))
                    r_code.font.name = "Courier New"
                    r_code.font.size = Pt(9.5)
                if topic.get("worked_example"):
                    p_ex = doc.add_paragraph()
                    r_ex = p_ex.add_run("Worked Example: ")
                    r_ex.bold = True
                    p_ex.add_run(str(topic["worked_example"]))
                if topic.get("practical_application"):
                    p_pa = doc.add_paragraph()
                    r_pa = p_pa.add_run("Practical Application: ")
                    r_pa.bold = True
                    p_pa.add_run(str(topic["practical_application"]))
    elif concepts:
        for c_idx, c in enumerate(concepts, start=1):
            if not isinstance(c, dict):
                continue
            _add_heading_styled(doc, f"3.{c_idx} {c.get('title', 'Concept')}", level=2)
            if c.get("definition"):
                doc.add_paragraph(f"Definition: {c['definition']}")
            doc.add_paragraph(str(c.get("detailed_explanation") or c.get("explanation") or ""))
            if c.get("formula") or c.get("code_example"):
                p_c = doc.add_paragraph()
                rc = p_c.add_run(str(c.get("formula") or c.get("code_example")))
                rc.font.name = "Courier New"
                rc.font.size = Pt(9.5)
            if c.get("practical_example"):
                doc.add_paragraph(f"Worked Example: {c['practical_example']}")

    # 4. Practical Applications
    if section_data.get("practical_applications"):
        _add_heading_styled(doc, "4. Real-World Applications", level=1)
        for app_item in section_data["practical_applications"]:
            doc.add_paragraph(str(app_item), style="List Bullet")

    # 5. Important Points & Exam Focus
    if section_data.get("important_points") or section_data.get("exam_important_topics"):
        _add_heading_styled(doc, "5. Important Points & Exam Focus", level=1)
        if section_data.get("exam_important_topics"):
            p_et = doc.add_paragraph()
            p_et.add_run("Exam-Important Topics: ").bold = True
            p_et.add_run(", ".join(str(x) for x in section_data["exam_important_topics"]))
        for pt_item in section_data.get("important_points") or []:
            doc.add_paragraph(str(pt_item), style="List Bullet")

    # 6. Summary
    if section_data.get("summary"):
        _add_heading_styled(doc, "6. Chapter Summary", level=1)
        doc.add_paragraph(str(section_data["summary"]))

    # 7. Practice Questions
    pqs = section_data.get("practice_questions") or []
    if pqs:
        _add_heading_styled(doc, "7. Practice Questions", level=1)
        for idx, pq in enumerate(pqs, start=1):
            if isinstance(pq, dict):
                p_q = doc.add_paragraph()
                p_q.add_run(f"Q{idx}. ").bold = True
                p_q.add_run(str(pq.get("question", "")))
                if pq.get("hint"):
                    doc.add_paragraph(f"Hint: {pq['hint']}")
                if pq.get("answer_outline"):
                    doc.add_paragraph(f"Answer Outline: {pq['answer_outline']}")
            else:
                doc.add_paragraph(f"Q{idx}. {pq}")

    # 8. References
    refs = section_data.get("references") or []
    if refs:
        _add_heading_styled(doc, "8. References", level=1)
        for ref in refs:
            doc.add_paragraph(str(ref), style="List Number")

    doc.save(filepath)
    return filepath
