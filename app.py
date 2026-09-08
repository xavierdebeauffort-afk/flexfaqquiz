"""
Flex Knowledge Quiz — Luminus sales team learning tool.
Run: python -m streamlit run tools/flex_quiz/app.py
"""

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
DEFAULT_QUESTIONS_FILE = QUIZ_DIR / "questions.yaml"
LANGUAGE_FILES = {
    "English": QUIZ_DIR / "questions_en.yaml",
    "Nederlands": QUIZ_DIR / "questions_nl.yaml",
    "Français": QUIZ_DIR / "questions_fr.yaml",
}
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
    layout="wide",
)


def load_questions(language: str = "English"):
    question_file = LANGUAGE_FILES.get(language, DEFAULT_QUESTIONS_FILE)
    if not question_file.exists():
        question_file = DEFAULT_QUESTIONS_FILE
    with open(question_file, encoding="utf-8") as f:
        return yaml.safe_load(f)["questions"]


# ── Session state ─────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "screen": "welcome",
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
        "language": "English",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()
all_questions = load_questions(st.session_state.get("language", "English"))
categories = ["All"] + sorted({q["category"] for q in all_questions})


# ── Game logic ────────────────────────────────────────────────────────────────
def start_game(language: str, category: str, duration_label: str):
    qs = (
        load_questions(language)
        if category == "All"
        else [q for q in load_questions(language) if q["category"] == category]
    )
    qs = list(qs)
    seed = int(time.time())
    rng = random.Random(seed)
    rng.shuffle(qs)
    duration = DURATION_OPTIONS[duration_label]
    st.session_state.update(
        {
            "screen": "playing",
            "language": language,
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
        @import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800;900&family=Mulish:wght@400;500;600;700&display=swap');

        :root {
            --bg: #f5f8fb;
            --surface: #ffffff;
            --surface-soft: #eef4f9;
            --border: #dfe7ef;
            --text: #26355e;
            --muted: #67758f;
            --accent: #00B612;
            --accent-soft: rgba(0, 182, 18, 0.10);
            --danger: #e74c3c;
            --warn: #e67e22;
            --shadow: rgba(38, 53, 94, 0.08);
        }

        .stApp, [data-testid="stAppViewContainer"] {
            background: linear-gradient(180deg, #f8fbff 0%, #f2f7fb 100%) !important;
            color: var(--text) !important;
        }
        [data-testid="stHeader"] { display: none !important; }
        #MainMenu, footer { visibility: hidden !important; }
        .stApp > header { display: none !important; }

        html, body, p, label, .stSelectbox, .stRadio, .stTextInput, .stSlider {
            font-family: 'Mulish', 'Segoe UI', sans-serif !important;
        }
        h1, h2, h3, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
            font-family: 'Nunito', ui-rounded, sans-serif !important;
            color: var(--text) !important;
            letter-spacing: -0.02em !important;
        }
        .stMarkdown p, .stMarkdown li { color: var(--text) !important; }
        .stCaption p { color: var(--muted) !important; font-size: 0.82rem !important; }

        [data-testid="stMetricLabel"] {
            color: var(--muted) !important;
            font-size: 0.72rem !important;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            font-weight: 700 !important;
        }
        [data-testid="stMetricValue"] {
            color: var(--text) !important;
            font-size: 1.8rem !important;
            font-weight: 800 !important;
        }

        hr { border-color: var(--border) !important; margin: 20px 0 !important; }

        .stButton > button[kind="primary"] {
            background-color: var(--accent) !important;
            border: none !important;
            color: #ffffff !important;
            font-weight: 800 !important;
            font-size: 1rem !important;
            letter-spacing: 0.02em !important;
            border-radius: 10px !important;
            padding: 12px 22px !important;
            box-shadow: 0 8px 18px rgba(0, 182, 18, 0.18) !important;
            transition: transform 0.12s ease, box-shadow 0.12s ease !important;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #12c221 !important;
            box-shadow: 0 10px 22px rgba(0, 182, 18, 0.24) !important;
            transform: translateY(-1px) !important;
        }

        .stButton > button:not([kind="primary"]) {
            background-color: var(--surface) !important;
            border: 1px solid var(--border) !important;
            color: var(--text) !important;
            font-size: 0.97rem !important;
            text-align: left !important;
            border-radius: 10px !important;
            padding: 14px 18px !important;
            width: 100% !important;
            box-shadow: 0 2px 8px rgba(38,53,94,0.04) !important;
            transition: border-color 0.12s ease, box-shadow 0.12s ease !important;
        }
        .stButton > button:not([kind="primary"]):hover {
            border-color: var(--accent) !important;
            background-color: var(--accent-soft) !important;
            box-shadow: 0 6px 16px rgba(0, 182, 18, 0.10) !important;
        }

        .stProgress > div > div > div > div {
            background: linear-gradient(90deg, #0ba311, var(--accent)) !important;
            border-radius: 6px !important;
        }
        .stProgress > div > div {
            background-color: #dfeaf3 !important;
            border-radius: 6px !important;
        }

        [data-testid="stAlertContainer"] {
            border-radius: 10px !important;
            border: 1px solid var(--border) !important;
        }

        .stTextInput input, .stSelectbox div[data-baseweb="select"] > div {
            background-color: var(--surface) !important;
            border-color: var(--border) !important;
            color: var(--text) !important;
            border-radius: 10px !important;
            box-shadow: none !important;
        }
        .stRadio label, .stRadio [data-testid="stMarkdownContainer"] p { color: var(--text) !important; }

        .opt-correct {
            background: rgba(0,182,18,0.10);
            border-left: 4px solid var(--accent);
            color: #1a5d1e;
            padding: 12px 16px;
            border-radius: 0 8px 8px 0;
            margin: 6px 0;
            font-size: 0.96rem;
            font-weight: 600;
        }
        .opt-wrong {
            background: rgba(231,76,60,0.08);
            border-left: 4px solid var(--danger);
            color: #9f2d2d;
            padding: 12px 16px;
            border-radius: 0 8px 8px 0;
            margin: 6px 0;
            font-size: 0.96rem;
            font-weight: 600;
        }
        .opt-neutral {
            background: #f1f5f9;
            border-left: 4px solid var(--border);
            color: var(--muted);
            padding: 12px 16px;
            border-radius: 0 8px 8px 0;
            margin: 6px 0;
            font-size: 0.96rem;
        }

        .cat-pill {
            display: inline-block;
            background: var(--accent-soft);
            color: var(--accent);
            font-size: 0.72rem;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            padding: 4px 10px;
            border-radius: 999px;
            margin-bottom: 12px;
        }

        .q-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 28px 30px 18px 30px;
            margin: 16px 0 20px 0;
            box-shadow: 0 8px 18px var(--shadow);
        }
        .q-card h3 {
            color: var(--text) !important;
            font-size: 1.2rem !important;
            font-weight: 700 !important;
            line-height: 1.5 !important;
            margin: 0 !important;
        }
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
        <div style="text-align:center;padding:42px 0 26px 0;max-width:760px;margin:0 auto;">
          <div style="font-size:0.72rem;letter-spacing:0.14em;text-transform:uppercase;
                      color:#00B612;margin-bottom:12px;font-weight:800;font-family:'Nunito',sans-serif;">
            LUMINUS ENERGY
          </div>
          <div style="font-size:3rem;font-weight:900;color:#26355e;line-height:1.05;
                      letter-spacing:-0.04em;font-family:'Nunito',sans-serif;">
            Flex Knowledge Quiz
          </div>
          <div style="color:#67758f;margin-top:14px;font-size:1rem;max-width:520px;
                      margin-left:auto;margin-right:auto;line-height:1.6;font-family:'Mulish',sans-serif;">
            Build product fluency with quick recall drills and structured study review.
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

    language = st.selectbox("Language", ["English", "Nederlands", "Français"], index=0)
    st.session_state["language"] = language
    all_questions = load_questions(language)
    categories = ["All"] + sorted({q["category"] for q in all_questions})

    # ── Config row ───────────────────────────────────────────────────────────
    if is_study:
        col_cat = st.columns([1])[0]
        duration_label = "Study mode"
    else:
        col_cat, col_dur = st.columns([2, 2])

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

    btn_label = "Start Study Session  →" if is_study else "Start Quiz  →"
    if st.button(
        btn_label,
        type="primary",
        use_container_width=True,
    ):
        start_game(language, category, duration_label)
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
    _ = end_t - st.session_state.start_time
    is_study = st.session_state.study_mode

    if st.session_state.finish_reason == "completed":
        st.markdown("## ⚡ All done!")
    else:
        st.markdown("## ⏱ Time's Up!")
    st.markdown(f"## Practice session · {st.session_state.duration_label}")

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

    # Practice-only view: no leaderboard and no competition metrics.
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

    st.divider()
    if st.button("Practice Again", type="primary", use_container_width=True):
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
