#!/usr/bin/env python3
"""Step 1. Find every video under the folders you give it, once.

CapCut keeps the same file in several places: the raw take in a draft, a copy in
another draft you duplicated, the exported edit, the cloud cache. Hashing whole
files of that size is slow, so a file's identity is (size, md5 of 64 KB from the
middle). Identical copies collapse to one entry, with the other paths kept.

    python3 inventory.py ~/Videos/sketches                 # any folders
    python3 inventory.py "~/Movies/CapCut/User Data/Projects/com.lveditor.draft" \
                         "~/Movies/CapCut/User Data/Cloud files" ~/Movies/CapCut

Finds .mp4, .mov and .m4v files. Files under --min-mb (default 0.2 MB) are
skipped and counted, so thumbnails and tiny proxies don't clutter the list.
Writes work/inventory.json.
"""
import argparse
import hashlib
import json
import os
import subprocess
import time

EXTS = (".mp4", ".mov", ".m4v")


def probe(p):
    # ffprobe sometimes dies with EINTR under load; retry rather than lose the file
    for _ in range(5):
        try:
            o = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                "format=duration:stream=codec_type,width,height", "-of", "json", p],
                               capture_output=True, text=True, timeout=30)
            return json.loads(o.stdout)
        except Exception:
            time.sleep(0.5)
    return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="+")
    ap.add_argument("--min-mb", type=float, default=0.2,
                    help="skip files smaller than this many MB (default 0.2; use 0 to keep everything)")
    ap.add_argument("--work", default="work")
    a = ap.parse_args()

    seen, small = {}, 0
    for r in a.roots:
        for dp, _, fn in os.walk(os.path.abspath(os.path.expanduser(r))):
            if "/.recycle_bin" in dp:
                continue
            for f in fn:
                if not f.lower().endswith(EXTS):
                    continue
                p = os.path.join(dp, f)
                try:
                    s = os.path.getsize(p)
                except OSError:
                    continue
                if s < a.min_mb * 1_000_000:
                    small += 1
                    continue
                with open(p, "rb") as fh:
                    fh.seek(s // 2)
                    h = hashlib.md5(fh.read(65536)).hexdigest()
                seen.setdefault((s, h), []).append(p)

    out = []
    for (s, _), ps in seen.items():
        j = probe(ps[0])
        st = j.get("streams", [])
        v = [x for x in st if x.get("codec_type") == "video"]
        au = [x for x in st if x.get("codec_type") == "audio"]
        out.append({"id": hashlib.md5(ps[0].encode()).hexdigest()[:12],
                    "path": ps[0], "copies": len(ps), "all": ps, "size": s,
                    "dur": float(j.get("format", {}).get("duration", 0) or 0),
                    "w": v[0].get("width") if v else None, "h": v[0].get("height") if v else None,
                    "audio": bool(au)})
    os.makedirs(a.work, exist_ok=True)
    with open(os.path.join(a.work, "inventory.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    mins = sum(x["dur"] for x in out) / 60
    talk = sum(x["dur"] for x in out if x["audio"]) / 60
    dupes = sum(x["copies"] - 1 for x in out)
    print(f"{len(out)} unique files ({dupes} duplicate copies skipped), "
          f"{mins / 60:.1f} hrs ({mins:.0f} min) total, {talk:.0f} min with audio -> {a.work}/inventory.json")
    if small:
        print(f"{small} files skipped as smaller than {a.min_mb:g} MB (--min-mb 0 keeps them)")


if __name__ == "__main__":
    main()
