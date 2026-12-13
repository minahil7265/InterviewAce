"""Agent loop, short-term memory (threads), long-term store, HITL, PII, isolation, injection guard."""
import json

from interviewace import agent as A
from interviewace import memory


def events(ag, uid, tid, msg=None, dec=None):
    return list(A.stream(uid, tid, msg, dec, ag=ag))


def test_question_then_answer_is_graded_and_saved(ag):
    ev = events(ag, "alice", "t1", "give me a dbms question")
    assert any(e["type"] == "tool_call" and e["name"] == "get_practice_question" for e in ev)
    ev = events(ag, "alice", "t1", "answer dbms-01: a primary key uniquely identifies a row; a foreign key references it")
    assert any(e["type"] == "tool_result" and e["name"] == "evaluate_answer" for e in ev)
    assert any(e["type"] == "token" for e in ev)
    assert memory.readiness(memory.store(), "alice")["total_answers"] == 1


def test_thread_memory_and_isolation(ag):
    events(ag, "bob", "a", "hello")
    events(ag, "bob", "a", "hello again")
    msgs, _ = A.history("bob", "a", ag=ag)
    assert sum(1 for m in msgs if m["role"] == "user") == 2
    assert A.history("bob", "b", ag=ag)[0] == []          # another thread
    assert A.history("carol", "a", ag=ag)[0] == []        # same thread name, other user


def test_long_term_memory_crosses_threads(ag):
    memory.save_profile(memory.store(), "dina", target_role="Data Engineer")
    ev = events(ag, "dina", "new-thread", "show my progress")
    res = next(e for e in ev if e["type"] == "tool_result" and e["name"] == "get_my_progress")
    assert json.loads(res["content"])["profile"]["target_role"] == "Data Engineer"


def test_hitl_blocks_until_approved(ag):
    memory.add_evaluation(memory.store(), "erin", {"domain": "dsa", "topic": "x", "technical_score": 5})
    ev = events(ag, "erin", "t", "please delete my progress")
    assert any(e["type"] == "interrupt" for e in ev)
    assert memory.readiness(memory.store(), "erin")["total_answers"] == 1     # nothing deleted yet
    events(ag, "erin", "t", dec={"type": "reject", "message": "no"})
    assert memory.readiness(memory.store(), "erin")["total_answers"] == 1
    events(ag, "erin", "t", "please delete my progress")
    events(ag, "erin", "t", dec={"type": "approve"})
    assert memory.readiness(memory.store(), "erin")["total_answers"] == 0


def test_pii_is_redacted_before_the_model(ag):
    events(ag, "fay", "t", "hi, my email is fay@example.com and phone 0300-1234567")
    msgs, _ = A.history("fay", "t", ag=ag)
    first = msgs[0]["content"]
    assert "fay@example.com" not in first and "0300-1234567" not in first


def test_tool_output_wrapped_as_untrusted(ag):
    ev = events(ag, "gus", "t", "explain normalization")
    res = next(e for e in ev if e["type"] == "tool_result")
    assert res["content"].startswith("<tool_data")
