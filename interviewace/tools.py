"""Custom tools. The user identity always comes from the runtime context (never from model
arguments), so one candidate can never read or change another candidate's data.

Error handling: every tool validates its inputs and returns {"error": "...", "hint": "..."} instead
of raising, so the agent can explain the problem or retry with corrected arguments.
"""
from __future__ import annotations

import functools
import json
from dataclasses import dataclass
from typing import Literal

from langchain.tools import ToolRuntime, tool

from interviewace import memory
from interviewace import question_bank as qb
from interviewace.grading import grader_graph
from interviewace.knowledge import kb

Domain = Literal["dsa", "dbms", "system_design", "hr"]
Difficulty = Literal["easy", "medium", "hard"]


@dataclass
class Context:
    user_id: str
    thread_id: str = "default"


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False, default=str)


def safe(fn):
    """Turn any exception into a clear error object for the model."""

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except ValueError as e:
            return _j({"error": str(e), "hint": "Fix the arguments and call the tool again."})
        except Exception as e:  # noqa: BLE001
            return _j({"error": f"{type(e).__name__}: {str(e)[:300]}",
                       "hint": "Tell the user this step failed; do not invent a result."})

    return wrapper


def _uid(runtime: ToolRuntime) -> str:
    ctx = runtime.context
    uid = getattr(ctx, "user_id", None) if ctx is not None else None
    if not uid:
        raise ValueError("No signed-in user.")
    return uid


# ------------------------------------------------------------------ 1. RAG
@tool
@safe
def search_interview_notes(query: str, domain: Domain | None = None) -> str:
    """Search InterviewAce's curated interview notes (DSA, DBMS/SQL, System Design, HR/Behavioral) and
    return the most relevant sections with their source. Use it before explaining a concept so the
    explanation is grounded. Returns found=false when the notes do not cover the topic: then say so."""
    if not query or len(query) > 500:
        raise ValueError("query must be 1-500 characters.")
    return _j(kb().search(query, domain=domain, k=3))


# ------------------------------------------------------------------ 2. question bank
@tool
@safe
def get_practice_question(domain: Domain, runtime: ToolRuntime, topic: str | None = None,
                          difficulty: Difficulty | None = None) -> str:
    """Get the next verified practice question for a domain (dsa, dbms, system_design, hr), optionally
    for a topic (e.g. 'joins', 'graphs', 'caching', 'weaknesses') and difficulty (easy, medium, hard).
    Questions the candidate has already been asked are skipped. With a topic, only questions on that topic are
    returned; if none exist you get an error with the available topics (never substitute another topic).
    Returns the question id: keep it, because evaluate_answer needs it. The rubric and model answer are hidden from the candidate."""
    uid = _uid(runtime)
    st = runtime.store
    asked = memory.asked_ids(st, uid)
    q = qb.pick(domain, topic=topic, difficulty=difficulty, exclude=asked)
    if q is None and topic and qb.pick(domain, topic=topic) is not None:
        return _j({"error": f"The candidate has already answered every {domain} question on '{topic}'.",
                   "available_topics": qb.topics(domain),
                   "hint": "Say so, offer to explain the topic with search_interview_notes, or offer a related topic."})
    if q is None and topic:
        return _j({"error": f"The question bank has no {domain} question on '{topic}'.",
                   "available_topics": qb.topics(domain),
                   "hint": "Do NOT give a question on another topic without asking. Tell the candidate, offer to explain "
                           "the topic (search_interview_notes) and let them pick one of the available topics."})
    if q is None:
        return _j({"error": f"No unasked {domain} questions left.",
                   "hint": "Offer another domain, or tell the user they finished this question bank."})
    memory.mark_asked(st, uid, q["id"])
    return _j({"question": qb.public_view(q),
               "instructions": "Ask the candidate this question exactly; do not reveal the answer."})


# ------------------------------------------------------------------ 3. DSA links
@tool
@safe
def recommend_dsa_problems(topic: str, difficulty: Difficulty | None = None, limit: int = 3) -> str:
    """Recommend curated coding problems with direct links to the original platform (LeetCode) for a DSA
    topic such as 'arrays', 'hashing', 'two pointers', 'sliding window', 'stacks', 'linked lists', 'trees',
    'graphs', 'dynamic programming', 'recursion', 'searching', 'sorting' or 'sql'. Only return these links;
    never make up a URL. The candidate solves the problem on the original site."""
    t = topic.lower().strip()
    scored = [(qb.topic_matches(t, p["topic"]), p) for p in qb.dsa_problems()]
    top = max((sc for sc, _ in scored), default=0)
    probs = [p for sc, p in scored if sc > 0 and sc == top]  # only the most specific topic match
    if difficulty:
        probs = [p for p in probs if p["difficulty"] == difficulty] or probs
    if not probs:
        topics = sorted({p["topic"] for p in qb.dsa_problems()})
        return _j({"error": f"No curated problems for '{topic}'.", "available_topics": topics})
    return _j({"problems": probs[: max(1, min(limit, 6))]})


