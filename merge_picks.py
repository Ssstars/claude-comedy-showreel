#!/usr/bin/env python3
"""Step 5. Merge the agents' picks, drop duplicate jokes, number what's left.

The same joke usually exists two or three times: the raw take, the exported
edit, the re-upload. Quotes are compared after lowercasing and stripping
punctuation; anything with a difflib similarity of 0.8 or more counts as the
same joke. The copy with the higher score wins, then the higher resolution,
then the shorter clip.

Ids are assigned 001, 002, ... in score order, so the best clips sort first.

    python3 merge_picks.py
Writes work/picks_merged.json and work/clip_index.csv.
"""
import argparse
import csv
import difflib
import glob
import json
import os
import re

norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    ap.add_argument("--min-score", type=int, default=3)
    ap.add_argument("--similarity", type=float, default=0.8)
    a = ap.parse_args()

    files = {}
    for f in glob.glob(os.path.join(a.work, "tx", "*.json")):
        t = json.load(open(f))
        files[t["id"]] = t

    picks = []
    for f in sorted(glob.glob(os.path.join(a.work, "picks", "*.json"))):
        for p in json.load(open(f)):
            t = files.get(p.get("file"))
            if not t:
                print(f"  unknown file id {p.get('file')!r} in {os.path.basename(f)}, skipped")
                continue
            if int(p.get("score", 0)) < a.min_score:
                continue
            p["start"] = max(0.0, float(p["start"]))
            p["end"] = min(float(p["end"]), t["dur"])
            if p["end"] - p["start"] < 1.0:
                continue
            p.update(path=t["path"], w=t["w"], h=t["h"])
            picks.append(p)
    raw = len(picks)

    picks.sort(key=lambda p: (-int(p["score"]), -((p["w"] or 0) * (p["h"] or 0)),
                              p["end"] - p["start"]))
    kept, keys = [], []
    for p in picks:
        k = norm(p["quote"])
        if any(difflib.SequenceMatcher(None, k, q).ratio() >= a.similarity for q in keys):
            continue
        keys.append(k)
        kept.append(p)
    for i, p in enumerate(kept, 1):
        p["id"] = f"{i:03d}"

    with open(os.path.join(a.work, "picks_merged.json"), "w") as fh:
        json.dump(kept, fh, indent=1)
    with open(os.path.join(a.work, "clip_index.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "score", "seconds", "quote", "why", "speaker_guess", "source_file", "start", "end"])
        for p in kept:
            w.writerow([p["id"], p["score"], round(p["end"] - p["start"], 1), p["quote"], p.get("why", ""),
                        p.get("speaker_guess", ""), p["path"], p["start"], p["end"]])
    by = {s: sum(1 for p in kept if int(p["score"]) == s) for s in (5, 4, 3)}
    print(f"{raw} picks -> {len(kept)} after dedupe  (5s: {by[5]}, 4s: {by[4]}, 3s: {by[3]})")


if __name__ == "__main__":
    main()
