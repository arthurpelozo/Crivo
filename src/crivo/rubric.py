"""A rubric is data: criteria, each with ordered levels, points and a descriptor."""
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, field_validator


class Level(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    points: int
    descriptor: str


class Criterion(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    name: str
    levels: tuple[Level, ...]

    @field_validator("levels")
    @classmethod
    def _ordered(cls, levels):
        points = [level.points for level in levels]
        if len(points) < 2 or points != sorted(set(points)):
            raise ValueError(f"levels need at least two distinct points in increasing order, got {points}")
        return levels

    @property
    def points(self) -> list[int]:
        return [level.points for level in self.levels]


class Rubric(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    title: str
    language: str          # language of the feedback, e.g. "pt-BR"
    genre: str             # what kind of text is being graded
    source: str            # where the criteria come from
    criteria: tuple[Criterion, ...]

    @field_validator("criteria")
    @classmethod
    def _unique(cls, criteria):
        ids = [c.id for c in criteria]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError(f"criterion ids must be unique and non-empty, got {ids}")
        return criteria

    def criterion(self, criterion_id: str) -> Criterion:
        return {c.id: c for c in self.criteria}[criterion_id]


def load_rubric(path: str | Path) -> Rubric:
    return Rubric.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))
