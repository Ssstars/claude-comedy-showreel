# claude-comedy-showreel

Point it at every video you've ever made, and it finds the jokes that work without context and cuts them into a showreel, trimmed to the word. Whisper does the listening and Claude does the judging. I used it on 5.8 hours of my own CapCut footage, which became an 89-second reel without me rewatching any of it.

[![30 second demo](demo/poster.jpg)](demo/showreel_30s.mp4)

**[Watch the 30-second demo](demo/showreel_30s.mp4)**: the first five clips of my reel, exactly as the pipeline rendered them.

![12 of the 13 clips in the reel](demo/contact_sheet.jpg)

## What you need

- **Python 3.10+** and **ffmpeg / ffprobe** on your PATH.
- **One whisper backend** (step 1 below).
- **[Claude Code](https://claude.com/claude-code)** for step 4, where four subagents read the transcripts and score the jokes. Any other LLM works too if you can get it to write `work/picks/*.json` in the format shown under "The Claude part".
- **Disk space:** every pick gets cut to its own file. My 367 picks came to 2.8 GB.

The footage can be anywhere: CapCut drafts, an exports folder, a phone dump. It only needs to be `.mp4`, `.mov` or `.m4v`.

## Run it

**1. Install.** Clone the repo and pick a whisper backend:

```bash
git clone https://github.com/Ssstars/claude-comedy-showreel.git
R="$PWD/claude-comedy-showreel"        # every command below uses $R
```

| Your machine | Install | Notes |
|---|---|---|
| Apple silicon Mac | `pip install -r "$R/requirements.txt"` | mlx-whisper, the fastest. This is what I used. |
| NVIDIA GPU or CPU | `pip install faster-whisper Pillow` | |
| Anything | `pip install openai-whisper Pillow` | the original, slowest |

The first transcription downloads the model: large-v3-turbo, about 1.5 GB. For a smaller, faster model with rougher transcripts, set `WHISPER_MODEL` before running steps 2 and 7:

```bash
export WHISPER_MODEL=mlx-community/whisper-small-mlx   # mlx
export WHISPER_MODEL=small                             # faster-whisper or openai-whisper
```

**2. Make a working folder** somewhere with space. Everything the pipeline writes goes into `./work/` inside it.

```bash
mkdir ~/showreel && cd ~/showreel
cp "$R/AGENT_INSTRUCTIONS.md" .
```

Open your copy of `AGENT_INSTRUCTIONS.md` and rewrite the "About the creator" line: two lines on who you are and what's in the footage. The agents read it.

**3. Run steps 1 to 3** (find, transcribe, batch):

```bash
# 1. find every video once. Any folders you like:
python3 "$R/inventory.py" ~/Videos/sketches ~/Desktop/exports
#    or, for CapCut on macOS:
python3 "$R/inventory.py" "~/Movies/CapCut/User Data/Projects/com.lveditor.draft" \
                          "~/Movies/CapCut/User Data/Cloud files" ~/Movies/CapCut

# 2. transcribe: shortest files first, resumable if you stop it
python3 "$R/transcribe.py"

# 3. split the transcripts into 4 batches, one per agent
python3 "$R/make_batches.py" --n 4
```

**4. Claude scores the jokes.** See "The Claude part" below. The output is `work/picks/b0.json` to `b3.json`.

**5. Merge, cut and look:**

```bash
python3 "$R/merge_picks.py"            # dedupe jokes, number them 001, 002... by score
python3 "$R/cut.py"                    # every pick as its own clip + thumbnail
python3 "$R/contact_sheet.py"          # one image of every clip
```

Read `work/clip_index.csv`, watch the clips in `work/clips/` and choose your running order. Use the 3-digit ids from `work/clip_index.csv`, which also start each clip's file name.

**6. Trim to the word and render:**

```bash
python3 "$R/tighten.py" 012,026,014,015,020,019,005
python3 "$R/render_reel.py" --title "YOUR NAME" --subtitle "comedy reel" --end "yoursite.com"
```

`work/showreel.mp4` is the reel.

What else ends up in `work/`:

- `clips/`: every pick as its own file, named `<id>_s<score>_<first words>.mp4`, so sorting by name sorts by quality
- `clip_index.csv`: every pick with its quote, why it's funny, and the source file and times
- `contact_sheet.jpg`: a frame from every clip, for checking who's speaking
- `reel_edl.json`: the trimmed in and out points of your running order

**7. Optional: an editable CapCut draft** of the same reel. This needs [capcut-drafts-from-code](https://github.com/Ssstars/capcut-drafts-from-code) and VectCutAPI set up as that README says. Quit CapCut first.

```bash
~/VectCutAPI/venv/bin/python "$R/to_capcut.py" --name "My showreel" \
    --capcut-repo ~/capcut-drafts-from-code --vectcut ~/VectCutAPI
```

To see it work without touching CapCut, add `--root /tmp/fake_capcut --init-root --skip-capcut-check`. That builds the draft into a throwaway folder instead of CapCut's (which is `--root` by default, or `CAPCUT_ROOT`).

### The Claude part

Step 4 is where the jokes get found. Open Claude Code in your working folder (the one holding `work/` and your edited `AGENT_INSTRUCTIONS.md`), then do one of these:

- **Use the skill.** From inside the cloned repo, `cp -r . ~/.claude/skills/comedy-showreel`. Then ask Claude "make me a showreel from my footage" and it runs every step, asking you for folders, the running order and the card text.
- **Run it by hand:**

  > Spawn 4 subagents in parallel. Agent N reads work/batches/bN.txt and ./AGENT_INSTRUCTIONS.md, follows the instructions, and writes work/picks/bN.json.

Each agent reads every transcript in its batch and returns a scored list. A pick looks like this (`file` is the 12-character id in the batch file's header):

```json
{"file": "3f9c1a7b2e04", "start": 0, "end": 5.57,
 "quote": "And then he said, how do guerrillas do marketing? And so then the date was over.",
 "why": "Tight bad-date punchline", "score": 5, "speaker_guess": "me"}
```

Re-running `merge_picks.py` after you change picks renumbers them. Run `cut.py` again afterwards: it deletes the clips it made earlier that no longer match and cuts the new ones. Anything you put in `work/clips/` yourself is left alone.

## How it works

1. **Inventory.** CapCut keeps the same file in a lot of places: the raw take inside a draft, a copy in every duplicated draft, the export, the cloud cache. A file's identity is its size plus the md5 of 64 KB from its middle. That's fast, and good enough that my 1,045 video files collapsed to 476 unique ones.
2. **Transcribe.** Shortest files run first, so there's something to look at early. Segment timestamps only, no word timing yet, which is cheaper. Each file gets its own JSON, so a crash loses one file, not the run.
3. **Batches.** Transcripts are packed into N text files, balanced by line count. Each file gets a header with its source label (the CapCut draft name is often the only clue to what a clip is).
4. **Scoring.** Each agent follows `AGENT_INSTRUCTIONS.md`, which says:
   - funny with no context
   - probably me speaking
   - starts and ends on a sentence
   - 2 to 15 seconds long
   - score 3 to 5, and skip ad reads and explainers

   Duplicates are allowed and get flagged in notes.
5. **Merge.** Quotes are lowercased and stripped of punctuation. Anything 80% similar by difflib counts as the same joke. The highest score wins, then the highest resolution.
6. **Cut.** Each pick is cut with 0.15 s of handle before and 0.25 s after, plus a mid-clip thumbnail.
7. **Tighten.** Only the clips in your running order are re-transcribed, this time with word timestamps. The cut moves to 0.12 s before the quote's first word and 0.40 s after its last, without crossing into a neighbouring word. The 0.4 s tail keeps the beat after the punchline.
8. **Render.** A title card and an end card in Georgia on cream. Vertical clips sit in the middle of a 16:9 frame over a blurred copy of themselves. Each clip is loudness-normalised to -15 LUFS with 50 ms fades.

## Gotchas

- **A score is a guess about a transcript, not about the video.** Agents only read text. They can't see that a joke lands on a facial expression, or that the speaker isn't you. Always look at the contact sheet before choosing.
- **Whisper doesn't hear the same line the same way twice.** The first pass wrote "guerrillas", and the word-level pass on the same clip wrote "gorillas". `tighten.py` matches the quote's first two words and last word. When it can't find them it uses the clip's edge and prints `QUOTE NOT FOUND`, so look at those clips.
- **Segment timestamps are loose.** They often start mid-breath or run into the next line. That's why `tighten.py` re-transcribes with word timing, and why `cut.py` leaves handles.
- **Files of 3 seconds or less are skipped** by `transcribe.py`. Lower `--min-seconds` if your jokes are shorter than that.
- **Mixed loudness.** A whisper next to a yell sounds broken. `render_reel.py` runs `loudnorm` per clip, so every clip arrives at the same level.
- **Fonts in drawtext.** Colons, apostrophes and percent signs in titles break ffmpeg's drawtext. `render_reel.py` escapes them, and turns straight apostrophes into curly ones.
- **ffprobe sometimes dies with EINTR** under load on macOS. `inventory.py` retries 5 times.
- **Small files are skipped.** `inventory.py` ignores files under 0.2 MB (thumbnails, tiny proxies) and says how many it skipped. `--min-mb 0` keeps everything.
- **Disk space.** `cut.py` re-encodes every pick. 367 clips came to 2.8 GB. `cut.py --min-score 4` skips the 3s.

## How I made it

I had two years of comedy sketches scattered across CapCut drafts, exports and a shared cloud space, and no showreel. This is what happened, with Claude doing the work.

1. **Getting the footage.** About half my work lives in a shared CapCut Space (227 GB: 93 projects, 1,339 media files, 130 exports). Spaces aren't on disk, so I had to download them. In CapCut:
   1. Go to Spaces, open the space, and switch the view toggle to List.
   2. Set the type filter to "Exported videos".
   3. Hover the header checkbox and select all.
   4. Click the download icon in the floating bar.

   The files land in `~/Movies/CapCut/User Data/Cloud files/`, as `.ever.temp` while they're still downloading. Select-all only appears on hover, so this is a job for your hands (or Claude with computer use). No API does it.
2. **Inventory.** Claude wrote `inventory.py` and ran it over the local drafts, Cloud files and my exports folder. Result: 476 unique files, 5.8 hours, after skipping 569 duplicate copies.
3. **Transcription.** 25 minutes for 5.8 hours of audio, on an M-series Mac with mlx-whisper large-v3-turbo.
4. **Scoring.** I asked Claude to split the transcripts four ways and run four subagents in parallel, each with the same instruction file. They came back with 93, 124, 129 and 75 picks: 421 in total.
5. **Dedupe.** That left 367 unique jokes: 47 scored 5, 186 scored 4, 134 scored 3.
6. **Choosing.** Claude cut all 367 into clips and made a contact sheet, so we could both look at faces. That's how one of the 5/5 picks turned out to be someone else telling a story in my video. It's out.
7. **The edit.** 13 clips made the running order. Claude tightened each one to the word and rendered the 89-second cut.
8. **CapCut.** Claude also built the same 13 clips plus title cards as an editable CapCut draft, with [capcut-drafts-from-code](https://github.com/Ssstars/capcut-drafts-from-code). That's where I'd do anything taste-based: swapping clips, adding music, timing a cut on a reaction.

Not counting the cloud download, the run from first script to rendered reel took about 70 minutes. I never had to watch the 5.8 hours.

## Files

```
inventory.py          step 1  find + dedupe every video under the folders you name
transcribe.py         step 2  whisper, resumable
asr.py                        one transcribe() for mlx-whisper / faster-whisper / openai-whisper
make_batches.py       step 3  pack transcripts into N batches for N agents
AGENT_INSTRUCTIONS.md step 4  what the scoring agents look for, and the JSON they return
merge_picks.py        step 5  dedupe jokes across agents, number them by score
cut.py                step 6  one file + thumbnail per pick
contact_sheet.py              one image of every clip, to check who's speaking
tighten.py            step 7  word-level in/out for your running order
render_reel.py        step 8  cards + clips -> showreel.mp4
to_capcut.py          step 9  the same reel as an editable CapCut draft
SKILL.md                      the whole flow as a Claude Code skill
demo/                         30-second demo, poster frame, contact sheet of the reel
tests/test_cut.py             cut.py only deletes clips it made (python3 tests/test_cut.py, needs ffmpeg)
```

## Credits

Built with Claude Code, [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) and ffmpeg. The CapCut step uses [VectCutAPI](https://github.com/sun-guannan/VectCutAPI).

## License

The code is MIT. The demo video and images are my own work and aren't covered by the MIT license: please don't reuse them. Made by [Renée Shaw](https://reneeshaw.co).
