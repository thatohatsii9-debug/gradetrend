from dataclasses import dataclass
from typing import Optional
import numpy as np
from core.models import Course, Assignment
from core.gpa import to_gpa

@dataclass
class CategoryBreakdown:
    category: str
    weight: float
    current: Optional[float]
    count: int

@dataclass
class ImpactItem:
    assignment: Assignment
    potential_gain: float

@dataclass
class GradeAnalysis:
    current_grade: Optional[float]
    trend_slope: Optional[float]
    predicted_final: Optional[float]
    risk_level: str
    needed_on_remaining: Optional[float]
    message: str

def current_weighted_grade(course: Course) -> Optional[float]:
    graded = [a for a in course.assignments if a.score is not None]
    total_weight = sum(a.weight for a in graded)
    if total_weight == 0:
        return None
    return sum(a.score * a.weight for a in graded) / total_weight

def trend_slope(course: Course) -> Optional[float]:
    graded = sorted(
        [a for a in course.assignments if a.score is not None],
        key=lambda a: a.date,
    )
    if len(graded) < 2:
        return None
    y = np.array([a.score for a in graded], dtype=float)
    x = np.arange(len(y))
    slope, _ = np.polyfit(x, y, 1)
    return float(slope)

def predicted_final(course: Course) -> Optional[float]:
    graded = [a for a in course.assignments if a.score is not None]
    ungraded = [a for a in course.assignments if a.score is None]
    current = current_weighted_grade(course)
    if current is None:
        return None
    if not ungraded:
        return current

    slope = trend_slope(course) or 0.0
    last_score = sorted(graded, key=lambda a: a.date)[-1].score
    projected_scores = [
        max(0.0, min(100.0, last_score + slope * (i + 1)))
        for i in range(len(ungraded))
    ]
    graded_weight = sum(a.weight for a in graded)
    ungraded_weight = sum(a.weight for a in ungraded)
    projected_avg = sum(
        s * a.weight for s, a in zip(projected_scores, ungraded)
    ) / ungraded_weight

    return (current * graded_weight + projected_avg * ungraded_weight) / (
        graded_weight + ungraded_weight
    )

def needed_on_remaining(course: Course) -> Optional[float]:
    graded = [a for a in course.assignments if a.score is not None]
    ungraded = [a for a in course.assignments if a.score is None]
    if not ungraded or course.target_grade is None:
        return None
    current = current_weighted_grade(course) or 0.0
    graded_weight = sum(a.weight for a in graded)
    ungraded_weight = sum(a.weight for a in ungraded)
    total = graded_weight + ungraded_weight
    if ungraded_weight == 0:
        return None
    needed = (course.target_grade * total - current * graded_weight) / ungraded_weight
    return float(needed)

def category_breakdown(course: Course) -> list[CategoryBreakdown]:
    groups: dict[str, list[Assignment]] = {}
    for a in course.assignments:
        groups.setdefault(a.category, []).append(a)

    out = []
    for cat, items in groups.items():
        graded = [x for x in items if x.score is not None]
        weight = sum(x.weight for x in items)
        if graded:
            total_w = sum(x.weight for x in graded)
            cur = sum(x.score * x.weight for x in graded) / total_w if total_w else None
        else:
            cur = None
        out.append(CategoryBreakdown(cat, weight, cur, len(items)))
    return sorted(out, key=lambda c: -c.weight)

def most_impactful(course: Course) -> Optional[ImpactItem]:
    ungraded = [a for a in course.assignments if a.score is None]
    if not ungraded or course.target_grade is None:
        return None
    trend = trend_slope(course) or 0.0
    graded = [a for a in course.assignments if a.score is not None]
    last_score = sorted(graded, key=lambda a: a.date)[-1].score if graded else 70.0
    total_weight = sum(a.weight for a in course.assignments)
    if total_weight == 0:
        return None

    best = None
    for i, a in enumerate(ungraded):
        projected = max(0.0, min(100.0, last_score + trend * (i + 1)))
        gain = (course.target_grade - projected) * a.weight / total_weight
        if best is None or gain > best.potential_gain:
            best = ImpactItem(assignment=a, potential_gain=gain)
    return best

def projected_gpa_value(courses: list[Course]) -> Optional[float]:
    vals = []
    for c in courses:
        pf = predicted_final(c)
        g = to_gpa(pf)
        if g is not None:
            vals.append(g)
    return sum(vals) / len(vals) if vals else None

def analyze(course: Course) -> GradeAnalysis:
    current = current_weighted_grade(course)
    slope = trend_slope(course)
    predicted = predicted_final(course)
    needed = needed_on_remaining(course)

    risk = "safe"
    if needed is not None:
        if needed > 100:
            risk = "at-risk"
        elif needed > 85:
            risk = "watch"
    if slope is not None and slope < -2 and risk == "safe":
        risk = "watch"

    parts = []
    if current is not None:
        parts.append(f"Current: {current:.1f}%")
    if predicted is not None:
        parts.append(f"Projected final: {predicted:.1f}%")
    if needed is not None:
        if needed > 100:
            parts.append(f"⚠️ Need {needed:.0f}% on remaining — target at risk")
        elif needed > 85:
            parts.append(f"Heads up: need {needed:.0f}% on remaining")
        else:
            parts.append(f"Need {needed:.0f}% on remaining to hit target")

    return GradeAnalysis(
        current_grade=current,
        trend_slope=slope,
        predicted_final=predicted,
        risk_level=risk,
        needed_on_remaining=needed,
        message=" · ".join(parts) if parts else "Add graded work to see insights",
    )