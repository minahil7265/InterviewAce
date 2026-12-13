import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["INTERVIEWACE_RUNTIME_DIR"] = tempfile.mkdtemp(prefix="ia_test_")
os.environ.pop("EMBEDDINGS_MODEL", None)
os.environ.pop("FALLBACK_MODEL", None)
os.environ["LANGSMITH_TRACING"] = "false"
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import pytest  # noqa: E402
from fake_llm import FakeChatModel  # noqa: E402

from interviewace import config  # noqa: E402

config.set_model_override(FakeChatModel())


@pytest.fixture
def fake():
    m = FakeChatModel()
    config.set_model_override(m)
    yield m
    config.set_model_override(FakeChatModel())


@pytest.fixture(scope="session")
def ag():
    from interviewace import agent as A
    return A.build_agent()
