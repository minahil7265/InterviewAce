"""Visual theme and HTML card helpers for the Streamlit UI. All dynamic text is HTML-escaped."""
from __future__ import annotations

from html import escape

CSS = """

<style>
:root { --ink:#0f1b2d; --ink2:#334155; --muted:#64748b; --line:#e2e8f0; --bg:#f6f8fb; --teal:#0f766e; --teal2:#14b8a6;
        --tint:#e6f4f1; --amber:#b45309; --amber-bg:#fff7e6; --red:#b42318; --red-bg:#fdecea; --green:#15803d; --green-bg:#e8f6ec; }
html, body, [class*="css"], .stApp { font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif; }
.stApp { background: var(--bg); }
.block-container { padding-top: 1.6rem; max-width: 1180px; }
header[data-testid="stHeader"] { background: transparent; }
/* sidebar */
section[data-testid="stSidebar"] { background: #0f1b2d; }
section[data-testid="stSidebar"] * { color: #e2e8f0; }
section[data-testid="stSidebar"] .stButton button { background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.10);
   color: #e2e8f0; text-align: left; justify-content: flex-start; border-radius: 10px; }
section[data-testid="stSidebar"] .stButton button:hover { background: rgba(255,255,255,.10); border-color: rgba(255,255,255,.2); }
section[data-testid="stSidebar"] .stButton button[kind="primary"] { background: var(--teal); border-color: var(--teal); justify-content: center; }
section[data-testid="stSidebar"] input { background: #1e293b !important; color: #f1f5f9 !important; }

/* profile expander */
section[data-testid="stSidebar"] [data-testid="stExpander"],
section[data-testid="stSidebar"] [data-testid="stExpander"] details,
section[data-testid="stSidebar"] [data-testid="stExpander"] summary { background: #1e293b !important; border-color: rgba(255,255,255,.12) !important; }
section[data-testid="stSidebar"] [data-testid="stExpander"] summary svg { fill: #e2e8f0 !important; color: #e2e8f0 !important; }

/* Level / Language / Focus boxes (andar tak dark) */
section[data-testid="stSidebar"] [data-baseweb="select"],
section[data-testid="stSidebar"] [data-baseweb="select"] * {
  background-color: #1e293b !important; color: #f1f5f9 !important; border-color: rgba(255,255,255,.18) !important; }
section[data-testid="stSidebar"] [data-baseweb="select"] svg { fill: #cbd5e1 !important; color: #cbd5e1 !important; }

/* Focus ke andar wala clear-all (x) icon hatao */
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="select"] > div > div:last-child > div:first-child:not(:last-child) { display: none !important; }
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] [aria-label="Clear all"],
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] [title="Clear all"] { display: none !important; }

/* dropdown arrow patti: har state mein dark */
section[data-testid="stSidebar"] [data-testid="stSelectbox"],
section[data-testid="stSidebar"] [data-testid="stMultiSelect"],
section[data-testid="stSidebar"] [data-testid="stSelectbox"] *,
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] *,
section[data-testid="stSidebar"] [data-testid="stSelectbox"] *::before,
section[data-testid="stSidebar"] [data-testid="stSelectbox"] *::after,
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] *::before,
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] *::after {
  background-color: #1e293b !important;
  background-image: none !important;
  color: #f1f5f9 !important;
  border-color: rgba(255,255,255,.18) !important;
}
section[data-testid="stSidebar"] [data-testid="stSelectbox"] svg,
section[data-testid="stSidebar"] [data-testid="stMultiSelect"] svg {
  background: transparent !important; fill: #cbd5e1 !important; color: #cbd5e1 !important;
}

/* tags teal (ye select wali rules ke BAAD hi rehni chahiye) */
section[data-testid="stSidebar"] [data-baseweb="tag"],
section[data-testid="stSidebar"] [data-baseweb="tag"] * { background-color: #0f766e !important; color: #fff !important; }

/* Save profile button */
section[data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button { background: #0f766e !important; border: 1px solid #0f766e !important; color: #fff !important; }

/* "Saved" box */
section[data-testid="stSidebar"] [data-testid="stAlert"],
section[data-testid="stSidebar"] [data-testid="stAlertContainer"] { background: rgba(21,128,61,.18) !important; border: 1px solid rgba(74,222,128,.4) !important; border-radius: 10px; }
section[data-testid="stSidebar"] [data-testid="stAlert"] *,
section[data-testid="stSidebar"] [data-testid="stAlertContainer"] * { background: transparent !important; color: #bbf7d0 !important; }

/* dropdown list popup */
[data-baseweb="popover"] ul, [data-baseweb="popover"] li { background: #1e293b !important; color: #f1f5f9 !important; }
[data-baseweb="popover"] li:hover { background: #0f766e !important; }
/* buttons */
.stButton button { border-radius: 10px; font-weight: 600; }
.stButton button[kind="primary"] { background: var(--teal); border-color: var(--teal); }
/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid var(--line); }
.stTabs [data-baseweb="tab"] { font-weight: 600; padding: 10px 16px; }
/* chat bubbles */
[data-testid="stChatMessage"] { background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px;
   box-shadow: 0 1px 2px rgba(15,27,45,.04); }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
[data-testid="stChatMessage"][aria-label*="from user"],
[data-testid="stChatMessage"]:has(.ia-user-mark) { background: var(--tint); border-color: #cfe9e4;
   margin-left: auto; max-width: 88%; }
[data-testid="stChatInput"] { border-radius: 14px; }
/* cards */
.ia-hero { background: linear-gradient(120deg, #0f1b2d 0%, #12334a 55%, #0f766e 100%); color: #fff; border-radius: 20px;
   padding: 26px 28px; margin-bottom: 18px; }
.ia-hero h1 { color: #fff; font-size: 1.75rem; margin: 0 0 4px; font-weight: 750; letter-spacing: -.01em; }
.ia-hero p { color: #cbd5e1; margin: 0; font-size: 1rem; }
.ia-hero.compact { padding: 14px 20px; border-radius: 16px; display: flex; align-items: center; gap: 18px; flex-wrap: wrap; }
.ia-hero.compact h1 { font-size: 1.1rem; margin: 0; } .ia-hero.compact .ia-pills { margin-top: 0; }
.ia-user-mark { display: none; }
.ia-pills { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 16px; }
.ia-pill { background: rgba(255,255,255,.10); border: 1px solid rgba(255,255,255,.18); border-radius: 999px; padding: 6px 12px;
   font-size: .85rem; color: #e2e8f0; }
.ia-pill b { color: #fff; }
.ia-card { background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: 18px; height: 100%;
   box-shadow: 0 1px 2px rgba(15,27,45,.04); }
.ia-domain { border-top: 4px solid var(--c, var(--teal)); min-height: 150px; }
.ia-domain .ic { font-size: 1.6rem; }
.ia-domain h3 { margin: 6px 0 4px; font-size: 1.05rem; color: var(--ink); }
.ia-domain p { margin: 0; color: var(--muted); font-size: .88rem; line-height: 1.35; }
.ia-badge { display: inline-block; border-radius: 999px; padding: 2px 10px; font-size: .75rem; font-weight: 650; margin: 0 4px 4px 0;
   background: #eef2f7; color: var(--ink2); }
.b-easy { background: var(--green-bg); color: var(--green); } .b-medium { background: var(--amber-bg); color: var(--amber); }
.b-hard { background: var(--red-bg); color: var(--red); } .b-teal { background: var(--tint); color: var(--teal); }
.ia-q { border-left: 5px solid var(--teal); background: #fff; border-radius: 14px; padding: 16px 18px; margin: 4px 0 10px;
   border-top: 1px solid var(--line); border-right: 1px solid var(--line); border-bottom: 1px solid var(--line); }
.ia-q .label { font-size: .72rem; text-transform: uppercase; letter-spacing: .08em; color: var(--muted); font-weight: 700; }
.ia-q .text { font-size: 1.08rem; color: var(--ink); font-weight: 600; margin: 6px 0 8px; line-height: 1.45; }
.ia-link { display: inline-block; margin-top: 4px; padding: 6px 12px; border-radius: 9px; background: var(--ink); color: #fff !important;
   text-decoration: none !important; font-size: .85rem; font-weight: 600; }
.ia-score { background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: 16px 18px; margin: 4px 0 10px; }
.ia-score .row { display: flex; gap: 22px; align-items: center; flex-wrap: wrap; }
.ia-ring { width: 74px; height: 74px; border-radius: 50%; display: grid; place-items: center;
   background: conic-gradient(var(--rc) calc(var(--v) * 1%), #e8edf3 0); }
.ia-ring > div { width: 58px; height: 58px; border-radius: 50%; background: #fff; display: grid; place-items: center;
   font-weight: 750; color: var(--ink); font-size: 1.05rem; }
.ia-ring-l { font-size: .75rem; color: var(--muted); text-align: center; margin-top: 4px; font-weight: 600; }
.ia-verdict { font-weight: 750; font-size: 1.05rem; }
.ia-chips { margin-top: 10px; } .ia-chips .h { font-size: .78rem; font-weight: 700; color: var(--muted); margin: 8px 0 4px; }
.chip-ok { background: var(--green-bg); color: var(--green); } .chip-miss { background: var(--red-bg); color: var(--red); }
.ia-next { margin-top: 10px; background: var(--tint); color: var(--teal); border-radius: 10px; padding: 8px 12px; font-size: .9rem; font-weight: 600; }
.ia-src { font-size: .82rem; color: var(--muted); margin: 2px 0 8px; } .ia-src span { background: #eef2f7; border-radius: 6px; padding: 2px 8px; margin-right: 6px; }
.ia-prob { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 14px; margin-bottom: 12px; min-height: 118px; }
.ia-prob h4 { margin: 0 0 6px; font-size: .98rem; color: var(--ink); }
.ia-kpi { background: #fff; border: 1px solid var(--line); border-radius: 16px; padding: 16px; }
.ia-kpi .v { font-size: 1.7rem; font-weight: 750; color: var(--ink); } .ia-kpi .l { color: var(--muted); font-size: .85rem; font-weight: 600; }
.ia-section { font-size: 1.05rem; font-weight: 700; color: var(--ink); margin: 14px 0 8px; }
.ia-login { background: linear-gradient(150deg, #0f1b2d 0%, #12334a 60%, #0f766e 100%); border-radius: 24px; padding: 36px; color: #fff; min-height: 460px; }
.ia-login h1 { color: #fff; font-size: 2.3rem; margin: 0 0 6px; font-weight: 800; }
.ia-login .tag { color: #99f6e4; font-weight: 600; margin-bottom: 22px; }
.ia-login .f { display: flex; gap: 12px; margin: 14px 0; color: #e2e8f0; } .ia-login .f b { color: #fff; display: block; }
.ia-voice { background: #fff; border: 1px dashed #cbd5e1; border-radius: 14px; padding: 4px 12px; }
</style>

"""

