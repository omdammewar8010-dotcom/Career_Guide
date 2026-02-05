import streamlit as st
import firebase_admin
from firebase_admin import credentials, auth, db
import datetime
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="CareerQuest AI",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for a modern look
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stButton>button { width: 100%; border-radius: 8px; height: 3em; background-color: #4F46E5; color: white; }
    .stButton>button:hover { background-color: #4338CA; border: none; }
    .card { padding: 20px; border-radius: 10px; background-color: white; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-bottom: 20px; }
    .stat-box { text-align: center; padding: 15px; background: #EEF2FF; border-radius: 10px; border: 1px solid #C7D2FE; }
    </style>
    """, unsafe_allow_html=True)

# ---------------- FIREBASE INIT ----------------
@st.cache_resource
def init_firebase():
    if not firebase_admin._apps:
        cred = credentials.Certificate(dict(st.secrets["firebase"]))
        firebase_admin.initialize_app(
            cred,
            {"databaseURL": st.secrets["firebase"]["databaseURL"]}
        )

try:
    init_firebase()
except Exception as e:
    st.error(f"Configuration Error: Please ensure Firebase secrets are set. {e}")
    st.stop()

# ---------------- SESSION STATE ----------------
if "page" not in st.session_state:
    st.session_state.update({
        "page": "login",
        "user": None,
        "uid": None,
        "current_career": None,
        "task_scores": {},
        "responses": {}
    })

# ---------------- ACTUAL TASK DATA ----------------
ASSESSMENTS = {
    "Software Engineer": [
        {"q": "If all A are B, and all B are C, are all A necessarily C?", "options": ["Yes", "No"], "answer": "Yes", "weight": 5},
        {"q": "Which is more important in a clean code?", "options": ["Speed", "Readability"], "answer": "Readability", "weight": 5}
    ],
    "Data Scientist": [
        {"q": "A coin is flipped twice. What is the probability of two heads?", "options": ["1/2", "1/4", "1/3"], "answer": "1/4", "weight": 5},
        {"q": "Which tool is best for cleaning massive datasets?", "options": ["Excel", "Python/SQL"], "answer": "Python/SQL", "weight": 5}
    ],
    "Designer": [
        {"q": "Which color contrast is generally more accessible?", "options": ["Grey on White", "Black on White"], "answer": "Black on White", "weight": 5},
        {"q": "In UI design, 'Affordance' refers to:", "options": ["Visual clues to usage", "Cost of the software"], "answer": "Visual clues to usage", "weight": 5}
    ]
}

# ---------------- AUTH LOGIC ----------------
def login_user(email, password):
    user = auth.get_user_by_email(email)
    st.session_state.user = user.display_name
    st.session_state.uid = user.uid
    st.session_state.page = "home"

def signup_user(name, email, password, age):
    user = auth.create_user(email=email, password=password, display_name=name)
    db.reference(f"users/{user.uid}").set({
        "name": name,
        "email": email,
        "age": age,
        "created_at": datetime.datetime.now().isoformat()
    })
    return True

# ---------------- PDF GENERATION ----------------
def generate_pdf():
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Title'],
        textColor=colors.HexColor("#4F46E5")
    )

    story.append(Paragraph("CareerQuest AI: Talent Discovery Report", title_style))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Name: {st.session_state.user}", styles["Normal"]))
    story.append(Paragraph(f"Date: {datetime.date.today()}", styles["Normal"]))
    story.append(Spacer(1, 24))

    data = [["Career Path", "Score Performance"]]
    for career, scores in st.session_state.task_scores.items():
        total = sum(scores.values())
        data.append([career, f"{total} points"])

    table = Table(data, colWidths=[200, 150])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#EEF2FF")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey)
    ]))

    story.append(table)
    doc.build(story)
    buffer.seek(0)
    return buffer

# ---------------- UI PAGES ----------------
def show_login_page():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.title("Welcome to CareerQuest 🚀")
        st.write("Discover your potential through interactive challenges.")

        tab1, tab2 = st.tabs(["Login", "Sign Up"])

        with tab1:
            e = st.text_input("Email", key="log_email")
            p = st.text_input("Password", type="password", key="log_pass")
            if st.button("Sign In"):
                try:
                    login_user(e, p)
                    st.rerun()
                except Exception:
                    st.error("Invalid credentials")

        with tab2:
            n = st.text_input("Full Name")
            se = st.text_input("Email")
            sp = st.text_input("Password", type="password")
            sa = st.number_input("Age", 10, 100, 18)
            if st.button("Create Account"):
                try:
                    signup_user(n, se, sp, sa)
                    st.success("Account created! Please log in.")
                except Exception as ex:
                    st.error(f"Error: {ex}")
        st.markdown('</div>', unsafe_allow_html=True)

def show_home_page():
    st.title(f"Hello, {st.session_state.user}! ✨")
    st.subheader("Select a path to test your skills:")

    cols = st.columns(3)
    icons = ["💻", "📊", "🎨"]

    for i, (career, tasks) in enumerate(ASSESSMENTS.items()):
        with cols[i]:
            st.markdown(f"""
            <div class="card">
                <h3>{icons[i]} {career}</h3>
                <p>Test your aptitude in {career.lower()} principles.</p>
            </div>
            """, unsafe_allow_html=True)
            if st.button(f"Start {career} Test", key=career):
                st.session_state.current_career = career
                st.session_state.page = "tasks"
                st.rerun()

    st.divider()
    if st.button("Logout"):
        st.session_state.clear()
        st.rerun()

def show_tasks_page():
    career = st.session_state.current_career
    questions = ASSESSMENTS[career]

    st.markdown(f"## {career} Assessment")
    st.progress(100)

    with st.form("task_form"):
        temp_scores = {}
        for i, q_data in enumerate(questions):
            st.markdown(f"**Question {i+1}:** {q_data['q']}")
            ans = st.radio("Select answer:", q_data['options'], key=f"q_{i}")
            score = q_data['weight'] if ans == q_data['answer'] else 0
            temp_scores[f"task_{i}"] = score
            st.divider()

        if st.form_submit_button("Submit Results"):
            uid = st.session_state.uid
            db.reference(f"results/{uid}/{career}").set(temp_scores)
            st.session_state.task_scores[career] = temp_scores
            st.session_state.page = "recommendation"
            st.rerun()

def show_recommendation_page():
    st.title("Your Career Insights 🎯")

    totals = {c: sum(s.values()) for c, s in st.session_state.task_scores.items()}
    best_path = max(totals, key=totals.get) if totals else "N/A"

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown(f"""
        <div class="card" style="border-left: 5px solid #4F46E5;">
            <h3>Top Match: {best_path}</h3>
            <p>Based on your logical reasoning and subject knowledge, you show strong potential in this field.</p>
        </div>
        """, unsafe_allow_html=True)

        st.write("### Score Breakdown")
        st.bar_chart(totals)

    with col2:
        st.markdown('<div class="stat-box">', unsafe_allow_html=True)
        st.write("### Actions")
        pdf = generate_pdf()
        st.download_button("📩 Download PDF Report", pdf, "Career_Report.pdf", "application/pdf")
        if st.button("🔄 Retake Tests"):
            st.session_state.page = "home"
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

# ---------------- MAIN ROUTER ----------------
def main():
    if st.session_state.page == "login":
        show_login_page()
    elif st.session_state.page == "home":
        show_home_page()
    elif st.session_state.page == "tasks":
        show_tasks_page()
    elif st.session_state.page == "recommendation":
        show_recommendation_page()

if __name__ == "__main__":
    main()
