"""
Flex Knowledge Quiz — Luminus sales team learning tool.
Run: python -m streamlit run tools/flex_quiz/app.py
"""

import json
import math
import random
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
import yaml
from streamlit_autorefresh import st_autorefresh

# ── Config ────────────────────────────────────────────────────────────────────
QUIZ_DIR = Path(__file__).parent
QUESTIONS_FILE = QUIZ_DIR / "questions.yaml"
SCORES_FILE = QUIZ_DIR / "scores.json"
TOP_N = 10

DURATION_OPTIONS = {
    "1 min": 60,
    "2 min": 120,
    "3 min": 180,
    "5 min": 300,
    "Study mode": None,
}
DEFAULT_DURATION_LABEL = "3 min"

st.set_page_config(
    page_title="Flex Knowledge Quiz",
    page_icon="⚡",
    layout="centered",
)

# ── Data loading ──────────────────────────────────────────────────────────────
def load_questions():
    with open(QUESTIONS_FILE, encoding="utf-8") as f:
        return yaml.safe_load(f)["questions"]


def load_scores() -> list:
    if SCORES_FILE.exists():
        return json.loads(SCORES_FILE.read_text(encoding="utf-8"))
    return []


def save_score(name: str, score: int, total: int, pct: float, elapsed: float) -> list:
    scores = load_scores()
    scores.append(
        {
            "name": name,
            "score": score,
            "total": total,
            "pct": round(pct, 1),
            "elapsed": round(elapsed, 1),
            "date": time.strftime("%Y-%m-%d %H:%M"),
        }
    )
    scores.sort(key=lambda x: (-x["score"], x["elapsed"]))
    SCORES_FILE.write_text(json.dumps(scores[:50], indent=2), encoding="utf-8")
    return scores


# ── Session state ─────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "screen": "welcome",
        "player_name": "",
        "questions": [],
        "q_idx": 0,
        "score": 0,
        "answered": [],
        "start_time": None,
        "game_seed": 0,
        "choice_made": None,
        "choice_correct": None,
        "show_feedback": False,
        "category": "All",
        "duration_label": DEFAULT_DURATION_LABEL,
        "duration": DURATION_OPTIONS[DEFAULT_DURATION_LABEL],
        "study_mode": False,
        "score_saved": False,
        "game_end_time": None,
        "finish_reason": "time",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()
all_questions = load_questions()
categories = ["All"] + sorted({q["category"] for q in all_questions})


# ── Game logic ────────────────────────────────────────────────────────────────
def start_game(name: str, category: str, duration_label: str):
    qs = (
        all_questions
        if category == "All"
        else [q for q in all_questions if q["category"] == category]
    )
    qs = list(qs)
    seed = int(time.time())
    rng = random.Random(seed)
    rng.shuffle(qs)
    duration = DURATION_OPTIONS[duration_label]
    st.session_state.update(
        {
            "screen": "playing",
            "player_name": name,
            "questions": qs,
            "q_idx": 0,
            "score": 0,
            "answered": [],
            "start_time": time.time(),
            "game_seed": seed,
            "choice_made": None,
            "choice_correct": None,
            "show_feedback": False,
            "duration_label": duration_label,
            "duration": duration,
            "study_mode": duration is None,
            "score_saved": False,
            "game_end_time": None,
            "finish_reason": "completed",
        }
    )


def time_left() -> float:
    dur = st.session_state.duration
    if dur is None:
        return float("inf")
    return max(0.0, dur - (time.time() - st.session_state.start_time))


def current_q():
    idx = st.session_state.q_idx
    qs = st.session_state.questions
    return qs[idx] if idx < len(qs) else None


def shuffled_options(q, q_idx: int) -> list:
    opts = list(q["options"])
    rng = random.Random(st.session_state.game_seed + q_idx)
    rng.shuffle(opts)
    return opts


def record_answer(chosen: str, q):
    correct = chosen == q["answer"]
    st.session_state.choice_made = chosen
    st.session_state.choice_correct = correct
    st.session_state.show_feedback = True
    if correct:
        st.session_state.score += 1
    st.session_state.answered.append(
        {
            "q": q["question"],
            "category": q["category"],
            "correct": correct,
            "chosen": chosen,
            "answer": q["answer"],
            "explanation": q.get("explanation", ""),
        }
    )