DOMAIN_META = {
    "dsa": ("🧩", "DSA", "Arrays, hashing, trees, graphs, recursion, DP", "#0f766e"),
    "dbms": ("🗄️", "DBMS & SQL", "Keys, normalization, joins, transactions, real SQL", "#2563eb"),
    "system_design": ("🏗️", "System Design", "Scaling, caching, databases, classic designs", "#7c3aed"),
    "hr": ("🤝", "HR & Behavioral", "STAR answers, strengths, teamwork, etiquette", "#b45309"),
}
VERDICT = {"strong": ("Strong answer", "#15803d"), "incomplete": ("Correct, but incomplete", "#0f766e"),
           "partial": ("Partly correct", "#b45309"), "incorrect": ("Not correct yet", "#b42318"),
           "vague": ("Too unclear to grade", "#64748b")}
NEXT = {"harder_question": "Next: a harder question", "follow_up": "Next: a follow-up on what was missing",
        "simpler_question": "Next: a simpler question to build up", "explain_and_retry": "Next: review the explanation, then retry",
        "clarify": "Next: try answering in your own words"}


def e(x) -> str:
    return escape(str(x if x is not None else ""))


def badge(text, cls="") -> str:
    return f"<span class='ia-badge {cls}'>{e(text)}</span>"


