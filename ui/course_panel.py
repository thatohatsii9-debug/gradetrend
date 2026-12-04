import streamlit as st
from core.models import Course, Assignment
from core.analytics import analyze, most_impactful
from core.storage import save_courses, delete_course
from ui.charts import course_trend_figure, category_bar_figure
from ui.whatif_panel import render_whatif

def render_course(course: Course, courses: list[Course]) -> None:
    a = analyze(course)
    with st.container(border=True):
        # --- HEADER ROW WITH EDIT/DELETE MENU ---
        header_col1, header_col2 = st.columns([8, 1])
        header_col1.subheader(course.name)
        
        with header_col2:
            with st.popover("⋮"):
                st.markdown("**Course Settings**")
                
                # Edit Form
                with st.form(f"edit_course_{course.id}"):
                    new_name = st.text_input("Course name", value=course.name)
                    new_target = st.number_input("Target grade (%)", 0.0, 100.0, float(course.target_grade or 90.0))
                    if st.form_submit_button("Save Changes"):
                        course.name = new_name
                        course.target_grade = new_target
                        save_courses(courses)
                        st.rerun()
                
                st.divider()
                
                # Delete Button with Confirm
                if st.button("🗑 Delete Course", type="primary", key=f"del_course_{course.id}"):
                    if "confirm_delete" not in st.session_state:
                        st.session_state.confirm_delete = None
                    st.session_state.confirm_delete = course.id
                
                # Confirmation logic
                if st.session_state.get("confirm_delete") == course.id:
                    st.warning("Are you sure? This cannot be undone.")
                    col_yes, col_no = st.columns(2)
                    if col_yes.button("Yes, delete", key=f"yes_del_{course.id}"):
                        delete_course(courses, course.id)
                        st.session_state.confirm_delete = None
                        st.rerun()
                    if col_no.button("Cancel", key=f"no_del_{course.id}"):
                        st.session_state.confirm_delete = None
                        st.rerun()

        # --- METRICS ROW ---
        col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
        col1.write(f"**Target:** {course.target_grade}%")
        col2.metric("Current", f"{a.current_grade:.1f}%" if a.current_grade is not None else "—")
        col3.metric("Projected", f"{a.predicted_final:.1f}%" if a.predicted_final is not None else "—")
        risk_emoji = {"safe": "🟢", "watch": "🟡", "at-risk": "🔴"}[a.risk_level]
        col4.metric("Risk", f"{risk_emoji} {a.risk_level}")

        # Impact callout
        impact = most_impactful(course)
        if impact and impact.potential_gain > 0.5:
            st.info(
                f"🎯 Biggest lever: **{impact.assignment.name}** "
                f"({impact.assignment.weight:.0f}% weight) — hitting target here "
                f"adds **+{impact.potential_gain:.1f} pts** to your final."
            )

        # Weight warning
        total_w = course.total_weight()
        if course.assignments and abs(total_w - 100) > 0.01:
            st.warning(f"⚠️ Weights total **{total_w:.0f}%**, not 100%.")

        # --- TABS ---
        tab_chart, tab_whatif, tab_data = st.tabs(["📈 Trend", "🎯 What-If", "📋 Assignments"])

        with tab_chart:
            st.plotly_chart(course_trend_figure(course), use_container_width=True, key=f"trend_{course.id}")
            st.caption(a.message)
            if any(x.score is not None for x in course.assignments):
                st.markdown("**Category breakdown**")
                st.plotly_chart(category_bar_figure(course), use_container_width=True, key=f"cat_{course.id}")

        with tab_whatif:
            render_whatif(course)

        with tab_data:
            _render_assignments_tab(course, courses)

def _render_assignments_tab(course: Course, courses: list[Course]) -> None:
    with st.form(f"add_asg_{course.id}", clear_on_submit=True):
        c1, c2, c3, c4 = st.columns(4)
        an = c1.text_input("Name", key=f"n_{course.id}")
        w = c2.number_input("Weight %", 0.0, 100.0, 10.0, key=f"w_{course.id}")
        sc = c3.number_input("Score (blank = ungraded)", 0.0, 100.0, value=None, key=f"s_{course.id}")
        cat = c4.selectbox("Category", ["general", "exam", "homework", "project"], key=f"c_{course.id}")
        if st.form_submit_button("Add assignment"):
            course.add_assignment(Assignment(name=an, weight=w, score=sc, category=cat))
            save_courses(courses)
            st.rerun()

    if not course.assignments:
        st.caption("No assignments yet.")
        return

    for asg in list(course.assignments):
        cols = st.columns([3, 1, 1, 1, 1])
        cols[0].write(f"**{asg.name}** — {asg.weight:.0f}% · {asg.category}" + (f" · {asg.score:.0f}%" if asg.score is not None else " · ungraded"))
        with cols[1].popover("✏️ Edit"):
            new_name = st.text_input("Name", value=asg.name, key=f"en_{asg.id}")
            new_w = st.number_input("Weight", 0.0, 100.0, asg.weight, key=f"ew_{asg.id}")
            new_s = st.number_input("Score (blank = ungraded)", 0.0, 100.0, value=asg.score, key=f"es_{asg.id}")
            if st.button("Save", key=f"save_{asg.id}"):
                asg.name = new_name
                asg.weight = new_w
                asg.score = new_s
                save_courses(courses)
                st.rerun()
        if cols[2].button("🗑", key=f"del_{asg.id}"):
            course.assignments.remove(asg)
            save_courses(courses)
            st.rerun()