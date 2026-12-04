#!/usr/bin/env python3
"""Step 8. Render the reel: title card, the clips in reel_edl.json order, end card.

Vertical clips sit in the middle of a 16:9 frame over a blurred, darkened copy
of themselves. Every clip is loudness-normalised (-15 LUFS) so a whisper and a
yell land at the same volume, with 50 ms fades so cuts don't click.

    python3 render_reel.py --title "YOUR NAME" --subtitle "comedy reel" --end "yoursite.com"

Writes work/showreel.mp4 and keeps each rendered part in work/reel_parts/.
"""
import argparse
import json
import os
import subprocess

FONT_CANDIDATES = [
    ("/System/Library/Fonts/Supplemental/Georgia Bold.ttf", "/System/Library/Fonts/Supplemental/Georgia Italic.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"),
    ("C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/georgiai.ttf"),
]


def run(a):
    subprocess.run(a, check=True)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)


def esc(t):
    # drawtext treats : ' and \ as syntax
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    ap.add_argument("--title", required=True, help="big line on the title and end cards")
    ap.add_argument("--subtitle", default="comedy reel")
    ap.add_argument("--end", default="", help="small line on the end card, e.g. your website")
    ap.add_argument("--font", help="bold font file for the title")
    ap.add_argument("--font-italic", help="font file for the small lines")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--paper", default="0xf6efe4", help="card background colour")
    ap.add_argument("--ink", default="0x1d1a17", help="card text colour")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    W, H = (int(x) for x in a.size.lower().split("x"))
    font, fonti = a.font, a.font_italic
    if not font:
        for b, i in FONT_CANDIDATES:
            if os.path.exists(b):
                font, fonti = b, fonti or i
                break
    if not font:
        raise SystemExit("no default font found; pass --font /path/to/font.ttf")
    fonti = fonti or font

    E = json.load(open(os.path.join(a.work, "reel_edl.json")))
    pd = os.path.join(a.work, "reel_parts")
    os.makedirs(pd, exist_ok=True)
    k = H / 1080

    def card(name, big, small, d):
        out = os.path.join(pd, f"{name}.mp4")
        dt = [f"drawtext=fontfile='{font}':text='{esc(big)}':fontsize={int(150 * k)}:fontcolor={a.ink}:"
              f"x=(w-tw)/2:y=(h/2)-{int(130 * k)}:alpha='min(1,t/0.4)'"]
        if small:
            dt.append(f"drawtext=fontfile='{fonti}':text='{esc(small)}':fontsize={int(70 * k)}:fontcolor={a.ink}:"
                      f"x=(w-tw)/2:y=(h/2)+{int(50 * k)}:alpha='min(1,t/0.4)'")
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={a.paper}:s={W}x{H}:r=30:d={d}",
             "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(d),
             "-vf", ",".join(dt) + f",fade=t=out:st={d - 0.3}:d=0.3", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-crf", "18", "-c:a", "aac", "-b:a", "192k", out])
        return out

    parts = [card("intro", a.title, a.subtitle, 2.2)]
    for e in E:
        out = os.path.join(pd, f"{e['id']}.mp4")
        end = e["out"] if e.get("out") is not None else dur(e["clip"])
        d = end - e["in"]
        fc = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"boxblur=40:2,eq=brightness=-0.12:saturation=0.8[bg];"
              f"[b]scale=-2:{H}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p[v];"
              f"[0:a]loudnorm=I=-15:TP=-1.5:LRA=11,afade=t=in:d=0.05,afade=t=out:st={d - 0.12:.2f}:d=0.12,"
              f"aresample=48000[au]")
        run(["ffmpeg", "-y", "-v", "error", "-ss", str(e["in"]), "-i", e["clip"], "-t", f"{d:.2f}",
             "-filter_complex", fc, "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-crf", "18",
             "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ac", "2", out])
        parts.append(out)
        print(f"  {e['id']}  {d:5.2f}s", flush=True)
    parts.append(card("outro", a.title, a.end, 2.5))

    lst = os.path.join(pd, "list.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    out = a.out or os.path.join(a.work, "showreel.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-crf", "19",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
    print(f"{out}  {dur(out):.1f}s, {len(E)} clips")


if __name__ == "__main__":
    main()
