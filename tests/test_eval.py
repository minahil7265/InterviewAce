"""The LangSmith evaluation script runs end to end (local mode, test model)."""
import importlib


def test_eval_local_writes_table(tmp_path, monkeypatch):
    ev = importlib.import_module("eval.run_eval")
    monkeypatch.setattr(ev, "HERE", tmp_path)
    monkeypatch.setattr(ev, "DELAY", 0)
    monkeypatch.setattr(ev, "CASES", ev.CASES[:3])
    ev.run_local()
    out = (tmp_path / "results.md").read_text()
    assert "| 1 | rag-joins |" in out and "Averages" in out
    assert len(ev.CASES) == 3 and len(ev.json.loads((ev.Path(ev.__file__).parent / "cases.json").read_text())) == 10
