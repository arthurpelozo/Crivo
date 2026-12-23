"""How often does the comparison give the right answer? Simulated graders of known quality, judged by the same code as the real ones.

Each essay has a true quality per competence. A person sees it through noise. The noise is set so that two simulated people agree
as much as the two graders published for this set (Silveira et al., 2024). Grades follow the distribution of Essay-BR.
"""
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.optimize import brentq
from scipy.stats import norm, rankdata

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from run_baselines import CRITERIA, SCALE, load_corpus  # noqa: E402

from crivo.comparison import Protocol, _kappa, compare  # noqa: E402

PUBLISHED = {"c1": 0.57, "c2": 0.54, "c3": 0.59, "c4": 0.45, "c5": 0.64}
ESSAYS, TOPICS, REPEATS, SEED = 385, 38, 600, 11


def main(path: Path):
    protocol = Protocol(**yaml.safe_load((ROOT / "evaluation/protocol.yaml").read_text())["comparison"])
    data, _ = load_corpus(path)
    human = data[CRITERIA].to_numpy()
    z = norm.ppf(np.apply_along_axis(rankdata, 0, human) / (len(human) + 1))
    between = np.linalg.cholesky(np.corrcoef(z.T))                                       # competences move together
    cuts = [norm.ppf(np.cumsum([(human[:, j] == s).mean() for s in SCALE])[:-1]) for j in range(5)]
    rng = np.random.default_rng(SEED)

    def grades(quality, share, rng):
        """share: how much of the variance of a grade is the true quality of the essay."""
        seen = np.sqrt(share) * quality + np.sqrt(1 - share) * rng.standard_normal(quality.shape)
        return np.stack([np.searchsorted(cuts[j], seen[:, j]) for j in range(5)], 1)

    big = rng.standard_normal((200_000, 5)) @ between.T
    def expected_kappa(j, s1, s2):
        r = np.random.default_rng(5)
        x, y = (np.searchsorted(cuts[j], np.sqrt(s) * big[:, j] + np.sqrt(1 - s) * r.standard_normal(len(big))) for s in (s1, s2))
        table = np.zeros((6, 6)); np.add.at(table, (x, y), 1)
        return _kappa(table.reshape(1, 36), 6)[0]
    person = np.array([brentq(lambda s: expected_kappa(j, s, s) - PUBLISHED[c], 0.05, 0.99, xtol=1e-3) for j, c in enumerate(CRITERIA)])

    def scenario(gap):
        """A grader whose agreement with people is `gap` away from the agreement between people."""
        share = np.array([brentq(lambda s: expected_kappa(j, s, person[j]) - PUBLISHED[c] - gap, 0.01, 0.9999, xtol=1e-3) for j, c in enumerate(CRITERIA)])
        passed, every, third = np.zeros(5), 0, 0
        for _ in range(REPEATS):
            topic = rng.integers(0, TOPICS, ESSAYS)
            quality = (np.sqrt(0.1) * rng.standard_normal((TOPICS, 5))[topic] + np.sqrt(0.9) * rng.standard_normal((ESSAYS, 5))) @ between.T
            a, b, g = (np.array(SCALE)[grades(quality, s, rng)] for s in (person, person, share))
            r = compare(a, b, g, topic, SCALE, protocol, CRITERIA)
            passed += [r["criteria"][c]["passes"] for c in CRITERIA]
            every += all(r["criteria"][c]["passes"] for c in CRITERIA); third += r["comparable"]
        return {"kappa_gap": gap, "passes_by_competence": dict(zip(CRITERIA, (passed / REPEATS).round(3).tolist())),
                "passes_all_competences": every / REPEATS, "called_comparable": third / REPEATS}
    out = {"essays": ESSAYS, "topics": TOPICS, "repeats": REPEATS, "margin": protocol.kappa_margin, "scenarios": [scenario(g) for g in (0.05, 0.0, -0.05, -0.10, -0.15)]}
    (ROOT / "evaluation/results/simulation.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
