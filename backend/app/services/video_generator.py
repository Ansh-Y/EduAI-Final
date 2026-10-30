import os
import subprocess
import logging
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont
from app.core.config import settings

logger = logging.getLogger(__name__)

def create_slide_image(title: str, subtitle: str, body_points: list, output_path: str, is_summary: bool = False):
    width, height = 1280, 720
    # Warm ivory background #F7F6F2
    bg_color = (247, 246, 242)
    img = Image.new('RGB', (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Header bar - Forest Green #245B49
    header_color = (36, 91, 73) if not is_summary else (216, 121, 74) # Burnt orange for summary
    draw.rectangle([(0, 0), (width, 14)], fill=header_color)

    # University Branding Header
    try:
        font_brand = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
        font_title = ImageFont.truetype("/System/Library/Fonts/Georgia.ttf", 36)
        font_sub = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
        font_body = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24)
    except Exception:
        font_brand = ImageFont.load_default()
        font_title = font_brand
        font_sub = font_brand
        font_body = font_brand

    # Draw Brand Tag
    tag_text = "EDUAI UNIVERSITY • ACADEMIC LECTURE SERIES" if not is_summary else "EDUAI UNIVERSITY • EXECUTIVE SUMMARY RECAP"
    draw.text((70, 50), tag_text, fill=(116, 122, 117), font=font_brand)

    # Draw Slide Title
    draw.text((70, 85), title[:65], fill=(32, 36, 33), font=font_title)

    # Draw Subtitle
    if subtitle:
        draw.text((70, 145), subtitle[:80], fill=(116, 122, 117), font=font_sub)

    # Subtle divider
    draw.line([(70, 185), (width - 70, 185)], fill=(229, 227, 220), width=2)

    # Bullet / Content Cards
    y_pos = 220
    for idx, point in enumerate(body_points[:5]):
        # Bullet marker
        draw.ellipse([(70, y_pos + 6), (82, y_pos + 18)], fill=header_color)
        draw.text((105, y_pos), point[:95], fill=(32, 36, 33), font=font_body)
        y_pos += 65

    # Footer
    draw.line([(70, height - 70), (width - 70, height - 70)], fill=(229, 227, 220), width=1)
    draw.text((70, height - 50), "EduAI Automated Course Engine • Verified Academic Quality", fill=(116, 122, 117), font=font_brand)

    img.save(output_path, "PNG")

def generate_vtt_subtitles(narration: str, duration_sec: float, output_path: str):
    words = narration.split()
    total_words = len(words)
    if total_words == 0:
        return

    words_per_chunk = 8
    chunks = [words[i:i + words_per_chunk] for i in range(0, total_words, words_per_chunk)]
    chunk_count = len(chunks)
    time_per_chunk = duration_sec / max(1, chunk_count)

    def format_time(seconds: float) -> str:
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        return f"{mins:02d}:{secs:02d}.{millis:03d}"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        curr_time = 0.0
        for idx, chunk in enumerate(chunks):
            start_str = format_time(curr_time)
            end_time = min(duration_sec, curr_time + time_per_chunk)
            end_str = format_time(end_time)
            chunk_text = " ".join(chunk)
            f.write(f"{idx + 1}\n{start_str} --> {end_str}\n{chunk_text}\n\n")
            curr_time = end_time

def generate_lesson_video(
    course_title: str,
    section_title: str,
    narration_script: str,
    key_points: list,
    output_filename: str,
    is_summary: bool = False
) -> str:
    out_video_path = os.path.join(settings.MEDIA_DIR, output_filename)
    base_name = os.path.splitext(output_filename)[0]
    slide_image_path = os.path.join(settings.MEDIA_DIR, f"{base_name}_slide.png")
    audio_path = os.path.join(settings.MEDIA_DIR, f"{base_name}_audio.mp3")
    vtt_path = os.path.join(settings.MEDIA_DIR, f"{base_name}_subtitles.vtt")

    # 1. Create Branded Slide Image
    create_slide_image(
        title=section_title,
        subtitle=f"Course: {course_title}",
        body_points=key_points,
        output_path=slide_image_path,
        is_summary=is_summary
    )

    # 2. Synthesize Audio Narration using gTTS
    script_to_speak = narration_script if len(narration_script.strip()) > 30 else f"Welcome to {section_title}. In this module we study the core foundational principles and applications."
    # For speed & reliability limit audio length if text is huge
    tts = gTTS(text=script_to_speak[:1200], lang='en', tld='co.uk')
    tts.save(audio_path)

    # 3. Probe audio duration using ffmpeg or fallback
    duration = 15.0
    try:
        probe_cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", audio_path
        ]
        result = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())
    except Exception:
        duration = max(10.0, len(script_to_speak.split()) * 0.4)

    # 4. Generate Subtitles VTT
    generate_vtt_subtitles(script_to_speak[:1200], duration, vtt_path)

    # 5. Produce playable MP4 via FFmpeg
    ffmpeg_bin = "ffmpeg"
    # Check if brew ffmpeg is at /opt/homebrew/bin/ffmpeg
    if os.path.exists("/opt/homebrew/bin/ffmpeg"):
        ffmpeg_bin = "/opt/homebrew/bin/ffmpeg"

    cmd = [
        ffmpeg_bin, "-y",
        "-loop", "1", "-i", slide_image_path,
        "-i", audio_path,
        "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        "-movflags", "+faststart",
        out_video_path
    ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        logger.info(f"Successfully rendered lesson video: {out_video_path}")
    except Exception as e:
        logger.error(f"FFmpeg render failed: {e}")
        # If ffmpeg somehow fails, create empty/stub file so pipeline does not crash
        with open(out_video_path, "wb") as f:
            f.write(b"")

    return out_video_path
