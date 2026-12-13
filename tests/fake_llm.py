"""Test double for the chat model (used ONLY by the automated tests, never by the app).

`policy(messages, tool_names)` returns the next AIMessage, so a test can script the agent's
choices; with_structured_output returns `grade` (a dict) as the Grade model.
"""
from __future__ import annotations

import uuid
from typing import Any, Callable, Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda
from langchain_core.utils.function_calling import convert_to_openai_tool


def call(name: str, **args) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": "c_" + uuid.uuid4().hex[:8], "type": "tool_call"}])


def default_policy(messages: list[BaseMessage], tools: list[str]) -> AIMessage:
    last = messages[-1]
    if isinstance(last, ToolMessage):
        return AIMessage(content=f"Done ({last.name}): {str(last.content)[:300]}")
    text = next((m.text for m in reversed(messages) if isinstance(m, HumanMessage)), "").lower()
    if "delete my progress" in text and "clear_my_progress" in tools:
        return call("clear_my_progress")
    if text.startswith("answer ") and "evaluate_answer" in tools:
        qid, ans = text[7:].split(":", 1)
        return call("evaluate_answer", question_id=qid.strip(), answer=ans.strip())
    if "question" in text and "get_practice_question" in tools:
        dom = next((d for k, d in (("dbms", "dbms"), ("sql", "dbms"), ("system design", "system_design"), ("hr", "hr"))
                    if k in text), "dsa")
        import re as _re
        m = _re.search(r"about ([a-z ]+?)[.?]?$", text)
        return call("get_practice_question", domain=dom, **({"topic": m.group(1).strip()} if m else {}))
    if "explain" in text and "search_interview_notes" in tools:
        return call("search_interview_notes", query=text)
    if "progress" in text:
        return call("get_my_progress")
    if "sql" in text and "run_readonly_query" in tools:
        return call("run_readonly_query", query="SELECT name FROM customers ORDER BY id LIMIT 2")
    return AIMessage(content="Hello! Which domain would you like to practise?")


class FakeChatModel(BaseChatModel):
    policy: Callable = default_policy
    grade: dict = {"technical_score": 8, "communication_score": 7, "covered_points": ["a"], "missing_points": ["b"],
                   "verdict": "strong", "feedback": "Good.", "improved_answer": "Model answer."}
    tool_names: list[str] = []

    @property
    def _llm_type(self) -> str:
        return "fake"

    def bind_tools(self, tools: Sequence[Any], **kw):
        return self.model_copy(update={"tool_names": [convert_to_openai_tool(t)["function"]["name"] for t in tools]})

    structured: dict = {"Judgement": {"correctness": 4, "helpfulness": 4, "reasoning": "Meets most criteria."}}

    def with_structured_output(self, schema, **kw):
        data = self.structured.get(schema.__name__, self.grade)
        return RunnableLambda(lambda _msgs: schema(**data))

    def _generate(self, messages, stop=None, run_manager=None, **kw) -> ChatResult:
        if isinstance(messages[-1], HumanMessage) and "summar" in messages[-1].text.lower()[:200]:
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content="Summary of earlier turns."))])
        return ChatResult(generations=[ChatGeneration(message=self.policy(messages, self.tool_names))])
