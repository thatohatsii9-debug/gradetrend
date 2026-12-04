from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Optional
from uuid import uuid4

def _new_id() -> str:
    return uuid4().hex[:8]

@dataclass
class Assignment:
    name: str
    weight: float                 # percentage, e.g. 20.0
    score: Optional[float] = None # 0-100, None = not graded yet
    category: str = "general"
    date: str = field(default_factory=lambda: date.today().isoformat())
    id: str = field(default_factory=_new_id)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Assignment":
        return cls(**{k: d[k] for k in d if k in cls.__dataclass_fields__})

@dataclass
class Course:
    name: str
    target_grade: Optional[float] = 90.0
    assignments: list[Assignment] = field(default_factory=list)
    id: str = field(default_factory=_new_id)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "target_grade": self.target_grade,
            "assignments": [a.to_dict() for a in self.assignments],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Course":
        return cls(
            id=d.get("id", _new_id()),
            name=d["name"],
            target_grade=d.get("target_grade", 90.0),
            assignments=[Assignment.from_dict(a) for a in d.get("assignments", [])],
        )

    def add_assignment(self, a: Assignment) -> None:
        self.assignments.append(a)

    def total_weight(self) -> float:
        return sum(a.weight for a in self.assignments)