def advance():
    st.session_state.q_idx += 1
    st.session_state.choice_made = None
    st.session_state.choice_correct = None
    st.session_state.show_feedback = False
    if st.session_state.q_idx >= len(st.session_state.questions):
        st.session_state.screen = "finished"
        st.session_state.game_end_time = time.time()
        st.session_state.finish_reason = "completed"
    elif not st.session_state.study_mode and time_left() <= 0:
        st.session_state.screen = "finished"
        st.session_state.game_end_time = time.time()
        st.session_state.finish_reason = "time"


# ── Shared styling ────────────────────────────────────────────────────────────
def inject_css():
    st.markdown(
        """
        <style>
        /* ── Base ───────────────────────────────────────────────── */
        :root {
            --bg:      #0b1219;
            --surface: #111c26;
            --border:  #1e3040;
            --text:    #dde6ee;
            --muted:   #5a7a90;
            --accent:  #00B612;
            --danger:  #e74c3c;
            --warn:    #e67e22;
        }
        .stApp, [data-testid="stAppViewContainer"] {
            background-color: var(--bg) !important;
        }
        [data-testid="stHeader"] { display: none !important; }
        #MainMenu, footer { visibility: hidden !important; }
        .stApp > header { display: none !important; }

        /* ── Typography ─────────────────────────────────────────── */
        .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
            color: var(--text) !important;
            font-weight: 800 !important;
        }
        .stMarkdown p, .stMarkdown li { color: var(--text) !important; }
        .stCaption p { color: var(--muted) !important; font-size: 0.82rem !important; }

        /* ── Metrics ────────────────────────────────────────────── */
        [data-testid="stMetricLabel"] {
            color: var(--muted) !important;
            font-size: 0.72rem !important;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        [data-testid="stMetricValue"] {
            color: var(--text) !important;
            font-size: 1.9rem !important;
            font-weight: 800 !important;
        }

        /* ── Divider ────────────────────────────────────────────── */
        hr { border-color: var(--border) !important; margin: 20px 0 !important; }

        /* ── Primary button (Start / Next) ──────────────────────── */
        .stButton > button[kind="primary"] {
            background-color: var(--accent) !important;
            border: none !important;
            color: #000 !important;
            font-weight: 800 !important;
            font-size: 1rem !important;
            letter-spacing: 0.4px !important;
            border-radius: 6px !important;
            padding: 14px 28px !important;
            transition: background 0.15s, box-shadow 0.15s, transform 0.1s !important;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #00d615 !important;
            box-shadow: 0 0 20px rgba(0,182,18,0.40) !important;
            transform: translateY(-1px) !important;
        }
        .stButton > button[kind="primary"]:active {
            transform: translateY(0) !important;
        }

        /* ── Answer option buttons ──────────────────────────────── */
        .stButton > button:not([kind="primary"]) {
            background-color: var(--surface) !important;
            border: 1px solid var(--border) !important;
            color: var(--text) !important;
            font-size: 0.97rem !important;
            text-align: left !important;
            border-radius: 6px !important;
            padding: 14px 20px !important;
            width: 100% !important;
            transition: border-color 0.12s, background 0.12s, box-shadow 0.12s !important;
        }
        .stButton > button:not([kind="primary"]):hover {
            border-color: var(--accent) !important;
            background-color: rgba(0,182,18,0.07) !important;
            box-shadow: 0 0 0 1px rgba(0,182,18,0.25) !important;
            color: #fff !important;
        }

        /* ── Progress bar ───────────────────────────────────────── */
        .stProgress > div > div > div > div {
            background: linear-gradient(90deg, #009e10, var(--accent)) !important;
            border-radius: 4px !important;
        }
        .stProgress > div > div {
            background-color: var(--border) !important;
            border-radius: 4px !important;
        }

        /* ── Alerts ─────────────────────────────────────────────── */
        [data-testid="stAlertContainer"] {
            border-radius: 6px !important;
        }

        /* ── Inputs / Selects ────────────────────────────────────── */
        .stTextInput input, .stSelectbox div[data-baseweb="select"] > div {
            background-color: var(--surface) !important;
            border-color: var(--border) !important;
            color: var(--text) !important;
            border-radius: 6px !important;
        }
        .stRadio label { color: var(--text) !important; }
        .stRadio [data-testid="stMarkdownContainer"] p { color: var(--text) !important; }

        /* ── Answer feedback boxes ──────────────────────────────── */
        .opt-correct {
            background: rgba(0,182,18,0.12);
            border-left: 4px solid var(--accent);
            color: #b6f5b9;
            padding: 12px 16px;
            border-radius: 0 6px 6px 0;
            margin: 6px 0;
            font-size: 0.97rem;
        }
        .opt-wrong {
            background: rgba(231,76,60,0.12);
            border-left: 4px solid var(--danger);
            color: #f5b6b0;
            padding: 12px 16px;
            border-radius: 0 6px 6px 0;
            margin: 6px 0;
            font-size: 0.97rem;
        }
        .opt-neutral {
            background: rgba(30,48,64,0.5);
            border-left: 4px solid var(--border);
            color: var(--muted);
            padding: 12px 16px;
            border-radius: 0 6px 6px 0;
            margin: 6px 0;
            font-size: 0.97rem;
        }

        /* ── Category pill ──────────────────────────────────────── */
        .cat-pill {
            display: inline-block;
            background: rgba(0,182,18,0.12);
            color: var(--accent);
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 1.2px;
            padding: 3px 10px;
            border-radius: 20px;
            margin-bottom: 10px;
        }

        /* ── Question card ──────────────────────────────────────── */
        .q-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 28px 32px 20px 32px;
            margin: 16px 0 20px 0;
        }
        .q-card h3 { color: var(--text) !important; font-size: 1.2rem !important;
                     font-weight: 700 !important; line-height: 1.5 !important; margin: 0 !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_js_timer(remaining: float, total_duration: int):
    """Client-side JS countdown — updates every 100ms without server reruns."""
    if remaining > total_duration * 0.5:
        init_color = "#27ae60"
    elif remaining > total_duration * 0.25:
        init_color = "#e67e22"
    else:
        init_color = "#e74c3c"
    components.html(
        f"""
        <div style="display:flex;align-items:center;justify-content:center">
          <span id="ctimer" style="font-size:2.8rem;font-weight:800;
                font-family:monospace;color:{init_color}">{math.ceil(remaining)}s</span>
        </div>
        <script>
          var rem = {remaining:.3f};
          var dur = {total_duration};
          var t0  = Date.now();
          setInterval(function() {{
            var cur = Math.max(0, rem - (Date.now() - t0) / 1000);
            var el  = document.getElementById('ctimer');
            if (!el) return;
            el.textContent = Math.ceil(cur) + 's';
            var pct = cur / dur;
            if      (pct > 0.5)  el.style.color = '#27ae60';
            else if (pct > 0.25) el.style.color = '#e67e22';
            else                  el.style.color = '#e74c3c';
          }}, 100);
        </script>
        """,
        height=70,
    )


# ── Welcome screen ────────────────────────────────────────────────────────────
def render_welcome():
    inject_css()

    # ── Hero ────────────────────────────────────────────────────────────────
    st.markdown("""
        <div style="text-align:center;padding:44px 0 28px 0">
          <div style="font-size:0.7rem;letter-spacing:3px;text-transform:uppercase;
                      color:#00B612;margin-bottom:14px;font-weight:700">LUMINUS ENERGY</div>
          <div style="font-size:2.6rem;font-weight:900;color:#dde6ee;line-height:1.1;
                      letter-spacing:-0.5px">Flex Knowledge Quiz</div>
          <div style="color:#5a7a90;margin-top:12px;font-size:0.95rem;max-width:440px;
                      margin-left:auto;margin-right:auto;line-height:1.6">
            Build product fluency. Speed rounds drill recall.<br>
            Study mode is for onboarding and deep review.
          </div>
        </div>
    """, unsafe_allow_html=True)

    st.divider()

    # ── Mode selection (prominent radio) ────────────────────────────────────
    mode_choice = st.radio(
        "Select mode",
        options=["⚡  Speed Round", "📚  Study Mode"],
        horizontal=True,
        label_visibility="collapsed",
    )
    is_study = mode_choice.startswith("📚")

    # ── Config row ───────────────────────────────────────────────────────────
    if is_study:
        col_name, col_cat = st.columns([3, 2])
        duration_label = "Study mode"
    else:
        col_name, col_cat, col_dur = st.columns([3, 2, 2])

    with col_name:
        name = st.text_input("Your name", max_chars=30, placeholder="Enter your name…",
                              label_visibility="collapsed")
        st.caption("Your name")
    with col_cat:
        category = st.selectbox("Category", categories, label_visibility="collapsed")
        st.caption("Category")
    if not is_study:
        with col_dur:
            speed_labels = [k for k, v in DURATION_OPTIONS.items() if v is not None]
            dur_pick = st.selectbox("Duration", speed_labels,
                                     index=speed_labels.index(DEFAULT_DURATION_LABEL),
                                     label_visibility="collapsed")
            st.caption("Duration")
            duration_label = dur_pick

    n_qs = (len(all_questions) if category == "All"
            else sum(1 for q in all_questions if q["category"] == category))
    if is_study:
        st.caption(f"{n_qs} questions available · no timer · explanations shown after each answer")
    else:
        st.caption(f"{n_qs} questions available · {DURATION_OPTIONS[duration_label]}s on the clock")

    st.divider()

    # ── Leaderboard ──────────────────────────────────────────────────────────
    scores = load_scores()
    if scores:
        st.markdown("""
            <div style="font-size:0.7rem;letter-spacing:2px;text-transform:uppercase;
                        color:#00B612;font-weight:700;margin-bottom:12px">🏆 LEADERBOARD</div>
        """, unsafe_allow_html=True)
        hcols = st.columns([3, 1, 1, 2])
        for h, c in zip(["Player", "Score", "Accuracy", "Date"], hcols):
            c.markdown(f"<span style='color:#5a7a90;font-size:0.75rem;text-transform:uppercase;"
                       f"letter-spacing:0.8px'>{h}</span>", unsafe_allow_html=True)
        medals = ["🥇", "🥈", "🥉"]
        for i, s in enumerate(scores[:TOP_N], 1):
            icon = medals[i - 1] if i <= 3 else f"<span style='color:#5a7a90'>{i}.</span>"
            dcols = st.columns([3, 1, 1, 2])
            dcols[0].markdown(f"{icon} **{s['name']}**", unsafe_allow_html=True)
            dcols[1].markdown(f"**{s['score']}**")
            dcols[2].markdown(f"{s['pct']}%")
            dcols[3].markdown(f"<span style='color:#5a7a90;font-size:0.85rem'>{s['date']}</span>",
                              unsafe_allow_html=True)
        st.divider()

    btn_label = "Start Study Session  →" if is_study else "Start Quiz  →"
    if st.button(
        btn_label,
        disabled=not (name or "").strip(),
        type="primary",
        use_container_width=True,
    ):
        start_game(name.strip(), category, duration_label)
        st.rerun()


# ── Playing screen ─────────────────────────────────────────────────────────────
def render_playing():
    inject_css()

    is_study = st.session_state.study_mode

    if not is_study:
        # 3s server tick — JS handles visual countdown, server only checks expiry
        st_autorefresh(interval=3000, key="quiz_tick")
        tl = time_left()
        if tl <= 0 and not st.session_state.show_feedback:
            st.session_state.screen = "finished"
            st.session_state.game_end_time = time.time()
            st.session_state.finish_reason = "time"
            st.rerun()
            return

    q = current_q()
    if q is None:
        st.session_state.screen = "finished"
        st.session_state.game_end_time = time.time()
        st.session_state.finish_reason = "completed"
        st.rerun()
        return

    total_qs = len(st.session_state.questions)
    q_idx = st.session_state.q_idx

    # ── Header ──────────────────────────────────────────────────────────────
    if is_study:
        c1, c2, c3 = st.columns(3)
        c1.markdown("📚 **Study Mode**")
        c2.metric("Correct so far", st.session_state.score)
        c3.metric("Progress", f"{q_idx + 1} / {total_qs}")
        st.progress(q_idx / total_qs if total_qs > 0 else 0)
    else:
        dur = st.session_state.duration
        tl = time_left()
        c1, c2, c3 = st.columns(3)
        with c1:
            render_js_timer(tl, dur)
        c2.metric("Score", st.session_state.score)
        c3.metric("Question", f"{q_idx + 1} / {total_qs}")
        st.progress(tl / dur if dur else 0)

    st.divider()
    # Question card
    st.markdown(
        f"<div class='q-card'>"
        f"<div class='cat-pill'>{q['category']}</div>"
        f"<h3>{q['question']}</h3>"
        f"</div>",
        unsafe_allow_html=True,
    )

    options = shuffled_options(q, q_idx)

    # ── Feedback state ───────────────────────────────────────────────────────
    if st.session_state.show_feedback:
        for opt in options:
            is_correct = opt == q["answer"]
            was_chosen = opt == st.session_state.choice_made
            if is_correct:
                st.markdown(f"<div class='opt-correct'>✓ &nbsp;{opt}</div>", unsafe_allow_html=True)
            elif was_chosen:
                st.markdown(f"<div class='opt-wrong'>✗ &nbsp;{opt}</div>", unsafe_allow_html=True)
            else:
                st.markdown(f"<div class='opt-neutral'>{opt}</div>", unsafe_allow_html=True)

        if q.get("explanation"):
            st.info(f"💡 {q['explanation']}")

        st.write("")
        tl_now = time_left()
        if is_study or tl_now > 0:
            if st.button("Next →", type="primary", use_container_width=True):
                advance()
                st.rerun()
        else:
            st.warning("Time's up!")
            if st.button("See Results", type="primary", use_container_width=True):
                st.session_state.screen = "finished"
                st.session_state.game_end_time = time.time()
                st.session_state.finish_reason = "time"
                st.rerun()

    # ── Answer buttons ───────────────────────────────────────────────────────
    else:
        if is_study:
            st.caption("Select the correct answer to reveal the explanation.")
        for i, opt in enumerate(options):
            if st.button(opt, key=f"opt_{i}", use_container_width=True):
                record_answer(opt, q)
                st.rerun()


# ── Finished screen ───────────────────────────────────────────────────────────
def render_finished():
    inject_css()

    answered = st.session_state.answered
    score = st.session_state.score
    total = len(answered)
    pct = (score / total * 100) if total > 0 else 0
    end_t = st.session_state.game_end_time or time.time()
    el = end_t - st.session_state.start_time
    is_study = st.session_state.study_mode

    if st.session_state.finish_reason == "completed":
        st.markdown("## ⚡ All done!")
    else:
        st.markdown("## ⏱ Time's Up!")
    st.markdown(f"**{st.session_state.player_name}** · {st.session_state.duration_label}")

    c1, c2, c3 = st.columns(3)
    c1.metric("Correct", score)
    c2.metric("Answered", total)
    c3.metric("Accuracy", f"{pct:.0f}%")

    if is_study:
        if pct >= 85:
            st.success("Excellent — you know this material well.")
        elif pct >= 70:
            st.info("Good. Review the missed ones below and you're client-ready.")
        else:
            st.warning("Keep reading — focus on the categories you missed.")
    else:
        if pct >= 85:
            st.success("Outstanding — you could run the Flex onboarding yourself.")
        elif pct >= 70:
            st.info("Strong result. Review the missed questions below and you're client-ready.")
        elif pct >= 50:
            st.warning("Solid base. Focus on the categories you missed most.")
        else:
            st.error("Keep at it — go back to the FAQ and replay until you hit 70%+.")

    # Leaderboard only for speed rounds; save only once
    if not is_study:
        if not st.session_state.score_saved:
            scores = save_score(st.session_state.player_name, score, total, pct, el)
            st.session_state.score_saved = True
        else:
            scores = load_scores()
    else:
        scores = None

    # Category breakdown
    if answered:
        st.divider()
        st.markdown("### Results by category")
        cat_stats: dict = {}
        for a in answered:
            cat = a["category"]
            if cat not in cat_stats:
                cat_stats[cat] = {"correct": 0, "total": 0}
            cat_stats[cat]["total"] += 1
            if a["correct"]:
                cat_stats[cat]["correct"] += 1
        hcols = st.columns([3, 2, 2])
        for h, c in zip(["Category", "Score", "%"], hcols):
            c.markdown(f"**{h}**")
        for cat, s in sorted(cat_stats.items()):
            cat_pct = s["correct"] / s["total"] * 100
            icon = "✅" if cat_pct >= 70 else ("⚠️" if cat_pct >= 50 else "❌")
            dcols = st.columns([3, 2, 2])
            dcols[0].markdown(f"{icon} {cat}")
            dcols[1].markdown(f"{s['correct']}/{s['total']}")
            dcols[2].markdown(f"{cat_pct:.0f}%")

    # Missed questions
    missed = [a for a in answered if not a["correct"]]
    if missed:
        st.divider()
        st.markdown("### Missed questions — review these")
        for a in missed:
            label = a["q"][:80] + ("…" if len(a["q"]) > 80 else "")
            with st.expander(label):
                st.markdown(f"**Your answer:** {a['chosen']}")
                st.markdown(f"**Correct answer:** ✅ {a['answer']}")
                if a.get("explanation"):
                    st.info(f"💡 {a['explanation']}")

    # Leaderboard (speed rounds only)
    if scores:
        st.divider()
        st.markdown("### 🏆 Leaderboard")
        medals = ["🥇", "🥈", "🥉"]
        for i, s in enumerate(scores[:TOP_N], 1):
            icon = medals[i - 1] if i <= 3 else f"{i}."
            st.markdown(
                f"{icon} **{s['name']}** — {s['score']} correct ({s['pct']}%) · {s['date']}"
            )

    st.divider()
    if st.button("Play Again", type="primary", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()


# ── Router ─────────────────────────────────────────────────────────────────────
screen = st.session_state.screen
if screen == "welcome":
    render_welcome()
elif screen == "playing":
    render_playing()
elif screen == "finished":
    render_finished()
