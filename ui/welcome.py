import streamlit as st

def render_welcome():
    # If the user hasn't entered their name yet, ask for it.
    if "user_name" not in st.session_state:
        st.markdown("### 👋 Welcome to GradeTrend!")
        st.write("Let's get started. What should we call you?")
        
        with st.form("name_form", clear_on_submit=True):
            name = st.text_input("Your name", placeholder="e.g., Thato")
            if st.form_submit_button("Start Tracking", type="primary"):
                if name.strip():
                    st.session_state.user_name = name.strip()
                    st.rerun()
        
        # Stop the app from rendering the rest of the dashboard until they enter a name
        st.stop()
    
    # If they have a name, greet them!
    name = st.session_state.user_name
    st.title(f"Hey, {name}! 👋")
    st.caption("Here is your predictive academic performance dashboard.")