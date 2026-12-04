#!/usr/bin/env python3
"""Step 7. Trim each chosen clip to the exact first and last word of the joke.

Segment timestamps from step 2 are loose: they often start on a breath or run
into the next line. Here each chosen clip is re-transcribed WITH word
timestamps, the quote's first two words and last word are found, and the cut
moves to:

  in  = 0.12 s before the first word (but never into the previous word)
  out = 0.40 s after the last word   (but never into the next word)

The 0.4 s tail keeps the beat after a punchline, which is where the laugh lives.

The ids are the 3-digit ids in work/clip_index.csv (and at the start of each
file name in work/clips/).

    python3 tighten.py 012,026,014,015,020
Writes work/reel_edl.json in that order.
"""
import argparse
import json
import os
import re
import subprocess

from asr import transcribe

norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


def clip_seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("order", help="comma-separated clip ids, in reel order")
    ap.add_argument("--work", default="work")
    ap.add_argument("--backend", default="auto")
    a = ap.parse_args()

    K = {k["id"]: k for k in json.load(open(os.path.join(a.work, "picks_merged.json")))}
    out = []
    for i in a.order.split(","):
        i = i.strip()
        if i not in K:
            raise SystemExit(f"{i} isn't an id in {a.work}/clip_index.csv")
        c = K[i].get("clip")
        if c and not os.path.exists(c):
            c = os.path.join(a.work, "clips", os.path.basename(c))
        if not c or not os.path.exists(c):
            raise SystemExit(f"no clip for id {i}; run cut.py first (or lower its --min-score)")
        clip_len = clip_seconds(c)
        segs = transcribe(c, backend=a.backend, words=True)
        W = [w for s in segs for w in s["words"]]
        q = [norm(x) for x in K[i]["quote"].split() if norm(x)]
        ws = [norm(w["word"]) for w in W]
        if not W or not q:
            print(f"{i}: no words found, keeping the whole clip")
            out.append({"id": i, "clip": c, "in": 0.0, "out": None, "text": K[i]["quote"]})
            continue

        def find_first():
            for j in range(len(ws)):
                if ws[j] == q[0] and (len(q) < 2 or j + 1 >= len(ws) or ws[j + 1] == q[1]):
                    return j
            return None

        def find_last():
            for j in range(len(ws) - 1, -1, -1):
                if ws[j] == q[-1]:
                    return j
            return None

        f, l = find_first(), find_last()
        flags = []
        if f is None:
            flags.append("first words")
            f = 0
        if l is None:
            flags.append("last word")
            l = len(W) - 1
        if l < f:
            flags.append("word order")
            f, l = 0, len(W) - 1
        st = max(0, W[f]["start"] - 0.12)
        if f > 0:
            st = max(st, W[f - 1]["end"] + 0.02)
        en = W[l]["end"] + 0.4
        if l + 1 < len(W):
            en = min(en, W[l + 1]["start"] - 0.02)
        if clip_len:
            en = min(en, clip_len)  # the 0.4 s tail can't run past the end of the file
        out.append({"id": i, "clip": c, "in": round(st, 2), "out": round(en, 2),
                    "text": " ".join(w["word"].strip() for w in W[f:l + 1])})
        if flags:
            out[-1]["quote_not_found"] = flags
        warn = f"   QUOTE NOT FOUND ({', '.join(flags)}): using the clip edge, check it" if flags else ""
        print(f"{i}  {out[-1]['in']:6.2f} -> {out[-1]['out']:6.2f} | {out[-1]['text'][:100]}{warn}", flush=True)

    with open(os.path.join(a.work, "reel_edl.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"wrote {a.work}/reel_edl.json ({len(out)} clips)")


if __name__ == "__main__":
    main()
