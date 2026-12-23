"""crivo tutor: open the tutor in the browser. crivo grade: grade one text file. crivo evaluate: compare a grader's points with human points."""
import argparse
import json
from pathlib import Path

import pandas as pd

from .grading import RubricGrader
from .metrics import agreement
from .providers import AnthropicProvider, OpenAIProvider
from .rubric import load_rubric


def main(argv=None):
    parser = argparse.ArgumentParser(prog="crivo", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    t = sub.add_parser("tutor", help="open the tutor on this computer")
    t.add_argument("--port", type=int, default=8765)
    t.add_argument("--journal", type=Path, default=Path.home() / ".crivo/journal.db", help="file with the student's drafts")
    g = sub.add_parser("grade", help="grade one text")
    g.add_argument("text", type=Path)
    g.add_argument("--task", type=Path, required=True, help="file with the task given to the student")
    g.add_argument("--rubric", type=Path, required=True)
    g.add_argument("--provider", choices=["openai", "anthropic"], required=True)
    g.add_argument("--model", required=True)
    g.add_argument("--runs", type=int, required=True, help="odd number of independent gradings")
    g.add_argument("--max-tokens", type=int, default=4000, help="anthropic only")
    e = sub.add_parser("evaluate", help="CSV with columns criterion, human, grader")
    e.add_argument("csv", type=Path)
    e.add_argument("--rubric", type=Path, required=True)
    a = parser.parse_args(argv)
    if a.command == "tutor":
        from .app import run
        return run(a.port, a.journal)
    rubric = load_rubric(a.rubric)
    if a.command == "grade":
        provider = OpenAIProvider(a.model) if a.provider == "openai" else AnthropicProvider(a.model, a.max_tokens)
        grade = RubricGrader(provider, rubric, a.runs).grade(a.task.read_text("utf-8"), a.text.read_text("utf-8"))
        print(json.dumps({**grade.model_dump(), "total": grade.total, "needs_person": grade.needs_person}, ensure_ascii=False, indent=2))
    else:
        table = pd.read_csv(a.csv)
        report = {c.id: agreement(rows.human, rows.grader, c.points) for c in rubric.criteria
                  for rows in [table[table.criterion == c.id]]}
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
