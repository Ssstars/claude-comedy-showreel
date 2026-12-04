# Task: find showreel-worthy funny clips

<!-- Fill this in before you run the agents. Two or three lines is enough. -->
**About the creator:** I'm a comedic content creator. These are whisper transcripts of my footage: talking-head sketches, skits, vlogs, raw takes and exported edits. Most of the time the speaker is me, but some clips feature other people (colleagues, friends, interviewees).

Read your batch file fully. Each file starts with a `=== FILE <id> | <label> | <length> | <WxH> ===` header, then one transcript segment per line as `[start-end] text`.

Find moments that would work in a **comedy showreel**:

- **Funny:** a punchline, an absurd line, deadpan, a roast, a character bit, a self-own, a great reaction.
- **No context needed:** a stranger seeing only this 3 to 15 second clip gets the joke. Penalise anything that needs setup or inside knowledge.
- **Probably the creator speaking:** a solo talking-head monologue, first-person "I", the creator's character voice. Mark `speaker_guess`.
- **Self-contained:** start and end on clean sentence boundaries. Clip length 2 to 15 s (max 20 s). Use the segment timestamps and pad about 0.3 s.

Skip product explainers, ad reads, straight information, flubbed takes (unless the flub itself is funny), and anything that is only setup.

Duplicates are expected (a raw take and the exported edit of the same joke). Include both, and when you spot one, say so in `notes`.

Score 1 to 5:

- 5 = would open the reel
- 4 = strong
- 3 = decent filler

Only return score 3 or above. Be picky but thorough: aim for every genuinely good moment, which may be 10 to 40 per batch.

Write a JSON array to `work/picks/<batchname>.json` (for example `work/picks/b0.json`). Each item:

```json
{"file": "<FILE id>", "label": "<label from header>", "start": 12.3, "end": 18.9,
 "quote": "exact transcript text", "why": "one line on why it's funny standalone",
 "score": 4, "speaker_guess": "me|other|unsure", "notes": ""}
```

Then reply with only the count of picks and your top 5 quotes.
