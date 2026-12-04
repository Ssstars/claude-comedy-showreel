#!/usr/bin/env python3
"""Optional. One image of every clip's middle frame, numbered, so you (or Claude,
which can read images) can spot clips where the speaker isn't you.

    python3 contact_sheet.py                 # all clips
    python3 contact_sheet.py --ids 012,026,014
Writes work/contact_sheet.jpg.
"""
import argparse
import json
import os

from PIL import Image, ImageDraw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    ap.add_argument("--ids", help="comma-separated ids, in order (default: all)")
    ap.add_argument("--cols", type=int, default=8)
    a = ap.parse_args()

    K = json.load(open(os.path.join(a.work, "picks_merged.json")))
    ids = a.ids.split(",") if a.ids else [k["id"] for k in K]
    TW, TH, pad = 135, 240, 8
    rows = (len(ids) + a.cols - 1) // a.cols
    sheet = Image.new("RGB", (a.cols * (TW + pad) + pad, rows * (TH + pad + 18) + pad), "white")
    d = ImageDraw.Draw(sheet)
    for n, i in enumerate(ids):
        p = os.path.join(a.work, "frames", f"{i}.jpg")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        w, h = im.size
        s = max(TW / w, TH / h)
        im = im.resize((round(w * s), round(h * s)))
        w, h = im.size
        im = im.crop(((w - TW) // 2, (h - TH) // 2, (w - TW) // 2 + TW, (h - TH) // 2 + TH))
        x, y = pad + (n % a.cols) * (TW + pad), pad + (n // a.cols) * (TH + pad + 18)
        sheet.paste(im, (x, y))
        d.text((x, y + TH + 3), i, fill="black")
    out = os.path.join(a.work, "contact_sheet.jpg")
    sheet.save(out, quality=85)
    print(out)


if __name__ == "__main__":
    main()
