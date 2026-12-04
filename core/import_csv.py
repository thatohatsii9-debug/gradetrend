import io
import pandas as pd
from datetime import date
from core.models import Course, Assignment

REQUIRED = {"assignment", "weight"}

class CSVImportError(Exception):
    pass

def _clean_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df

def _parse_score(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    s = str(v).strip()
    if s == "" or s.lower() in {"na", "n/a", "none", "-", "ungraded"}:
        return None
    try:
        return float(s)
    except ValueError:
        raise CSVImportError(f"Invalid score value: {v!r}")

def _parse_weight(v) -> float:
    try:
        return float(str(v).strip().rstrip("%"))
    except (ValueError, AttributeError):
        raise CSVImportError(f"Invalid weight value: {v!r}")

def parse_csv(file_obj, default_course: str | None = None) -> list[Course]:
    try:
        raw = file_obj.read()
    except Exception as e:
        raise CSVImportError(f"Could not read file: {e}")

    if isinstance(raw, bytes):
        raw = raw.decode("utf-8-sig")
    df = _clean_columns(pd.read_csv(io.StringIO(raw)))

    missing = REQUIRED - set(df.columns)
    if missing:
        raise CSVImportError(
            f"Missing required column(s): {', '.join(sorted(missing))}. "
            f"Found: {', '.join(df.columns)}"
        )

    if df.empty:
        raise CSVImportError("CSV has no rows.")

    has_course_col = "course" in df.columns
    grouped: dict[str, list[Assignment]] = {}

    for i, row in df.iterrows():
        if has_course_col:
            course_name = str(row["course"]).strip()
            if not course_name:
                raise CSVImportError(f"Row {i+2}: empty course name.")
        else:
            course_name = (default_course or "Imported Course").strip()

        name = str(row["assignment"]).strip()
        if not name:
            raise CSVImportError(f"Row {i+2}: empty assignment name.")

        weight = _parse_weight(row["weight"])
        score = _parse_score(row["score"]) if "score" in df.columns else None
        category = (
            str(row["category"]).strip()
            if "category" in df.columns and not pd.isna(row["category"])
            else "general"
        )
        dt = (
            str(row["date"]).strip()
            if "date" in df.columns and not pd.isna(row["date"])
            else date.today().isoformat()
        )

        grouped.setdefault(course_name, []).append(
            Assignment(name=name, weight=weight, score=score, category=category, date=dt)
        )

    return [Course(name=cn, assignments=asgs) for cn, asgs in grouped.items()]