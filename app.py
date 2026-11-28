import json
import os
import time
import datetime
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# ==================== CONFIGURATION ====================
PRESENTER_NAME = "Dr. Anurag Nema"
ADMIN_PASSWORD = "admin123"
QUIZ_MINUTES = 60
RESULTS_FILE = "results.csv"
QUESTIONS_FILE = "questions.json"
MARKS_CORRECT = 4
MARKS_WRONG = -1

st.set_page_config(
    page_title="Quiz by " + PRESENTER_NAME,
    page_icon="🌾",
    layout="wide",
)

# ==================== DATA LOADING ====================
@st.cache_data
def load_questions():
    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_result(row: dict):
    df_new = pd.DataFrame([row])
    if os.path.exists(RESULTS_FILE):
        df_old = pd.read_csv(RESULTS_FILE)
        df_all = pd.concat([df_old, df_new], ignore_index=True)
    else:
        df_all = df_new
    df_all.to_csv(RESULTS_FILE, index=False)


# ==================== TIMER + ANTI-CHEAT ====================
def timer_and_anti_cheat(start_ts: float, duration_min: int = QUIZ_MINUTES):
    end_ms = int((start_ts + duration_min * 60) * 1000)
    quiz_id = int(start_ts)
    components.html(
        f"""
        <div id="quiz-timer" style="font-family:Arial,Helvetica,sans-serif;font-size:24px;
             font-weight:700;color:#b71c1c;text-align:center;padding:10px;margin-bottom:6px;
             border:2px solid #b71c1c;border-radius:10px;background:#fff3f3;">
             ⏱ 60:00
        </div>
        <script>
        (function() {{
            const END_TIME = {end_ms};
            const QUIZ_ID  = {quiz_id};
            const parentWin = window.parent;
            const parentDoc = parentWin.document;

            function fireSubmit() {{
                try {{
                    if (parentWin.__quizFiredFor === QUIZ_ID) return;
                    parentWin.__quizFiredFor = QUIZ_ID;
                }} catch (e) {{}}
                const buttons = parentDoc.querySelectorAll('button');
                for (let i = 0; i < buttons.length; i++) {{
                    const txt = (buttons[i].innerText || '').toLowerCase();
                    if (txt.indexOf('submit quiz') !== -1) {{
                        buttons[i].click();
                        return;
                    }}
                }}
            }}

            function tick() {{
                const rem = Math.max(0, Math.floor((END_TIME - Date.now()) / 1000));
                const m = String(Math.floor(rem / 60)).padStart(2, '0');
                const s = String(rem % 60).padStart(2, '0');
                const el = document.getElementById('quiz-timer');
                if (el) el.textContent = '⏱ ' + m + ':' + s;
                if (rem <= 0) {{ fireSubmit(); return; }}
                setTimeout(tick, 1000);
            }}
            tick();

            parentDoc.addEventListener('visibilitychange', function() {{
                if (parentDoc.hidden) fireSubmit();
            }});
        }})();
        </script>
        """,
        height=90,
    )


