"""InterviewAce Streamlit UI.   Run:  streamlit run app.py"""
from __future__ import annotations

import hashlib
import json
import re

import altair as alt
import pandas as pd
import streamlit as st

import interviewace  # noqa: F401  (warning filters)
from interviewace import accounts, memory, voice
from interviewace import agent as ia
from interviewace import question_bank as qb
from interviewace import ui_style as ui
from interviewace.config import MODEL
from interviewace.knowledge import kb

st.set_page_config(page_title="InterviewAce", page_icon="🎯", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)

TOOL_LABELS = {
    "get_practice_question": "Picking a practice question",
    "evaluate_answer": "Grading your answer",
    "search_interview_notes": "Searching the interview notes",
    "recommend_dsa_problems": "Finding practice problems",
    "get_my_progress": "Reading your saved progress",
    "update_my_profile": "Saving your profile",
    "clear_my_progress": "Deleting your progress",
    "describe_database": "Reading the practice database",
    "run_readonly_query": "Running your SQL in the sandbox",
}
LEVELS = ["Any level", "Easy", "Medium", "Hard"]


def parse(content: str):
    s = re.sub(r"^<tool_data[^>]*>\s*|\s*</tool_data>$", "", str(content).strip())
    try:
        return json.loads(s)
    except Exception:
        return None


def short(x, n=300) -> str:
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    s = re.sub(r"</?tool_data[^>]*>", "", s).strip()
    return s if len(s) <= n else s[:n] + " …"


def queue(prompt: str):
    st.session_state.queued = prompt


# ------------------------------------------------------------------ sign in
def login_screen():
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        st.markdown(ui.login_panel(), unsafe_allow_html=True)
    with right:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        tab_in, tab_up = st.tabs(["Sign in", "Create account"])
        with tab_in, st.form("signin", border=True):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            if st.form_submit_button("Sign in", type="primary", use_container_width=True):
                uid = accounts.sign_in(u, p)
                if uid:
                    st.session_state.update(user_id=uid, username=u.strip().lower())
                    st.rerun()
                st.error("Wrong username or password.")
        with tab_up, st.form("signup", border=True):
            u = st.text_input("Choose a username")
            p = st.text_input("Choose a password (6+ characters)", type="password")
            if st.form_submit_button("Create account", type="primary", use_container_width=True):
                try:
                    uid = accounts.sign_up(u, p)
                    st.session_state.update(user_id=uid, username=u.strip().lower())
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))
        st.caption("Your chats and scores are stored on this computer only.")


# ------------------------------------------------------------------ sidebar
def sidebar(uid: str):
    with st.sidebar:
        st.markdown("<div style='font-size:1.35rem;font-weight:800;margin:4px 0 2px'>🎯 InterviewAce</div>"
                    f"<div style='opacity:.7;font-size:.85rem;margin-bottom:14px'>Signed in as {ui.e(st.session_state.username)}</div>",
                    unsafe_allow_html=True)
        if st.button("＋  New interview", use_container_width=True, type="primary"):
            st.session_state.thread_id = accounts.new_thread_id()
            st.session_state.pending = None
            st.rerun()
        st.markdown("<div style='opacity:.6;font-size:.75rem;font-weight:700;letter-spacing:.08em;margin:18px 0 6px'>RECENT CHATS</div>",
                    unsafe_allow_html=True)
        threads = accounts.list_threads(uid)
        if not threads:
            st.caption("No chats yet.")
        for t in threads[:12]:
            active = t["thread_id"] == st.session_state.thread_id
            if st.button(("● " if active else "") + t["title"], key="th_" + t["thread_id"], use_container_width=True):
                st.session_state.thread_id = t["thread_id"]
                st.session_state.pending = None
                st.rerun()
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        with st.expander("👤  My profile"):
            prof = memory.get_profile(memory.store(), uid)
            levels = ["student", "fresh graduate", "1-2 years", "3+ years"]
            langs = ["English", "Roman Urdu", "Mixed"]
            with st.form("profile", border=False):
                role = st.text_input("Target role", prof["target_role"])
                level = st.selectbox("Level", levels, index=levels.index(prof["level"]) if prof["level"] in levels else 1)
                lang = st.selectbox("Language", langs, index=langs.index(prof["language"]) if prof["language"] in langs else 0)
                focus = st.multiselect("Focus", qb.DOMAINS, prof["focus_domains"], format_func=lambda d: memory.DOMAIN_NAMES[d])
                if st.form_submit_button("Save profile", use_container_width=True):
                    memory.save_profile(memory.store(), uid, target_role=role, level=level, language=lang, focus_domains=focus)
                    st.success("Saved — used in every chat.")
        if st.button("Log out", use_container_width=True):
            for k in ("user_id", "username", "thread_id", "pending", "voice_text", "voice_hash"):
                st.session_state.pop(k, None)
            st.rerun()


