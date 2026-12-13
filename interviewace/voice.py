"""Speech-to-text for voice answers.

Why Whisper: a general chat model often mishears technical terms ("hash map", "SELECT", "BFS") and mixed
English/Urdu speech. Whisper is a dedicated speech model; on Groq it is fast and has a free tier.
Steps: 1) check the recording (too short / too quiet), 2) transcribe with Whisper using a vocabulary
prompt of interview terms, 3) if the text came out in Urdu script, convert it to Roman Urdu (technical
terms stay in English) so the grader and the candidate see the same text. The candidate always
reviews and edits the transcript before it is sent.

STT_MODEL in .env:  groq:whisper-large-v3-turbo (default when GROQ_API_KEY is set),
groq:whisper-large-v3 (slower, a little more accurate), or "chat" to use the main chat model.
"""
from __future__ import annotations

import array
import base64
import io
import os
import re
import wave

from interviewace.config import get_model

VOCAB = ("Software engineering interview answer in English, Urdu or Roman Urdu. Terms: array, hash map, hash set, "
         "linked list, stack, queue, heap, binary search, binary tree, BST, recursion, recursion tree, base case, "
         "memoization, dynamic programming, backtracking, BFS, DFS, graph, Big O, O(n log n), sliding window, two pointers, "
         "SQL, SELECT, JOIN, LEFT JOIN, GROUP BY, HAVING, primary key, foreign key, normalization, 3NF, ACID, index, "
         "transaction, system design, load balancer, cache, Redis, sharding, replication, API, STAR method.")
URDU_SCRIPT = re.compile(r"[؀-ۿ]")
# Whisper sometimes "hears" these on silence
HALLUCINATIONS = re.compile(r"^\s*(thanks? (you )?for watching|thank you\.?|subscribe|\.+)\s*$", re.I)


def stt_model() -> str:
    m = os.getenv("STT_MODEL", "").strip()
    if m:
        return m
    return "groq:whisper-large-v3-turbo" if os.getenv("GROQ_API_KEY") else "chat"


def audio_stats(data: bytes) -> dict:
    """Duration (s) and loudness (RMS 0-1) of a 16-bit PCM WAV file."""
    try:
        with wave.open(io.BytesIO(data)) as w:
            frames = w.readframes(w.getnframes())
            dur = w.getnframes() / float(w.getframerate() or 1)
            if w.getsampwidth() != 2 or not frames:
                return {"duration": dur, "rms": None}
            a = array.array("h", frames)
            step = max(1, len(a) // 50000)
            sample = a[::step]
            rms = (sum(x * x for x in sample) / len(sample)) ** 0.5 / 32768
            return {"duration": round(dur, 2), "rms": round(rms, 4)}
    except Exception:
        return {"duration": None, "rms": None}


def check_recording(stats: dict) -> str | None:
    if stats.get("duration") is not None and stats["duration"] < 1.0:
        return "The recording is shorter than a second. Hold the button and speak your full answer."
    if stats.get("rms") is not None and stats["rms"] < 0.004:
        return "The recording is almost silent. Check that the right microphone is selected and speak closer to it."
    return None


def to_roman_urdu(text: str) -> str:
    """Convert Urdu-script text to Roman Urdu; English technical terms stay in English."""
    res = get_model(temperature=0).invoke([
        ("system", "Rewrite the user's text in Roman Urdu (Urdu written with English letters, as Pakistani students type). "
                   "Keep English technical terms in English. Do not translate, add, remove or correct anything. Return only the text."),
        ("human", text)])
    return (res.text if isinstance(res.text, str) else str(res.content)).strip()


def _groq(data: bytes, model: str, language: str | None) -> str:
    from groq import Groq

    client = Groq()
    kw = {"file": ("answer.wav", data), "model": model, "prompt": VOCAB, "temperature": 0.0, "response_format": "text"}
    if language:
        kw["language"] = language
    out = client.audio.transcriptions.create(**kw)
    return (out if isinstance(out, str) else getattr(out, "text", str(out))).strip()


def _chat(data: bytes, language: str | None) -> str:
    lang = {"en": "English", "ur": "Urdu (write it in Roman Urdu)"}.get(language or "", "English, Urdu or a mix (write Urdu in Roman Urdu)")
    res = get_model(temperature=0).invoke([{"role": "user", "content": [
        {"type": "text", "text": f"Transcribe this spoken interview answer word for word. Language: {lang}. {VOCAB} "
                                 "Write technical terms and code keywords correctly. Do not summarise, answer or add anything. "
                                 "If a part is unclear write [unclear]. Return only the transcript."},
        {"type": "audio", "base64": base64.b64encode(data).decode(), "mime_type": "audio/wav"}]}])
    return (res.text if isinstance(res.text, str) else str(res.content)).strip()


def transcribe(data: bytes, language: str = "auto") -> dict:
    """language: 'auto' | 'en' | 'ur'. Returns {text, provider, warning}."""
    stats = audio_stats(data)
    warning = check_recording(stats)
    if warning and stats.get("duration") is not None and stats["duration"] < 1.0:
        return {"text": "", "provider": None, "warning": warning}
    lang = None if language == "auto" else language
    model = stt_model()
    if model.startswith("groq:"):
        text, provider = _groq(data, model.split(":", 1)[1], lang), f"Whisper ({model.split(':', 1)[1]}) on Groq"
    else:
        text, provider = _chat(data, lang), "chat model"
    if HALLUCINATIONS.match(text or ""):
        return {"text": "", "provider": provider, "warning": "No clear speech was detected. Please try again."}
    if URDU_SCRIPT.search(text or ""):
        text = to_roman_urdu(text)
    return {"text": text, "provider": provider, "warning": warning, "stats": stats}
