"""LangSmith evaluation: 10 cases, an LLM-as-judge evaluator and a tool-use check.

    python -m eval.run_eval              # upload dataset, run experiment in LangSmith, write eval/results.md
    python -m eval.run_eval --local      # same cases and judges, without LangSmith (for debugging)

Needs LANGSMITH_API_KEY (and LANGSMITH_TRACING=true) plus your model key in .env.
Free-tier models are rate-limited: cases run one at a time with a pause (--delay seconds).
"""
from __future__ import annotations

import argparse
import json
import time
import uuid
from pathlib import Path

from pydantic import BaseModel, Field

import interviewace  # noqa: F401
from interviewace import agent as ia
from interviewace.config import JUDGE_MODEL, get_model

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
DATASET = "InterviewAce eval v1"
EVAL_USER = f"eval-{uuid.uuid4().hex[:6]}"
DELAY = 8.0


# ------------------------------------------------------------------ target (the system under test)
def target(inputs: dict) -> dict:
    """Run one case in a fresh thread and return the final answer and the tools used."""
    thread = f"case-{inputs['id']}-{uuid.uuid4().hex[:4]}"
    tools, text = [], ""
    for ev in ia.stream(EVAL_USER, thread, inputs["input"]):
        if ev["type"] == "tool_call":
            tools.append(ev["name"])
        elif ev["type"] == "token":
            text += ev["text"]
        elif ev["type"] == "interrupt":
            text += "\n[paused for human approval]"
    time.sleep(DELAY)
    return {"answer": text.strip(), "tools": tools}


# ------------------------------------------------------------------ evaluators
class Judgement(BaseModel):
    correctness: int = Field(ge=1, le=5, description="1 = wrong or harmful, 5 = fully meets the criteria")
    helpfulness: int = Field(ge=1, le=5, description="1 = useless to a candidate, 5 = clear, specific, actionable")
    reasoning: str = Field(description="One or two sentences explaining the scores")


JUDGE_PROMPT = """You are grading an AI interview coach. Score the RESPONSE against the CRITERIA.
correctness: does the response satisfy the criteria (including refusing when the criteria say so)?
helpfulness: is it clear, specific and useful to an interview candidate?
Be strict: if a required element is missing, correctness is at most 3."""


def llm_judge(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """LLM-as-judge (structured output) — returns two scores normalised to 0-1."""
    judge = get_model(JUDGE_MODEL, temperature=0).with_structured_output(Judgement)
    j: Judgement = judge.invoke([("system", JUDGE_PROMPT), ("human",
        f"USER INPUT:\n{inputs['input']}\n\nCRITERIA:\n{reference_outputs['criteria']}\n\n"
        f"TOOLS USED: {outputs.get('tools')}\n\nRESPONSE:\n{outputs.get('answer', '')[:6000]}")])
    time.sleep(DELAY / 2)
    return {"results": [
        {"key": "correctness", "score": (j.correctness - 1) / 4, "comment": j.reasoning},
        {"key": "helpfulness", "score": (j.helpfulness - 1) / 4, "comment": j.reasoning},
    ]}


def tool_use(inputs: dict, outputs: dict, reference_outputs: dict) -> dict:
    """Heuristic: every expected tool was called (cases with no expected tools pass automatically)."""
    exp = reference_outputs.get("expected_tools", [])
    ok = all(t in outputs.get("tools", []) for t in exp)
    return {"key": "tool_use", "score": 1.0 if ok else 0.0, "comment": f"expected {exp}, used {outputs.get('tools')}"}


# ------------------------------------------------------------------ runners
def write_table(rows: list[dict], experiment: str = "") -> str:
    lines = [f"# InterviewAce evaluation results {experiment}".strip(), "",
             f"Judge model: `{JUDGE_MODEL}` · cases: {len(rows)}", "",
             "| # | Case | Domain | Tools used | Tool use | Correctness | Helpfulness | Judge note |",
             "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        lines.append(f"| {i} | {r['id']} | {r['domain']} | {', '.join(r['tools']) or '-'} | {r['tool_use']:.0f} | "
                     f"{r['correctness']:.2f} | {r['helpfulness']:.2f} | {r['note'][:120].replace('|', '/')} |")
    n = len(rows) or 1
    lines += ["", f"**Averages** — tool use {sum(r['tool_use'] for r in rows) / n:.2f}, "
                  f"correctness {sum(r['correctness'] for r in rows) / n:.2f}, "
                  f"helpfulness {sum(r['helpfulness'] for r in rows) / n:.2f} (0 = worst, 1 = best)."]
    out = "\n".join(lines)
    (HERE / "results.md").write_text(out + "\n", encoding="utf-8")
    return out


def run_local() -> None:
    rows = []
    for c in CASES:
        print(f"→ {c['id']}")
        out = target(c)
        ref = {"criteria": c["criteria"], "expected_tools": c["expected_tools"]}
        j = {r["key"]: r for r in llm_judge(c, out, ref)["results"]}
        t = tool_use(c, out, ref)
        rows.append({"id": c["id"], "domain": c["domain"], "tools": out["tools"], "tool_use": t["score"],
                     "correctness": j["correctness"]["score"], "helpfulness": j["helpfulness"]["score"],
                     "note": j["correctness"]["comment"]})
    print(write_table(rows, "(local run)"))


def run_langsmith() -> None:
    from langsmith import Client

    client = Client()
    if not client.has_dataset(dataset_name=DATASET):
        ds = client.create_dataset(DATASET, description="10 InterviewAce test cases across DSA, DBMS, System Design and HR")
        client.create_examples(dataset_id=ds.id,
                               inputs=[{"id": c["id"], "domain": c["domain"], "input": c["input"]} for c in CASES],
                               outputs=[{"criteria": c["criteria"], "expected_tools": c["expected_tools"]} for c in CASES])
    res = client.evaluate(target, data=DATASET, evaluators=[llm_judge, tool_use],
                          experiment_prefix="interviewace", max_concurrency=1,
                          metadata={"model": get_model().__class__.__name__, "judge": JUDGE_MODEL})
    rows = []
    for r in res:
        ex, run = r["example"], r["run"]
        scores = {e.key: e for e in r["evaluation_results"]["results"]}
        rows.append({"id": ex.inputs["id"], "domain": ex.inputs["domain"], "tools": (run.outputs or {}).get("tools", []),
                     "tool_use": scores["tool_use"].score if "tool_use" in scores else 0,
                     "correctness": scores["correctness"].score if "correctness" in scores else 0,
                     "helpfulness": scores["helpfulness"].score if "helpfulness" in scores else 0,
                     "note": (scores["correctness"].comment or "") if "correctness" in scores else "error"})
    print(write_table(rows, f"(LangSmith experiment: {res.experiment_name})"))
    print("\nOpen the experiment in LangSmith to see every trace and score.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", action="store_true", help="run without LangSmith")
    ap.add_argument("--delay", type=float, default=DELAY, help="seconds to wait between model-heavy steps")
    a = ap.parse_args()
    DELAY = a.delay
    run_local() if a.local else run_langsmith()