# ------------------------------------------------------------------ rich rendering of tool results
def render_cards(results: list[dict]):
    for r in results:
        data = parse(r["content"])
        if not isinstance(data, dict) or "error" in data:
            continue
        name = r["name"]
        if name == "get_practice_question" and data.get("question"):
            st.markdown(ui.question_card(data["question"]), unsafe_allow_html=True)
        elif name == "evaluate_answer":
            st.markdown(ui.score_card(data), unsafe_allow_html=True)
            g = data.get("grade") or {}
            if g.get("improved_answer"):
                with st.expander("✨ See an improved answer"):
                    st.markdown(g["improved_answer"])
            if data.get("explanation_from_notes"):
                with st.expander("📚 Explanation from the notes"):
                    for x in data["explanation_from_notes"]:
                        st.caption(x["source"])
                        st.markdown(x["text"])
            if data.get("next_question") and data.get("next_action") in ("harder_question", "simpler_question"):
                st.markdown(ui.question_card(data["next_question"]), unsafe_allow_html=True)
        elif name == "search_interview_notes" and data.get("found"):
            st.markdown(ui.sources_line([x["source"] for x in data["results"]]), unsafe_allow_html=True)
        elif name == "recommend_dsa_problems" and data.get("problems"):
            cols = st.columns(min(3, len(data["problems"])))
            for i, p in enumerate(data["problems"]):
                cols[i % len(cols)].markdown(ui.problem_card(p), unsafe_allow_html=True)
        elif name == "run_readonly_query" and "rows" in data:
            st.dataframe(pd.DataFrame(data["rows"], columns=data["columns"]), hide_index=True, use_container_width=True)


def render_steps(steps: list[dict]):
    calls = [c for s in steps if s["role"] == "tools" for c in s["calls"]]
    if not calls:
        return
    with st.expander(f"🔧 Agent steps · {len(calls)} tool call(s)"):
        for s in steps:
            if s["role"] == "tools":
                for c in s["calls"]:
                    st.markdown(f"**→ {c['name']}** `{short(c['args'], 160)}`")
            else:
                st.markdown(f"**← {s['name']}**")
                st.code(short(s["content"], 500), language="json")


def render_history(msgs: list[dict]):
    turn: list[dict] = []

    def flush():
        if not turn:
            return
        with st.chat_message("assistant", avatar="🎯"):
            render_cards([m for m in turn if m["role"] == "tool_result"])
            for m in turn:
                if m["role"] == "assistant":
                    st.markdown(m["content"])
            render_steps([m for m in turn if m["role"] in ("tools", "tool_result")])
        turn.clear()

    for m in msgs:
        if m["role"] == "user":
            flush()
            with st.chat_message("user", avatar="🧑‍🎓"):
                st.markdown("<span class='ia-user-mark'></span>", unsafe_allow_html=True)
                st.markdown(m["content"])
        else:
            turn.append(m)
    flush()


