"""Agreement between a grader and people, on a fixed scale of points."""
import numpy as np


def _levels(values, scale):
    index = {p: i for i, p in enumerate(scale)}
    return np.array([index[v] for v in values])      # KeyError if a grade is off the scale


def qwk(human, grader, scale) -> float:
    """Quadratic weighted kappa (Cohen, 1968): 1 is perfect agreement, 0 is what the two sets of marginals give by chance."""
    h, g, k = _levels(human, scale), _levels(grader, scale), len(scale)
    if len(h) != len(g) or len(h) == 0:
        raise ValueError("human and grader need the same, non-zero length")
    observed = np.zeros((k, k))
    np.add.at(observed, (h, g), 1)
    expected = np.outer(np.bincount(h, minlength=k), np.bincount(g, minlength=k)) / len(h)
    weight = (np.subtract.outer(np.arange(k), np.arange(k)) / (k - 1)) ** 2
    denominator = (weight * expected).sum()
    if denominator == 0:
        raise ValueError("kappa is undefined: both graders gave one and the same level to every text")
    return float(1 - (weight * observed).sum() / denominator)


def agreement(human, grader, scale) -> dict:
    h, g = np.asarray(human), np.asarray(grader)
    gap = np.abs(_levels(h, scale) - _levels(g, scale))
    return {"n": int(len(h)), "qwk": qwk(h, g, scale), "exact": float((gap == 0).mean()), "adjacent": float((gap <= 1).mean()),
            "mae_points": float(np.abs(h - g).mean()), "bias_points": float((g - h).mean())}


def cluster_bootstrap(human, grader, groups, scale, draws: int, rng: np.random.Generator) -> tuple[float, float]:
    """95% interval for the QWK, resampling whole groups (essay topics), since essays on one topic are not independent."""
    human, grader, groups = map(np.asarray, (human, grader, groups))
    members = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    stats = []
    for _ in range(draws):
        rows = np.concatenate([members[i] for i in rng.integers(0, len(members), len(members))])
        stats.append(qwk(human[rows], grader[rows], scale))
    low, high = np.percentile(stats, [2.5, 97.5])
    return float(low), float(high)
