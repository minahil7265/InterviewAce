"""Memory.

Short-term: SqliteSaver checkpointer; every conversation is a thread_id, so each chat keeps its
own history and survives app restarts.
Long-term: SqliteStore, namespaced per user: ("users", <user_id>, "profile" | "evaluations" | "asked").
It holds the candidate profile (role, level, language) and every graded answer, which powers the
readiness score and lets a new chat know the candidate's weak topics.
"""
from __future__ import annotations

import sqlite3
import time
import uuid
from collections import defaultdict
from functools import lru_cache

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.store.sqlite import SqliteStore

from interviewace.config import CHECKPOINT_DB, STORE_DB

DOMAIN_NAMES = {"dsa": "DSA", "dbms": "DBMS", "system_design": "System Design", "hr": "HR / Behavioral"}


@lru_cache(maxsize=1)
def checkpointer() -> SqliteSaver:
    saver = SqliteSaver(sqlite3.connect(CHECKPOINT_DB, check_same_thread=False))
    saver.setup()
    return saver


@lru_cache(maxsize=1)
def store() -> SqliteStore:
    st = SqliteStore(sqlite3.connect(STORE_DB, check_same_thread=False, isolation_level=None))
    st.setup()
    return st


def ns(user_id: str, kind: str) -> tuple:
    return ("users", user_id, kind)


# ---------------------------------------------------------------- profile
DEFAULT_PROFILE = {"target_role": "Software Engineer", "level": "fresh graduate", "language": "English",
                   "focus_domains": ["dsa", "dbms", "system_design", "hr"]}


def get_profile(st, user_id: str) -> dict:
    item = st.get(ns(user_id, "profile"), "profile")
    return {**DEFAULT_PROFILE, **(item.value if item else {})}


def save_profile(st, user_id: str, **fields) -> dict:
    allowed = {"target_role", "level", "language", "focus_domains", "notes"}
    prof = {**get_profile(st, user_id), **{k: v for k, v in fields.items() if k in allowed and v not in (None, "")}}
    st.put(ns(user_id, "profile"), "profile", prof)
    return prof


# ---------------------------------------------------------------- asked questions (avoid repetition)
def asked_ids(st, user_id: str) -> set[str]:
    item = st.get(ns(user_id, "asked"), "ids")
    return set(item.value.get("ids", [])) if item else set()


def mark_asked(st, user_id: str, qid: str) -> None:
    ids = asked_ids(st, user_id) | {qid}
    st.put(ns(user_id, "asked"), "ids", {"ids": sorted(ids)})


# ---------------------------------------------------------------- evaluations
def add_evaluation(st, user_id: str, record: dict) -> str:
    key = f"{int(time.time() * 1000)}-{uuid.uuid4().hex[:6]}"
    st.put(ns(user_id, "evaluations"), key, {**record, "ts": time.time()})
    return key


def evaluations(st, user_id: str, limit: int = 200) -> list[dict]:
    items = st.search(ns(user_id, "evaluations"), limit=limit)
    return sorted((i.value for i in items), key=lambda v: v.get("ts", 0))


def readiness(st, user_id: str) -> dict:
    """Practice-based readiness per domain: mean technical score of the latest 5 answers, as %."""
    evs = evaluations(st, user_id)
    by_domain: dict[str, list[dict]] = defaultdict(list)
    for e in evs:
        by_domain[e["domain"]].append(e)
    domains = {}
    topic_scores: dict[tuple, list[float]] = defaultdict(list)
    for e in evs:
        topic_scores[(e["domain"], e["topic"])].append(e["technical_score"])
    for d, name in DOMAIN_NAMES.items():
        recent = by_domain.get(d, [])[-5:]
        domains[d] = {
            "name": name,
            "answered": len(by_domain.get(d, [])),
            "readiness_percent": round(sum(e["technical_score"] for e in recent) / len(recent) * 10) if recent else None,
        }
    weak = sorted(((sum(v) / len(v), d, t) for (d, t), v in topic_scores.items() if sum(v) / len(v) < 6))
    strong = sorted(((sum(v) / len(v), d, t) for (d, t), v in topic_scores.items() if sum(v) / len(v) >= 8), reverse=True)
    return {
        "domains": domains,
        "weak_topics": [{"domain": d, "topic": t, "avg_score": round(s, 1)} for s, d, t in weak[:6]],
        "strong_topics": [{"domain": d, "topic": t, "avg_score": round(s, 1)} for s, d, t in strong[:6]],
        "total_answers": len(evs),
        "note": "Readiness is a practice estimate from rubric scores, not a prediction of hiring.",
    }


def clear_progress(st, user_id: str) -> int:
    n = 0
    for kind in ("evaluations", "asked"):
        for item in st.search(ns(user_id, kind), limit=1000):
            st.delete(ns(user_id, kind), item.key)
            n += 1
    return n
