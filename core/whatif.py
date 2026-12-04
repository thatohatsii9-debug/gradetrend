from dataclasses import replace
from core.models import Course
from core.analytics import analyze, GradeAnalysis

def simulate(course: Course, hypothetical: dict[str, float]) -> GradeAnalysis:
    clone_assignments = [
        replace(a, score=hypothetical[a.id])
        if a.id in hypothetical and a.score is None
        else a
        for a in course.assignments
    ]
    clone = Course(
        id=course.id,
        name=course.name,
        target_grade=course.target_grade,
        assignments=clone_assignments,
    )
    return analyze(clone)

def ungraded_assignments(course: Course):
    return [a for a in course.assignments if a.score is None]