import gc
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import textwrap
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional

from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont

from app.core.config import settings
from app.services.storage_service import storage_service

logger = logging.getLogger(__name__)
_CLOUD_ENCODE_LOCK = threading.Lock()


def _load_font(size: int, bold: bool = False, mono: bool = False):
    candidates = []
    if mono:
        candidates = [
            "/System/Library/Fonts/Menlo.ttc",
            "/System/Library/Fonts/Courier.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        ]
    elif bold:
        candidates = [
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates = [
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def is_ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def _probe_duration(filepath: str) -> float:
    """Measure exact media duration via ffprobe."""
    try:
        res = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                filepath,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return max(1.0, float(res.stdout.strip()))
    except Exception:
        return 0.0


def validate_video_file(filepath: str) -> Dict[str, Any]:
    """Validate that a rendered MP4 has non-zero size, valid video stream, audio stream, and duration."""
    if not os.path.exists(filepath):
        raise RuntimeError(f"Rendered video missing at {filepath}")
    size = os.path.getsize(filepath)
    if size < 4096:
        raise RuntimeError(f"Rendered video suspiciously small ({size} bytes)")
    try:
        res = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_format",
                "-show_streams",
                "-of",
                "json",
                filepath,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        meta = json.loads(res.stdout)
        streams = meta.get("streams", [])
        has_video = any(s.get("codec_type") == "video" for s in streams)
        has_audio = any(s.get("codec_type") == "audio" for s in streams)
        duration = float(meta.get("format", {}).get("duration") or 0.0)
        if not has_video or not has_audio or duration <= 0.5:
            raise RuntimeError(f"Invalid video streams (video={has_video}, audio={has_audio}, duration={duration})")
        return {
            "valid": True,
            "size_bytes": size,
            "duration_sec": round(duration, 2),
            "has_video": has_video,
            "has_audio": has_audio,
        }
    except Exception as exc:
        raise RuntimeError(f"Video validation failed: {exc}") from exc


def _clean_narration(text: str) -> str:
    clean = re.sub(r"```[\s\S]*?```", " Examine the code diagram on this slide. ", text or "")
    clean = re.sub(r"[#*_`>|~]", " ", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean


def build_video_scenes(
    course_title: str,
    section_title: str,
    narration_script: str,
    key_points: List[str],
    section_data: Optional[Dict[str, Any]] = None,
    is_summary: bool = False,
) -> List[Dict[str, Any]]:
    """Construct 8-14 cohesive multi-scene educational storyboard scenes (or 4-6 for summary)."""
    scenes: List[Dict[str, Any]] = []

    if is_summary:
        pts = [str(p) for p in (key_points or []) if p][:4] or [section_title]
        summary_text = _clean_narration(narration_script) or f"Rapid review of {section_title}."
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", summary_text) if len(s.strip()) > 10]
        chunks = [
            " ".join(sentences[i : i + 2])
            for i in range(0, max(1, len(sentences)), 2)
        ][:4] or [summary_text]

        scenes.append(
            {
                "scene_number": 1,
                "scene_type": "title",
                "visual_type": "comparison",
                "title": f"Quick Revision: {section_title}",
                "subtitle": f"{course_title} • Summary Briefing",
                "bullets": pts,
                "visual_data": {"left_title": "Key Topics", "right_title": "Exam Priorities", "items": pts},
                "narration": f"Welcome to the concise summary review of {section_title}. {chunks[0]}",
                "transition": "fade",
            }
        )
        for idx, pt in enumerate(pts[:3], start=2):
            narr = chunks[min(idx - 1, len(chunks) - 1)]
            scenes.append(
                {
                    "scene_number": idx,
                    "scene_type": "highlight",
                    "visual_type": "flowchart" if idx % 2 == 0 else "bullets",
                    "title": f"Takeaway {idx - 1}: {pt[:65]}",
                    "subtitle": "Core Principle & Recall",
                    "bullets": [pt, "Verify preconditions and edge cases", "Apply in analytical problems"],
                    "visual_data": {"steps": ["Understand Definition", pt[:40], "Verify Invariant"]},
                    "narration": f"Takeaway {idx - 1} focuses on {pt}. {narr}",
                    "transition": "fade",
                }
            )
        return scenes

    # Full Lesson Multi-Scene Extraction
    data = section_data or {}
    objectives = [str(o) for o in (data.get("learning_objectives") or []) if o][:4]
    intro = str(data.get("introduction") or "")
    lessons = data.get("lessons") if isinstance(data.get("lessons"), list) else []
    concepts = data.get("concepts") if isinstance(data.get("concepts"), list) else []

    # Scene 1: Title & Objectives
    scenes.append(
        {
            "scene_number": 1,
            "scene_type": "title",
            "visual_type": "architecture",
            "title": section_title,
            "subtitle": f"{course_title} • {data.get('module_title') or 'Course Chapter'}",
            "bullets": objectives or [str(p) for p in key_points[:4]] or [f"Core mastery of {section_title}"],
            "visual_data": {
                "layers": [
                    section_title[:42],
                    *[o[:42] for o in (objectives[:3] or key_points[:3])],
                ]
            },
            "narration": _clean_narration(
                f"Welcome to {section_title}, part of {course_title}. "
                f"In this lecture, our learning objectives cover: {'; '.join(objectives[:3]) if objectives else section_title}."
            ),
            "transition": "fade",
        }
    )

    # Scene 2: Introduction & Motivation
    intro_clean = _clean_narration(intro) or _clean_narration(narration_script[:320])
    if intro_clean:
        scenes.append(
            {
                "scene_number": len(scenes) + 1,
                "scene_type": "intro",
                "visual_type": "flowchart",
                "title": "Conceptual Context & Problem Motivation",
                "subtitle": "Why This Topic Matters",
                "bullets": [
                    sentence.strip()[:95]
                    for sentence in re.split(r"(?<=[.!?])\s+", intro_clean)
                    if len(sentence.strip()) > 15
                ][:4]
                or [intro_clean[:95]],
                "visual_data": {
                    "steps": [
                        "Motivation & Scope",
                        "Formal Foundations",
                        "Step-by-Step Analysis",
                        "Applied Engineering",
                    ]
                },
                "narration": intro_clean[:420],
                "transition": "fade",
            }
        )

    # Scene 3..N: Rich per-topic & worked example / code / formula scenes
    topics_pool: List[Dict[str, Any]] = []
    if lessons:
        for lsn in lessons:
            if not isinstance(lsn, dict):
                continue
            l_title = str(lsn.get("lesson_title") or "")
            for topic in lsn.get("topics") or []:
                if isinstance(topic, dict):
                    topics_pool.append({**topic, "_lesson": l_title})
    elif concepts:
        for c in concepts:
            if isinstance(c, dict):
                topics_pool.append(
                    {
                        "topic_title": c.get("title", "Core Concept"),
                        "definition": c.get("definition", ""),
                        "detailed_explanation": c.get("detailed_explanation") or c.get("explanation", ""),
                        "step_by_step": c.get("step_by_step", []),
                        "technical_detail": c.get("formula") or c.get("code_example") or "",
                        "worked_example": c.get("practical_example", ""),
                        "practical_application": c.get("practical_application", ""),
                        "_lesson": c.get("lesson_title", section_title),
                    }
                )

    for idx, t in enumerate(topics_pool[:6]):
        t_title = str(t.get("topic_title") or f"Concept {idx + 1}")
        defn = _clean_narration(str(t.get("definition") or ""))
        expl = _clean_narration(str(t.get("detailed_explanation") or ""))
        steps = [str(s) for s in (t.get("step_by_step") or []) if s][:4]
        tech = str(t.get("technical_detail") or t.get("formula") or t.get("code_example") or "").strip()
        worked = _clean_narration(str(t.get("worked_example") or ""))
        lesson_lbl = str(t.get("_lesson") or section_title)

        # Pick visual diagram style suited to content
        if tech and ("def " in tech or "SELECT " in tech.upper() or "class " in tech or "for " in tech or "{" in tech):
            v_type = "code"
        elif tech and ("=" in tech or "O(" in tech or "=>" in tech or "->" in tech):
            v_type = "formula"
        elif steps:
            v_type = "flowchart"
        else:
            v_type = "comparison" if idx % 2 == 1 else "architecture"

        bullets = []
        if defn:
            bullets.append(defn[:105])
        for st in steps[:3]:
            bullets.append(str(st)[:105])
        if not bullets and expl:
            bullets = [s.strip()[:105] for s in re.split(r"(?<=[.!?])\s+", expl) if len(s.strip()) > 12][:3]

        narr_main = _clean_narration(f"{t_title}. {defn} {expl[:260]}")
        scenes.append(
            {
                "scene_number": len(scenes) + 1,
                "scene_type": "concept",
                "visual_type": v_type,
                "title": t_title,
                "subtitle": lesson_lbl,
                "bullets": bullets[:4],
                "visual_data": {
                    "code_or_formula": tech[:420],
                    "steps": steps or [t_title[:36], "Analyze Invariants", "Verify Result"],
                    "layers": [lesson_lbl[:38], t_title[:38], (steps[0] if steps else "Applied Execution")[:38]],
                    "items": bullets[:3],
                },
                "narration": narr_main or f"Let us study {t_title}.",
                "transition": "fade",
            }
        )

        # Add dedicated worked-example / trace scene when worked example exists (stay under 14 scenes)
        if worked and len(scenes) < 12:
            scenes.append(
                {
                    "scene_number": len(scenes) + 1,
                    "scene_type": "worked_example",
                    "visual_type": "code" if tech else "flowchart",
                    "title": f"Worked Example: {t_title}",
                    "subtitle": f"{lesson_lbl} • Step-by-Step Trace",
                    "bullets": [
                        s.strip()[:105]
                        for s in re.split(r"(?<=[.!?])\s+", worked)
                        if len(s.strip()) > 10
                    ][:4]
                    or [worked[:105]],
                    "visual_data": {
                        "code_or_formula": tech[:380] if tech else worked[:340],
                        "steps": steps[:4] or ["Input Specification", "Transformation Trace", "Validated Output"],
                    },
                    "narration": f"Consider a worked example illustrating {t_title}. {worked[:320]}",
                    "transition": "fade",
                }
            )

    # Fallback chunking if script lacked structured topics
    if len(scenes) < 4:
        clean_full = _clean_narration(narration_script)
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean_full) if len(s.strip()) > 12]
        for b_idx in range(0, len(sentences), 2):
            if len(scenes) >= 10:
                break
            segment_text = " ".join(sentences[b_idx : b_idx + 2])
            kp = key_points[(b_idx // 2) % len(key_points)] if key_points else f"Core Segment {len(scenes)}"
            scenes.append(
                {
                    "scene_number": len(scenes) + 1,
                    "scene_type": "concept",
                    "visual_type": "flowchart" if len(scenes) % 2 == 0 else "architecture",
                    "title": str(kp)[:70],
                    "subtitle": section_title,
                    "bullets": sentences[b_idx : b_idx + 3],
                    "visual_data": {"steps": ["Input Context", str(kp)[:36], "Verified Insight"]},
                    "narration": segment_text,
                    "transition": "fade",
                }
            )

    # Exam Highlights Scene
    imp_pts = [str(p) for p in (data.get("important_points") or []) if p][:4]
    exam_topics = [str(t) for t in (data.get("exam_important_topics") or []) if t][:4]
    if imp_pts or exam_topics:
        pts_combined = imp_pts or exam_topics
        scenes.append(
            {
                "scene_number": len(scenes) + 1,
                "scene_type": "exam_insights",
                "visual_type": "comparison",
                "title": "High-Yield Exam Insights & Common Pitfalls",
                "subtitle": f"Assessment Focus • {section_title}",
                "bullets": [p[:105] for p in pts_combined[:4]],
                "visual_data": {
                    "left_title": "Key Exam Focus",
                    "right_title": "Verification Checklist",
                    "items": pts_combined[:4],
                },
                "narration": "Before concluding, focus closely on these examination takeaways: "
                + ". ".join(_clean_narration(p) for p in pts_combined[:3]),
                "transition": "fade",
            }
        )

    # Summary Scene
    sum_text = _clean_narration(str(data.get("summary") or "")) or f"That completes {section_title}."
    scenes.append(
        {
            "scene_number": len(scenes) + 1,
            "scene_type": "summary",
            "visual_type": "architecture",
            "title": f"Chapter Summary: {section_title}",
            "subtitle": "Review, Practice Quiz & Next Steps",
            "bullets": [
                s.strip()[:100]
                for s in re.split(r"(?<=[.!?])\s+", sum_text)
                if len(s.strip()) > 12
            ][:3]
            or [f"Mastered {section_title}"],
            "visual_data": {
                "layers": [
                    "1. Reviewed Definitions & Proofs",
                    "2. Traced Worked Scenarios",
                    "3. Ready for Section Assessment",
                ]
            },
            "narration": f"To summarize {section_title}: {sum_text[:340]}. Complete the chapter quiz next to test your mastery.",
            "transition": "fade",
        }
    )

    return scenes


def _draw_wrapped_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: int,
    y: int,
    max_chars: int,
    font,
    fill,
    line_height: int = 28,
    max_lines: int = 4,
) -> int:
    lines = textwrap.wrap(str(text), width=max_chars)[:max_lines]
    curr_y = y
    for ln in lines:
        draw.text((x, curr_y), ln, fill=fill, font=font)
        curr_y += line_height
    return curr_y


def _draw_visual_panel(
    draw: ImageDraw.ImageDraw,
    scene: Dict[str, Any],
    px: int,
    py: int,
    pw: int,
    ph: int,
    font_panel_hdr,
    font_small,
    font_mono,
) -> None:
    """Render structured per-scene visual diagrams/code/formulas inside right slide panel."""
    vtype = scene.get("visual_type", "flowchart")
    vdata = scene.get("visual_data") or {}

    if vtype in ("code", "formula"):
        # Dark slate technical panel
        draw.rounded_rectangle([px, py, px + pw, py + ph], radius=14, fill=(30, 38, 34), outline=(55, 82, 68), width=2)
        hdr = "TECHNICAL CODE / PSEUDOCODE" if vtype == "code" else "FORMAL MODEL & EQUATIONS"
        draw.text((px + 22, py + 18), hdr, fill=(145, 185, 157), font=font_panel_hdr)
        draw.line([(px + 20, py + 48), (px + pw - 20, py + 48)], fill=(58, 74, 65), width=1)

        code_text = str(vdata.get("code_or_formula") or "\n".join(scene.get("bullets") or [])).strip()
        raw_lines = code_text.splitlines()
        wrapped: List[str] = []
        for rl in raw_lines:
            wrapped.extend(textwrap.wrap(rl, width=44) or [""])
        cy = py + 66
        for ln in wrapped[:14]:
            draw.text((px + 22, cy), ln, fill=(238, 244, 239), font=font_mono)
            cy += 24
        return

    # Light sage academic diagram canvas
    draw.rounded_rectangle([px, py, px + pw, py + ph], radius=14, fill=(236, 241, 235), outline=(188, 206, 193), width=2)

    if vtype == "flowchart":
        draw.text((px + 22, py + 18), "CONCEPTUAL PROCESS FLOW", fill=(36, 91, 73), font=font_panel_hdr)
        steps = vdata.get("steps") or scene.get("bullets") or ["Input", "Transform", "Output"]
        steps = [str(s) for s in steps[:4]]
        box_h = 68
        gap = 26
        cy = py + 62
        for idx, st in enumerate(steps):
            box_fill = (36, 91, 73) if idx == 0 else (255, 255, 255)
            txt_fill = (255, 255, 255) if idx == 0 else (32, 36, 33)
            outline_c = (36, 91, 73)
            draw.rounded_rectangle([px + 26, cy, px + pw - 26, cy + box_h], radius=10, fill=box_fill, outline=outline_c, width=2)
            _draw_wrapped_text(draw, f"{idx + 1}. {st}", px + 42, cy + 12, max_chars=36, font=font_small, fill=txt_fill, line_height=22, max_lines=2)
            if idx < len(steps) - 1:
                mid_x = px + pw // 2
                draw.line([(mid_x, cy + box_h + 2), (mid_x, cy + box_h + gap - 4)], fill=(36, 91, 73), width=3)
                draw.polygon(
                    [(mid_x - 6, cy + box_h + gap - 10), (mid_x + 6, cy + box_h + gap - 10), (mid_x, cy + box_h + gap - 1)],
                    fill=(36, 91, 73),
                )
            cy += box_h + gap
        return

    if vtype == "architecture":
        draw.text((px + 22, py + 18), "HIERARCHICAL STRUCTURE", fill=(36, 91, 73), font=font_panel_hdr)
        layers = [str(x) for x in (vdata.get("layers") or scene.get("bullets") or [scene.get("title", "Layer")])[:4]]
        cy = py + 68
        palette = [(36, 91, 73), (52, 114, 92), (216, 121, 74), (255, 255, 255)]
        for idx, layer in enumerate(layers):
            fill_c = palette[idx % len(palette)]
            txt_c = (32, 36, 33) if idx % len(palette) == 3 else (255, 255, 255)
            inset = idx * 10
            draw.rounded_rectangle(
                [px + 24 + inset, cy, px + pw - 24 - inset, cy + 72],
                radius=10,
                fill=fill_c,
                outline=(36, 91, 73),
                width=2,
            )
            _draw_wrapped_text(draw, layer, px + 40 + inset, cy + 16, max_chars=34, font=font_small, fill=txt_c, line_height=22, max_lines=2)
            cy += 88
        return

    # Comparison / Highlights grid
    draw.text((px + 22, py + 18), "KEY COMPARATIVE INSIGHTS", fill=(36, 91, 73), font=font_panel_hdr)
    items = [str(x) for x in (vdata.get("items") or scene.get("bullets") or [])[:4]]
    cy = py + 64
    for idx, item in enumerate(items):
        draw.rounded_rectangle([px + 22, cy, px + pw - 22, cy + 76], radius=10, fill=(255, 255, 255), outline=(210, 220, 212), width=1)
        draw.ellipse([px + 34, cy + 26, px + 50, cy + 42], fill=(216, 121, 74) if idx % 2 else (36, 91, 73))
        _draw_wrapped_text(draw, item, px + 64, cy + 16, max_chars=34, font=font_small, fill=(32, 36, 33), line_height=22, max_lines=2)
        cy += 92


def render_scene_slide(
    scene: Dict[str, Any],
    course_title: str,
    section_title: str,
    scene_idx: int,
    total_scenes: int,
    output_path: str,
    is_summary: bool = False,
    institution_name: str = "Demo University",
) -> str:
    """Render an individual 1280x720 educational slide PNG with university corner branding and diagram."""
    width, height = 1280, 720
    img = Image.new("RGB", (width, height), color=(247, 246, 242))
    draw = ImageDraw.Draw(img)

    font_brand = _load_font(14, bold=True)
    font_tag = _load_font(15, bold=True)
    font_title = _load_font(33, bold=True)
    font_sub = _load_font(19, bold=False)
    font_bullet = _load_font(21, bold=False)
    font_panel_hdr = _load_font(15, bold=True)
    font_small = _load_font(17, bold=False)
    font_mono = _load_font(16, mono=True)
    font_footer = _load_font(15, bold=False)

    accent = (216, 121, 74) if is_summary else (36, 91, 73)
    inst_label = (institution_name or "Demo University").strip()[:34]

    # Top accent bar + Scene progress track
    draw.rectangle([0, 0, width, 10], fill=accent)
    prog_w = int((width * scene_idx) / max(1, total_scenes))
    draw.rectangle([0, 10, prog_w, 14], fill=(216, 121, 74) if not is_summary else (36, 91, 73))

    # Top-left University Branding Overlay Pill (compact, unobtrusive, readable)
    inst_text = inst_label.upper()
    try:
        inst_text_w = int(draw.textlength(inst_text, font=font_brand))
    except Exception:
        inst_text_w = len(inst_text) * 9
    pill_w = max(160, min(390, inst_text_w + 30))
    draw.rounded_rectangle(
        [56, 22, 56 + pill_w, 52],
        radius=8,
        fill=(227, 234, 226),
        outline=accent,
        width=1,
    )
    draw.text((71, 29), inst_text, fill=accent, font=font_brand)

    # Top-right opposite corner: Scene Counter pill + EduAI branding pill
    draw.rounded_rectangle([width - 154, 22, width - 56, 52], radius=8, fill=accent)
    draw.text((width - 130, 29), "EduAI", fill=(255, 255, 255), font=font_brand)

    badge_text = f"SCENE {scene_idx} / {total_scenes}"
    draw.rounded_rectangle([width - 310, 22, width - 166, 52], radius=8, fill=(240, 239, 234), outline=(213, 210, 200), width=1)
    draw.text((width - 294, 29), badge_text, fill=(32, 36, 33), font=font_brand)

    # Course + Section context line below top corner badges
    breadcrumb = f"{course_title[:52]}  •  {section_title[:42]}"
    draw.text((56, 59), breadcrumb, fill=(116, 122, 117), font=font_tag)

    # Title & Subtitle
    title_end_y = _draw_wrapped_text(
        draw,
        scene.get("title") or section_title,
        56,
        84,
        max_chars=38,
        font=font_title,
        fill=(32, 36, 33),
        line_height=39,
        max_lines=2,
    )
    draw.text((56, title_end_y + 4), str(scene.get("subtitle") or section_title)[:75], fill=accent, font=font_sub)

    # Left panel: Educational Explanation & Key Points
    content_top = max(198, title_end_y + 38)
    left_x, left_w = 56, 610
    draw.rounded_rectangle([left_x, content_top, left_x + left_w, height - 86], radius=14, fill=(255, 255, 255), outline=(229, 227, 220), width=1)
    draw.text((left_x + 24, content_top + 18), "LECTURE HIGHLIGHTS", fill=(116, 122, 117), font=font_panel_hdr)

    bullets = [str(b) for b in (scene.get("bullets") or []) if b][:4]
    by = content_top + 54
    for idx, bp in enumerate(bullets):
        if by > height - 135:
            break
        draw.ellipse([left_x + 24, by + 7, left_x + 36, by + 19], fill=accent)
        by = _draw_wrapped_text(
            draw,
            bp,
            left_x + 50,
            by,
            max_chars=46,
            font=font_bullet,
            fill=(38, 43, 40),
            line_height=27,
            max_lines=3,
        )
        by += 16

    # Right panel: Dynamic Conceptual Visual / Diagram / Code / Formula
    right_x = left_x + left_w + 26
    right_w = width - 56 - right_x
    _draw_visual_panel(
        draw,
        scene,
        right_x,
        content_top,
        right_w,
        (height - 86) - content_top,
        font_panel_hdr,
        font_small,
        font_mono,
    )

    # Footer
    draw.line([(56, height - 62), (width - 56, height - 62)], fill=(229, 227, 220), width=1)
    draw.text((56, height - 44), f"{inst_label}  •  EduAI Multi-Scene Lesson  •  {section_title[:48]}", fill=(116, 122, 117), font=font_footer)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.save(output_path, "PNG")
    return output_path


def _format_vtt_time(seconds: float) -> str:
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int(round((seconds - int(seconds)) * 1000))
    if millis >= 1000:
        millis = 999
    return f"{hrs:02d}:{mins:02d}:{secs:02d}.{millis:03d}"


def generate_vtt_from_scene_timings(scene_timings: List[Dict[str, Any]], output_path: str) -> str:
    """Create accurately synchronized WebVTT subtitles aligned to each scene's real audio duration."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    cue_idx = 1
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for sc in scene_timings:
            t_start = float(sc["start_sec"])
            t_end = float(sc["end_sec"])
            dur = max(0.5, t_end - t_start)
            words = str(sc.get("narration") or "").split()
            if not words:
                continue
            words_per_cue = 10
            chunks = [words[i : i + words_per_cue] for i in range(0, len(words), words_per_cue)]
            step = dur / len(chunks)
            for idx, chunk in enumerate(chunks):
                cs = t_start + idx * step
                ce = t_end if idx == len(chunks) - 1 else (cs + step)
                f.write(f"{cue_idx}\n{_format_vtt_time(cs)} --> {_format_vtt_time(ce)}\n{' '.join(chunk)}\n\n")
                cue_idx += 1
    return output_path


def generate_interactive_scene_manifest(
    course_title: str,
    section_title: str,
    narration_script: str,
    key_points: List[str],
    output_prefix: str,
    section_data: Optional[Dict[str, Any]] = None,
    is_summary: bool = False,
    institution_name: str = "Demo University",
) -> List[Dict[str, Any]]:
    """Render slide PNGs + timings for interactive slide+speech player fallback when FFmpeg is absent."""
    scenes = build_video_scenes(
        course_title=course_title,
        section_title=section_title,
        narration_script=narration_script,
        key_points=key_points,
        section_data=section_data,
        is_summary=is_summary,
    )
    slides_dir = os.path.join(settings.MEDIA_DIR, "slides")
    os.makedirs(slides_dir, exist_ok=True)
    total = len(scenes)
    t_cursor = 0.0
    manifest: List[Dict[str, Any]] = []
    for idx, sc in enumerate(scenes, start=1):
        img_name = f"{output_prefix}_s{idx:02d}.png"
        img_path = os.path.join(slides_dir, img_name)
        render_scene_slide(
            sc,
            course_title,
            section_title,
            idx,
            total,
            img_path,
            is_summary=is_summary,
            institution_name=institution_name,
        )
        storage_service.upload_file(img_path, f"media/slides/{img_name}", "image/png")
        est_dur = round(max(4.5, len(str(sc.get("narration", "")).split()) / 2.2), 2)
        manifest.append(
            {
                **sc,
                "slide_url": f"/api/v1/courses/media/{img_name}",
                "start_sec": round(t_cursor, 2),
                "end_sec": round(t_cursor + est_dur, 2),
                "duration_sec": est_dur,
            }
        )
        t_cursor += est_dur
    return manifest


def generate_lesson_video(
    course_title: str,
    section_title: str,
    narration_script: str,
    key_points: list,
    output_filename: str,
    is_summary: bool = False,
    section_data: Optional[Dict[str, Any]] = None,
    institution_name: str = "Demo University",
) -> Dict[str, Any]:
    """Full multi-scene video synthesis pipeline: scenes -> slides -> per-scene TTS/timing -> FFmpeg MP4 + VTT + validation."""
    safe_out_name = os.path.basename(output_filename)
    final_video_path = os.path.join(settings.MEDIA_DIR, safe_out_name)
    vtt_filename = safe_out_name.rsplit(".", 1)[0] + ".vtt"
    vtt_path = os.path.join(settings.MEDIA_DIR, vtt_filename)
    os.makedirs(settings.MEDIA_DIR, exist_ok=True)

    prefix = safe_out_name.rsplit(".", 1)[0]
    slides_dir = os.path.join(settings.MEDIA_DIR, "slides")
    os.makedirs(slides_dir, exist_ok=True)

    scenes = build_video_scenes(
        course_title=course_title,
        section_title=section_title,
        narration_script=narration_script,
        key_points=key_points or [],
        section_data=section_data,
        is_summary=is_summary,
    )

    total_scenes = len(scenes)
    audio_mode = "tts"
    scene_manifest: List[Dict[str, Any]] = []

    if not is_ffmpeg_available():
        manifest = generate_interactive_scene_manifest(
            course_title,
            section_title,
            narration_script,
            key_points or [],
            prefix,
            section_data,
            is_summary,
            institution_name=institution_name,
        )
        total_dur = round(sum(s["duration_sec"] for s in manifest), 2)
        generate_vtt_from_scene_timings(manifest, vtt_path)
        storage_service.upload_file(vtt_path, f"media/{vtt_filename}", "text/vtt")
        return {
            "video_path": None,
            "vtt_path": vtt_path,
            "duration_sec": total_dur,
            "scene_count": len(manifest),
            "scenes": manifest,
            "audio_mode": "browser_speech_synthesis",
            "mode": "interactive_fallback",
            "institution_name": institution_name or "Demo University",
        }

    with tempfile.TemporaryDirectory(prefix="eduai_vid_") as tmpdir:
        segment_paths: List[str] = []
        t_cursor = 0.0

        # Render all scene slides and synthesize per-scene TTS audio concurrently for 5x+ faster pipeline
        prepared_scenes: List[Dict[str, Any]] = []
        for idx, sc in enumerate(scenes, start=1):
            slide_name = f"{prefix}_s{idx:02d}.png"
            slide_public_path = os.path.join(slides_dir, slide_name)
            render_scene_slide(
                sc,
                course_title,
                section_title,
                idx,
                total_scenes,
                slide_public_path,
                is_summary=is_summary,
                institution_name=institution_name,
            )
            audio_path = os.path.join(tmpdir, f"scene_{idx:02d}.mp3")
            narr = _clean_narration(str(sc.get("narration") or sc.get("title") or section_title))
            prepared_scenes.append(
                {
                    "idx": idx,
                    "sc": sc,
                    "slide_name": slide_name,
                    "slide_public_path": slide_public_path,
                    "audio_path": audio_path,
                    "narr": narr,
                }
            )

        is_low_mem = bool(os.getenv("RENDER") or os.getenv("LOW_MEMORY_MODE"))
        gtts_failures: List[int] = []
        gtts_lock = threading.Lock()
        t_vid_start = time.perf_counter()

        def _synth_scene_audio(item: Dict[str, Any]) -> tuple[float, str]:
            idx = item["idx"]
            narr = item["narr"] or f"Slide {idx}"
            audio_path = item["audio_path"]
            espeak_bin = shutil.which("espeak-ng") or shutil.which("espeak")
            with gtts_lock:
                over_budget = is_low_mem and bool(espeak_bin) and (time.perf_counter() - t_vid_start) > 15.0
                skip_gtts = len(gtts_failures) >= 2 or over_budget
            if not skip_gtts:
                try:
                    tts_limit = 420 if is_low_mem else 950
                    tts = gTTS(text=narr[:tts_limit], lang="en", slow=False, lang_check=False, timeout=4 if is_low_mem else 10)
                    tts.save(audio_path)
                    dur = _probe_duration(audio_path)
                    if dur > 0.4:
                        return dur, "tts"
                except Exception as tts_err:
                    with gtts_lock:
                        gtts_failures.append(idx)
                    logger.warning("gTTS scene %d fallback triggered: %s", idx, tts_err)

            # Deterministic local spoken TTS fallback (macOS 'say' or Linux 'espeak-ng') before silent audio
            say_bin = shutil.which("say")
            if say_bin:
                aiff_path = os.path.join(tmpdir, f"scene_{idx:02d}.aiff")
                try:
                    subprocess.run(
                        [say_bin, "-o", aiff_path, narr[:950]],
                        capture_output=True,
                        check=True,
                        timeout=25,
                    )
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", aiff_path, "-q:a", "5", "-acodec", "libmp3lame", audio_path],
                        capture_output=True,
                        check=True,
                        timeout=25,
                    )
                    dur = _probe_duration(audio_path)
                    if dur > 0.4:
                        return dur, "local_tts_fallback"
                except Exception as local_err:
                    logger.warning("Local say TTS scene %d fallback failed: %s", idx, local_err)
            elif espeak_bin:
                wav_path = os.path.join(tmpdir, f"scene_{idx:02d}.wav")
                try:
                    subprocess.run(
                        [espeak_bin, "-s", "155", "-w", wav_path, narr[:950]],
                        capture_output=True,
                        check=True,
                        timeout=15,
                    )
                    subprocess.run(
                        ["ffmpeg", "-y", "-i", wav_path, "-q:a", "5", "-acodec", "libmp3lame", audio_path],
                        capture_output=True,
                        check=True,
                        timeout=20,
                    )
                    dur = _probe_duration(audio_path)
                    if dur > 0.4:
                        return dur, "local_tts_fallback"
                except Exception as local_err:
                    logger.warning("Local espeak TTS scene %d fallback failed: %s", idx, local_err)

            est_dur = max(4.0, len(narr.split()) / 2.2)
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "anullsrc=r=24000:cl=mono",
                    "-t",
                    f"{est_dur:.2f}",
                    "-q:a",
                    "5",
                    "-acodec",
                    "libmp3lame",
                    audio_path,
                ],
                capture_output=True,
                check=True,
            )
            return est_dur, "silent_fallback"

        tts_workers = min(8, max(1, len(prepared_scenes))) if is_low_mem else 4
        with ThreadPoolExecutor(max_workers=tts_workers) as pool:
            audio_results = list(pool.map(_synth_scene_audio, prepared_scenes))

        def _encode_segment(args):
            item, dur_sec = args
            idx = item["idx"]
            sc = item["sc"]
            slide_name = item["slide_name"]
            slide_public_path = item["slide_public_path"]
            audio_path = item["audio_path"]

            seg_duration = max(3.5, round(dur_sec + 0.35, 2))
            seg_path = os.path.join(tmpdir, f"seg_{idx:02d}.mp4")

            if is_low_mem:
                vf_filter = "scale=854:480,format=yuv420p"
                fps_val = "1"
                threads_val = "1"
                audio_rate = "22050"
                audio_ch = "1"
                audio_bitrate = "64k"
                extra_x264 = ["-g", "2", "-x264-params", "rc-lookahead=2:ref=1:bframes=0"]
            else:
                fade_out_start = max(0.2, seg_duration - 0.35)
                vf_filter = f"scale=1280:720,format=yuv420p,fade=t=in:st=0:d=0.3,fade=t=out:st={fade_out_start:.2f}:d=0.3"
                fps_val = "12"
                threads_val = "2"
                audio_rate = "44100"
                audio_ch = "2"
                audio_bitrate = "128k"
                extra_x264 = []

            seg_cmd = [
                "ffmpeg",
                "-y",
                "-threads",
                threads_val,
                "-framerate",
                fps_val,
                "-loop",
                "1",
                "-i",
                slide_public_path,
                "-i",
                audio_path,
                "-t",
                f"{seg_duration:.2f}",
                "-vf",
                vf_filter,
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-tune",
                "stillimage",
                "-crf",
                "28",
                *extra_x264,
                "-r",
                fps_val,
                "-c:a",
                "aac",
                "-ar",
                audio_rate,
                "-ac",
                audio_ch,
                "-b:a",
                audio_bitrate,
                "-shortest",
                seg_path,
            ]
            proc = subprocess.run(seg_cmd, capture_output=True, text=True, timeout=90)
            if proc.returncode != 0:
                raise RuntimeError(f"FFmpeg segment {idx} error: {proc.stderr[-300:]}")
            return seg_path, seg_duration, sc, slide_name

        for _, scene_audio_mode in audio_results:
            if scene_audio_mode == "silent_fallback":
                audio_mode = "silent_fallback"
            elif scene_audio_mode == "local_tts_fallback" and audio_mode == "tts":
                audio_mode = "local_tts_fallback"

        def _run_enc_pool():
            enc_workers = 1 if is_low_mem else 4
            with ThreadPoolExecutor(max_workers=enc_workers) as enc_pool:
                return list(
                    enc_pool.map(
                        _encode_segment,
                        [(item, dur) for item, (dur, _) in zip(prepared_scenes, audio_results)],
                    )
                )

        if is_low_mem:
            with _CLOUD_ENCODE_LOCK:
                encoded = _run_enc_pool()
        else:
            encoded = _run_enc_pool()
        gc.collect()
        logger.info(
            "Encoded %s (%d scenes, mode=%s) in %.2fs",
            safe_out_name,
            len(encoded),
            audio_mode,
            time.perf_counter() - t_vid_start,
        )

        for seg_path, seg_duration, sc, slide_name in encoded:
            segment_paths.append(seg_path)
            scene_manifest.append(
                {
                    **sc,
                    "slide_url": f"/api/v1/courses/media/{slide_name}",
                    "start_sec": round(t_cursor, 2),
                    "end_sec": round(t_cursor + seg_duration, 2),
                    "duration_sec": seg_duration,
                }
            )
            t_cursor += seg_duration

        concat_list_path = os.path.join(tmpdir, "concat.txt")
        with open(concat_list_path, "w", encoding="utf-8") as cf:
            for sp in segment_paths:
                cf.write(f"file '{sp}'\n")

        concat_cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_list_path,
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            final_video_path,
        ]
        c_proc = subprocess.run(concat_cmd, capture_output=True, text=True)
        if c_proc.returncode != 0:
            raise RuntimeError(f"FFmpeg concat failed: {c_proc.stderr[-300:]}")

    validation = validate_video_file(final_video_path)
    generate_vtt_from_scene_timings(scene_manifest, vtt_path)

    # Persist generated MP4, VTT subtitles, and slide assets to S3 object storage when configured
    if storage_service.is_configured():
        storage_service.upload_file(final_video_path, f"media/{safe_out_name}", "video/mp4")
        storage_service.upload_file(vtt_path, f"media/{vtt_filename}", "text/vtt")
        slide_uploads = [
            (os.path.join(slides_dir, os.path.basename(sc_item.get("slide_url") or "")), os.path.basename(sc_item.get("slide_url") or ""))
            for sc_item in scene_manifest
            if sc_item.get("slide_url")
        ]
        with ThreadPoolExecutor(max_workers=4) as up_pool:
            list(
                up_pool.map(
                    lambda pair: storage_service.upload_file(pair[0], f"media/slides/{pair[1]}", "image/png"),
                    [(p, n) for p, n in slide_uploads if n],
                )
            )

    return {
        "video_path": final_video_path,
        "vtt_path": vtt_path,
        "duration_sec": validation["duration_sec"],
        "scene_count": len(scene_manifest),
        "scenes": scene_manifest,
        "audio_mode": audio_mode,
        "mode": "mp4_multi_scene",
        "size_bytes": validation["size_bytes"],
        "institution_name": institution_name or "Demo University",
    }