# ==================== SESSION STATE ====================
def init_state():
    defaults = {
        "quiz_started": False,
        "submitted": False,
        "start_time": None,
        "student_name": "",
        "final_answers": {},
        "result": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_state()
questions = load_questions()

# ==================== SIDEBAR : ADMIN ====================
with st.sidebar:
    st.header("🔐 Admin Dashboard")
    pwd = st.text_input("Admin Password", type="password", key="admin_pwd")

    if pwd:
        if pwd == ADMIN_PASSWORD:
            st.success("Logged in as Admin")
            if os.path.exists(RESULTS_FILE):
                df = pd.read_csv(RESULTS_FILE)
                st.dataframe(df, use_container_width=True)
                st.download_button(
                    label="⬇️ Download results.csv",
                    data=df.to_csv(index=False).encode("utf-8"),
                    file_name="results.csv",
                    mime="text/csv",
                )
                st.caption(f"Total attempts recorded: {len(df)}")
            else:
                st.info("No results recorded yet.")
        else:
            st.error("Incorrect password")

# ==================== HEADER ====================
st.title("🌾 Quiz by " + PRESENTER_NAME)
st.caption(
    "Structure & composition of grains and pulses · Anti-nutritional factors · "
    "Milling of grains and pulses · Traditional products · Protein concentrates/isolates · "
    "Modified starches & proteins"
)

# ==================== PAGE 1 : START ====================
if not st.session_state.quiz_started:
    st.subheader("👤 Student Details")
    st.write(
        f"This quiz contains **{len(questions)} questions** and **{QUIZ_MINUTES} minutes**. "
        "It is **auto-submitted** if you switch tabs, minimise the window or open another app."
    )
    st.info(
        f"**Marking scheme:** +{MARKS_CORRECT} for correct · {MARKS_WRONG} for wrong · 0 for unattempted"
    )

    name = st.text_input("Full Name / Roll No. (required)", value="")

    if st.button("🚀 Start Quiz", type="primary"):
        if name.strip() == "":
            st.error("Please enter your Full Name / Roll No. before starting.")
        else:
            st.session_state.student_name = name.strip()
            st.session_state.quiz_started = True
            st.session_state.submitted = False
            st.session_state.start_time = time.time()
            st.session_state.final_answers = {}
            st.session_state.result = None
            st.rerun()

# ==================== PAGE 2 : QUIZ ====================
elif not st.session_state.submitted:
    timer_and_anti_cheat(st.session_state.start_time, QUIZ_MINUTES)

    st.markdown(
        f"**Student:** {st.session_state.student_name} &nbsp;|&nbsp; "
        f"**Questions:** {len(questions)} &nbsp;|&nbsp; "
        f"**Marking:** +{MARKS_CORRECT} / {MARKS_WRONG} / 0"
    )
    st.warning(
        "⚠️ Do **not** switch tabs, minimise the window or open other applications — "
        "the quiz will be submitted automatically."
    )

    with st.form("quiz_form", clear_on_submit=False):
        current_section = None
        for q in questions:
            if q["section"] != current_section:
                current_section = q["section"]
                st.markdown("---")
                st.markdown(f"### 📌 {current_section}")
            st.markdown(f"**Q{q['id']}. {q['question']}**")
            
            # Yahan "-- Select --" hata diya gaya hai, index=None kiya gaya hai
            st.radio(
                label=f"options_{q['id']}",
                options=q["options"],
                index=None,
                key=f"q_{q['id']}",
                label_visibility="collapsed",
            )
            st.write("")

        submitted = st.form_submit_button("✅ Submit Quiz", type="primary")

    if submitted:
        final_answers = {}
        score = 0
        correct = wrong = unattempted = 0

        for q in questions:
            ua = st.session_state.get(f"q_{q['id']}", None)
            final_answers[q["id"]] = ua
            if ua is None:
                unattempted += 1
            elif ua == q["answer"]:
                correct += 1
                score += MARKS_CORRECT
            else:
                wrong += 1
                score += MARKS_WRONG

        total = len(questions)
        max_score = total * MARKS_CORRECT
        percentage = (score / max_score * 100) if max_score else 0.0

        row = {
            "Name": st.session_state.student_name,
            "Score": score,
            "Correct": correct,
            "Wrong": wrong,
            "Unattempted": unattempted,
            "Percentage": round(percentage, 2),
            "Timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        save_result(row)

        st.session_state.final_answers = final_answers
        st.session_state.result = {
            "name": st.session_state.student_name,
            "score": score,
            "max_score": max_score,
            "correct": correct,
            "wrong": wrong,
            "unattempted": unattempted,
            "percentage": percentage,
            "total": total,
        }
        st.session_state.submitted = True
        st.rerun()

# ==================== PAGE 3 : RESULT ====================
else:
    res = st.session_state.result

    st.subheader("🎯 Result Summary")
    st.success(f"Quiz submitted successfully for **{res['name']}**.")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Score", f"{res['score']} / {res['max_score']}")
    c2.metric("Correct", res["correct"])
    c3.metric("Wrong", res["wrong"])
    c4.metric("Unattempted", res["unattempted"])
    c5.metric("Percentage", f"{res['percentage']:.2f}%")

    st.markdown("---")
    st.subheader("📖 Detailed Review")

    for q in questions:
        ua = st.session_state.final_answers.get(q["id"], None)
        
        if ua == q["answer"]:
            status = "✅"
        elif ua is None:
            status = "⚪"
        else:
            status = "❌"

        with st.expander(f"{status} Q{q['id']}. {q['question']}"):
            st.markdown(f"**Section:** {q['section']}")
            for opt in q["options"]:
                if opt == q["answer"]:
                    st.markdown(f"- **{opt}** ✅ *(Correct Answer)*")
                elif opt == ua:
                    st.markdown(f"- **{opt}** ❌ *(Your Answer)*")
                else:
                    st.markdown(f"- {opt}")

            if ua is None:
                st.markdown("**Your Answer:** ⚪ Not Attempted")
            elif ua == q["answer"]:
                st.markdown(f"**Your Answer:** ✅ {ua}")
            else:
                st.markdown(f"**Your Answer:** ❌ {ua}")

            st.markdown(f"**Correct Answer:** ✅ {q['answer']}")
            st.markdown(f"**Explanation:** 💡 {q['explanation']}")

    st.markdown("---")
    if st.button("🔄 Attempt Again"):
        for k in list(st.session_state.keys()):
            if k.startswith("q_"):
                del st.session_state[k]
        st.session_state.quiz_started = False
        st.session_state.submitted = False
        st.session_state.start_time = None
        st.session_state.final_answers = {}
        st.session_state.result = None
        st.rerun()