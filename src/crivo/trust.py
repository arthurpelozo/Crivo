"""A grade is shown to a student only if the grader that produced it has passed the comparison with people.

A record belongs to one grader: provider, model, number of runs, rubric and instructions. Change any of them and the record no longer applies.
"""
import hashlib
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from .prompt import SYSTEM
from .rubric import Rubric

RECORDS = Path(__file__).parent / "records"


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grader: str                  # fingerprint
    provider: str
    model: str
    runs: int
    rubric: str
    tested_on: str
    tested_at: str
    passed: bool
    checks: dict[str, bool]      # comparison, one per manipulation, evidence
    results: dict


def fingerprint(provider: str, model: str, runs: int, rubric: Rubric) -> str:
    whole = json.dumps([provider, model, runs, rubric.model_dump(mode="json"), SYSTEM], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(whole.encode()).hexdigest()[:16]


def find_record(provider: str, model: str, runs: int, rubric: Rubric, folder: Path = RECORDS) -> Record | None:
    path = folder / f"{fingerprint(provider, model, runs, rubric)}.json"
    if not path.exists():
        return None
    record = Record.model_validate_json(path.read_text(encoding="utf-8"))
    if record.passed != all(record.checks.values()):
        raise ValueError(f"{path.name}: 'passed' does not match its own checks")
    return record
