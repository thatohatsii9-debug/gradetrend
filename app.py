import streamlit as st
from core.storage import load_courses, save_courses
from core.models import Course
from core.analytics import projected_gpa_value
from core.import_csv import parse_csv, CSVImportError
from ui.charts import overview_figure
from ui.course_panel import render_course

st.set_page_config(page_title="GradeTrend", page_icon="📈", layout="wide")

if "courses" not in st.session_state:
    st.session_state.courses = load_courses()

courses = st.session_state.courses

st.title("📈 GradeTrend")
st.caption("Predictive academic performance dashboard")

# ---------- Sidebar ----------
with st.sidebar:
    st.header("📥 Import")
    uploaded = st.file_uploader("CSV file", type=["csv"])
    default_course = st.text_input("Course name (single-course CSV)", value="")
    if uploaded is not None:
        try:
            parsed = parse_csv(uploaded, default_course or None)
            if st.button("Import into dashboard", type="primary"):
                courses.extend(parsed)
                save_courses(courses)
                st.success(f"Imported {len(parsed)} course(s).")
                st.rerun()
            else:
                st.caption(f"Preview: {len(parsed)} course(s)")
                for c in parsed[:5]:
                    st.write(f"• {c.name} — {len(c.assignments)} assignments")
        except CSVImportError as e:
            st.error(f"Import failed: {e}")

    st.divider()
    st.header("➕ Add course")
    with st.form("add_course", clear_on_submit=True):
        name = st.text_input("Course name")
        target = st.number_input("Target grade (%)", 0.0, 100.0, 90.0, step=1.0)
        if st.form_submit_button("Create") and name.strip():
            courses.append(Course(name=name.strip(), target_grade=target))
            save_courses(courses)
            st.rerun()

# ---------- First run ----------
if not courses:
    st.info("Welcome! Load sample data or add a course from the sidebar to get started.")
    if st.button("📥 Load sample data"):
        try:
            with open("data/sample_grades.csv", "rb") as f:
                parsed = parse_csv(f)
            courses.extend(parsed)
            save_courses(courses)
            st.rerun()
        except Exception as e:
            st.error(f"Could not load sample data: {e}")
    st.stop()

# ---------- Overview ----------
st.subheader("Overview")
gpa = projected_gpa_value(courses)
if gpa is not None:
    st.metric("Projected GPA", f"{gpa:.2f}")
st.plotly_chart(overview_figure(courses), use_container_width=True)
st.divider()

# ---------- Per-course ----------
for course in courses:
    render_course(course, courses)