"""Render an original animated storyboard to a vertical H.264 MP4."""
import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont

W, H, FPS = 540, 960, 24
TINTS = {"orbit": ("#0F1229", "#BAA5FF"), "rain": ("#10252D", "#78CBC0"),
         "dawn": ("#381421", "#FFC080")}


def load(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not 1 <= len(data) <= 30:
        raise ValueError("Expected a list of 1–30 scenes")
    for shot in data:
        if not isinstance(shot, dict) or shot.get("style") not in TINTS:
            raise ValueError("Each scene needs style orbit, rain or dawn")
        duration = shot.get("seconds")
        if type(duration) not in (int, float) or not math.isfinite(duration) or not 1 <= duration <= 20:
            raise ValueError("Each scene must last 1–20 seconds")
        for field in ("title", "caption"):
            value = shot.get(field)
            if not isinstance(value, str) or not value.strip() or len(value) > 120 or "\n" in value:
                raise ValueError(f"{field}: use one non-empty line, up to 120 characters")
    return data


def gradient(top, bottom):
    canvas = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(canvas)
    for y in range(H):
        ratio = (y / H) ** 1.8 * .13
        d.line((0, y, W, y), tuple(round(a + (b - a) * ratio) for a, b in zip(top, bottom)))
    return canvas


def font(size, path):
    if path:
        return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def centered(draw, y, text, max_size, font_path, color):
    f = font(max_size, font_path)
    while f.getlength(text) > W - 84 and max_size > 12:
        max_size -= 1
        f = font(max_size, font_path)
    if f.getlength(text) > W - 84:
        raise ValueError("Text is too wide. Shorten it before rendering.")
    draw.text((W // 2, y), text, font=f, fill=color, anchor="mm")


def graphics(canvas, style, accent, phase):
    d = ImageDraw.Draw(canvas)
    cx, cy = W // 2, 394
    if style == "orbit":
        for j, radius in enumerate((83, 123, 163, 202)):
            color = tuple(int(k * (.35 + j * .09)) for k in accent)
            d.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), outline=color)
            angle = phase * math.tau * (j + 1) / 2 + j * 1.1
            x, y = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
            d.ellipse((x-5, y-5, x+5, y+5), fill=accent)
        d.ellipse((cx-28, cy-28, cx+28, cy+28), fill=accent)
    elif style == "rain":
        for j in range(40):
            x = 46 + ((j * 109) % 448)
            y = 170 + ((phase * 520 + j * 77) % 396)
            color = tuple(int(k * (.43 + (j % 5) / 12)) for k in accent)
            d.line((x+13, y-23, x, y), fill=color, width=1 + j % 2)
        for j in range(6):
            r = 22 + ((j / 6 + phase) % 1) * 152
            color = tuple(int(k * (.58 - r/550)) for k in accent)
            d.ellipse((cx-r, 553-r/5, cx+r, 553+r/5), outline=color)
    else:
        sun_y = 475 - 155 * phase
        d.ellipse((cx-84, sun_y-84, cx+84, sun_y+84), fill=accent)
        for j in range(3):
            pts = [(x, 480 + j*45 + 29*math.sin(x/75 + j + phase*.6)) for x in range(0, W+1, 9)]
            d.polygon(pts + [(W, 680), (0, 680)], fill=("#583040", "#462238", "#321A2E")[j])
        d.line((45, 633, W-45, 633), fill="#9E6271")


def render(shots, destination, font_path=None):
    if not shutil.which("ffmpeg"):
        raise ValueError("Install ffmpeg and put it on PATH")
    if destination.suffix.lower() != ".mp4":
        raise ValueError("Output must end in .mp4")
    # Use a new temporary pathname so an existing user file is never overwritten.
    import tempfile
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        temporary = Path(scratch) / "render.mp4"
        with subprocess.Popen(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                               "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
                               "-threads", "2", "-movflags", "+faststart", str(temporary)],
                              stdin=subprocess.PIPE) as encoder:
            for index, shot in enumerate(shots, 1):
                style = shot["style"]
                top, accent = map(ImageColor.getrgb, TINTS[style])
                background = gradient(top, accent)
                overlay = Image.new("RGBA", (W, H))
                draw = ImageDraw.Draw(overlay)
                draw.line((44, 105, W-44, 105), fill=accent + (140,))
                centered(draw, 75, f"SCENE {index:02} / {len(shots):02}", 16, font_path, accent)
                centered(draw, 748, shot["title"], 53, font_path, "#FFF5E8")
                centered(draw, 806, shot["caption"], 22, font_path, "#E0D5CD")
                count = round(FPS * shot["seconds"])
                for i in range(count):
                    frame = background.copy()
                    graphics(frame, style, accent, i / max(1, count - 1))
                    frame.paste(overlay, (0, 0), overlay)
                    ImageDraw.Draw(frame).rectangle((44, 878, 44 + (W - 88)*i/(count-1), 881), fill=accent)
                    encoder.stdin.write(frame.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise ValueError("ffmpeg exited without a usable video")
        temporary.replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("storyboard", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", help="Optional local font path; use a CJK font for Chinese")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new filename")
    try:
        render(load(args.storyboard), args.output, args.font)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
