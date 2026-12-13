"""Regression tests for: topic substitution (recursion tree → Two Sum), Roman Urdu search, voice pipeline."""
import io
import json
import math
import wave

from interviewace import question_bank as qb
from interviewace import voice
from interviewace.knowledge import kb


class _RT:
    def __init__(self, store):
        from interviewace.tools import Context
        self.context = Context(user_id="topic-user")
        self.store = store


def _tool(name):
    from interviewace import tools
    return getattr(tools, name).func


def test_recursion_tree_question_is_about_recursion_trees():
    from interviewace import memory
    out = json.loads(_tool("get_practice_question")(domain="dsa", topic="recursion tree", runtime=_RT(memory.store())))
    assert out["question"]["topic"] == "recursion tree"
    assert "Two Sum" not in json.dumps(out)


def test_unknown_topic_is_reported_not_substituted():
    from interviewace import memory
    out = json.loads(_tool("get_practice_question")(domain="dsa", topic="tries", runtime=_RT(memory.store())))
    assert "error" in out and "recursion tree" in out["available_topics"]
    assert qb.pick("dsa", topic="tries") is None


def test_synonyms_and_exact_topic_preference():
    assert qb.pick("dsa", topic="recursion tree")["topic"] == "recursion tree"
    assert qb.pick("dsa", topic="memoization")["topic"] in ("dynamic programming", "recursion tree")
    assert qb.pick("dbms", topic="sql")["type"] == "sql"
    assert qb.pick("dsa", topic="recursion tree", difficulty="hard")["difficulty"] == "hard"


def test_recursion_links_and_notes():
    out = json.loads(_tool("recommend_dsa_problems")(topic="recursion tree"))
    assert {p["title"] for p in out["problems"]} & {"Subsets", "Permutations", "Combination Sum"}
    r = kb().search("recursion tree kya hota hai")
    assert r["found"] and "Recursion trees" in r["results"][0]["source"]
    assert kb().search("biryani kaise banti hai")["found"] is False


def _wav(seconds=2.0, amp=0.3, rate=16000):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        n = int(seconds * rate)
        frames = b"".join(int(amp * 32767 * math.sin(2 * math.pi * 220 * i / rate)).to_bytes(2, "little", signed=True) for i in range(n))
        w.writeframes(frames)
    return buf.getvalue()


def test_voice_quality_checks():
    assert voice.check_recording(voice.audio_stats(_wav(0.5))) is not None          # too short
    assert "silent" in voice.check_recording(voice.audio_stats(_wav(2, amp=0.0)))  # silent
    assert voice.check_recording(voice.audio_stats(_wav(2))) is None


def test_voice_uses_whisper_and_romanises_urdu(monkeypatch):
    monkeypatch.setenv("STT_MODEL", "groq:whisper-large-v3-turbo")
    seen = {}

    def fake_groq(data, model, language):
        seen.update(model=model, language=language)
        return "ریکرشن ٹری میں base case ضروری ہے"

    monkeypatch.setattr(voice, "_groq", fake_groq)
    monkeypatch.setattr(voice, "to_roman_urdu", lambda t: "recursion tree mein base case zaroori hai")
    out = voice.transcribe(_wav(), "ur")
    assert seen == {"model": "whisper-large-v3-turbo", "language": "ur"}
    assert out["text"] == "recursion tree mein base case zaroori hai" and "Whisper" in out["provider"]


def test_voice_filters_silence_hallucination(monkeypatch):
    monkeypatch.setenv("STT_MODEL", "groq:whisper-large-v3-turbo")
    monkeypatch.setattr(voice, "_groq", lambda *a: "Thank you for watching")
    assert voice.transcribe(_wav(), "auto")["text"] == ""
