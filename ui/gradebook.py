import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.storage import save_courses
from ui.styles import INK, LIME, PALE_PINK, PINK, RASPBERRY

FILE = Path(__file__).resolve().parent.parent / "data" / "gradebook.json"
COLS = ["Assignment", "Score", "Out of", "Weight (%)"]
NUM = ["Score", "Out of", "Weight (%)"]

_EXTRA_CSS = """
<style>
.proj-card{
  background-color:#fff;
  background-image: repeating-linear-gradient(to bottom, transparent 0, transparent 23px, var(--line) 23px, var(--line) 24px);
  border:2px solid var(--ink); border-radius:12px;
  padding:12px 18px; box-shadow:4px 4px 0 var(--ink);
  animation: pop .5s ease both;
}
.proj-label{ font-size:.75rem; letter-spacing:.1em; font-weight:700; color:var(--ink); opacity:.65; }
.proj-value{ font-size:2.7rem; font-weight:700; color:var(--rasp); line-height:1.1; }
.proj-sub{ font-size:.9rem; color:var(--ink); opacity:.85; }
.proj-sub b{ text-decoration:underline; text-decoration-color:var(--pink); text-decoration-thickness:2px; }
</style>
"""


# ---------- storage ----------
def _plain(o):
    return o.item() if hasattr(o, "item") else str(o)


def _store():
    if "gradebook" not in st.session_state:
        try:
            st.session_state.gradebook = json.loads(FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            st.session_state.gradebook = {}
    return st.session_state.gradebook


def _save():
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(_store(), indent=2, default=_plain), encoding="utf-8")


def remove_course(name):
    _store().pop(name, None)
    _save()


# ---------- maths ----------
def _frame(rows):
    df = pd.DataFrame(rows, columns=COLS)
    df["Assignment"] = df["Assignment"].astype("object")
    for c in NUM:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def _records(df):
    return [
        {k: (None if pd.isna(v) else v) for k, v in r.items()}
        for r in df.to_dict("records")
    ]


def summarize(df, target):
    d = df.copy()
    for c in NUM:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=["Score", "Weight (%)"])
    d["Out of"] = d["Out of"].fillna(100)
    d = d[d["Out of"] > 0].copy()
    d["pct"] = d["Score"] / d["Out of"] * 100

    done = float(d["Weight (%)"].sum())
    earned = float((d["pct"] * d["Weight (%)"] / 100).sum())
    current = earned / done * 100 if done > 0 else None
    remaining = max(0.0, 100 - done)
    needed = (target - earned) / remaining * 100 if remaining > 0 else None
    return {"d": d, "done": done, "earned": earned, "current": current,
            "remaining": remaining, "needed": needed, "n": len(d)}


def course_summary(course):
    rows = _store().get(course.name, [])
    return summarize(_frame(rows), float(course.target_grade))


# ---------- charts ----------
def _style(fig):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="white",
        font=dict(color=INK), margin=dict(l=10, r=10, t=40, b=10),
        hoverlabel=dict(bgcolor=RASPBERRY, font_color="white"),
        legend=dict(orientation="h", y=-0.2),
    )
    fig.update_xaxes(gridcolor=PALE_PINK, linecolor=INK)
    fig.update_yaxes(gridcolor=PALE_PINK, linecolor=INK, range=[0, 105])
    return fig


def overview_chart(courses):
    names, current, targets = [], [], []
    for c in courses:
        s = course_summary(c)
        names.append(c.name)
        current.append(round(s["current"], 1) if s["current"] is not None else 0)
        targets.append(c.target_grade)
    fig = go.Figure()
    fig.add_bar(x=names, y=current, name="Current mark", marker_color=RASPBERRY,
                marker_line=dict(color=INK, width=2))
    fig.add_bar(x=names, y=targets, name="Target", marker_color=LIME,
                marker_line=dict(color=INK, width=2))
    fig.update_layout(barmode="group", title="Current mark vs target")
    return _style(fig)