def hero(name: str, readiness: dict, compact: bool = False) -> str:
    pills = "".join(f"<span class='ia-pill'>{e(v['name'])}: <b>{e(str(v['readiness_percent']) + '%' if v['readiness_percent'] is not None else '—')}</b></span>"
                    for v in readiness["domains"].values())
    greet = "Welcome back" if readiness["total_answers"] else "Welcome"
    if compact:
        return f"<div class='ia-hero compact'><h1>🎯 {e(name)}</h1><div class='ia-pills'>{pills}</div></div>"
    return (f"<div class='ia-hero'><h1>{greet}, {e(name)} 👋</h1>"
            f"<p>Practise a real interview round, get graded instantly, and see exactly what to improve.</p>"
            f"<div class='ia-pills'>{pills}<span class='ia-pill'>Answers graded: <b>{readiness['total_answers']}</b></span></div></div>")


def domain_card(key: str) -> str:
    ic, name, desc, color = DOMAIN_META[key]
    return f"<div class='ia-card ia-domain' style='--c:{color}'><div class='ic'>{ic}</div><h3>{e(name)}</h3><p>{e(desc)}</p></div>"


def question_card(q: dict) -> str:
    diff = q.get("difficulty", "")
    link = q.get("practice_link")
    link_html = (f"<a class='ia-link' href='{e(link['url'])}' target='_blank' rel='noopener'>Practise “{e(link['title'])}” on LeetCode ↗</a>"
                 if link and str(link.get("url", "")).startswith("https://leetcode.com/") else "")
    note = f"<div style='color:#64748b;font-size:.85rem;margin-bottom:6px'>{e(q['note'])}</div>" if q.get("note") else ""
    name = DOMAIN_META.get(q.get("domain"), ("", q.get("domain", ""), "", ""))[1]
    return (f"<div class='ia-q'><div class='label'>Practice question · {e(q.get('id'))}</div>"
            f"<div class='text'>{e(q.get('question'))}</div>{note}"
            f"{badge(name, 'b-teal')}{badge(q.get('topic'))}{badge(diff, 'b-' + diff)} {link_html}</div>")


