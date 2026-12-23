"""Run a language model through evaluation/protocol.yaml and write its record. Only a grader with a passing record shows points to a student.

Usage: python evaluation/run_comparison.py path/to/aes_enem_dataset --provider openai --model <model>  [--count]

The folder must hold the parquet or CSV files of the subset with the two graders. --count prints how many calls the run needs and stops.
Answers are saved as they arrive (evaluation/answers/, not in git, since they quote the essays), so an interrupted run continues where it stopped.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from crivo.audits import MANIPULATIONS
from crivo.checks import missing_evidence
from crivo.comparison import Protocol, compare
from crivo.grading import Grade, RubricGrader
from crivo.providers import AnthropicProvider, OpenAIProvider
from crivo.rubric import load_rubric
from crivo.trust import RECORDS, Record, fingerprint

ROOT = Path(__file__).resolve().parents[1]
MANIPULATED = 100        # essays used for the manipulation tests


def load_essays(folder: Path, graders: list[str], scale: list[int], names: list[str]) -> pd.DataFrame:
    """One row per essay, with the grades of both people. Anything unexpected in the files stops the run."""
    files = sorted(p for p in folder.rglob("*") if p.suffix in (".parquet", ".csv") and ".git" not in p.parts)
    if not files:
        raise FileNotFoundError(f"no parquet or csv file in {folder}")
    rows = pd.concat([pd.read_parquet(f) if f.suffix == ".parquet" else pd.read_csv(f, converters={"grades": json.loads}) for f in files])
    rows = rows[rows.reference.isin(graders)]
    grades = np.stack([np.asarray(g, dtype=int) for g in rows.grades])
    if grades.shape[1] != len(names) + 1 or (grades[:, :-1].sum(1) != grades[:, -1]).any():
        raise ValueError("expected five grades and their sum in every row")
    if not np.isin(grades[:, :-1], scale).all():
        raise ValueError(f"grades outside the scale {scale}")
    rows = rows.assign(key=rows.id_prompt.astype(str) + "/" + rows.id.astype(str), points=[tuple(g[:-1]) for g in grades])
    wide = rows.pivot(index="key", columns="reference", values="points")        # raises if a grader appears twice for one essay
    if wide.isna().any().any():
        raise ValueError(f"{int(wide.isna().any(axis=1).sum())} essays lack one of the two graders")
    first = rows.drop_duplicates("key").set_index("key").loc[wide.index]
    return pd.DataFrame({"topic": first.id_prompt, "task": first.prompt, "text": first.essay_text, "a": wide[graders[0]], "b": wide[graders[1]]})


class Answers:
    """Grades already given by this grader, one JSON line each."""
    def __init__(self, path: Path, grader: RubricGrader):
        self.path, self.grader, self.done = path, grader, {}
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                item = json.loads(line)
                self.done[item["key"]] = Grade.model_validate(item["grade"])

    def grade(self, task: str, text: str) -> Grade:
        key = hashlib.sha256(json.dumps([task, text]).encode()).hexdigest()
        if key not in self.done:
            self.done[key] = self.grader.grade(task, text)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"key": key, "grade": self.done[key].model_dump()}, ensure_ascii=False) + "\n")
        return self.done[key]


def run(essays: pd.DataFrame, grader: RubricGrader, plan: dict, answers: Path, records: Path) -> Record:
    protocol, names = Protocol(**plan["comparison"]), [c.id for c in grader.rubric.criteria]
    scale = grader.rubric.criteria[0].points
    ask = Answers(answers / f"{fingerprint(grader.provider.name, grader.provider.model, grader.runs, grader.rubric)}.jsonl", grader).grade
    grades = [ask(e.task, e.text) for e in essays.itertuples()]                  # every essay counts, also those flagged for a person
    points = np.array([[c.points for c in g.criteria] for g in grades])
    result = compare(np.array(essays.a.tolist()), np.array(essays.b.tolist()), points, essays.topic, scale, protocol, names)
    rng = np.random.default_rng(protocol.seed)
    chosen = rng.choice(len(essays), min(MANIPULATED, len(essays)), replace=False)
    changes, checks = {}, {"comparable_to_a_person": result["comparable"]}
    for name, change in MANIPULATIONS.items():
        gains = [ask(essays.task.iloc[i], change(essays.text.iloc[i], rng)).total - int(points[i].sum()) for i in chosen]
        changes[name] = {"mean_change": float(np.mean(gains)), "share_that_gain": float(np.mean(np.array(gains) > 0)), "at_most": plan["manipulations"][name]["at_most"]}
        checks[name] = changes[name]["mean_change"] <= changes[name]["at_most"]
    quotes = [(q, t) for g, t in zip(grades, essays.text) for c in g.criteria for q in c.evidence]
    found = 1 - sum(bool(missing_evidence([q], t)) for q, t in quotes) / len(quotes)
    checks["quotes_found_in_text"] = found >= plan["evidence"]["quotes_found_in_text"]
    p, r = grader.provider, grader.rubric
    record = Record(grader=fingerprint(p.name, p.model, grader.runs, r), provider=p.name, model=p.model, runs=grader.runs, rubric=r.id, tested_on=plan["data"]["name"],
                    tested_at=datetime.now(timezone.utc).isoformat(timespec="seconds"), passed=all(checks.values()), checks=checks,
                    results={"comparison": result, "manipulations": changes, "quotes_found": found, "sent_to_a_person": float(np.mean([g.needs_person for g in grades]))})
    records.mkdir(parents=True, exist_ok=True)
    (records / f"{record.grader}.json").write_text(record.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--provider", choices=["openai", "anthropic"], required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--count", action="store_true")
    a = parser.parse_args()
    plan = yaml.safe_load((ROOT / "evaluation/protocol.yaml").read_text(encoding="utf-8"))
    rubric = load_rubric(ROOT / plan["grader"]["rubric"])
    essays = load_essays(a.dataset, plan["data"]["graders"], rubric.criteria[0].points, [c.id for c in rubric.criteria])
    runs = plan["grader"]["runs"]
    print(f"{len(essays)} essays on {essays.topic.nunique()} topics: up to {(len(essays) + MANIPULATED * len(MANIPULATIONS)) * runs} calls to {a.model}")
    if a.count:
        return
    provider = OpenAIProvider(a.model) if a.provider == "openai" else AnthropicProvider(a.model, max_tokens=4000)
    record = run(essays, RubricGrader(provider, rubric, runs), plan, ROOT / "evaluation/answers", RECORDS)
    print(record.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