def trend_chart(res, target):
    d = res["d"]
    labels = [(a if a else f"#{i + 1}") for i, a in enumerate(d["Assignment"])]
    cum_w = d["Weight (%)"].cumsum()
    cum_e = (d["pct"] * d["Weight (%)"] / 100).cumsum()
    running = (cum_e / cum_w * 100).tolist()

    fig = go.Figure()
    fig.add_scatter(x=labels, y=d["pct"].round(1), mode="lines+markers",
                    name="Each assignment", line=dict(color=PINK, width=3),
                    marker=dict(size=11, color=PINK, line=dict(color=INK, width=2)))
    fig.add_scatter(x=labels, y=[round(r, 1) for r in running], mode="lines+markers",
                    name="Running mark", line=dict(color=RASPBERRY, width=4),
                    marker=dict(size=11, color=RASPBERRY, line=dict(color=INK, width=2)))
    fig.add_hline(y=target, line_dash="dash", line_color=INK,
                  annotation_text=f"target {target:.0f}%")
    fig.update_layout(title="Your trend")
    return _style(fig)


# ---------- pop-ups ----------
@st.dialog("🎯 Edit goal")
def goal_dialog(idx, course, courses):
    new = st.slider("Target mark (%)", 0, 100, int(course.target_grade), key=f"goal_{idx}")
    if st.button("Save goal", type="primary", key=f"goal_save_{idx}"):
        course.target_grade = float(new)
        save_courses(courses)
        st.session_state.toast = (f"Goal set to {new}%", "🎯")
        st.rerun()


@st.dialog("🧪 What-if")
def whatif_dialog(idx, earned, done, target):
    remaining = max(0.0, 100 - done)
    if remaining <= 0:
        st.info("All of your assessments are already in, so there's nothing left to predict 🍓")
        return
    st.write(f"**{remaining:.0f}%** of your mark is still to come. "
             "What if you average this much on it?")
    avg = st.slider("Average on the rest (%)", 0, 100, 70, key=f"wi_{idx}")
    final = earned + remaining * avg / 100
    st.metric("Your final mark would be", f"{final:.1f}%", f"{final - target:+.1f} vs goal")
    if final >= target:
        st.success("That reaches your goal 🎉")
    else:
        st.warning("That would fall short of your goal.")


def _toggle(key):
    st.session_state[key] = not st.session_state[key]


