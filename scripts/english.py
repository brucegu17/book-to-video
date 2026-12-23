"""Finish a timed, caption-free board with measured English narration."""
import argparse
import json
import re
import subprocess as sp
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FPS = 30
SIZE = (1920, 1080)
DEFAULT_FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def probe(path):
    return json.loads(sp.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", path
    ]))["streams"]


def stamp(frame):
    seconds, ms = divmod(round(frame * 1000 / FPS), 1000)
    return f"{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02},{ms:03}"


def normalized(text):
    return "".join(c for c in text.lower() if c.isalnum())


def plan(data, frames, font):
    cues = []
    spoken = []
    for i, row in enumerate(data["cues"], 1):
        match = re.fullmatch(r"([^\[\]\n]*)\[([^\[\]\n]+)\]([^\[\]\n]*)", row["text"])
        require(match, f"Cue {i}: use one [keyword]")
        left, key, right = match.groups()
        text = left + key + right
        # Expand only reviewed spellings of complete numeric tokens.
        spoken.append(re.sub(r"(?<!\w)[0-9]+(?!\w)",
                             lambda m: data.get("numbers", {}).get(m[0], m[0]), text))
        require(normalized(key) and key == key.strip(), f"Cue {i}: empty keyword")
        require(not re.search(r"[\u3400-\u9fff]", text), f"Cue {i}: untranslated text")
        require(font.getlength(text) <= 1800, f"Cue {i}: split at a phrase boundary")
        start, mark, end = (round(row[k] * FPS) for k in ("start", "mark", "end"))
        require(0 <= start <= mark <= end - 5 and end <= frames, f"Cue {i}: check timing")
        require(23 <= end - start <= 108, f"Cue {i}: check reading time")
        require(not cues or start >= cues[-1][2], f"Cue {i}: overlap")
        cues.append((start, mark, end, text, left, key))
    require(cues and normalized(data["narration"]) == normalized(" ".join(spoken)),
            "Check narration against captions, including numbers and names")
    return cues


def subtitle(draw, cue, frame, font, green_from):
    _, mark, _, text, left, key = cue
    x = (1920 - font.getlength(text)) / 2
    active = frame >= mark
    for idx, part in enumerate((left, key, text[len(left)+len(key):])):
        width = font.getlength(part)
        color, y = "#133441", 965
        if idx == 1 and active:
            progress = 1 - (1 - min(1, (frame-mark+1)/8))**3
            draw.line((x, 1004, x + width*progress, 1004), "#FFDF72", 16)
            color = "#14745B" if mark >= green_from else "#255BB3"
            y -= 5 * progress
        draw.text((x, y), part, color, font, anchor="lm")
        x += width


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("board", "audio", "plan", "out"):
        cli.add_argument("--"+name, type=Path, required=True)
    cli.add_argument("--font", default=DEFAULT_FONT)
    cli.add_argument("--max-seconds", type=float)
    cli.add_argument("--check-only", action="store_true")
    args = cli.parse_args()
    video = next(s for s in probe(args.board) if s["codec_type"] == "video")
    audio = next(s for s in probe(args.audio) if s["codec_type"] == "audio")
    frames = int(video["nb_frames"])
    require((video["width"], video["height"]) == SIZE and video["avg_frame_rate"] == "30/1"
            and video["r_frame_rate"] == "30/1", "Use a 1080p 30 fps CFR board")
    duration = frames / FPS
    require(abs(float(audio["duration"]) - duration) <= 1/FPS, "Align audio and board before export")
    require(args.max_seconds is None or duration <= args.max_seconds, "Over target duration")
    data = json.loads(args.plan.read_text(encoding="utf-8"))
    font = ImageFont.truetype(args.font, 62)
    cues = plan(data, frames, font)
    print(f"{frames} frames, {duration:.3f}s, {len(cues)} cues")
    if args.check_only:
        return
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    srt = "\n\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}"
                       for i, (a, _, b, text, *_) in enumerate(cues, 1))
    (out/"English.srt").write_text(srt+"\n", encoding="utf-8")
    (out/"Narration.txt").write_text(data["narration"]+"\n", encoding="utf-8")
    ff = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n"]
    mux = ["-i", args.audio, "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac",
           "-ar", "48000", "-b:a", "192k", "-movflags", "+faststart"]
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p"]
    clean = ["-c:v", "copy"] if (video["codec_name"], video["pix_fmt"]) == ("h264", "yuv420p") else enc
    sp.run(ff + ["-i", args.board] + mux + clean + [out/"Clean.mp4"], check=True)
    raw = ["-f", "rawvideo", "-pix_fmt", "rgb24"]
    read = ff + ["-i", args.board, "-map", "0:v:0"] + raw + ["pipe:1"]
    write = ff + raw + ["-s", "1920x1080", "-r", "30", "-i", "pipe:0"] + mux + enc + [out/"English.mp4"]
    index = 0
    with sp.Popen(read, stdout=sp.PIPE) as src, sp.Popen(write, stdin=sp.PIPE) as dst:
        for frame in range(frames):
            image = Image.frombytes("RGB", SIZE, src.stdout.read(1920*1080*3))
            while index < len(cues) and frame >= cues[index][2]:
                index += 1
            if index < len(cues) and frame >= cues[index][0]:
                subtitle(ImageDraw.Draw(image), cues[index], frame, font,
                         round(data.get("green_from", 12)*FPS))
            dst.stdin.write(image.tobytes())
        dst.stdin.close()
        require(not src.stdout.read(1), "Frame count differs from input metadata")
        require(src.wait() == 0 and dst.wait() == 0, "FFmpeg failed")
    for name in ("Clean.mp4", "English.mp4"):
        streams = probe(out/name)
        require([s["codec_type"] for s in streams] == ["video", "audio"]
                and int(streams[0]["nb_frames"]) == frames
                and all(abs(float(s["duration"]) - duration) <= 1/FPS for s in streams),
                f"Check {name}")
        sp.run(ff + ["-i", out/name, "-f", "null", "-"], check=True)


if __name__ == "__main__":
    main()
