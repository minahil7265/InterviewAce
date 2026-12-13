"""Settings and model factory. All secrets come from environment variables (.env), never code."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"
QUESTION_BANK = DATA_DIR / "question_bank.json"
DSA_PROBLEMS = DATA_DIR / "dsa_problems.json"
SAMPLE_DB_SQL = DATA_DIR / "sample_db" / "company.sql"
SAMPLE_DB = DATA_DIR / "sample_db" / "company.db"
RUNTIME_DIR = Path(os.getenv("INTERVIEWACE_RUNTIME_DIR", str(DATA_DIR / "runtime")))
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
CHECKPOINT_DB = RUNTIME_DIR / "checkpoints.sqlite"   # short-term memory (threads)
STORE_DB = RUNTIME_DIR / "store.sqlite"             # long-term memory (profile, progress)
APP_DB = RUNTIME_DIR / "app.sqlite"                 # users and thread titles

MODEL = os.getenv("MODEL", "google_genai:gemini-2.5-flash")
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "")      # e.g. groq:llama-3.3-70b-versatile
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "") or MODEL    # LLM-as-judge for evaluation
EMBEDDINGS_MODEL = os.getenv("EMBEDDINGS_MODEL", "")  # e.g. google_genai:models/gemini-embedding-001 ; empty = BM25 only
MCP_SQL_SERVER = os.getenv("MCP_SQL_SERVER", str(ROOT / "mcp_servers" / "sql_sandbox.py"))  # path (stdio) or http URL

_override = None  # tests can inject a fake chat model


def set_model_override(model) -> None:
    global _override
    _override = model
    get_model.cache_clear()


@lru_cache(maxsize=4)
def get_model(name: str | None = None, temperature: float = 0.3):
    """Every chat model in the project is created here with init_chat_model."""
    if _override is not None:
        return _override
    from langchain.chat_models import init_chat_model

    return init_chat_model(name or MODEL, temperature=temperature)


@lru_cache(maxsize=1)
def get_embeddings():
    if not EMBEDDINGS_MODEL or _override is not None:
        return None
    from langchain.embeddings import init_embeddings

    return init_embeddings(EMBEDDINGS_MODEL)
