"""Grades a text several times, checks every answer, and decides which grades a person has to see."""
from collections import Counter
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict

from .checks import missing_evidence, steering_phrases
from .prompt import answer_schema, build_messages
from .providers import Provider
from .rubric import Rubric


class CriterionGrade(BaseModel):
    model_config = ConfigDict(extra="forbid")
    criterion: str
    points: int
    points_per_run: list[int]
    evidence: list[str]
    rationale: str
    next_step: str
    review: list[str]        # reasons a person must look at this criterion; empty means none


class Grade(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rubric: str
    provider: str
    model: str
    graded_at: str
    criteria: list[CriterionGrade]
    review: list[str]        # reasons that concern the whole text

    @property
    def total(self) -> int:
        return sum(c.points for c in self.criteria)

    @property
    def needs_person(self) -> bool:
        return bool(self.review) or any(c.review for c in self.criteria)


class RubricGrader:
    def __init__(self, provider: Provider, rubric: Rubric, runs: int):
        if runs < 1 or runs % 2 == 0:
            raise ValueError("runs must be odd, so that the median is one of the grades given")
        self.provider, self.rubric, self.runs = provider, rubric, runs

    def grade(self, task: str, text: str) -> Grade:
        if not text.strip():
            raise ValueError("empty text")
        schema = answer_schema(self.rubric)
        answers = [self.provider.complete(*build_messages(self.rubric, task, text), schema) for _ in range(self.runs)]
        steering = steering_phrases(text)
        return Grade(
            rubric=self.rubric.id, provider=self.provider.name, model=self.provider.model,
            graded_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            criteria=[self._merge(c, [a[c.id] for a in answers], text) for c in self.rubric.criteria],
            review=[f"text addresses the grader: {phrase!r}" for phrase in steering],
        )

    def _merge(self, criterion, runs: list[dict], text: str) -> CriterionGrade:
        scale = criterion.points
        given = [run["points"] for run in runs]
        off_scale = [p for p in given if p not in scale]
        if off_scale:
            raise ValueError(f"{criterion.id}: points {off_scale} are not levels of the rubric {scale}")
        median = sorted(given)[len(given) // 2]
        chosen = next(run for run in runs if run["points"] == median)   # feedback comes from a run that gave this grade
        review = []
        absent = missing_evidence(chosen["evidence"], text)
        if absent:
            review.append(f"quoted passages not found in the text: {absent}")
        if not chosen["evidence"] and median > scale[0]:
            review.append("no evidence quoted for a level above the lowest")
        spread = scale.index(max(given)) - scale.index(min(given))
        if spread > 1:
            review.append(f"runs disagree by {spread} levels: {dict(sorted(Counter(given).items()))}")
        return CriterionGrade(criterion=criterion.id, points=median, points_per_run=given, evidence=chosen["evidence"],
                              rationale=chosen["rationale"], next_step=chosen["next_step"], review=review)
