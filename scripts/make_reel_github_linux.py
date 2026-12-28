import json
import os
import numpy as np
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import VideoClip, AudioFileClip

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "fonts"
ASSETS = ROOT / "assets"
OUTPUT = ROOT / "output"

INPUT_QUOTE = OUTPUT / "today_quote.json"
OUT_VIDEO = OUTPUT / "reel.mp4"

BG_IMAGE = ASSETS / "bg_krishna_arjuna.png"
MUSIC_DIR = ASSETS / "music"

W, H = 1080, 1920
DURATION = 12
FPS = 30


def load_quote():
    return json.loads(INPUT_QUOTE.read_text(encoding="utf-8"))


def font(path: Path, size: int):
    if not path.exists():
        raise FileNotFoundError(f"Font not found: {path}")
    return ImageFont.truetype(str(path), size)

# --- Text rendering utilities ---
def clamp(x, a=0, b=1):
    return max(a, min(b, x))

# Easing function for smoother fade effects
def ease_out(t):
    return 1 - (1 - t) * (1 - t)

# Calculate alpha value for fade-in effect based on time 't' and start time, with a default duration of 0.8 seconds for the fade
def fade_alpha(t, start, duration=0.8):
    x = (t - start) / duration
    return ease_out(clamp(x))

# Wrap text into lines that fit within max_width
def wrap_lines(draw, text, font_obj, max_width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        bbox = draw.textbbox((0, 0), test, font=font_obj)
        if bbox[2] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ✅ Gold text (best for blue AMOLED background)
def draw_text_glow(draw, x, y, text, font_obj, alpha=255):
    shadow_alpha = int(alpha * 0.40)
    draw.text((x + 2, y + 3), text, font=font_obj, fill=(0, 0, 0, shadow_alpha))

    glow_alpha = int(alpha * 0.15)
    for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        draw.text((x + ox, y + oy), text, font=font_obj, fill=(255, 225, 150, glow_alpha))

    draw.text((x, y), text, font=font_obj, fill=(255, 215, 120, alpha))

def _composite_text(bg, render, alpha):
    """Render text on its own layer and alpha-composite it.

    Drawing RGBA text directly with ImageDraw does not blend: the
    alpha is written, not composited, so fade-ins never actually
    faded (all text was visible from frame 1). Compositing a layer
    makes the fade timings real.
    """
    if alpha <= 0:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    render(ImageDraw.Draw(layer, "RGBA"))
    if alpha < 1:
        layer.putalpha(layer.getchannel("A").point(lambda a: int(a * alpha)))
    bg.alpha_composite(layer)


def block_height(text, font_obj, max_width=940, line_spacing=26):
    draw = ImageDraw.Draw(Image.new("RGBA", (W, H)))
    lines = wrap_lines(draw, text, font_obj, max_width=max_width)
    heights = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font_obj)
        heights.append(bbox[3] - bbox[1])
    return sum(heights) + line_spacing * max(0, len(lines) - 1)


# center text block with dynamic line count
def draw_centered_block(bg, text, font_obj, center_y, alpha, max_width=940, line_spacing=18):
    def render(draw):
        lines = wrap_lines(draw, text, font_obj, max_width=max_width)
        heights, widths = [], []
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font_obj)
            widths.append(bbox[2] - bbox[0])
            heights.append(bbox[3] - bbox[1])
        total_h = sum(heights) + line_spacing * (len(lines) - 1)
        y = int(center_y - total_h / 2)
        for i, line in enumerate(lines):
            x = (W - widths[i]) // 2
            draw_text_glow(draw, x, y, line, font_obj, alpha=255)
            y += heights[i] + line_spacing
    _composite_text(bg, render, alpha)


# stack text dynamically from top
def draw_block_from_top(bg, text, font_obj, start_y, alpha,
                        max_width=940, line_spacing=26):
    def render(draw):
        lines = wrap_lines(draw, text, font_obj, max_width=max_width)
        y = start_y
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font_obj)
            x = (W - (bbox[2] - bbox[0])) // 2
            draw_text_glow(draw, x, y, line, font_obj, alpha=255)
            y += (bbox[3] - bbox[1]) + line_spacing
    _composite_text(bg, render, alpha)
    return start_y + block_height(text, font_obj, max_width, line_spacing)


# Load and resize background image to fit the video dimensions, cropping if necessary
def load_background():
    if not BG_IMAGE.exists():
        raise FileNotFoundError(f"Background image not found: {BG_IMAGE}")

    img = Image.open(BG_IMAGE).convert("RGB")

    img_ratio = img.width / img.height
    target_ratio = W / H
    # If image is wider than target, fit height and crop width; else fit width and crop height
    if img_ratio > target_ratio:
        new_h = H
        new_w = int(H * img_ratio)
    else:
        new_w = W
        new_h = int(W / img_ratio)
    # Use LANCZOS resampling for high-quality resizing
    img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    left = (new_w - W) // 2
    top = (new_h - H) // 2
    img = img.crop((left, top, left + W, top + H))

    return img

# Pick a random music file from the preferred list or all available MP3 files
def pick_music_file(seed: str = ""):
    rng = random.Random(seed) if seed else random
    preferred = []
    # Check for specifically named music files (Music1.mp3 to Music10.mp3) and prefer them if they exist
    for i in range(1, 11):
        f = MUSIC_DIR / f"Music{i}.mp3"
        if f.exists():
            preferred.append(f)
    # If preferred files are found, choose randomly among them; otherwise, pick from all MP3s in the directory
    if preferred:
        return rng.choice(preferred)

    mp3s = list(MUSIC_DIR.glob("*.mp3"))
    if not mp3s:
        raise FileNotFoundError("No mp3 files found")
    return rng.choice(mp3s)

