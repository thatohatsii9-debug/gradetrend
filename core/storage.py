import json
from pathlib import Path
from core.models import Course

DATA_FILE = Path("data/courses.json")

def _ensure_file() -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text(json.dumps({"courses": []}, indent=2))

def load_courses() -> list[Course]:
    _ensure_file()
    raw = json.loads(DATA_FILE.read_text())
    return [Course.from_dict(c) for c in raw.get("courses", [])]

def save_courses(courses: list[Course]) -> None:
    _ensure_file()
    payload = {"courses": [c.to_dict() for c in courses]}
    DATA_FILE.write_text(json.dumps(payload, indent=2))

def get_course(courses: list[Course], course_id: str) -> Course | None:
    return next((c for c in courses if c.id == course_id), None)

def delete_course(courses: list[Course], course_id: str) -> None:
    """Removes a course by ID and saves the updated list."""
    updated = [c for c in courses if c.id != course_id]
    save_courses(updated)