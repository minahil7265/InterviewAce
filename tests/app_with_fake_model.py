"""Test-only entry point: runs the real app.py with the scripted test model (no API key needed).
   streamlit run tests/app_with_fake_model.py"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from fake_llm import FakeChatModel  # noqa: E402

from interviewace import config  # noqa: E402

config.set_model_override(FakeChatModel())
runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