# ------------------------------------------------------------------ running a turn
def run_turn(uid: str, message: str | None = None, decision: dict | None = None):
    tid = st.session_state.thread_id
    if message:
        accounts.touch_thread(uid, tid, message)
        with st.chat_message("user", avatar="🧑‍🎓"):
            st.markdown(message)
    with st.chat_message("assistant", avatar="🎯"):
        status = st.status("Thinking…", expanded=False)
        box = st.empty()
        text, n = "", 0
        try:
            for ev in ia.stream(uid, tid, message, decision):
                if ev["type"] == "tool_call":
                    n += 1
                    status.update(label=TOOL_LABELS.get(ev["name"], ev["name"]) + "…", expanded=False)
                    status.markdown(f"🔧 **{ev['name']}** `{short(ev['args'], 140)}`")
                elif ev["type"] == "tool_result":
                    status.markdown(f"✅ **{ev['name']}** done")
                elif ev["type"] == "token":
                    text += ev["text"]
                    box.markdown(text + "▌")
                elif ev["type"] == "interrupt":
                    st.session_state.pending = ev["value"]
            box.markdown(text)
            status.update(label=f"Done · {n} step(s)", state="complete")
        except Exception as err:  # rate limits, missing key, network
            status.update(label="Something went wrong", state="error")
            msg = str(err)
            hint = ("The model provider rate-limited the request (free tier). Wait a minute and try again."
                    if "429" in msg or "rate" in msg.lower() or "quota" in msg.lower() else "Check your API keys in .env and the terminal log.")
            st.error(f"{type(err).__name__}: {msg[:300]}\n\n{hint}")
            return
    st.rerun()


def approval_card(uid: str):
    pending = st.session_state.get("pending")
    if not pending:
        return
    req = (pending[0] if isinstance(pending, list) else pending)["action_requests"][0]
    with st.container(border=True):
        st.markdown(f"#### ⚠️ Approval needed\n{req.get('description', req['name'])}")
        st.caption(f"Action `{req['name']}` will run only if you approve.")
        c1, c2, _ = st.columns([1, 1, 4])
        if c1.button("Approve", type="primary", use_container_width=True):
            st.session_state.pending = None
            run_turn(uid, decision={"type": "approve"})
        if c2.button("Reject", use_container_width=True):
            st.session_state.pending = None
            run_turn(uid, decision={"type": "reject", "message": "The user rejected deleting their progress."})


def voice_panel():
    with st.expander("🎙️  Answer by voice"):
        c1, c2 = st.columns([2, 3])
        lang = c1.segmented_control("I'm speaking", ["Auto", "English", "Urdu / Roman Urdu"], default="Auto",
                                    key="voice_lang")
        c2.caption("Speak clearly, close to the mic. You can edit the transcript before sending — transcription "
                   "mistakes are never graded.")
        audio = st.audio_input("Record your answer", key=f"audio_{st.session_state.thread_id}")
        if audio is not None:
            data = audio.getvalue()
            h = hashlib.sha1(data).hexdigest()
            if st.session_state.get("voice_hash") != h:
                st.session_state.voice_hash = h
                with st.spinner("Transcribing…"):
                    try:
                        res = voice.transcribe(data, {"Auto": "auto", "English": "en", "Urdu / Roman Urdu": "ur"}.get(lang or "Auto", "auto"))
                        st.session_state.voice_text = res["text"]
                        st.session_state.voice_info = res
                    except Exception as err:
                        st.session_state.voice_text = ""
                        st.session_state.voice_info = {"warning": f"Transcription failed: {str(err)[:200]}. "
                                                                  "Add GROQ_API_KEY to .env for Whisper, or type your answer."}
        info = st.session_state.get("voice_info") or {}
        if info.get("warning"):
            st.warning(info["warning"])
        if st.session_state.get("voice_text"):
            edited = st.text_area("Your transcript (edit anything that was misheard)", st.session_state.voice_text,
                                  key=f"vt_{st.session_state.get('voice_hash')}", height=110)
            b1, b2, _ = st.columns([1, 1, 3])
            if b1.button("Send answer", type="primary", use_container_width=True):
                st.session_state.voice_text = ""
                queue(edited)
            if b2.button("Discard", use_container_width=True):
                st.session_state.voice_text = ""
                st.rerun()
            if info.get("provider"):
                st.caption(f"Transcribed by {info['provider']}")


