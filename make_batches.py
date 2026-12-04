#!/usr/bin/env python3
"""Step 3. Pack the transcripts into N text batches, one per scoring agent.

Each file in a batch looks like:

    === FILE 00f381ded687 | draft:My sketch 0429 | 20s | 1080x1920 ===
    [0.0-1.7] first line of dialogue
    [1.9-3.3] next line

The label tells the agent where the footage came from (a CapCut draft's name is
often the only hint at what a clip is). Batches are balanced by line count.

    python3 make_batches.py --n 4
"""
import argparse
import glob
import json
import os


def label(path):
    parts = path.split(os.sep)
    if "com.lveditor.draft" in parts:
        i = parts.index("com.lveditor.draft")
        if i + 1 < len(parts):
            return "draft:" + parts[i + 1]
    return "folder:" + os.path.basename(os.path.dirname(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    ap.add_argument("--n", type=int, default=4, help="number of batches (= number of agents)")
    a = ap.parse_args()

    docs = []
    for f in sorted(glob.glob(os.path.join(a.work, "tx", "*.json"))):
        t = json.load(open(f))
        if not t["segs"]:
            continue
        head = (f"=== FILE {t['id']} | {label(t['path'])} | {round(t['dur'])}s | "
                f"{t['w']}x{t['h']} ===")
        lines = [head] + [f"[{s['s']}-{s['e']}] {s['t']}" for s in t["segs"]]
        docs.append(lines)

    docs.sort(key=len, reverse=True)
    batches = [[] for _ in range(a.n)]
    for d in docs:  # greedy: biggest file into the lightest batch
        min(batches, key=lambda b: sum(len(x) for x in b)).append(d)

    bd = os.path.join(a.work, "batches")
    os.makedirs(bd, exist_ok=True)
    os.makedirs(os.path.join(a.work, "picks"), exist_ok=True)
    for i, b in enumerate(batches):
        with open(os.path.join(bd, f"b{i}.txt"), "w") as fh:
            fh.write("\n\n".join("\n".join(d) for d in b) + "\n")
        print(f"b{i}.txt  {len(b)} files  {sum(len(d) - 1 for d in b)} lines")


if __name__ == "__main__":
    main()
