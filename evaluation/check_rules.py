"""Do the offline checks see what human graders see? Uses only the held-out topics, which played no part in writing the rules.

1. Precision: 150 flagged passages drawn at random and read one by one (rule_review.csv). This is a first reading: no teacher has reviewed it.
   Two rules were widened after that reading. Every passage they added on these topics was read too.
2. Relation with human grades: mistakes in formal writing against competence 1, elements of the proposal against competence 5,
   each also with the number of words held fixed (partial rank correlation). Intervals resample whole topics.

Usage: python evaluation/check_rules.py path/to/essay-br
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from statsmodels.stats.proportion import proportion_confint

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from run_baselines import CONFIG, load_corpus  # noqa: E402

from crivo.mistakes import find_mistakes  # noqa: E402
from crivo.structure import describe  # noqa: E402


def partial_rank(x, y, z) -> float:
    """Spearman correlation of x and y with z held fixed."""
    a, b, c = (rankdata(v) for v in (x, y, z))
    residual = lambda u: u - np.polyval(np.polyfit(c, u, 1), c)
    return float(np.corrcoef(residual(a), residual(b))[0, 1])


def by_topic(statistic, frame, columns, draws, rng):
    members = [np.flatnonzero(frame.prompt == t) for t in frame.prompt.unique()]
    values = frame[columns].to_numpy(float)
    out = [statistic(*values[np.concatenate([members[i] for i in rng.integers(0, len(members), len(members))])].T) for _ in range(draws)]
    return [float(v) for v in np.percentile(out, [2.5, 97.5])]


def main(path: Path):
    review = pd.read_csv(ROOT / "evaluation/rule_review.csv")
    sample, added = (review[review.batch == b] for b in ("random sample", "every hit added by widening two rules"))
    right, n = int(sample.correct.sum()), len(sample)
    data, _ = load_corpus(path)
    rng = np.random.default_rng(CONFIG["seed"])
    topics = rng.permutation(np.unique(data.prompt))
    test = data[data.prompt.isin(topics[: round(len(topics) * CONFIG["test_share_of_topics"])])].reset_index(drop=True)
    shape = [describe(t) for t in test.text]
    found = [find_mistakes(t) for t in test.text]
    test = test.assign(words=[s.words for s in shape], elements=[s.proposal_elements for s in shape],
                       mistakes=[100 * sum(m.criterion == "c1" for m in f) / s.words for f, s in zip(found, shape)])
    plain = lambda x, y: float(np.corrcoef(rankdata(x), rankdata(y))[0, 1])
    result = {"essays": len(test), "topics": int(test.prompt.nunique()),
              "precision": {"read": n, "correct": right, "share": right / n, "wilson_95ci": list(proportion_confint(right, n, method="wilson")),
                            "reviewed_by_a_teacher": False, "added_by_widening_two_rules": {"read": len(added), "correct": int(added.correct.sum())}},
              "essays_with_a_mistake": float(np.mean([bool(f) for f in found])), "relation_with_human_grades": {}}
    for name, x, y in [("mistakes per 100 words, with competence 1", "mistakes", "c1"), ("elements of the proposal, with competence 5", "elements", "c5")]:
        result["relation_with_human_grades"][name] = {
            "spearman": plain(test[x], test[y]), "spearman_95ci": by_topic(plain, test, [x, y], 2000, np.random.default_rng(CONFIG["seed"])),
            "holding_length": partial_rank(test[x], test[y], test.words), "holding_length_95ci": by_topic(partial_rank, test, [x, y, "words"], 2000, np.random.default_rng(CONFIG["seed"]))}
    result["mean_c5_by_elements_found"] = {int(k): [round(float(v.c5.mean()), 1), len(v)] for k, v in test.groupby("elements")}
    (ROOT / "evaluation/results").mkdir(exist_ok=True)
    (ROOT / "evaluation/results/rules.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