def start_screen():
    st.markdown("<div class='ia-section'>Start a mock interview</div>", unsafe_allow_html=True)
    c1, c2 = st.columns([1, 1.4])
    level = c1.segmented_control("Difficulty", LEVELS, default="Any level", key="start_level")
    topic = c2.text_input("Topic (optional)", placeholder="e.g. recursion tree, joins, caching, weaknesses", key="start_topic")
    cols = st.columns(4)
    for col, key in zip(cols, ["dsa", "dbms", "system_design", "hr"]):
        with col:
            st.markdown(ui.domain_card(key), unsafe_allow_html=True)
            if st.button(f"Start {ui.DOMAIN_META[key][1]}", key=f"start_{key}", use_container_width=True):
                lv = "" if (level or "Any level") == "Any level" else f"{level.lower()} "
                tp = f" about {topic.strip()}" if topic.strip() else ""
                queue(f"Give me a {lv}{ui.DOMAIN_META[key][1]} practice question{tp}.")
    st.markdown("<div class='ia-section'>Or learn a concept</div>", unsafe_allow_html=True)
    with st.form("learn", border=False):
        a, b = st.columns([5, 1])
        concept = a.text_input("Concept", placeholder="e.g. What is a recursion tree?  /  Normalization samjhao",
                               label_visibility="collapsed")
        if b.form_submit_button("Explain", type="primary", use_container_width=True) and concept.strip():
            queue(concept.strip() if len(concept.split()) > 3 else f"Explain {concept.strip()} with an example.")
    a, b, c = st.columns(3)
    if a.button("📊  My progress report + 7-day plan", use_container_width=True):
        queue("Give me my progress report with a 7-day preparation plan.")
    if b.button("🧩  Recommend DSA problems", use_container_width=True):
        queue("Recommend 3 DSA problems for my weak topics, or medium recursion problems if I have none.")
    if c.button("🗄️  Show the practice database", use_container_width=True):
        queue("Describe the practice SQL database.")


def chat_tab(uid: str):
    try:
        msgs, pending = ia.history(uid, st.session_state.thread_id)
    except Exception as err:
        st.error(f"Could not start the agent: {err}\n\nSet your API key in `.env` (see `.env.example`).")
        return
    if pending and not st.session_state.get("pending"):
        st.session_state.pending = pending
    if not msgs:
        start_screen()
    render_history(msgs)
    approval_card(uid)
    voice_panel()
    queued = st.session_state.pop("queued", None)
    typed = st.chat_input("Type your answer, or ask for a question or explanation…", disabled=bool(st.session_state.get("pending")))
    if queued or typed:
        run_turn(uid, message=queued or typed)


