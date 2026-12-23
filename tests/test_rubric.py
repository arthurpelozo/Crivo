from pathlib import Path

import pytest
from pydantic import ValidationError

from crivo import load_rubric
from crivo.rubric import Criterion

ROOT = Path(__file__).resolve().parents[1]


def test_enem_adds_up_to_one_thousand():
    rubric = load_rubric(ROOT / "src/crivo/rubrics/enem.yaml")
    assert [c.id for c in rubric.criteria] == ["c1", "c2", "c3", "c4", "c5"]
    assert all(c.points == [0, 40, 80, 120, 160, 200] for c in rubric.criteria)
    assert sum(max(c.points) for c in rubric.criteria) == 1000


def test_every_rubric_in_the_repository_loads():
    for path in (ROOT / "rubrics").glob("*.yaml"):
        load_rubric(path)


@pytest.mark.parametrize("points", [[0], [40, 0], [0, 40, 40]])
def test_levels_must_increase(points):
    with pytest.raises(ValidationError):
        Criterion(id="x", name="x", levels=[{"points": p, "descriptor": "d"} for p in points])


def test_a_typo_in_a_rubric_is_an_error():
    with pytest.raises(ValidationError):
        Criterion(id="x", name="x", levels=[{"points": 0, "descriptor": "a"}, {"points": 1, "descriptor": "b", "weigth": 2}])
