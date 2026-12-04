"""One transcribe() for three whisper backends.

auto picks the first that imports:
  mlx       mlx-whisper, fastest on Apple silicon (what I used)
  faster    faster-whisper, CPU or NVIDIA
  openai    openai-whisper, the original

Returns [{"s": start, "e": end, "t": text, "words": [{"word", "start", "end"}]}].
"""
import os

MODELS = {
    "mlx": "mlx-community/whisper-large-v3-turbo",
    "faster": "large-v3-turbo",
    "openai": "turbo",
}
_cache = {}


def pick_backend(name="auto"):
    if name != "auto":
        return name
    for b, mod in (("mlx", "mlx_whisper"), ("faster", "faster_whisper"), ("openai", "whisper")):
        try:
            __import__(mod)
            return b
        except ImportError:
            continue
    raise SystemExit("No whisper backend installed. pip install mlx-whisper (Apple silicon), "
                     "faster-whisper, or openai-whisper.")


def transcribe(path, backend="auto", words=False, model=None):
    b = pick_backend(backend)
    m = model or os.environ.get("WHISPER_MODEL") or MODELS[b]
    if b == "mlx":
        import mlx_whisper
        r = mlx_whisper.transcribe(path, path_or_hf_repo=m, word_timestamps=words,
                                   condition_on_previous_text=False)
        segs = r["segments"]
    elif b == "faster":
        from faster_whisper import WhisperModel
        if m not in _cache:
            _cache[m] = WhisperModel(m, compute_type="auto")
        it, _ = _cache[m].transcribe(path, word_timestamps=words, condition_on_previous_text=False)
        segs = [{"start": s.start, "end": s.end, "text": s.text,
                 "words": [{"word": w.word, "start": w.start, "end": w.end} for w in (s.words or [])]}
                for s in it]
    else:
        import whisper
        if m not in _cache:
            _cache[m] = whisper.load_model(m)
        segs = _cache[m].transcribe(path, word_timestamps=words,
                                    condition_on_previous_text=False)["segments"]
    out = []
    for s in segs:
        out.append({"s": round(s["start"], 2), "e": round(s["end"], 2), "t": s["text"].strip(),
                    "words": [{"word": w["word"], "start": w["start"], "end": w["end"]}
                              for w in s.get("words") or []]})
    return out
