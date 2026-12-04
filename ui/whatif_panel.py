import streamlit as st
from core.models import Course
from core.whatif import simulate, ungraded_assignments

def render_whatif(course: Course) -> None:
    pending = ungraded_assignments(course)
    if not pending:
        st.caption("Nothing to simulate — all work is graded.")
        return

    st.markdown("**🎯 What-If simulator**")
    st.caption("Drag scores on ungraded work to see how the projection responds. "
               "Nothing is saved.")

    hypothetical = {}
    cols = st.columns(min(len(pending), 3))
    for i, a in enumerate(pending):
        with cols[i % len(cols)]:
            val = st.slider(
                f"{a.name} ({a.weight:.0f}%)",
                min_value=0, max_value=100, value=80, step=1,
                key=f"whatif_{course.id}_{a.id}",
            )
            hypothetical[a.id] = float(val)

    result = simulate(course, hypothetical)

    c1, c2, c3 = st.columns(3)
    c1.metric("Simulated final",
              f"{result.predicted_final:.1f}%" if result.predicted_final is not None else "—")
    c2.metric("Needed on remaining",
              f"{result.needed_on_remaining:.0f}%"
              if result.needed_on_remaining is not None else "—")
    risk_emoji = {"safe": "🟢", "watch": "🟡", "at-risk": "🔴"}[result.risk_level]
    c3.metric("Risk", f"{risk_emoji} {result.risk_level}")
    st.caption(result.message)