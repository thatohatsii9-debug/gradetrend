import json

import pytest

from core.analytics import assignment_impact, course_average, overall_gpa
from core.import_csv import parse_csv
from core.models import Assignment, Course
from core.storage import load_courses, save_courses
from core.whatif import simulate_grade


def test_csv_import_builds_courses_and_rejects_bad_rows():
    rows, errors = parse_csv(
        "course,category,assignment,grade,weight,date\n"
        "Math,STEM,Quiz,80,1,2026-09-10\n"
        "Math,STEM,Exam,90,2,2026-09-20\n"
    )
    assert not errors
    assert len(rows) == 1
    assert course_average(rows[0]) == pytest.approx(86.6666667)

    rows, errors = parse_csv(
        "course,category,assignment,grade,weight\nMath,STEM,Quiz,110,1\n"
    )
    assert not rows
    assert "between 0 and 100" in errors[0]


def test_whatif_simulation_does_not_change_saved_objects():
    assignment = Assignment(title="Exam", grade=70, weight=2)
    course = Course.create("Math")
    course.assignments.append(assignment)

    result = simulate_grade([course], course.id, assignment.id, 95)

    assert assignment.grade == 70
    assert result["course_average_before"] == 70
    assert result["course_average_after"] == 95
    assert result["course_average_change"] == 25


def test_assignment_impact_handles_ungraded_assignment_weight():
    course = Course.create("Science")
    course.assignments = [
        Assignment(title="Quiz", grade=80, weight=1),
        Assignment(title="Final", grade=None, weight=3),
    ]

    assert assignment_impact(course, 1, 100) == pytest.approx(15)


def test_storage_creates_json_only_when_saved(tmp_path):
    data_file = tmp_path / "data" / "courses.json"
    assert load_courses(data_file) == []
    assert not data_file.exists()

    course = Course.create("History")
    course.assignments.append(Assignment("Essay", 88, 1))
    save_courses([course], data_file)

    restored = load_courses(data_file)
    assert restored[0].name == "History"
    assert restored[0].assignments[0].grade == 88
    assert json.loads(data_file.read_text(encoding="utf-8"))[0]["id"] == course.id


def test_gpa_is_weighted_by_course_credits():
    one_credit = Course.create("A", credits=1)
    one_credit.assignments = [Assignment("Exam", 95, 1)]
    three_credits = Course.create("B", credits=3)
    three_credits.assignments = [Assignment("Exam", 65, 1)]

    assert overall_gpa([one_credit, three_credits]) == pytest.approx((4 + 3 * 1.0) / 4)
