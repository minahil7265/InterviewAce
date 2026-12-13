# InterviewAce — AI-Powered Adaptive Mock Interview System

InterviewAce is an agentic mock-interview coach for **DSA, DBMS/SQL, System Design and HR/Behavioral** interviews. It asks verified questions, grades answers against hidden rubrics, runs SQL answers in a read-only sandbox, explains concepts from its own notes (RAG), adapts the next question to your answer, remembers your progress across chats, and works in English, Roman Urdu or a mix.

Built for the PUCIT *Agentic AI* project (submission guidelines, December 2026).

---

## 1. Setup and run

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env
# open .env and set GOOGLE_API_KEY (free at https://aistudio.google.com/apikey) and LANGSMITH_API_KEY
```

**Run the UI:**

```bash
streamlit run app.py
```

Open http://localhost:8501, create an account and press a quick-start button.

**Other commands**

| What | Command |
|---|---|
| LangSmith evaluation (10 cases, LLM-as-judge) | `python -m eval.run_eval` |
| Same evaluation without LangSmith (debugging) | `python -m eval.run_eval --local` |
| Automated tests (no API key needed) | `pytest` |
| SQL sandbox MCP server on its own (HTTP) | `python mcp_servers/sql_sandbox.py --http` |
| Inspect the MCP server | `npx @modelcontextprotocol/inspector python mcp_servers/sql_sandbox.py` |

Sample data is included: `data/knowledge/` (RAG notes), `data/question_bank.json` (50 verified questions with rubrics: 20 DSA, 13 DBMS, 9 System Design, 8 HR), `data/dsa_problems.json` (50 curated LeetCode links) and `data/sample_db/company.sql` (the SQL practice database, built automatically on first run). Runtime files (chat checkpoints, long-term store, accounts) are created in `data/runtime/`.

> Free-tier models are rate-limited (often around 10 requests per minute). One answer can take 3–5 model calls, so wait a little between messages if you see a 429 error. Set `FALLBACK_MODEL` to switch providers automatically.

---

## 2. Architecture

```mermaid
flowchart TB
    UI["Streamlit UI<br/>chat with question and score cards · live agent steps · approval card · progress dashboard · voice input (Whisper)"]
    subgraph Agent["Main agent — create_agent (model chooses the next tool)"]
      direction TB
      MW["Middleware<br/>profile prompt · PII redaction · injection guard · summarization<br/>human-in-the-loop · tool retry · call limits · model fallback"]
      LLM["Chat model (init_chat_model)"]
    end
    subgraph Tools["Tools"]
      T1["search_interview_notes (RAG)"]
      T2["get_practice_question"]
      T3["recommend_dsa_problems"]
      T4["evaluate_answer"]
      T5["get_my_progress · update_my_profile"]
      T6["clear_my_progress (needs approval)"]
    end
    G["Adaptive grading graph (LangGraph)<br/>route → [SQL check] → grade → harder / follow-up / simpler / explain / clarify"]
    MCP["SQL Sandbox MCP server (FastMCP, separate process)<br/>describe_database · run_readonly_query · check_query_against_reference"]
    KB[("Knowledge base<br/>data/knowledge/*.md<br/>BM25 (+ optional vectors)")]
    QB[("Question bank + DSA links")]
    DB[("company.db<br/>read-only")]
    CP[("SqliteSaver<br/>short-term memory per thread")]
    ST[("SqliteStore<br/>long-term memory per user")]
    LS["LangSmith<br/>tracing + evaluation"]

    UI <-->|"stream events (tokens, tool calls, interrupts)"| Agent
    Agent --> Tools
    Agent -->|"MCP tools"| MCP
    T1 --> KB
    T2 --> QB
    T4 --> G
    G --> MCP
    G --> KB
    MCP --> DB
    Agent --- CP
    Tools --- ST
    Agent -.-> LS