# Build the audio clip, ensuring it matches the video duration and has fade in/out
def build_audio(seed: str = ""):
    music_path = pick_music_file(seed)
    audio = AudioFileClip(str(music_path))

    if audio.duration >= DURATION:
        audio = audio.subclip(0, DURATION)
    else:
        audio = audio.audio_loop(duration=DURATION)

    audio = audio.audio_fadein(1).audio_fadeout(1)
    audio = audio.volumex(0.12)
    return audio


def main():
    quote = load_quote()

    f_title = font(FONTS / "NotoSans-Regular.ttf", 62)
    f_om = font(FONTS / "NotoSansDevanagari-Regular.ttf", 82)
    f_footer = font(FONTS / "NotoSans-Regular.ttf", 34)

    # Auto-fit: long quotes used to overflow the bottom of the frame
    # and collide with the footer. Shrink the three text blocks
    # (and gaps) until they fit between the topic and the footer.
    TEXT_TOP, TEXT_BOTTOM = 470, 1580
    for scale in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58):
        f_sanskrit = font(FONTS / "NotoSansDevanagari-Regular.ttf", int(82 * scale))
        f_eng = font(FONTS / "NotoSans-Regular.ttf", int(55 * scale))
        f_hin = font(FONTS / "NotoSansDevanagari-Regular.ttf", int(60 * scale))
        line_spacing = max(12, int(26 * scale))
        gap1, gap2 = int(80 * scale), int(110 * scale)
        total = (
            block_height(quote["sanskrit"], f_sanskrit, line_spacing=line_spacing)
            + gap1
            + block_height(quote["english"], f_eng, line_spacing=line_spacing)
            + gap2
            + block_height(quote["hindi"], f_hin, line_spacing=line_spacing)
        )
        if TEXT_TOP + total <= TEXT_BOTTOM:
            break
    print(f"Text scale: {scale}, block height: {total}px")

    bg_base = load_background()

    # This function generates each video frame based on the current time 't', 
    #applying fade-in effects to different text elements according to the specified timings
    def make_frame(t):
        bg = bg_base.copy().convert("RGBA")
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 85))
        bg = Image.alpha_composite(bg, overlay)

        # Hook first: title/topic/Sanskrit are visible from frame 1
        # (also makes a good cover frame); the rest lands by ~3s so
        # viewers can actually read before the 12s loop ends.
        a_title = fade_alpha(t, -0.6)
        a_san = fade_alpha(t, -0.3)
        a_en = fade_alpha(t, 1.0)
        a_hi = fade_alpha(t, 2.0)
        a_footer = fade_alpha(t, 2.8)

        # OM + Topic (unchanged)
        draw_centered_block(bg, "|| ॐ ||", f_om, 165, a_title, 400, 0)
        draw_centered_block(bg, quote["topic"], f_title, 270, a_title, 900, 10)

        # Dynamic flow, auto-fitted above so it cannot overflow
        y = TEXT_TOP
        y = draw_block_from_top(bg, quote["sanskrit"], f_sanskrit, y, a_san,
                                line_spacing=line_spacing)
        y += gap1
        y = draw_block_from_top(bg, quote["english"], f_eng, y, a_en,
                                line_spacing=line_spacing)
        y += gap2
        draw_block_from_top(bg, quote["hindi"], f_hin, y, a_hi,
                            line_spacing=line_spacing)
        # footer
        footer = f"Bhagavad Gita {quote['reference']}"
        draw_centered_block(bg, footer, f_footer, 1660, a_footer, 1000, 10)

        # Thin gold progress bar: gives the static tail some motion
        # and signals the loop point.
        progress = clamp(t / DURATION)
        ImageDraw.Draw(bg, "RGBA").rectangle(
            [0, H - 14, int(W * progress), H], fill=(255, 215, 120, 220)
        )

        return np.array(bg.convert("RGB"))
    
    # RENDER_PREVIEW=1: save frame 0s/3s stills and exit (fast check
    # of layout/fades without rendering the full video).
    if os.getenv("RENDER_PREVIEW") == "1":
        OUTPUT.mkdir(exist_ok=True)
        for t in (0, 3):
            Image.fromarray(make_frame(t)).save(OUTPUT / f"preview_{t}s.jpg")
        print("✅ Preview frames saved to output/preview_0s.jpg, output/preview_3s.jpg")
        return

    # Create the video clip using the make_frame function and set the audio, 
    #then write the final video file with specified encoding and bitrate for good quality while keeping file size reasonable
    clip = VideoClip(make_frame, duration=DURATION)
    clip = clip.set_audio(build_audio(f"{quote.get('for_date') or quote.get('date', '')}:{quote.get('reference', '')}"))

    OUTPUT.mkdir(exist_ok=True)
    clip.write_videofile(
        str(OUT_VIDEO),
        fps=FPS,
        codec="libx264",
        audio_codec="aac",
        bitrate="6M",
        preset="medium",
        threads=2
    )

    print("✅ Linux reel generated successfully")


if __name__ == "__main__":
    main()
