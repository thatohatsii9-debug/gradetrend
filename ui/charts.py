import plotly.graph_objects as go
import numpy as np
from core.models import Course
from core.analytics import (
    trend_slope,
    predicted_final,
    current_weighted_grade,
    category_breakdown,
)

RISK_COLORS = {"safe": "#22c55e", "watch": "#eab308", "at-risk": "#ef4444"}

def course_trend_figure(course: Course) -> go.Figure:
    graded = sorted(
        [a for a in course.assignments if a.score is not None],
        key=lambda a: a.date,
    )
    ungraded = [a for a in course.assignments if a.score is None]

    fig = go.Figure()

    if not graded:
        fig.add_annotation(text="No graded work yet", showarrow=False,
                           font=dict(size=16, color="#888"))
        fig.update_layout(height=320, margin=dict(l=10, r=10, t=30, b=10))
        return fig

    x_graded = list(range(len(graded)))
    y_graded = [a.score for a in graded]
    labels = [a.name for a in graded]

    fig.add_trace(go.Scatter(
        x=x_graded, y=y_graded, mode="lines+markers",
        name="Score", line=dict(width=3, color="#3b82f6"),
        marker=dict(size=9),
        text=labels, hovertemplate="%{text}: %{y:.1f}%<extra></extra>",
    ))

    slope = trend_slope(course)
    if slope is not None and len(graded) >= 2:
        x_line = np.array(x_graded, dtype=float)
        y_line = np.polyval(np.polyfit(x_line, y_graded, 1), x_line)
        fig.add_trace(go.Scatter(
            x=x_line, y=y_line, mode="lines",
            name="Trend", line=dict(width=2, dash="dash", color="#94a3b8"),
            hoverinfo="skip",
        ))

    if ungraded and slope is not None:
        last_score = y_graded[-1]
        x_proj = [x_graded[-1] + i + 1 for i in range(len(ungraded))]
        y_proj = [
            max(0.0, min(100.0, last_score + slope * (i + 1)))
            for i in range(len(ungraded))
        ]
        fig.add_trace(go.Scatter(
            x=x_proj, y=y_proj, mode="lines+markers",
            name="Projected", line=dict(width=2, dash="dot", color="#f59e0b"),
            marker=dict(size=8, symbol="diamond"),
            text=[f"{a.name} (weight {a.weight}%)" for a in ungraded],
            hovertemplate="%{text}: ~%{y:.1f}%<extra></extra>",
        ))

    if course.target_grade is not None:
        fig.add_hline(y=course.target_grade, line_dash="dot",
                      line_color="#a855f7", opacity=0.6,
                      annotation_text=f"Target {course.target_grade:.0f}%",
                      annotation_position="right")

    fig.update_layout(
        height=340,
        margin=dict(l=10, r=10, t=30, b=10),
        yaxis=dict(range=[0, 105], title="Score (%)", gridcolor="#eee"),
        xaxis=dict(title="Assignment (chronological)", showgrid=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        hovermode="x unified",
    )
    return fig

def overview_figure(courses: list[Course]) -> go.Figure:
    names, current, projected, colors = [], [], [], []
    for c in courses:
        cur = current_weighted_grade(c)
        proj = predicted_final(c)
        if cur is None and proj is None:
            continue
        names.append(c.name)
        current.append(cur if cur is not None else 0)
        projected.append(proj if proj is not None else 0)
        if proj is not None and c.target_grade is not None:
            colors.append("#22c55e" if proj >= c.target_grade else "#ef4444")
        else:
            colors.append("#94a3b8")

    fig = go.Figure()
    if not names:
        fig.add_annotation(text="Add courses with grades to see the overview",
                           showarrow=False, font=dict(size=14, color="#888"))
        fig.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10))
        return fig

    fig.add_trace(go.Bar(name="Current", x=names, y=current,
                         marker_color="#93c5fd",
                         hovertemplate="%{y:.1f}%<extra>Current</extra>"))
    fig.add_trace(go.Bar(name="Projected final", x=names, y=projected,
                         marker_color=colors,
                         hovertemplate="%{y:.1f}%<extra>Projected</extra>"))

    fig.update_layout(
        height=320, barmode="group",
        margin=dict(l=10, r=10, t=30, b=10),
        yaxis=dict(range=[0, 105], title="Grade (%)", gridcolor="#eee"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    return fig

def category_bar_figure(course: Course) -> go.Figure:
    breakdown = category_breakdown(course)
    fig = go.Figure()
    if not breakdown:
        fig.add_annotation(text="No categories yet", showarrow=False,
                           font=dict(size=14, color="#888"))
        fig.update_layout(height=220, margin=dict(l=10, r=10, t=20, b=10))
        return fig

    cats = [b.category for b in breakdown]
    vals = [b.current if b.current is not None else 0 for b in breakdown]
    colors = []
    target = course.target_grade or 90
    for b in breakdown:
        if b.current is None:
            colors.append("#cbd5e1")
        elif b.current >= target:
            colors.append("#22c55e")
        elif b.current >= target - 10:
            colors.append("#eab308")
        else:
            colors.append("#ef4444")

    fig.add_trace(go.Bar(
        x=vals, y=cats, orientation="h",
        marker_color=colors,
        text=[f"{v:.0f}%" if v else "—" for v in vals],
        textposition="outside",
        hovertemplate="%{y}: %{x:.1f}%<extra></extra>",
    ))
    fig.update_layout(
        height=max(180, 60 * len(cats)),
        margin=dict(l=10, r=30, t=10, b=10),
        xaxis=dict(range=[0, 105], title="Grade (%)", gridcolor="#eee"),
        yaxis=dict(autorange="reversed"),
    )
    return fig