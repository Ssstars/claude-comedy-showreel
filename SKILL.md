---
name: comedy-showreel
description: Build a comedy showreel from someone's own video archive (CapCut drafts, exports, any folders). Finds every video, transcribes it, has parallel subagents score the funny standalone moments, dedupes, cuts, tightens to the word, and renders a reel (optionally as an editable CapCut draft). Use when the user says "make me a showreel", "find my funny clips", "mine my footage for jokes", "best-of reel", or "comedy reel".
---

# Comedy showreel from your own footage

The scripts live in this skill's folder (call it `$R`). Run every script as `python3 "$R/<script>.py"` from a working folder the user chooses; everything goes into `./work/` there. Step 4 needs you (Claude Code) to spawn subagents.

## 0. Ask first

- Which folders hold the footage. On macOS, CapCut's are `~/Movies/CapCut/User Data/Projects/com.lveditor.draft`, `~/Movies/CapCut/User Data/Cloud files` and `~/Movies/CapCut`.
- Who the creator is, in one or two lines. Copy `$R/AGENT_INSTRUCTIONS.md` into the working folder and put this in its "About the creator" line.
- What goes on the title card and end card (name, site).

Check a whisper backend is installed (`mlx_whisper`, `faster_whisper` or `whisper` imports). If none is, install one from the README's table. The first run downloads about 1.5 GB of model; `WHISPER_MODEL` picks a smaller one if the user wants speed over accuracy.

If they use CapCut Spaces, the space's exports are not on disk. Tell them how to download them (README, "How I made it", step 1) before you start.

## 1 to 3. Inventory, transcribe, batch

```bash
python3 "$R/inventory.py" <folders...>
python3 "$R/transcribe.py"          # long: run in the background; it resumes if interrupted
python3 "$R/make_batches.py" --n 4
```

Report the numbers each step prints (unique files, hours, duplicate copies skipped, small files skipped). If almost nothing was found, check the folders and `--min-mb`.

## 4. Score with 4 parallel subagents

Spawn 4 subagents in ONE message so they run in parallel. Give each this prompt, with N = 0..3:

> Read work/batches/bN.txt in full and ./AGENT_INSTRUCTIONS.md. Follow the instructions exactly and write the JSON array to work/picks/bN.json. Reply with only the count and your top 5 quotes.

If a subagent dies mid-run, re-run only that batch. Check that every `work/picks/b*.json` parses before moving on. If picks change later, re-run `merge_picks.py` and then `cut.py` (it removes stale clips).

## 5 and 6. Merge, cut, look

```bash
python3 "$R/merge_picks.py"
python3 "$R/cut.py"
python3 "$R/contact_sheet.py"
```

Open `work/contact_sheet.jpg` yourself and flag any clip where the speaker isn't the creator. Then show the user:

- the score-5 quotes from `work/clip_index.csv`
- your flags
- a suggested running order (8 to 15 clips, the strongest first, a strong closer, varied lengths), as the 3-digit ids from `work/clip_index.csv`

The user decides the order.

## 7 and 8. Tighten and render

```bash
python3 "$R/tighten.py" <id,id,id,...>
python3 "$R/render_reel.py" --title "<NAME>" --subtitle "comedy reel" --end "<site>"
```

Check every line `tighten.py` prints. A line ending in `QUOTE NOT FOUND` used the clip's edge instead of the joke's first or last word: look at that clip and tell the user.

## 9. Optional: an editable CapCut draft

This needs capcut-drafts-from-code and VectCutAPI (see that repo's README). The user must quit CapCut first.

```bash
<VectCutAPI>/venv/bin/python "$R/to_capcut.py" --name "<Name> showreel" --capcut-repo <path> --vectcut <path>
```

It checks the CapCut folder before building and refuses if the name is taken. For a dry run, add `--root /tmp/fake_capcut --init-root --skip-capcut-check`. Never use those flags on the real CapCut folder.
