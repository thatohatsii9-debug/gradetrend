from typing import Optional

DEFAULT_SCALE = [
    (93, 4.0), (90, 3.7), (87, 3.3), (83, 3.0), (80, 2.7),
    (77, 2.3), (73, 2.0), (70, 1.7), (67, 1.3), (63, 1.0),
    (60, 0.7), (0, 0.0),
]

def to_gpa(pct: Optional[float], scale=DEFAULT_SCALE) -> Optional[float]:
    if pct is None:
        return None
    for cutoff, points in scale:
        if pct >= cutoff:
            return points
    return 0.0