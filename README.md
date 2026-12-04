# claude-comedy-showreel

I had two years of comedy sketches scattered across CapCut drafts, exports and a cloud space, and no showreel. This pipeline:

1. found every video I'd ever put in CapCut
2. transcribed 5.8 hours of it
3. had four Claude agents read the transcripts and pull out every joke that works without context
4. cut the best 13 into an 89-second reel, trimmed to the word

It also builds the reel as an editable CapCut draft, so I could keep tweaking the order myself.

[![30 second demo](demo/poster.jpg)](demo/showreel_30s.mp4)

**[Watch the 30-second demo](demo/showreel_30s.mp4)**: the first five clips of the reel, exactly as the pipeline rendered them.

![12 of the 13 clips in the reel](demo/contact_sheet.jpg)

## Run it

You need Python 3.10+, `ffmpeg`/`ffprobe` on your PATH, and one whisper backend:

```bash
git clone https://github.com/Ssstars/claude-comedy-showreel.git
cd claude-comedy-showreel
pip install -r requirements.txt      # mlx-whisper (Apple silicon) + Pillow
# not on a Mac? pip install faster-whisper   (or openai-whisper)
```

Then, from any folder (everything goes into `./work/`):

```bash
# 1. find every video once (CapCut's folders on macOS; point it at any folders you like)
python3 inventory.py "~/Movies/CapCut/User Data/Projects/com.lveditor.draft" \
                     "~/Movies/CapCut/User Data/Cloud files" ~/Movies/CapCut

# 2. transcribe (resumable, shortest files first)
python3 transcribe.py

# 3. split the transcripts into 4 batches, one per agent
python3 make_batches.py --n 4

# 4. Claude scores the jokes: see "The Claude part" below. Output: work/picks/b0.json ... b3.json

# 5-6. dedupe, then cut every pick into its own clip + thumbnail
python3 merge_picks.py
python3 cut.py
python3 contact_sheet.py              # optional: one image of every clip

# 7. pick your running order, trim each clip to its first and last word
python3 tighten.py 012,026,014,015,020,019,005

# 8. render
python3 render_reel.py --title "YOUR NAME" --subtitle "comedy reel" --end "yoursite.com"
```

`work/showreel.mp4` is the reel. `work/clips/` holds every pick as its own file, named `<id>_s<score>_<first words>.mp4`, so sorting by name sorts by quality. `work/clip_index.csv` lists all of them with the quote, the reason it's funny and the source file.

**Optional:** send the reel to CapCut as an editable draft. This needs [capcut-drafts-from-code](https://github.com/Ssstars/capcut-drafts-from-code) and VectCutAPI. Quit CapCut first.

```bash
~/VectCutAPI/venv/bin/python to_capcut.py --name "My showreel" \
    --capcut-repo ~/capcut-drafts-from-code --vectcut ~/VectCutAPI
```

### The Claude part

Step 4 is where the jokes get found. Open Claude Code in the folder that holds `work/` and either:

- install the skill (`cp -r claude-comedy-showreel ~/.claude/skills/comedy-showreel`) and say "make me a showreel from my CapCut footage", or
- run it by hand. Edit the "About the creator" line at the top of `AGENT_INSTRUCTIONS.md`, then ask:

  > Spawn 4 subagents in parallel. Agent N reads work/batches/bN.txt and AGENT_INSTRUCTIONS.md, follows the instructions, and writes work/picks/bN.json.

Each agent reads every transcript in its batch and returns a scored list. A pick looks like:

```json
{"file": "3f9c1a7b2e04", "start": 0, "end": 5.57,
 "quote": "And then he said, how do guerrillas do marketing? And so then the date was over.",
 "why": "Tight bad-date punchline", "score": 5, "speaker_guess": "me"}
```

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

## How I made it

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

## Gotchas

- **A score is a guess about a transcript, not about the video.** Agents only read text. They can't see that a joke lands on a facial expression, or that the speaker isn't you. Always look at the contact sheet before choosing.
- **Whisper doesn't hear the same line the same way twice.** The first pass wrote "guerrillas", and the word-level pass on the same clip wrote "gorillas". `tighten.py` matches the quote's first two words and last word, and falls back to the clip's edge when it can't find them, so check any clip whose in point comes back as 0.00.
- **Segment timestamps are loose.** They often start mid-breath or run into the next line. That's why `tighten.py` re-transcribes with word timing, and why `cut.py` leaves handles.
- **Files of 3 seconds or less are skipped** by `transcribe.py`. Lower `--min-seconds` if your jokes are shorter than that.
- **Mixed loudness.** A whisper next to a yell sounds broken. `render_reel.py` runs `loudnorm` per clip, so every clip arrives at the same level.
- **Fonts in drawtext.** Colons, apostrophes and percent signs in titles break ffmpeg's drawtext. `render_reel.py` escapes them, and turns straight apostrophes into curly ones.
- **ffprobe sometimes dies with EINTR** under load on macOS. `inventory.py` retries 5 times.
- **Disk space.** `cut.py` re-encodes every pick. 367 clips came to 2.8 GB. `cut.py --min-score 4` skips the 3s.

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
```

## Credits

Built with Claude Code, [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) and ffmpeg. The CapCut step uses [VectCutAPI](https://github.com/sun-guannan/VectCutAPI).

## License

The code is MIT. The demo video and images are my own work and aren't covered by the MIT license: please don't reuse them. Made by [Renée Shaw](https://reneeshaw.co).
