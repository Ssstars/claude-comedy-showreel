#!/usr/bin/env python3
"""Optional step 9. Send the reel to CapCut as an editable draft instead of
(or as well as) the rendered mp4: title card, every clip trimmed to its
word-level in/out, end card, all on one track you can rearrange.

Needs https://github.com/Ssstars/capcut-drafts-from-code and VectCutAPI.
Run render_reel.py first (it makes the title and end cards), and quit CapCut.

    ~/VectCutAPI/venv/bin/python to_capcut.py --name "My showreel" \
        --capcut-repo ~/capcut-drafts-from-code --vectcut ~/VectCutAPI

To try it without CapCut, add: --root /tmp/fake_capcut --init-root --skip-capcut-check
"""
import argparse
import json
import os
import shutil
import subprocess
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    ap.add_argument("--name", required=True)
    ap.add_argument("--capcut-repo", required=True, help="path to capcut-drafts-from-code")
    ap.add_argument("--vectcut", help="path to VectCutAPI (or set VECTCUT_DIR)")
    ap.add_argument("--root", help="CapCut draft root (default: CapCut's own)")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--skip-capcut-check", action="store_true",
                    help="don't check whether CapCut is running (test roots only)")
    ap.add_argument("--init-root", action="store_true",
                    help="create a minimal root_meta_info.json in --root (test roots only)")
    a = ap.parse_args()

    work = os.path.abspath(a.work)
    repo = os.path.abspath(os.path.expanduser(a.capcut_repo))
    sys.path.insert(0, repo)
    from capcut_common import default_capcut_root, dimensions, duration, refuse_if_capcut_running, vectcut_dir
    import slim_assets
    from place_draft import preflight

    refuse_if_capcut_running(a.skip_capcut_check)
    # every check that can fail runs now, before anything is built
    root, _ = preflight(a.root or default_capcut_root(), a.name, init_root=a.init_root)
    W, H = (int(x) for x in a.size.lower().split("x"))
    E = json.load(open(os.path.join(work, "reel_edl.json")))
    parts = os.path.join(work, "reel_parts")
    for c in ("intro", "outro"):
        if not os.path.exists(os.path.join(parts, f"{c}.mp4")):
            sys.exit(f"{parts}/{c}.mp4 missing: run render_reel.py first")

    slim_assets.install_hardlink_copy()
    vc = vectcut_dir(a.vectcut)
    os.chdir(vc)
    sys.path.insert(0, vc)
    from create_draft import create_draft
    from add_video_track import add_video_track
    from save_draft_impl import save_draft_impl

    _, draft_id = create_draft(W, H)
    t, sources = 0.0, []

    def put(path, s, e):
        nonlocal t
        path = os.path.abspath(os.path.join(work, path) if not os.path.isabs(path) else path)
        w, h = dimensions(path)
        full = duration(path)
        s, e = max(0.0, s), min(e, full)  # an out point past the end would leave a gap
        d = round(e - s - 0.002, 3)  # 2 ms shave: touching segments trip SegmentOverlap
        add_video_track(video_url=path, draft_folder=root, draft_id=draft_id, width=W, height=H,
                        start=s, end=s + d, target_start=round(t, 3), duration=full,
                        volume=1.0, track_name="main",
                        background_blur=3 if (w > h) != (W > H) else None)
        sources.append(path)
        t += d

    put(os.path.join(parts, "intro.mp4"), 0, duration(os.path.join(parts, "intro.mp4")))
    for e in E:
        clip = e["clip"] if os.path.isabs(e["clip"]) else os.path.join(os.path.dirname(work), e["clip"])
        if not os.path.exists(clip):
            clip = os.path.join(work, "clips", os.path.basename(e["clip"]))
        put(clip, e["in"], e["out"] if e.get("out") is not None else duration(clip))
    put(os.path.join(parts, "outro.mp4"), 0, duration(os.path.join(parts, "outro.mp4")))

    res = save_draft_impl(draft_id, draft_folder=root)
    built = os.path.join(vc, draft_id)
    if not res.get("success") or not os.path.isdir(built):
        shutil.rmtree(built, ignore_errors=True)
        sys.exit(f"save failed: {res}")
    n, bad = slim_assets.repoint(built, sources)
    if bad:
        print(f"kept copies inside the draft: no exact source match for {bad}")
    print(f"built {len(E)} clips + cards, {t:.1f}s", flush=True)
    cmd = [sys.executable, os.path.join(repo, "place_draft.py"), built, "--name", a.name, "--root", root]
    if a.skip_capcut_check:
        cmd.append("--skip-capcut-check")
    rc = subprocess.run(cmd).returncode
    if rc != 0 and os.path.isdir(built):
        shutil.rmtree(built, ignore_errors=True)  # nothing was placed; don't leave it in the clone
    sys.exit(rc)


if __name__ == "__main__":
    main()