# ------------------------------------------------------------------ progress
def progress_tab(uid: str):
    st_ = memory.store()
    r = memory.readiness(st_, uid)
    evs = memory.evaluations(st_, uid)
    tech = [x["technical_score"] for x in evs]
    comm = [x.get("communication_score", 0) for x in evs]
    best = max((v for v in r["domains"].values() if v["readiness_percent"] is not None), key=lambda v: v["readiness_percent"], default=None)
    k = st.columns(4)
    k[0].markdown(ui.kpi(len(evs), "Answers graded"), unsafe_allow_html=True)
    k[1].markdown(ui.kpi(f"{sum(tech) / len(tech):.1f}/10" if tech else "—", "Average technical score"), unsafe_allow_html=True)
    k[2].markdown(ui.kpi(f"{sum(comm) / len(comm):.1f}/10" if comm else "—", "Average communication"), unsafe_allow_html=True)
    k[3].markdown(ui.kpi(best["name"] if best else "—", "Strongest domain"), unsafe_allow_html=True)
    if not evs:
        st.info("Answer a practice question in the Interview tab to see your readiness here.")
        return
    left, right = st.columns([1, 1.3], gap="large")
    with left:
        st.markdown("<div class='ia-section'>Readiness by domain</div>", unsafe_allow_html=True)
        df = pd.DataFrame([{"Domain": v["name"], "Readiness": v["readiness_percent"] or 0, "Answered": v["answered"]}
                           for v in r["domains"].values()])
        chart = alt.Chart(df).mark_bar(cornerRadiusEnd=6, height=22).encode(
            x=alt.X("Readiness:Q", scale=alt.Scale(domain=[0, 100]), title="Readiness %"),
            y=alt.Y("Domain:N", sort=None, title=None),
            color=alt.Color("Domain:N", legend=None, scale=alt.Scale(domain=["DSA", "DBMS", "System Design", "HR / Behavioral"],
                                                                     range=["#0f766e", "#2563eb", "#7c3aed", "#b45309"])),
            tooltip=["Domain", "Readiness", "Answered"])
        st.altair_chart(chart.properties(height=200), use_container_width=True)
        st.caption(r["note"])
    with right:
        st.markdown("<div class='ia-section'>Scores over time</div>", unsafe_allow_html=True)
        d2 = pd.DataFrame([{"Answer": i + 1, "Technical": x["technical_score"], "Communication": x.get("communication_score", 0)}
                           for i, x in enumerate(evs)]).melt("Answer", var_name="Score", value_name="Points")
        line = alt.Chart(d2).mark_line(point=True, strokeWidth=2.5).encode(
            x=alt.X("Answer:O"), y=alt.Y("Points:Q", scale=alt.Scale(domain=[0, 10])),
            color=alt.Color("Score:N", scale=alt.Scale(range=["#2563eb", "#0f766e"]), legend=alt.Legend(orient="top", title=None)))
        st.altair_chart(line.properties(height=220), use_container_width=True)
    st.markdown("<div class='ia-section'>Practise your weak topics</div>", unsafe_allow_html=True)
    if r["weak_topics"]:
        cols = st.columns(min(3, len(r["weak_topics"])))
        for i, w in enumerate(r["weak_topics"]):
            with cols[i % len(cols)]:
                st.markdown(f"<div class='ia-card'><b>{ui.e(w['topic'].title())}</b><br>"
                            f"<span style='color:#64748b;font-size:.85rem'>{ui.e(memory.DOMAIN_NAMES[w['domain']])} · avg {w['avg_score']}/10</span></div>",
                            unsafe_allow_html=True)
                if st.button("Practise this", key=f"weak_{i}", use_container_width=True):
                    queue(f"Give me a {memory.DOMAIN_NAMES[w['domain']]} practice question about {w['topic']}.")
                    st.toast("Your question is ready in the Interview tab.")
                    st.rerun()
    else:
        st.success("No weak topics yet — keep practising.")
    with st.expander("All graded answers"):
        df = pd.DataFrame(evs)
        df["time"] = pd.to_datetime(df["ts"], unit="s").dt.strftime("%d %b %H:%M")
        df["domain"] = df["domain"].map(memory.DOMAIN_NAMES)
        st.dataframe(df[["time", "domain", "topic", "difficulty", "technical_score", "communication_score", "verdict"]].iloc[::-1],
                     hide_index=True, use_container_width=True)


# ------------------------------------------------------------------ resources
def resources_tab():
    st.markdown("<div class='ia-section'>Curated DSA problems</div>", unsafe_allow_html=True)
    st.caption("Hand-picked LeetCode problems. Solve them on LeetCode; links are curated, never generated.")
    probs = qb.dsa_problems()
    topics = sorted({p["topic"] for p in probs})
    pick = st.pills("Topic", ["all"] + topics, default="all", key="res_topic")
    shown = [p for p in probs if pick in (None, "all") or p["topic"] == pick]
    cols = st.columns(3)
    for i, p in enumerate(shown):
        cols[i % 3].markdown(ui.problem_card(p), unsafe_allow_html=True)
    st.markdown("<div class='ia-section'>Interview notes</div>", unsafe_allow_html=True)
    dom = st.segmented_control("Domain", list(memory.DOMAIN_NAMES), default="dsa", format_func=lambda d: memory.DOMAIN_NAMES[d],
                               key="res_dom") or "dsa"
    for c in kb().chunks:
        if c.domain == dom:
            with st.expander(c.section):
                st.markdown(c.text)


# ------------------------------------------------------------------ main
def main():
    if "user_id" not in st.session_state:
        login_screen()
        return
    uid = st.session_state.user_id
    if "thread_id" not in st.session_state:
        threads = accounts.list_threads(uid)
        st.session_state.thread_id = threads[0]["thread_id"] if threads else accounts.new_thread_id()
    st.session_state.setdefault("pending", None)
    sidebar(uid)
    try:
        has_msgs = bool(ia.history(uid, st.session_state.thread_id)[0])
    except Exception:
        has_msgs = False
    st.markdown(ui.hero(st.session_state.username, memory.readiness(memory.store(), uid), compact=has_msgs), unsafe_allow_html=True)
    t1, t2, t3 = st.tabs(["💬  Interview", "📈  Progress", "📚  Resources"])
    with t1:
        chat_tab(uid)
    with t2:
        progress_tab(uid)
    with t3:
        resources_tab()


main()
