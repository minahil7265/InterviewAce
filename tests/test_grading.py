"""The adaptive grading graph: every conditional edge."""
import pytest

from interviewace import question_bank as qb
from interviewace.grading import grader_graph


def run(fake, qid, answer, verdict, score=6):
    fake.grade = {**fake.grade, "verdict": verdict, "technical_score": score, "missing_points": ["hash map", "O(n)"]}
    return grader_graph.invoke({"question": qb.get(qid), "answer": answer, "language": "English", "exclude": []})


@pytest.mark.parametrize("verdict,action", [("strong", "harder_question"), ("incomplete", "follow_up"),
                                            ("partial", "simpler_question"), ("incorrect", "explain_and_retry"),
                                            ("vague", "clarify")])
def test_routes(fake, verdict, action):
    out = run(fake, "dsa-01", "I would loop over all pairs of numbers and check the sum", verdict)
    assert out["next_action"] == action


def test_harder_goes_up_a_level(fake):
    out = run(fake, "dsa-01", "use a hash map storing seen values, O(n) time", "strong", 9)
    assert out["next_question"]["difficulty"] in ("medium", "hard") and out["next_question"]["id"] != "dsa-01"


def test_explain_uses_rag(fake):
    out = run(fake, "dbms-02", "normalization means making tables bigger", "incorrect", 2)
    assert out["explanation"] and out["explanation"][0]["source"].startswith("dbms.md")


def test_short_answer_goes_to_clarify_without_grading(fake):
    out = run(fake, "hr-01", "idk", "strong")
    assert out["next_action"] == "clarify" and "grade" not in out


def test_sql_answer_is_executed_and_wrong_sql_cannot_be_strong(fake):
    out = run(fake, "dbms-10", "SELECT MAX(salary) FROM employees", "strong", 9)
    assert out["sql_check"]["matches"] is False
    assert out["grade"]["verdict"] == "incomplete" and out["grade"]["technical_score"] <= 7
