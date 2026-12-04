#!/usr/bin/env python3
"""cut.py may only delete clips it made itself. Run on generated clips, no real footage:

    python3 tests/test_cut.py

Needs ffmpeg.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cut(work):
    r = subprocess.run([sys.executable, os.path.join(HERE, "cut.py"), "--work", work, "--jobs", "1"],
                       capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
    return r.returncode == 0


def main():
    tmp = tempfile.mkdtemp()
    try:
        src = os.path.join(tmp, "source.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=30:duration=6",
                        "-f", "lavfi", "-i", "sine=duration=6", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-shortest", src], check=True)
        work = os.path.join(tmp, "work")
        os.makedirs(work)

        def write_picks(start2):
            picks = [{"id": "001", "score": 5, "quote": "first joke", "path": src, "start": 0.5, "end": 2.0},
                     {"id": "002", "score": 4, "quote": "second joke", "path": src, "start": start2, "end": start2 + 1.5}]
            with open(os.path.join(work, "picks_merged.json"), "w") as fh:
                json.dump(picks, fh)

        write_picks(3.0)
        ok = cut(work)
        clips = os.path.join(work, "clips")
        mine = os.path.join(clips, "my_own_broll.mp4")      # a file the user put there
        shutil.copy(src, mine)
        before = sorted(f for f in os.listdir(clips) if f.endswith(".mp4"))

        write_picks(3.5)                                      # pick 002 moved: its clip is stale
        ok = cut(work) and ok
        after = sorted(f for f in os.listdir(clips) if f.endswith(".mp4"))
        checks = {
            "cut two clips the first time": len([f for f in before if f != "my_own_broll.mp4"]) == 2,
            "your own file in work/clips survives a re-cut": os.path.isfile(mine),
            "the moved pick is cut again, same count": len(after) == len(before),
        }
        for label, passed in checks.items():
            print(f"{'PASS' if passed else 'FAIL'}  {label}")
        ok = ok and all(checks.values())
        print(f"{sum(checks.values())}/{len(checks)} passed")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
