#!/usr/bin/env python3
"""Step 6. Cut every pick into its own file, plus a thumbnail, so you can watch
them in Finder and pick your running order.

Clips land in work/clips/<id>_s<score>_<first words>.mp4, so sorting by name
sorts by quality. 0.15 s of handle before and 0.25 s after; the word-level
trim in tighten.py takes it back off.

Safe to re-run after merge_picks.py renumbers things: clips from an earlier
merge that no longer match a pick are deleted, and a pick whose source or
times changed is cut again.

    python3 cut.py            # all picks
    python3 cut.py --min-score 4
"""
import argparse
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor


def slug(q):
    return re.sub(r"[^a-z0-9]+", "-", q.lower())[:40].strip("-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    ap.add_argument("--min-score", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()

    mp = os.path.join(a.work, "picks_merged.json")
    K = json.load(open(mp))
    os.makedirs(os.path.join(a.work, "clips"), exist_ok=True)
    os.makedirs(os.path.join(a.work, "frames"), exist_ok=True)

    clips_dir = os.path.join(a.work, "clips")
    man_p = os.path.join(clips_dir, ".manifest.json")
    old = json.load(open(man_p)) if os.path.exists(man_p) else {}
    want = {}
    for k in K:
        k.pop("clip", None)
        if int(k["score"]) >= a.min_score:
            name = f"{k['id']}_s{k['score']}_{slug(k['quote'])}.mp4"
            want[name] = [k["path"], round(k["start"], 2), round(k["end"], 2)]
    # Delete only clips this script made: the ones the manifest lists. A file you
    # dropped into work/clips yourself is never touched. With no manifest (first
    # run, or a folder from an older version) the only files removed are ones this
    # run is about to cut again under the same name.
    present = {f for f in os.listdir(clips_dir) if f.endswith(".mp4")}
    ours = set(old) if old else set(want)
    stale = [f for f in present & ours if f not in want or old.get(f) != want[f]]
    for f in stale:
        os.remove(os.path.join(clips_dir, f))
    if stale:
        print(f"removed {len(stale)} clips from an earlier merge")
    strangers = sorted(present - ours - set(want))
    if strangers:
        print(f"left alone (not made by cut.py): {', '.join(strangers[:5])}"
              f"{' ...' if len(strangers) > 5 else ''}")

    def cut(k):
        if int(k["score"]) < a.min_score:
            return
        k["clip"] = os.path.join(a.work, "clips", f"{k['id']}_s{k['score']}_{slug(k['quote'])}.mp4")
        s = max(0, k["start"] - 0.15)
        d = k["end"] - s + 0.25
        if not os.path.exists(k["clip"]):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{s:.2f}", "-i", k["path"], "-t", f"{d:.2f}",
                            "-vf", "scale='min(1920,iw)':-2", "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", k["clip"]])
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{s + d / 2:.2f}", "-i", k["path"],
                        "-frames:v", "1", "-vf", "scale=-2:240", os.path.join(a.work, "frames", f"{k['id']}.jpg")])

    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(cut, K))
    with open(mp, "w") as fh:
        json.dump(K, fh, indent=1)
    with open(man_p, "w") as fh:
        json.dump(want, fh, indent=1)
    print(f"{sum(1 for k in K if k.get('clip'))} clips in {a.work}/clips")


if __name__ == "__main__":
    main()
