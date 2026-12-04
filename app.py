import html
import streamlit as st
from core.storage import load_courses, save_courses
from core.models import Course
from ui.welcome import render_welcome
from ui.styles import load_css
from ui import gradebook as gb

st.set_page_config(page_title="GradeTrend", page_icon="🍓", layout="wide")
load_css()

# One colour + emoji per course, so each one is easy to spot
COURSE_COLOURS = ["#F16588", "#DBED9B", "#FF97AE", "#A9D6F5", "#FFE08A", "#C9B6F2"]
COURSE_EMOJI = ["🍓", "🍋", "🌸", "🫐", "🍑", "🍇"]

if "courses" not in st.session_state:
    st.session_state.courses = load_courses()
courses = st.session_state.courses

if "toast" in st.session_state:
    msg, icon = st.session_state.pop("toast")
    st.toast(msg, icon=icon)

# ---------- HERO ----------
st.markdown(
    '<div class="hero"><div class="win-bar"><span class="dot r"></span>'
    '<span class="dot y"></span><span class="dot g"></span>'
    '<span class="win-title">home.</span></div>'
    '<div class="hero-body"><h1>hi, i\'m <span class="name">GradeTrend</span>'
    '<span class="cursor">▍</span></h1>'
    '<p>add every assignment · see your final mark · hit your target</p></div></div>',
    unsafe_allow_html=True,
)
render_welcome()


# ---------- DIALOGS ----------
@st.dialog("Add New Course")
def add_course_modal():
    with st.form("new_course_form"):
        name = st.text_input("Course Name", placeholder="e.g., Mathematics")
        target = st.slider("Target Grade (%)", 0, 100, 75)
        if st.form_submit_button("Create Course", type="primary"):
            if not name.strip():
                st.warning("Please give your course a name.")
            elif any(c.name == name.strip() for c in courses):
                st.warning("You already have a course with that name.")
            else:
                courses.append(Course(name=name.strip(), target_grade=float(target)))
                save_courses(courses)
                st.session_state.toast = (f"{name.strip()} added!", "🍓")
                st.rerun()


@st.dialog("Remove course?")
def delete_course_modal(idx):
    course = courses[idx]
    st.write(f"This will permanently remove **{course.name}** and all its grades.")
    c1, c2 = st.columns(2)
    if c1.button("Yes, remove it", use_container_width=True):
        courses.pop(idx)
        save_courses(courses)
        if not any(c.name == course.name for c in courses):
            gb.remove_course(course.name)
        st.session_state.toast = (f"{course.name} removed", "🗑️")
        st.rerun()
    if c2.button("Keep it", use_container_width=True):
        st.rerun()


# ---------- EMPTY STATE ----------
if not courses:
    st.info("Welcome! Add a course to get started.")
    if st.button("➕ Add Your First Course", type="primary"):
        add_course_modal()
    st.stop()

# ---------- STATS (filled in at the bottom so they're always current) ----------
stats_box = st.container()

# ---------- CONTROLS ----------
c_add, c_search, c_sort, c_view = st.columns([1, 2, 1.3, 1.5])
with c_add:
    if st.button("➕ Add Course", use_container_width=True, type="primary"):
        add_course_modal()
with c_search:
    query = st.text_input("Search", placeholder="🔍 Search courses...",
                          label_visibility="collapsed")
with c_sort:
    sort_by = st.selectbox("Sort", ["Newest first", "Name (A–Z)", "Target (high → low)"],
                           label_visibility="collapsed")
with c_view:
    view = st.radio("View", ["Stacked", "Tabs"], horizontal=True,
                    label_visibility="collapsed")

items = [(i, c) for i, c in enumerate(courses) if query.lower() in c.name.lower()]
if sort_by == "Name (A–Z)":
    items.sort(key=lambda t: t[1].name.lower())
elif sort_by == "Target (high → low)":
    items.sort(key=lambda t: t[1].target_grade, reverse=True)
else:
    items.reverse()


def course_window(idx, course):
    colour = COURSE_COLOURS[idx % len(COURSE_COLOURS)]
    emoji = COURSE_EMOJI[idx % len(COURSE_EMOJI)]
    with st.container(border=True):
        st.markdown(
            f'<div class="course-head" style="background:{colour}">'
            f'<span class="badge">{idx + 1}</span>'
            f'<span class="cname">{html.escape(course.name)}</span>'
            f'<span class="emoji">{emoji}</span></div>',
            unsafe_allow_html=True,
        )
        gb.render_gradebook(course, courses, idx)
        if st.button("🗑️ Remove course", key=f"del_{idx}"):
            delete_course_modal(idx)
    st.markdown('<div class="course-gap"></div>', unsafe_allow_html=True)


# ---------- COURSES ----------
if not items:
    st.info("No courses match your search 🍓")
elif view == "Tabs":
    tabs = st.tabs([f"{COURSE_EMOJI[i % len(COURSE_EMOJI)]} {c.name}" for i, c in items])
    for tab, (i, c) in zip(tabs, items):
        with tab:
            course_window(i, c)
else:
    for i, c in items:
        course_window(i, c)

# ---------- STATS + OVERVIEW (now that edits are saved) ----------
with stats_box:
    sums = [gb.course_summary(c) for c in courses]
    marks = [s["current"] for s in sums if s["current"] is not None]
    on_track = sum(1 for c, s in zip(courses, sums)
                   if s["current"] is not None and s["current"] >= c.target_grade)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Courses", len(courses))
    m2.metric("Average mark", f"{sum(marks) / len(marks):.1f}%" if marks else "–")
    m3.metric("Assignments graded", sum(s["n"] for s in sums))
    m4.metric("On target", f"{on_track} / {len(courses)}")

    with st.expander("📊 Overview: all courses", expanded=False):
        st.plotly_chart(gb.overview_chart(courses), use_container_width=True)

    st.write("")

st.divider()
if st.button("🎉 Celebrate my progress"):
    st.balloons()