import streamlit as st
import sqlite3
from datetime import date, datetime, timedelta
import pandas as pd
import plotly.express as px
import os

DB_PATH = "thrivetrack.db"

st.set_page_config(
    page_title="ThriveTrack | Student Wellness",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------- Styling ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
html, body, [class*="css"] {font-family: 'DM Sans', sans-serif;}
.stApp {background: linear-gradient(135deg,#f8f7ff 0%,#f3fbf8 100%);}
.block-container {padding-top: 1.7rem; padding-bottom: 2rem; max-width: 1400px;}
h1,h2,h3 {font-family:'Manrope',sans-serif; color:#24233a;}
.hero {
  background: linear-gradient(120deg,#7563c8 0%,#9a83dc 55%,#72bfa9 100%);
  padding: 28px 32px; border-radius: 22px; color: white; margin-bottom: 22px;
  box-shadow: 0 12px 30px rgba(99,82,170,.16);
}
.hero h1 {color:white; font-size:2.25rem; margin:0;}
.hero p {color:#f5f1ff; margin:.45rem 0 0 0; font-size:1.02rem;}
.metric-card {
  background: white; border:1px solid #eeebf8; border-radius:18px;
  padding:18px 20px; box-shadow:0 5px 18px rgba(52,45,90,.045);
  min-height:118px;
}
.metric-label {color:#77748d; font-size:.88rem; font-weight:600;}
.metric-value {color:#292640; font-size:1.9rem; font-weight:800; margin-top:6px;}
.metric-note {color:#88859b; font-size:.78rem; margin-top:2px;}
.section-card {
 background:white; border:1px solid #eeebf8; border-radius:18px;
 padding:20px 22px; margin-bottom:14px;
}
.tip {
 background:#f0faf6; border-left:4px solid #69b99e; padding:13px 16px;
 border-radius:10px; margin:8px 0;
}
.warning {
 background:#fff7ed; border-left:4px solid #e9a34d; padding:13px 16px;
 border-radius:10px; margin:8px 0;
}
div[data-testid="stMetric"] {
 background:white; padding:15px; border:1px solid #eeebf8;
 border-radius:16px; box-shadow:0 5px 18px rgba(52,45,90,.04);
}
.stButton>button {border-radius:12px; font-weight:650; border:0; padding:.55rem 1rem;}
[data-testid="stSidebar"] {background:#f0eefb;}
small {color:#77748d;}
</style>
""", unsafe_allow_html=True)

# ---------- Database ----------
def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    with get_conn() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS checkins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entry_date TEXT UNIQUE,
            mood INTEGER,
            stress INTEGER,
            sleep REAL,
            activity REAL,
            study REAL,
            water INTEGER,
            notes TEXT,
            created_at TEXT
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS habits (
            entry_date TEXT PRIMARY KEY,
            water_done INTEGER DEFAULT 0,
            movement_done INTEGER DEFAULT 0,
            break_done INTEGER DEFAULT 0,
            sleep_routine_done INTEGER DEFAULT 0
        )
        """)
        conn.execute("""
        CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY CHECK (id=1),
            student_name TEXT,
            goal TEXT
        )
        """)
        conn.execute("INSERT OR IGNORE INTO profile (id, student_name, goal) VALUES (1,'Student','Build a balanced routine')")
        conn.commit()

def load_profile():
    with get_conn() as conn:
        row = conn.execute("SELECT student_name, goal FROM profile WHERE id=1").fetchone()
    return row or ("Student", "Build a balanced routine")

def save_profile(name, goal):
    with get_conn() as conn:
        conn.execute("UPDATE profile SET student_name=?, goal=? WHERE id=1", (name.strip() or "Student", goal))
        conn.commit()

def get_checkins():
    with get_conn() as conn:
        df = pd.read_sql_query("SELECT * FROM checkins ORDER BY entry_date", conn)
    if not df.empty:
        df["entry_date"] = pd.to_datetime(df["entry_date"])
    return df

def save_checkin(values):
    with get_conn() as conn:
        conn.execute("""
        INSERT INTO checkins(entry_date,mood,stress,sleep,activity,study,water,notes,created_at)
        VALUES(?,?,?,?,?,?,?,?,?)
        ON CONFLICT(entry_date) DO UPDATE SET
        mood=excluded.mood, stress=excluded.stress, sleep=excluded.sleep,
        activity=excluded.activity, study=excluded.study, water=excluded.water,
        notes=excluded.notes, created_at=excluded.created_at
        """, values)
        conn.commit()

def get_habits(day):
    with get_conn() as conn:
        row = conn.execute("SELECT water_done,movement_done,break_done,sleep_routine_done FROM habits WHERE entry_date=?", (day,)).fetchone()
    return row or (0,0,0,0)

def save_habits(day, vals):
    with get_conn() as conn:
        conn.execute("""
        INSERT INTO habits(entry_date,water_done,movement_done,break_done,sleep_routine_done)
        VALUES(?,?,?,?,?)
        ON CONFLICT(entry_date) DO UPDATE SET
        water_done=excluded.water_done,movement_done=excluded.movement_done,
        break_done=excluded.break_done,sleep_routine_done=excluded.sleep_routine_done
        """, (day, *[int(v) for v in vals]))
        conn.commit()

init_db()
student_name, saved_goal = load_profile()

# ---------- Recommendation logic ----------
def wellness_score(mood, stress, sleep, activity, study):
    # Transparent heuristic score from 0–100; not a medical assessment.
    mood_points = mood * 5
    stress_points = (6 - stress) * 4
    sleep_points = max(0, 20 - abs(8 - sleep) * 5)
    activity_points = min(activity / 30, 1) * 15
    study_points = max(0, 15 - max(0, study - 6) * 3 - max(0, 2 - study) * 2)
    return int(max(0, min(100, mood_points + stress_points + sleep_points + activity_points + study_points)))

def recommendations(mood, stress, sleep, activity, study):
    recs = []
    if stress >= 4:
        recs.append(("🧘 Stress reset", "Try 5 minutes of slow breathing, a short walk, or writing down what is on your mind. Break a large task into one small next step."))
    if sleep < 7:
        recs.append(("🌙 Give sleep priority", "If possible, move bedtime earlier and keep a consistent sleep/wake time. Reduce bright screens shortly before bed."))
    elif sleep > 9:
        recs.append(("😴 Check your sleep routine", "You recorded a long sleep duration. Notice whether you still feel rested; keep a consistent routine and seek advice if tiredness persists."))
    if activity < 30:
        recs.append(("🚶 Add gentle movement", "Consider a comfortable 10–20 minute walk, stretching, or another activity you enjoy. Start small and adapt to your ability."))
    if study > 7:
        recs.append(("📚 Balance study time", "Try focused study blocks with short breaks. Include meals, movement and downtime in your schedule."))
    elif study < 1:
        recs.append(("📝 Set a small study goal", "Choose one manageable 20-minute study task, then take a short break."))
    if mood <= 2:
        recs.append(("💚 Make space for support", "Consider talking with someone you trust about how you are feeling. If low mood continues or feels overwhelming, contact a qualified counsellor or healthcare professional."))
    if not recs:
        recs.append(("✨ Keep building consistency", "Your check-in does not show a strong flag in these simple rules. Keep your routine flexible, celebrate small wins, and check in again tomorrow."))
    return recs

def calculate_streak(df):
    if df.empty:
        return 0
    days = set(df["entry_date"].dt.date.tolist())
    today = date.today()
    cursor = today if today in days else today - timedelta(days=1)
    streak = 0
    while cursor in days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak

# ---------- Navigation ----------
with st.sidebar:
    st.markdown("## 🌿 ThriveTrack")
    st.caption("Your student wellness companion")
    page = st.radio("NAVIGATION", ["Overview", "Daily Check-in", "AI Recommendations", "Progress Reports", "Habit Tracker", "Profile"], label_visibility="visible")
    st.divider()
    st.markdown("**Small steps. Better balance.**")
    st.caption("A student wellness support tool — not a medical diagnosis.")

df = get_checkins()
today_str = date.today().isoformat()
today_row = df[df["entry_date"].dt.date == date.today()] if not df.empty else pd.DataFrame()
streak = calculate_streak(df)

# ---------- Overview ----------
if page == "Overview":
    st.markdown(f"""
    <div class="hero">
      <h1>Welcome back, {student_name} 🌿</h1>
      <p>A little check-in can help you understand your day and build healthier habits.</p>
    </div>
    """, unsafe_allow_html=True)

    if not today_row.empty:
        r = today_row.iloc[-1]
        score = wellness_score(int(r.mood), int(r.stress), float(r.sleep), float(r.activity), float(r.study))
        mood_text = {1:"Very low",2:"Low",3:"Okay",4:"Good",5:"Very good"}.get(int(r.mood),"—")
        st.caption("TODAY'S WELLNESS SNAPSHOT")
        cols = st.columns(4)
        cards = [("Wellness indicator",f"{score}/100","Based on today's check-in"),("Mood",mood_text,"Your self-reported mood"),("Sleep",f"{r.sleep:g} hrs","Last night's sleep"),("Daily streak",f"{streak} days","Consecutive check-in days")]
        for col,(label,value,note) in zip(cols,cards):
            col.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',unsafe_allow_html=True)
    else:
        st.info("You haven't completed today's check-in yet. Start with a quick check-in to unlock your daily snapshot.")
        if st.button("Complete today's check-in", type="primary"):
            st.session_state["nav_to_checkin"] = True
            st.rerun()

    st.markdown("### Your wellness at a glance")
    if not df.empty:
        recent = df.tail(7).copy()
        recent["wellness_score"] = recent.apply(lambda x: wellness_score(int(x.mood),int(x.stress),float(x.sleep),float(x.activity),float(x.study)),axis=1)
        c1,c2 = st.columns([1.35,1])
        with c1:
            fig = px.line(recent, x="entry_date", y="wellness_score", markers=True, title="Wellness indicator · recent check-ins")
            fig.update_traces(line=dict(width=3), marker=dict(size=8))
            fig.update_layout(height=300, margin=dict(l=10,r=10,t=50,b=10), yaxis_range=[0,100], xaxis_title="", yaxis_title="Indicator")
            st.plotly_chart(fig,use_container_width=True)
        with c2:
            avg_sleep = recent["sleep"].mean()
            avg_stress = recent["stress"].mean()
            st.markdown('<div class="section-card">',unsafe_allow_html=True)
            st.markdown("**Your recent averages**")
            st.metric("Average sleep",f"{avg_sleep:.1f} hours")
            st.metric("Average stress level",f"{avg_stress:.1f} / 5")
            st.metric("Check-ins recorded",len(df))
            st.markdown('</div>',unsafe_allow_html=True)
    else:
        st.markdown('<div class="section-card"><h4>🌱 Your journey starts here</h4><p>After a few daily check-ins, this space will show your trends, patterns and progress.</p></div>',unsafe_allow_html=True)

    st.markdown("### A gentle reminder")
    st.markdown('<div class="tip">You do not need to have a perfect day. Focus on one small action that supports your well-being.</div>',unsafe_allow_html=True)

# ---------- Daily Check-in ----------
elif page == "Daily Check-in":
    st.markdown("# ☀️ Daily Check-in")
    st.write("Take a moment to record how you're doing today. Your entries are saved on this device.")
    existing = today_row.iloc[-1] if not today_row.empty else None
    with st.form("daily_checkin_form"):
        a,b = st.columns(2)
        with a:
            mood = st.slider("How is your mood today?",1,5,int(existing.mood) if existing is not None else 3,help="1 = Very low · 5 = Very good")
            stress = st.slider("How stressed do you feel?",1,5,int(existing.stress) if existing is not None else 3,help="1 = Very relaxed · 5 = Very stressed")
            sleep = st.number_input("Hours of sleep last night",0.0,16.0,float(existing.sleep) if existing is not None else 7.0,0.5)
        with b:
            activity = st.number_input("Physical activity (minutes)",0,600,int(existing.activity) if existing is not None else 20,5)
            study = st.number_input("Study time today (hours)",0.0,18.0,float(existing.study) if existing is not None else 3.0,0.5)
            water = st.number_input("Glasses of water (approx.)",0,30,int(existing.water) if existing is not None else 5)
        notes = st.text_area("Anything you'd like to note? (optional)",value=str(existing.notes) if existing is not None and pd.notna(existing.notes) else "",placeholder="For example: Had a busy day, went for a walk...")
        submitted = st.form_submit_button("Save today's check-in",type="primary",use_container_width=True)
        if submitted:
            save_checkin((today_str,mood,stress,sleep,activity,study,water,notes,datetime.now().isoformat(timespec="seconds")))
            st.success("Your check-in has been saved. Well done for taking a moment for yourself!")
            st.rerun()
    st.caption("Your responses are personal self-reports. The wellness indicator is a simple project metric, not a clinical assessment.")

# ---------- AI Recommendations ----------
elif page == "AI Recommendations":
    st.markdown("# ✨ Personalized Recommendations")
    st.write("Suggestions are generated from your latest check-in using transparent wellness rules.")
    if df.empty:
        st.info("Complete a daily check-in first to receive recommendations.")
        if st.button("Go to Daily Check-in",type="primary"):
            st.session_state["go_checkin"] = True
            st.rerun()
    else:
        r = df.iloc[-1]
        recs = recommendations(int(r.mood),int(r.stress),float(r.sleep),float(r.activity),float(r.study))
        score = wellness_score(int(r.mood),int(r.stress),float(r.sleep),float(r.activity),float(r.study))
        st.markdown(f'<div class="hero"><h1>Your next small steps 🌱</h1><p>Based on your latest check-in · Wellness indicator: {score}/100</p></div>',unsafe_allow_html=True)
        for title,body in recs:
            st.markdown(f'<div class="section-card"><h4>{title}</h4><p>{body}</p></div>',unsafe_allow_html=True)
        st.markdown('<div class="warning"><b>Need more support?</b><br>If you feel unsafe, in crisis, or unable to cope, reach out to a trusted person and local emergency or professional support. This app cannot provide diagnosis or crisis care.</div>',unsafe_allow_html=True)
        st.caption("Recommendation engine: rule-based prototype. It is not a substitute for a qualified health professional.")

# ---------- Progress Reports ----------
elif page == "Progress Reports":
    st.markdown("# 📈 Progress Reports")
    if df.empty:
        st.info("Your reports will appear after you save your first check-in.")
    else:
        report = df.copy()
        report["wellness_score"] = report.apply(lambda x: wellness_score(int(x.mood),int(x.stress),float(x.sleep),float(x.activity),float(x.study)),axis=1)
        c1,c2 = st.columns(2)
        with c1:
            fig = px.line(report,x="entry_date",y="sleep",markers=True,title="Sleep duration over time")
            fig.update_layout(height=300,margin=dict(l=10,r=10,t=50,b=10),xaxis_title="",yaxis_title="Hours")
            st.plotly_chart(fig,use_container_width=True)
        with c2:
            fig = px.line(report,x="entry_date",y="stress",markers=True,title="Self-reported stress over time")
            fig.update_layout(height=300,margin=dict(l=10,r=10,t=50,b=10),xaxis_title="",yaxis_title="Stress (1–5)",yaxis_range=[1,5])
            st.plotly_chart(fig,use_container_width=True)
        c3,c4 = st.columns(2)
        with c3:
            fig = px.bar(report,x="entry_date",y="activity",title="Physical activity")
            fig.update_layout(height=280,margin=dict(l=10,r=10,t=50,b=10),xaxis_title="",yaxis_title="Minutes")
            st.plotly_chart(fig,use_container_width=True)
        with c4:
            fig = px.line(report,x="entry_date",y="wellness_score",markers=True,title="Wellness indicator trend")
            fig.update_layout(height=280,margin=dict(l=10,r=10,t=50,b=10),xaxis_title="",yaxis_title="Indicator",yaxis_range=[0,100])
            st.plotly_chart(fig,use_container_width=True)
        st.markdown("### Check-in history")
        show = report[["entry_date","mood","stress","sleep","activity","study","water","wellness_score"]].copy()
        show["entry_date"] = show["entry_date"].dt.strftime("%d %b %Y")
        show.columns = ["Date","Mood (1–5)","Stress (1–5)","Sleep (hrs)","Activity (min)","Study (hrs)","Water (glasses)","Indicator"]
        st.dataframe(show,hide_index=True,use_container_width=True)
        csv = report.to_csv(index=False).encode("utf-8")
        st.download_button("Download my report (CSV)",csv,"thrivetrack_report.csv","text/csv")

# ---------- Habit Tracker ----------
elif page == "Habit Tracker":
    st.markdown("# 🌼 Habit Tracker")
    st.write("Tick the habits you completed today. Small consistent actions matter.")
    current = get_habits(today_str)
    labels = ["Drank water regularly","Did some movement or stretching","Took breaks between study sessions","Followed a calming bedtime routine"]
    with st.form("habit_form"):
        vals = [st.checkbox(label,value=bool(current[i])) for i,label in enumerate(labels)]
        if st.form_submit_button("Save today's habits",type="primary",use_container_width=True):
            save_habits(today_str,vals)
            st.success("Your habits have been updated!")
            st.rerun()
    completed = sum(bool(v) for v in current)
    st.progress(completed/4)
    st.caption(f"{completed} of 4 habits completed today")

# ---------- Profile ----------
elif page == "Profile":
    st.markdown("# 👤 Your Profile")
    st.write("Personalize your ThriveTrack experience.")
    with st.form("profile_form"):
        name = st.text_input("Your name",value=student_name)
        goal = st.selectbox("Your current wellness goal",[
            "Build a balanced routine","Improve sleep consistency","Manage study stress",
            "Move more during the day","Build healthy daily habits","Improve study-life balance"
        ],index=["Build a balanced routine","Improve sleep consistency","Manage study stress","Move more during the day","Build healthy daily habits","Improve study-life balance"].index(saved_goal) if saved_goal in ["Build a balanced routine","Improve sleep consistency","Manage study stress","Move more during the day","Build healthy daily habits","Improve study-life balance"] else 0)
        if st.form_submit_button("Save profile",type="primary"):
            save_profile(name,goal)
            st.success("Profile saved!")
            st.rerun()
    st.markdown("### About ThriveTrack")
    st.markdown("""
    ThriveTrack is a student wellness monitoring prototype developed for the BAD24507 mini project.

    It records self-reported mood, stress, sleep, physical activity and study habits; provides supportive suggestions; and visualizes progress over time.
    """)
    st.caption("Privacy note: prototype data is stored in a local SQLite database file on the computer/server running this app. Do not enter highly sensitive personal information.")

st.sidebar.divider()
st.sidebar.caption("ThriveTrack · BAD24507 Mini Project")
st.sidebar.caption("Team 4 · Wellness starts with small steps")