# ------------------------------------------------------------------ 4. adaptive grading (LangGraph)
@tool
@safe
def evaluate_answer(question_id: str, answer: str, runtime: ToolRuntime) -> str:
    """Grade the candidate's answer to a practice question against its hidden rubric, using the adaptive
    grading workflow. SQL answers are also executed in the read-only SQL sandbox and compared with the
    reference result. Returns scores (0-10), covered and missing points, feedback, an improved answer,
    and the NEXT ACTION chosen by the adaptive rules (harder question, follow-up, simpler question,
    explanation and retry, or clarification). Pass the candidate's answer exactly as written."""
    uid = _uid(runtime)
    q = qb.get(question_id)
    if q is None:
        raise ValueError(f"Unknown question_id '{question_id}'. Use the id returned by get_practice_question.")
    if not answer or len(answer) > 6000:
        raise ValueError("answer must be 1-6000 characters.")
    st = runtime.store
    prof = memory.get_profile(st, uid)
    out = grader_graph.invoke({"question": q, "answer": answer, "language": prof["language"],
                               "exclude": sorted(memory.asked_ids(st, uid))})
    g = out.get("grade")
    if g:
        memory.add_evaluation(st, uid, {"question_id": q["id"], "domain": q["domain"], "topic": q["topic"],
                                        "difficulty": q["difficulty"], "technical_score": g["technical_score"],
                                        "communication_score": g["communication_score"], "verdict": g["verdict"],
                                        "missing_points": g["missing_points"]})
    nq = out.get("next_question")
    if nq and out.get("next_action") in ("harder_question", "simpler_question"):
        memory.mark_asked(st, uid, nq["id"])
    return _j({"question_id": q["id"], "grade": g, "sql_check": out.get("sql_check"),
               "next_action": out.get("next_action"), "next_question": nq,
               "explanation_from_notes": out.get("explanation"), "message": out.get("message"),
               "note": "Scores are practice estimates, not hiring decisions."})


# ------------------------------------------------------------------ 5-6. long-term memory
@tool
@safe
def get_my_progress(runtime: ToolRuntime) -> str:
    """Return the candidate's saved progress across all chats: readiness % per domain (DSA, DBMS,
    System Design, HR), number of answers, weak and strong topics, and their profile. Use it for
    progress questions and before writing a session report or a 7-day preparation plan."""
    uid = _uid(runtime)
    return _j({"profile": memory.get_profile(runtime.store, uid), **memory.readiness(runtime.store, uid)})


@tool
@safe
def update_my_profile(runtime: ToolRuntime, target_role: str | None = None, level: str | None = None,
                      language: Literal["English", "Roman Urdu", "Mixed"] | None = None,
                      focus_domains: list[Domain] | None = None) -> str:
    """Save the candidate's preparation profile so it is remembered in every future chat:
    target role (e.g. 'Backend Developer'), level (e.g. 'student', 'fresh graduate', '2 years'),
    preferred language (English, Roman Urdu or Mixed) and focus domains."""
    uid = _uid(runtime)
    if target_role and len(target_role) > 80:
        raise ValueError("target_role is too long.")
    return _j({"saved": memory.save_profile(runtime.store, uid, target_role=target_role, level=level,
                                             language=language, focus_domains=focus_domains)})


# ------------------------------------------------------------------ 7. sensitive (human approval)
@tool
@safe
def clear_my_progress(runtime: ToolRuntime) -> str:
    """Permanently delete the candidate's saved scores and asked-question history (the profile is kept).
    This requires the user's explicit approval in the UI before it runs."""
    n = memory.clear_progress(runtime.store, _uid(runtime))
    return _j({"deleted_records": n})


LOCAL_TOOLS = [search_interview_notes, get_practice_question, recommend_dsa_problems, evaluate_answer,
               get_my_progress, update_my_profile, clear_my_progress]
