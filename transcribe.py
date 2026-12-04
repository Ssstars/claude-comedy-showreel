#!/usr/bin/env python3
"""Step 2. Transcribe every file with audio. Resumable: kill it whenever, run it again.

Shortest files go first, so you get a usable pile early. Each file becomes
work/tx/<id>.json with segment timestamps (no word timing yet, that comes later
for only the clips you pick, which is much cheaper).

    python3 transcribe.py                 # auto backend
    python3 transcribe.py --backend faster
"""
import argparse
import json
import os
import subprocess
import tempfile

from asr import pick_backend, transcribe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    ap.add_argument("--backend", default="auto", choices=["auto", "mlx", "faster", "openai"])
    ap.add_argument("--min-seconds", type=float, default=3.0)
    a = ap.parse_args()

    backend = pick_backend(a.backend)
    inv = json.load(open(os.path.join(a.work, "inventory.json")))
    todo = sorted((x for x in inv if x["audio"] and x["dur"] > a.min_seconds), key=lambda x: x["dur"])
    txd = os.path.join(a.work, "tx")
    os.makedirs(txd, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="showreel_")
    print(f"{len(todo)} files, {sum(x['dur'] for x in todo) / 60:.0f} min, backend={backend}")

    for i, x in enumerate(todo, 1):
        out = os.path.join(txd, f"{x['id']}.json")
        if os.path.exists(out):
            continue
        wav = os.path.join(tmp, f"{x['id']}.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", x["path"], "-vn", "-ac", "1",
                        "-ar", "16000", wav])
        try:
            segs = transcribe(wav, backend=backend)
            for s in segs:
                s.pop("words", None)
        except Exception as e:
            segs = []
            print("ERR", x["path"], e, flush=True)
        with open(out, "w") as fh:
            json.dump({"id": x["id"], "path": x["path"], "dur": x["dur"], "w": x["w"], "h": x["h"],
                       "segs": segs}, fh)
        if os.path.exists(wav):
            os.remove(wav)
        print(f"[{i}/{len(todo)}] {round(x['dur'])}s {os.path.basename(x['path'])}", flush=True)


if __name__ == "__main__":
    main()