def ring(value: float, label: str, color: str) -> str:
    return (f"<div><div class='ia-ring' style='--v:{max(0, min(100, value * 10))};--rc:{color}'><div>{value:g}/10</div></div>"
            f"<div class='ia-ring-l'>{e(label)}</div></div>")


def score_card(res: dict) -> str:
    g = res.get("grade")
    if not g:
        return f"<div class='ia-score'><div class='ia-next'>{e(res.get('message', ''))}</div></div>"
    vtxt, vcol = VERDICT.get(g["verdict"], (g["verdict"], "#334155"))
    tcol = "#15803d" if g["technical_score"] >= 8 else "#0f766e" if g["technical_score"] >= 6 else "#b45309" if g["technical_score"] >= 4 else "#b42318"
    ok = "".join(badge(p, "chip-ok") for p in g.get("covered_points", [])[:6]) or badge("—")
    miss = "".join(badge(p, "chip-miss") for p in g.get("missing_points", [])[:6]) or badge("nothing important", "chip-ok")
    sql = res.get("sql_check")
    sql_html = ""
    if sql and "matches" in sql:
        sql_html = (f"<div class='ia-next' style='background:{'#e8f6ec' if sql['matches'] else '#fdecea'};"
                    f"color:{'#15803d' if sql['matches'] else '#b42318'}'>SQL sandbox: your query "
                    f"{'returns the expected result ✓' if sql['matches'] else 'does not return the expected result ✗'}"
                    f" ({e(sql.get('candidate_row_count', '?'))} rows vs {e(sql.get('expected_row_count', '?'))} expected)</div>")
    nxt = NEXT.get(res.get("next_action", ""), "")
    return (f"<div class='ia-score'><div class='row'>{ring(g['technical_score'], 'Technical', tcol)}"
            f"{ring(g['communication_score'], 'Communication', '#2563eb')}"
            f"<div style='flex:1;min-width:220px'><div class='ia-verdict' style='color:{vcol}'>{e(vtxt)}</div>"
            f"<div style='color:#334155;margin-top:4px;font-size:.92rem'>{e(g.get('feedback', ''))}</div></div></div>"
            f"<div class='ia-chips'><div class='h'>WHAT YOU COVERED</div>{ok}<div class='h'>WHAT'S MISSING</div>{miss}</div>"
            f"{sql_html}{f'<div class=ia-next>{e(nxt)}</div>' if nxt else ''}"
            f"<div style='color:#94a3b8;font-size:.75rem;margin-top:8px'>Practice estimate from a rubric, not a hiring decision.</div></div>")


def sources_line(sources: list[str]) -> str:
    return "<div class='ia-src'>📚 From the notes: " + "".join(f"<span>{e(s)}</span>" for s in sources) + "</div>"


def problem_card(p: dict) -> str:
    return (f"<div class='ia-prob'><h4>{e(p['title'])}</h4>{badge(p['topic'])}{badge(p['difficulty'], 'b-' + p['difficulty'])}<br>"
            f"<a class='ia-link' href='{e(p['url'])}' target='_blank' rel='noopener'>Open on LeetCode ↗</a></div>")


def kpi(value, label) -> str:
    return f"<div class='ia-kpi'><div class='v'>{e(value)}</div><div class='l'>{e(label)}</div></div>"


def login_panel() -> str:
    feats = [("🎯", "Real interview questions", "DSA, DBMS & SQL, System Design and HR"),
             ("⚡", "Instant, honest grading", "Scores, missing points and a model answer"),
             ("🧠", "Adapts to you", "Harder, simpler or a follow-up based on your answer"),
             ("🗣️", "English or Roman Urdu", "Type or speak your answer")]
    items = "".join(f"<div class='f'><div style='font-size:1.4rem'>{i}</div><div><b>{e(t)}</b>{e(d)}</div></div>" for i, t, d in feats)
    return f"<div class='ia-login'><h1>InterviewAce</h1><div class='tag'>AI-powered adaptive mock interviews</div>{items}</div>"
