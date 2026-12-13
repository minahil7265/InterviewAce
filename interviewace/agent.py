"""Builds the InterviewAce agent and gives the UI a simple event stream.

Control flow: one main agent (create_agent) decides which tool to call next; the adaptive
grading decisions inside evaluate_answer are made by a fixed LangGraph graph (grading.py).
"""
from __future__ import annotations

from typing import Any, Iterator

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, ToolMessage
from langgraph.types import Command

from interviewace import mcp_client, memory
from interviewace.config import get_model
from interviewace.middleware import build_middleware
from interviewace.prompts import SYSTEM_PROMPT
from interviewace.tools import LOCAL_TOOLS, Context

MCP_TOOLS = {"describe_database", "run_readonly_query"}  # check_query_against_reference is used by the grader
_agent = None


def build_agent(checkpointer=None, store=None, mcp_tools: list | None = None):
    if mcp_tools is None:
        try:
            mcp_tools = mcp_client.load_tools(allow=MCP_TOOLS)
        except Exception as e:  # sandbox missing: the rest of the coach still works
            print(f"[InterviewAce] SQL sandbox (MCP) unavailable: {e}")
            mcp_tools = []
    return create_agent(
        model=get_model(),
        tools=LOCAL_TOOLS + mcp_tools,
        system_prompt=SYSTEM_PROMPT,
        middleware=build_middleware(),
        context_schema=Context,
        checkpointer=checkpointer if checkpointer is not None else memory.checkpointer(),
        store=store if store is not None else memory.store(),
        name="interviewace",
    )


def agent():
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


def reset_agent():
    global _agent
    _agent = None


def config_for(user_id: str, thread_id: str) -> dict:
    # thread ids are namespaced by user, so users can never open each other's conversations
    return {"configurable": {"thread_id": f"{user_id}::{thread_id}"}, "recursion_limit": 40,
            "metadata": {"user_id": user_id, "thread": thread_id}, "tags": ["interviewace"]}


def stream(user_id: str, thread_id: str, message: str | None = None, decision: dict | None = None,
           ag=None) -> Iterator[dict]:
    """Yields UI events: token, tool_call, tool_result, interrupt, done."""
    ag = ag or agent()
    payload: Any = Command(resume={"decisions": [decision]}) if decision else {"messages": [HumanMessage(message or "")]}
    seen_calls: set[str] = set()
    for mode, chunk in ag.stream(payload, config=config_for(user_id, thread_id),
                                 context=Context(user_id=user_id, thread_id=thread_id),
                                 stream_mode=["messages", "updates"]):
        if mode == "messages":
            msg, meta = chunk
            if isinstance(msg, (AIMessageChunk, AIMessage)) and meta.get("langgraph_node") == "model":
                text = msg.text if isinstance(getattr(msg, "text", None), str) else ""
                if text:
                    yield {"type": "token", "text": text}
        elif mode == "updates":
            for node, upd in (chunk or {}).items():
                if node == "__interrupt__":
                    yield {"type": "interrupt", "value": upd[0].value}
                    continue
                for m in (upd or {}).get("messages", []) if isinstance(upd, dict) else []:
                    if isinstance(m, AIMessage):
                        for tc in m.tool_calls:
                            if tc["id"] not in seen_calls:
                                seen_calls.add(tc["id"])
                                yield {"type": "tool_call", "name": tc["name"], "args": tc["args"]}
                    elif isinstance(m, ToolMessage):
                        yield {"type": "tool_result", "name": m.name, "content": str(m.content)}
    yield {"type": "done"}


def history(user_id: str, thread_id: str, ag=None) -> tuple[list[dict], list | None]:
    ag = ag or agent()
    snap = ag.get_state(config_for(user_id, thread_id))
    msgs = []
    for m in (snap.values or {}).get("messages", []):
        if isinstance(m, HumanMessage):
            msgs.append({"role": "user", "content": m.text if isinstance(m.text, str) else str(m.content)})
        elif isinstance(m, AIMessage):
            if m.tool_calls:
                msgs.append({"role": "tools", "calls": [{"name": t["name"], "args": t["args"]} for t in m.tool_calls]})
            if m.text:
                msgs.append({"role": "assistant", "content": m.text})
        elif isinstance(m, ToolMessage):
            msgs.append({"role": "tool_result", "name": m.name, "content": str(m.content)})
    pending = [i.value for i in snap.interrupts] if snap.interrupts else None
    return msgs, pending
