"""Connects the agent to the SQL Sandbox MCP server and exposes its tools as LangChain tools.

Uses fastmcp.Client: a path to a .py file starts the server over stdio (no extra process to
manage); an http(s) URL connects to a running server. Every call has a timeout and returns
{"error": ...} instead of raising, so the agent can explain the failure to the user.
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import json
from typing import Any

import os
import sys
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import PythonStdioTransport
from langchain_core.tools import StructuredTool

from interviewace.config import MCP_SQL_SERVER

TIMEOUT = 20


def _target(target: str | None):
    t = target or MCP_SQL_SERVER
    if t.startswith("http"):
        return t
    # quiet server logs; run with the same Python interpreter as the app
    env = {**os.environ, "FASTMCP_LOG_LEVEL": "WARNING", "FASTMCP_SHOW_CLI_BANNER": "false"}
    return PythonStdioTransport(Path(t), python_cmd=sys.executable, env=env)


def _run(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with concurrent.futures.ThreadPoolExecutor(1) as ex:  # called from inside an event loop
        return ex.submit(asyncio.run, coro).result()


def _as_dict(res: Any) -> Any:
    if getattr(res, "structured_content", None) is not None:
        sc = res.structured_content
        return sc.get("result", sc) if isinstance(sc, dict) and set(sc) == {"result"} else sc
    text = "\n".join(getattr(c, "text", "") for c in getattr(res, "content", []) or [])
    try:
        return json.loads(text)
    except Exception:
        return {"text": text}


async def acall(name: str, args: dict, target: str | None = None) -> Any:
    try:
        async with Client(_target(target), timeout=TIMEOUT) as c:
            res = await c.call_tool(name, args, raise_on_error=False)
            if getattr(res, "is_error", False):
                return {"error": _as_dict(res)}
            return _as_dict(res)
    except Exception as e:  # server missing, crashed, timeout
        return {"error": f"SQL sandbox unavailable: {type(e).__name__}: {str(e)[:200]}"}


def call(name: str, args: dict, target: str | None = None) -> Any:
    return _run(acall(name, args, target))


def load_tools(target: str | None = None, allow: set[str] | None = None) -> list[StructuredTool]:
    """Discover the server's tools (names, descriptions, JSON schemas) and wrap them."""

    async def _list():
        async with Client(_target(target), timeout=TIMEOUT) as c:
            return await c.list_tools()

    tools = []
    for t in _run(_list()):
        if allow and t.name not in allow:
            continue

        def _sync(_n=t.name, **kw):
            return json.dumps(call(_n, kw, target), ensure_ascii=False, default=str)

        async def _async(_n=t.name, **kw):
            return json.dumps(await acall(_n, kw, target), ensure_ascii=False, default=str)

        schema = getattr(t, "input_schema", None) or t.inputSchema
        tools.append(StructuredTool.from_function(func=_sync, coroutine=_async, name=t.name,
                                                  description=t.description or t.name,
                                                  args_schema=schema, infer_schema=False))
    return tools
