"""Data, RAG, question bank, SQL sandbox (MCP) and tool error handling."""
import json

from interviewace import mcp_client
from interviewace import question_bank as qb
from interviewace.knowledge import kb
from interviewace.tools import recommend_dsa_problems, search_interview_notes


def test_rag_finds_and_rejects():
    r = kb().search("customers without orders left join", domain="dbms")
    assert r["found"] and r["results"][0]["source"].startswith("dbms.md")
    assert kb().search("best biryani recipe in lahore")["found"] is False
    assert kb().search("kya hai binary search")["found"] is True


def test_public_question_hides_rubric():
    v = qb.public_view(qb.get("dsa-01"))
    assert "key_points" not in v and "reference_answer" not in v
    assert v["practice_link"]["url"].startswith("https://leetcode.com/problems/")


def test_pick_skips_asked_and_validates():
    q = qb.pick("dbms", topic="joins", exclude={"dbms-06"})
    assert q["id"] != "dbms-06" and q["domain"] == "dbms"
    try:
        qb.pick("cooking")
        raise AssertionError
    except ValueError:
        pass


def test_dsa_links_are_curated_only():
    out = json.loads(recommend_dsa_problems.invoke({"topic": "linked lists", "difficulty": "easy"}))
    assert all(p["url"].startswith("https://leetcode.com/problems/") for p in out["problems"])
    err = json.loads(recommend_dsa_problems.invoke({"topic": "quantum knitting"}))
    assert "error" in err and "available_topics" in err


def test_tool_input_validation_returns_error_object():
    out = json.loads(search_interview_notes.invoke({"query": "x" * 600}))
    assert "error" in out and "hint" in out


def test_sql_sandbox_security_and_reference_check():
    ok = mcp_client.call("run_readonly_query", {"query": "SELECT name FROM customers ORDER BY id LIMIT 2"})
    assert ok["rows"] == [["Nadia Traders"], ["Kamran Stores"]]
    for bad in ["DELETE FROM customers", "SELECT 1; DROP TABLE orders", "PRAGMA writable_schema=1",
                "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT count(*) FROM c"]:
        assert "error" in mcp_client.call("run_readonly_query", {"query": bad}), bad
    good = mcp_client.call("check_query_against_reference", {"question_id": "dbms-08",
                           "query": "SELECT name FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)"})
    assert good["matches"] is True and "reference_query" not in json.dumps(good)
    assert mcp_client.call("check_query_against_reference", {"question_id": "dbms-10",
                           "query": "SELECT MAX(salary) FROM employees"})["matches"] is False


def test_mcp_tools_discovered_as_langchain_tools():
    names = {t.name for t in mcp_client.load_tools()}
    assert {"describe_database", "run_readonly_query", "check_query_against_reference"} <= names