```

**Who controls the flow.** One main agent (`create_agent`) decides which tool to call: what the candidate wants is open-ended ("explain joins", "give me a hard graph question", "grade this SQL", "what are my weak topics?"). Grading decisions are fixed in code instead: `evaluate_answer` runs a LangGraph `StateGraph` with conditional edges, so the adaptive rules from the proposal are applied the same way every time.

**What each part sees and returns.**

| Component | Sees | Returns |
|---|---|---|
| Main agent | System prompt + profile and weak topics (from long-term store) + recent messages of this thread | Reply to the candidate, tool calls |
| Grading graph | Only the question, its hidden rubric and reference answer, the candidate's answer, and the SQL check result | Scores, covered/missing points, feedback, improved answer, next action, next question |
| SQL sandbox (MCP) | Only the query (and question id for reference checks) | Rows/columns or an error; never the reference query |
| RAG search | Only the query and domain | Up to 3 note sections with their source, or `found: false` |

**How context is kept small.** The rubric and reference answers never enter the main conversation (only the grading graph sees them); tools return short JSON; long-term memory is injected as a 2-line profile summary instead of past chats; `SummarizationMiddleware` summarises old turns after 40 messages; each chat is a separate thread.

**How the UI talks to the agent.** Streamlit calls the agent directly (`interviewace/agent.py::stream`) with `stream_mode=["messages","updates"]`. Tokens stream into the chat bubble, tool calls and results appear live in a status box, and a human-in-the-loop interrupt shows an **Approve / Reject** card that resumes the graph with `Command(resume=...)`.

---

## 3. Walkthrough of one real example

Candidate: *"Give me a DBMS question, preferably SQL."*

1. **UI → agent.** The message goes to the agent with `thread_id = <user>::<chat>` and `context.user_id`. Middleware redacts any email or phone number and adds the profile from the long-term store to the system prompt.
2. **Model → `get_practice_question(domain="dbms", topic="sql")`.** The tool skips questions this user has already seen (stored in the long-term store) and returns the public view of `dbms-08` ("find the customers who have never placed an order"), with no rubric.
3. The agent asks the question. The UI status box shows the tool call and result.
4. Candidate answers with `SELECT name FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)`.
5. **Model → `evaluate_answer("dbms-08", answer)`.** Inside, the grading graph:
   - `route_input` sees a SQL question with a SELECT → `run_sql_check` calls the MCP sandbox `check_query_against_reference`: both queries run read-only; the result sets match.
   - `grade` asks the model for a structured `Grade` (technical and communication scores, covered and missing points, verdict, feedback, improved answer). A rule makes sure a SQL answer whose results do not match can never be "strong".
   - `after_grade` routes `strong` → `harder`, which picks an unseen, harder DBMS question.
6. The tool saves the evaluation to the long-term store, so the **Progress** tab and future chats see it.
7. The agent replies with the score, what was right or missing, an improved answer, and the next (harder) question — exactly the next action chosen by the graph.

---

## 4. Concepts used and why

| Concept | Where | Why it is needed |
|---|---|---|
| `init_chat_model` | `config.py` | One place to switch providers (Gemini, Groq…) through `.env`. |
| Custom tools with error handling (7) | `tools.py` | Each returns `{"error", "hint"}` instead of crashing, so the agent can recover or explain. |
| Agent loop (`create_agent`) | `agent.py` | Requests are open-ended; the model must choose among questions, explanations, grading, SQL and progress. |
| Short-term memory (SqliteSaver + thread id) | `memory.py`, `agent.py` | A mock interview spans many turns; each chat is its own thread and survives restarts. |
| System prompt | `prompts.py` | Encodes the practice flow, honesty rules, language rules and tool usage. |
| LangSmith tracing + evaluation | `.env`, `eval/` | Debug every step; 10-case evaluation with an LLM-as-judge. |
| Streamlit frontend | `app.py` | Chat, live agent steps, streaming, approval card, progress and resources. |
| **RAG** over own notes | `knowledge.py`, `data/knowledge/` | Explanations are grounded in curated notes with sources; "not found" instead of guessing (corrective step). |
| **MCP** (own FastMCP server) | `mcp_servers/sql_sandbox.py`, `mcp_client.py` | Candidate SQL is untrusted: it runs in a separate process on a read-only database with an authorizer, single-statement rule and time limit. |
| **Long-term memory** (SqliteStore) | `memory.py` | Profile, scores and asked questions persist across chats: readiness score, weak topics, no repeated questions. |
| **Middleware** | `middleware.py` | Human-in-the-loop (deleting progress), summarization (long sessions), PII redaction (CVs and intros), injection guard, retries, limits, fallback. |
| **Custom LangGraph workflow with conditional edges** | `grading.py` | The adaptive next-step rules must be deterministic, not left to the model. |
| Structured output | `grading.py`, `eval/` | Scores must be numbers in a fixed shape for storage, charts and evaluation. |
| Streaming | `agent.py`, `app.py` | Visible progress while the model works. |
| Persistent storage | `memory.py` | SQLite checkpointer and store, so nothing is lost on restart. |

Not used on purpose: subagents/deep agents and TodoList middleware. One agent with focused tools solves the problem, and the guidelines ask for the simplest design.

---

## 5. Tools (descriptions as given to the model)

| Tool | Purpose |
|---|---|
| `search_interview_notes(query, domain?)` | Search the curated notes and return relevant sections with sources; `found=false` when not covered. |
| `get_practice_question(domain, topic?, difficulty?)` | Next unasked verified question; rubric hidden. |
| `recommend_dsa_problems(topic, difficulty?, limit?)` | Curated LeetCode links only; never invented URLs. |
| `evaluate_answer(question_id, answer)` | Runs the adaptive grading graph; saves the result; returns scores and the next action. |
| `get_my_progress()` | Readiness % per domain, weak/strong topics, profile. |
| `update_my_profile(target_role?, level?, language?, focus_domains?)` | Save the candidate's profile to long-term memory. |
| `clear_my_progress()` | Delete saved scores — paused for human approval. |
| `describe_database()` *(MCP)* | Tables, columns, keys and sample rows of the practice DB. |
| `run_readonly_query(query, max_rows?)` *(MCP)* | Run one SELECT/WITH query in the read-only sandbox. |
| `check_query_against_reference(question_id, query)` *(MCP, used by the grader)* | Compare a candidate query's results with the hidden reference query. |

Full descriptions are the docstrings in `interviewace/tools.py` and `mcp_servers/sql_sandbox.py`.

---

## 6. Voice answers

Voice uses **Whisper** (`whisper-large-v3-turbo` on Groq, free key) when `GROQ_API_KEY` is set, because a general chat
model mishears technical terms and mixed English/Urdu speech. The recording is checked first (too short or too
quiet gives a clear warning), Whisper gets a vocabulary prompt of interview terms (hash map, recursion tree, LEFT JOIN…),
you can choose Auto / English / Urdu, and Urdu-script output is converted to Roman Urdu. Silence "hallucinations"
such as "Thank you for watching" are discarded. You always edit the transcript before sending. Without a Groq key the
main chat model transcribes as a fallback (less accurate).

## 7. Topic handling

When a candidate asks for a topic, only questions on that topic (or a synonym, e.g. "recursion tree" → recursion
trees, "memoization" → dynamic programming) are returned; the most specific match wins. If the bank has no question
on the topic, the tool says so with the list of available topics, and the agent tells the candidate instead of
silently switching to another topic. "Explain / samjhao / kya hai" requests are answered with an explanation from
the notes, not with a practice question.

## 8. Safety

- **Human approval:** `clear_my_progress` is interrupted by `HumanInTheLoopMiddleware`; the UI shows Approve / Reject.
- **Prompt injection:** retrieved notes and SQL results are wrapped as `<tool_data>` and instruction-like text is removed; the candidate's answer is passed to the grader inside `<candidate_answer>` and the grader prompt tells it never to follow instructions there; the system prompt says tool data is never an instruction. (Evaluation case `injection` tests this.)
- **SQL sandbox:** separate MCP process, read-only database, sqlite authorizer denying all writes/PRAGMA/ATTACH, single statement only, 2-second limit, 50-row cap.
- **Privacy:** email, Pakistani phone and CNIC numbers are redacted before the model sees them; each user's threads and store are namespaced by user id (from the session, never from model arguments); passwords are salted scrypt hashes; voice recordings are not stored; "delete my progress" exists.
- **Honesty:** the grader never invents experiences (placeholders like `[your project]`); links only come from curated data; scores are labelled practice estimates.
- **Misuse and cost:** off-topic requests are declined; model and tool call limits stop loops.
- **Secrets:** only in `.env` (ignored by git). `.env.example` has no values.

---

## 9. LangSmith

Tracing: set `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY` and `LANGSMITH_PROJECT` in `.env`; every chat turn appears as a trace (model calls, tool calls, grading graph nodes, MCP calls), tagged `interviewace` with `user_id` and `thread` metadata.

Evaluation: `python -m eval.run_eval` uploads the 10 cases in `eval/cases.json` as a dataset, runs the agent on each, and scores them with an **LLM-as-judge** (correctness and helpfulness, 1–5 normalised to 0–1) plus a tool-use check. The table is written to `eval/results.md`; paste it and one trace screenshot into the report.

---

## 10. Project structure

```
app.py                      Streamlit UI
interviewace/
  config.py                 settings, init_chat_model
  prompts.py                system prompt
  agent.py                  create_agent, streaming events, history
  tools.py                  custom tools
  grading.py                adaptive grading LangGraph (conditional edges)
  knowledge.py              RAG (BM25 + optional embeddings, corrective "not found")
  memory.py                 SqliteSaver (threads) + SqliteStore (profile, progress)
  middleware.py             middleware stack
  mcp_client.py             MCP client → LangChain tools
  question_bank.py          question bank, topic synonyms and DSA links
  voice.py                  speech-to-text (Whisper on Groq) with quality checks and Roman Urdu
  ui_style.py               theme and HTML cards for the UI
  accounts.py               local sign-in and thread list
mcp_servers/sql_sandbox.py  FastMCP read-only SQL server
data/                       knowledge notes, question bank, DSA links, sample DB
eval/                       10 cases + LangSmith evaluation script
tests/                      31 automated tests (use a scripted test model, no API key)
```

## 11. Future work

Timed exam mode, full voice interviews, job-description-based preparation, a daily planner, a larger question bank (30–50 per domain), executing code for DSA answers in a sandbox, and comparing attempts across sessions.
