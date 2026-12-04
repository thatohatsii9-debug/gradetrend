import streamlit as st
from core.models import Course, Assignment
from core.storage import save_courses

def render_onboarding(courses: list[Course]) -> None:
    st.markdown(f"### Let's get started, {st.session_state.user_name}! 🚀")
    st.write("You don't have any courses yet. Add your first course and some marks below to generate your dashboard.")
    
    with st.container(border=True):
        st.subheader("Add your first course")
        
        with st.form("onboarding_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            course_name = col1.text_input("Course Name", placeholder="e.g., Mathematics")
            target_grade = col2.number_input("Target Grade (%)", 0.0, 100.0, 90.0, step=1.0)
            
            st.divider()
            st.markdown("**Add some marks (optional)**")
            st.caption("You can leave the scores blank if they aren't graded yet.")
            
            num_rows = st.number_input("How many marks do you want to enter?", min_value=1, max_value=5, value=1)
            
            marks_data = []
            for i in range(int(num_rows)):
                st.markdown(f"**Mark {i+1}**")
                col_a, col_b, col_c = st.columns([2, 1, 1])
                name = col_a.text_input("Assignment Name", key=f"ob_name_{i}", placeholder="e.g., Quiz 1")
                weight = col_b.number_input("Weight (%)", 0.0, 100.0, 10.0, key=f"ob_weight_{i}")
                score = col_c.number_input("Score (%)", 0.0, 100.0, value=None, key=f"ob_score_{i}")
                marks_data.append((name, weight, score))
                
            st.divider()
            if st.form_submit_button("Create Course & Go to Dashboard", type="primary", use_container_width=True):
                if not course_name.strip():
                    st.error("Please enter a course name.")
                else:
                    # Create the course
                    new_course = Course(name=course_name.strip(), target_grade=target_grade)
                    
                    # Add the marks
                    for name, weight, score in marks_data:
                        if name.strip():
                            new_course.add_assignment(Assignment(name=name.strip(), weight=weight, score=score))
                    
                    # Save and refresh
                    courses.append(new_course)
                    save_courses(courses)
                    st.rerun()