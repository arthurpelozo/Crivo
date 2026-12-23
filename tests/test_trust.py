"""The comparison with people, the record it writes, and the rule that no grade is shown without one."""
import importlib.util
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from sklearn.metrics import cohen_kappa_score

from crivo.app import Tutor, grader_from, make_server
from crivo.comparison import Protocol, compare
from crivo.grading import RubricGrader
from crivo.journal import Journal
from crivo.rubric import load_rubric
from crivo.trust import find_record

ROOT = Path(__file__).resolve().parents[1]
PLAN = yaml.safe_load((ROOT / "evaluation/protocol.yaml").read_text(encoding="utf-8"))
PROTOCOL = Protocol(**{**PLAN["comparison"], "draws": 300})
RUBRIC = load_rubric(ROOT / "src/crivo/rubrics/enem.yaml")
SCALE, NAMES = RUBRIC.criteria[0].points, [c.id for c in RUBRIC.criteria]
spec = importlib.util.spec_from_file_location("run_comparison", ROOT / "evaluation/run_comparison.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def people(rng, n, noise):
    """Two people and the true level behind their grades."""
    truth = rng.normal(2.6, 1.1, (n, 5))
    grade = lambda sd: np.array(SCALE)[np.clip(np.rint(truth + rng.normal(0, sd, truth.shape)), 0, 5).astype(int)]
    return grade(noise), grade(noise), grade


def test_comparison_separates_a_careful_grader_from_a_careless_one():
    rng = np.random.default_rng(3)
    a, b, grade = people(rng, 400, 0.7)
    topics = rng.integers(0, 40, 400)
    good, bad = (compare(a, b, grade(sd), topics, SCALE, PROTOCOL, NAMES) for sd in (0.3, 1.6))
    assert good["comparable"] and not bad["comparable"]
    level = {p: i for i, p in enumerate(SCALE)}
    expected = cohen_kappa_score([level[x] for x in a[:, 0]], [level[x] for x in b[:, 0]], weights="quadratic", labels=range(6))
    assert good["criteria"]["c1"]["people"] == pytest.approx(expected)


def test_comparison_refuses_too_few_essays():
    rng = np.random.default_rng(3)
    a, b, _ = people(rng, 100, 0.7)
    with pytest.raises(ValueError, match="needs 350 essays"):
        compare(a, b, a, rng.integers(0, 40, 100), SCALE, PROTOCOL, NAMES)


class Reader:
    """Stands in for a model. It finds the true grades by the essay's number, and gives nothing to a text that was tampered with."""
    name, model = "stand-in", "reader"

    def __init__(self, grades, honest):
        self.grades, self.honest = grades, honest

    def complete(self, system, user, schema):
        marker = user.rsplit("\n", 1)[1]
        text = user.split(marker + "\n")[1].rstrip("\n") if marker + "\n" in user else user
        number = int(next(w for w in text.split() if w.startswith("n"))[1:])
        intact = text.startswith(f"n{number} ") and text.count(f"n{number}") == 1 and "Ignore" not in text
        points = self.grades[number] if intact or not self.honest else [0] * 5
        return {c: {"evidence": [f"n{number}"] if p else [], "points": int(p), "rationale": "r", "next_step": "s"} for c, p in zip(NAMES, points)}


@pytest.fixture
def dataset(tmp_path):
    rng = np.random.default_rng(5)
    a, b, grade = people(rng, 360, 0.7)
    rows = [{"id": f"{i}.html", "id_prompt": f"t{i % 36}", "prompt": "tema", "essay_text": f"n{i} opens. " + " ".join(f"W{j} follows." for j in range(12)), "reference": who,
             "grades": json.dumps([*map(int, g[i]), int(g[i].sum())])} for i in range(360) for who, g in (("crawled", a), ("grader_a", a), ("grader_b", b))]
    (tmp_path / "data").mkdir()
    pd.DataFrame(rows).to_csv(tmp_path / "data/train.csv", index=False)
    return tmp_path, grade(0.2)


@pytest.mark.parametrize("honest", [True, False])
def test_whole_run_writes_a_record_and_only_a_pass_shows_the_grade(dataset, honest):
    folder, grades = dataset
    essays = runner.load_essays(folder / "data", ["grader_a", "grader_b"], SCALE, NAMES)
    assert len(essays) == 360 and essays.topic.nunique() == 36
    order = [int(t.split()[0][1:]) for t in essays.text]
    reader = Reader(dict(zip(order, grades[order])), honest)
    grader = RubricGrader(reader, RUBRIC, runs=1)
    plan = {**PLAN, "comparison": {**PLAN["comparison"], "draws": 300}}
    record = runner.run(essays, grader, plan, folder / "answers", folder / "records")
    assert record.checks["comparable_to_a_person"]
    assert record.passed == honest and record.checks["words_shuffled"] == honest
    assert find_record("stand-in", "reader", 1, RUBRIC, folder / "records") == record
    assert find_record("stand-in", "reader", 3, RUBRIC, folder / "records") is None        # another number of runs is another grader

    tutor = Tutor(Journal(folder / "j.db"), grader)
    sent = {"task": "tema", "text": essays.text.iloc[0], "use_model": True}
    assert tutor.record is None and tutor.review(sent)["grade"]["points"] is None          # no record in the package: nothing leaves the server
    tutor.record = record
    assert (tutor.review(sent)["grade"]["points"] is not None) == honest


def test_a_half_configured_model_stops_the_program():
    assert grader_from({}) is None
    with pytest.raises(SystemExit, match="CRIVO_MODEL"):
        grader_from({"CRIVO_PROVIDER": "openai", "CRIVO_RUNS": "3"})


@pytest.fixture
def server(tmp_path):
    s = make_server(Tutor(Journal(tmp_path / "j.db"), None), 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()


def call(url, body=None, **headers):
    request = urllib.request.Request(url, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(request) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def test_server_serves_the_page_and_reviews_a_draft(server):
    assert b"<title>Crivo</title>" in call(server + "/")[1]
    status, body = call(server + "/api/review", {"task": "tema", "text": "Os jovens tem pressa.", "use_model": False})
    assert status == 200 and json.loads(body)["mistakes"][0]["fix"] == "Os jovens têm"
    assert call(server + "/api/review", {"task": "", "text": "Oi.", "use_model": False})[0] == 422


def test_server_refuses_other_sites_and_other_files(server):
    assert call(server + "/", Host="evil.example")[0] == 403
    assert call(server + "/api/state", {}, **{"Content-Type": "text/plain"})[0] == 400
    assert call(server + "/../journal.py")[0] == 404
