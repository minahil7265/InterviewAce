"""Verified question bank (data/question_bank.json) and curated DSA problem links."""
from __future__ import annotations

import json
from functools import lru_cache

from interviewace.config import DSA_PROBLEMS, QUESTION_BANK

DOMAINS = ["dsa", "dbms", "system_design", "hr"]
LEVELS = ["easy", "medium", "hard"]


@lru_cache(maxsize=1)
def questions() -> list[dict]:
    return json.loads(QUESTION_BANK.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def dsa_problems() -> list[dict]:
    return json.loads(DSA_PROBLEMS.read_text(encoding="utf-8"))


def get(question_id: str) -> dict | None:
    return next((q for q in questions() if q["id"] == question_id), None)


def public_view(q: dict) -> dict:
    """What the candidate may see: never the rubric or reference answer."""
    out = {k: q[k] for k in ("id", "domain", "topic", "difficulty", "type", "question")}
    if q["type"] == "sql":
        out["note"] = "Write a SQL query for the sample company database (tables: departments, employees, projects, employee_projects, customers, orders)."
    if q.get("related_problem"):
        p = next((p for p in dsa_problems() if p["title"] == q["related_problem"]), None)
        if p:
            out["practice_link"] = {"title": p["title"], "url": p["url"], "verified": p["verified"]}
    return out


# Words candidates use for a topic → the topic names used in the bank.
TOPIC_SYNONYMS = {
    "recursion tree": ["recursion tree", "recursion"], "recursive": ["recursion", "recursion tree"],
    "recursion": ["recursion", "recursion tree", "backtracking"], "backtrack": ["backtracking"],
    "memo": ["dynamic programming", "recursion tree"], "dp": ["dynamic programming"],
    "dynamic": ["dynamic programming"], "big o": ["complexity"], "time complexity": ["complexity", "recursion tree"],
    "hash": ["hashing"], "map": ["hashing"], "dictionary": ["hashing"], "bst": ["trees"], "binary tree": ["trees"],
    "tree": ["trees"], "bfs": ["graphs"], "dfs": ["graphs"], "graph": ["graphs"], "topological": ["graphs"],
    "linked": ["linked lists"], "stack": ["stacks"], "queue": ["stacks"], "heap": ["heaps"], "priority": ["heaps"],
    "sort": ["sorting"], "binary search": ["searching"], "search": ["searching"], "window": ["sliding window"],
    "interval": ["greedy"], "greedy": ["greedy"],
    "sql": ["joins", "aggregation", "subqueries", "window functions", "self join"], "query": ["joins", "aggregation"],
    "join": ["joins", "self join"], "group by": ["aggregation"], "normal": ["normalization"], "nf": ["normalization"],
    "acid": ["transactions"], "isolation": ["transactions"], "index": ["indexing"], "key": ["keys"], "er": ["er diagrams"],
    "cache": ["caching"], "load balanc": ["scaling"], "scal": ["scaling"], "shard": ["databases"], "replic": ["databases"],
    "cap": ["consistency"], "queue system": ["messaging"], "kafka": ["messaging"], "rate limit": ["rate limiting"],
    "url": ["url shortener"], "chat": ["chat"], "feed": ["news feed"],
    "intro": ["introduction"], "yourself": ["introduction"], "strength": ["strengths"], "weakness": ["weaknesses"],
    "conflict": ["teamwork"], "team": ["teamwork"], "mistake": ["failure"], "fail": ["failure"], "project": ["project"],
    "why": ["motivation"], "online": ["etiquette"], "etiquette": ["etiquette"],
}


def topics(domain: str) -> list[str]:
    return sorted({q["topic"] for q in questions() if q["domain"] == domain})


def topic_matches(requested: str, q_topic: str) -> float:
    """3 = exact, 2 = contains, 1.x = synonym (a longer, more specific phrase scores higher), 0 = no match."""
    r, t = requested.lower().strip(), q_topic.lower()
    if r == t:
        return 3
    if r in t or t in r:
        return 2
    best = 0.0
    for word, targets in TOPIC_SYNONYMS.items():
        if word in r and t in targets:
            best = max(best, 1 + len(word) / 100)
    return best


def pick(domain: str, topic: str | None = None, difficulty: str | None = None,
         exclude: set[str] | None = None) -> dict | None:
    """Choose an unasked question. If a topic is given, ONLY questions on that topic (or a synonym of it)
    are returned; there is never a silent switch to an unrelated topic. Returns None when nothing fits."""
    if domain not in DOMAINS:
        raise ValueError(f"domain must be one of {DOMAINS}")
    if difficulty and difficulty not in LEVELS:
        raise ValueError(f"difficulty must be one of {LEVELS}")
    exclude = exclude or set()
    pool = [q for q in questions() if q["domain"] == domain and q["id"] not in exclude]
    if topic:
        scored = [(topic_matches(topic, q["topic"]), q) for q in pool]
        pool = [q for m, q in sorted(scored, key=lambda x: -x[0]) if m > 0]
    if not pool:
        return None
    if difficulty:
        exact = [q for q in pool if q["difficulty"] == difficulty]
        if exact:
            return exact[0]
        # nearest difficulty on the same topic
        return sorted(pool, key=lambda q: abs(LEVELS.index(q["difficulty"]) - LEVELS.index(difficulty)))[0]
    return pool[0]


def shift(difficulty: str, step: int) -> str:
    i = max(0, min(len(LEVELS) - 1, LEVELS.index(difficulty) + step))
    return LEVELS[i]