# ---------- the per-course UI ----------
def render_gradebook(course, courses, idx):
    st.markdown(_EXTRA_CSS, unsafe_allow_html=True)
    store = _store()
    name = course.name
    rows = store.setdefault(name, [])
    target = float(course.target_grade)

    edit_key = f"edit_{idx}"
    if edit_key not in st.session_state:
        st.session_state[edit_key] = not rows   # start in edit mode if empty
    editing = st.session_state[edit_key]

    summary_box = st.container()   # filled after the table so it's always current
    tab_grades, tab_trend = st.tabs(["📝 Grades", "📈 Trend"])

    with tab_grades:
        if editing:
            ver_key = f"gb_ver_{idx}"
            st.session_state.setdefault(ver_key, 0)

            with st.expander("➕ Add an assignment", expanded=not rows):
                with st.form(f"add_form_{idx}", clear_on_submit=True):
                    c1, c2, c3, c4 = st.columns([3, 1.2, 1.2, 1.2])
                    a = c1.text_input("Assignment", placeholder="e.g. Test 1")
                    s = c2.number_input("Score", min_value=0.0, value=0.0, step=1.0)
                    o = c3.number_input("Out of", min_value=1.0, value=100.0, step=1.0)
                    w = c4.number_input("Weight (%)", min_value=0.0, max_value=100.0,
                                        value=10.0, step=1.0)
                    if st.form_submit_button("Add ✨"):
                        rows.append({"Assignment": a.strip() or None, "Score": s,
                                     "Out of": o, "Weight (%)": w})
                        _save()
                        st.session_state[ver_key] += 1
                        st.toast("Assignment added!", icon="🍓")

            ver = st.session_state[ver_key]
            base_key = f"gb_base_{idx}_{ver}"
            if base_key not in st.session_state:
                st.session_state[base_key] = [dict(r) for r in rows]

            st.caption("Edit any cell. Use the empty bottom row to add more, "
                       "or tick a row's box on the left and press 🗑️ to delete it. "
                       "No limit on rows!")
            edited = st.data_editor(
                _frame(st.session_state[base_key]),
                num_rows="dynamic", use_container_width=True, hide_index=True,
                key=f"ed_{idx}_{ver}",
                column_config={
                    "Assignment": st.column_config.TextColumn("Assignment", width="large"),
                    "Score": st.column_config.NumberColumn("Score", min_value=0.0, format="%.1f"),
                    "Out of": st.column_config.NumberColumn("Out of", min_value=1.0, format="%.1f",
                                                            help="Leave blank for 100"),
                    "Weight (%)": st.column_config.NumberColumn("Weight (%)", min_value=0.0,
                                                                max_value=100.0, format="%.1f"),
                },
            )
            records = _records(edited)
            if records != store.get(name):
                store[name] = records
                _save()
        else:
            edited = _frame(rows)
            if edited.empty:
                st.info("No assignments yet. Press **✏️ Edit breakdown** to add some 🍓")
            else:
                shown = edited.copy()
                out = shown["Out of"].fillna(100)
                out = out.where(out > 0)
                shown["Result (%)"] = (shown["Score"] / out * 100).round(1)
                st.dataframe(
                    shown, use_container_width=True, hide_index=True,
                    column_config={
                        "Score": st.column_config.NumberColumn(format="%.1f"),
                        "Out of": st.column_config.NumberColumn(format="%.1f"),
                        "Weight (%)": st.column_config.NumberColumn(format="%.1f"),
                        "Result (%)": st.column_config.NumberColumn(format="%.1f%%"),
                    },
                )

    res = summarize(edited, target)

    # ---------- summary card + buttons ----------
    with summary_box:
        cur = res["current"]
        cur_txt = f"{cur:.0f}%" if cur is not None else "–"
        c_card, b1, b2, b3 = st.columns([2.3, 1, 1, 1.4], vertical_alignment="center")

        with c_card:
            st.markdown(
                '<div class="proj-card">'
                '<div class="proj-label">PROJECTED</div>'
                f'<div class="proj-value">{cur_txt}</div>'
                f'<div class="proj-sub">Goal <b>{target:.0f}%</b> · {res["done"]:.0f}% scored</div>'
                '</div>',
                unsafe_allow_html=True,
            )
        if b1.button("🎯 Edit goal", key=f"btn_goal_{idx}", use_container_width=True):
            goal_dialog(idx, course, courses)
        if b2.button("🧪 What-if", key=f"btn_wi_{idx}", use_container_width=True):
            whatif_dialog(idx, res["earned"], res["done"], target)
        b3.button("✅ Done editing" if editing else "✏️ Edit breakdown",
                  key=f"btn_edit_{idx}", on_click=_toggle, args=(edit_key,),
                  use_container_width=True)

        # progress bar (current mark, with a line at the goal)
        st.markdown(
            f'<div class="bar"><span style="--w:{min(cur or 0, 100):.1f}%"></span>'
            f'<i style="left:{min(target, 100):.1f}%"></i></div>'
            f'<div class="bar-label">Bar = projected mark · line = your goal</div>',
            unsafe_allow_html=True,
        )

        # status message
        if res["n"] == 0:
            st.info("Add your first assignment to see your projected mark 🍓")
        elif res["done"] > 100:
            st.warning("Your weights add up to more than 100%. Check the Weight column.")
        elif res["remaining"] <= 0:
            if res["earned"] >= target:
                st.success(f"Goal met — your final mark of {res['earned']:.1f}% "
                           f"beats your target of {target:.0f}%.")
            else:
                st.warning(f"Your final mark is {res['earned']:.1f}%, "
                           f"{target - res['earned']:.1f} points below your target of {target:.0f}%.")
        else:
            if cur >= target:
                st.success(f"On track — at your current average you'll finish on {cur:.1f}%, "
                           f"beating your target of {target:.0f}%.")
            else:
                st.warning(f"Behind — at your current average you'll finish on {cur:.1f}%, "
                           f"below your target of {target:.0f}%.")
            if res["needed"] <= 0:
                st.caption("🎯 You've already locked in your target, whatever happens next.")
            elif res["needed"] > 100:
                best = res["earned"] + res["remaining"]
                st.caption(f"🎯 Your target is out of reach. The best you can finish with is {best:.1f}%.")
            else:
                st.caption(f"🎯 You need an average of {res['needed']:.1f}% on the remaining "
                           f"{res['remaining']:.0f}% to hit {target:.0f}%.")

    with tab_trend:
        if res["n"] >= 1:
            st.plotly_chart(trend_chart(res, target), use_container_width=True,
                            key=f"trend_{idx}")
        else:
            st.info("Add some grades and your trend shows up here 📈")