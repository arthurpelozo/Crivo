"""Is a grader comparable to a person? Compares its agreement with two people to the agreement between those two people.

The question is asked as a non-inferiority test (evaluation/protocol.yaml). For each criterion,

    difference = mean(kappa(grader, A), kappa(grader, B)) - kappa(A, B)

A third person as careful as A and B would give a difference of about zero. The grader passes a criterion when the lower
end of the interval for the difference stays above -margin, and passes the test only when every criterion passes.
"""
import numpy as np
from pydantic import BaseModel, ConfigDict


class Protocol(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    kappa_margin: float            # how much worse than a second person is still called comparable
    discrepancy_margin: float      # the same for the share of essays that would go to a third grader
    confidence: float              # one-sided
    draws: int
    seed: int
    criterion_gap: int             # points between two graders, above which the exam calls a third one
    total_gap: int
    minimum_essays: int
    minimum_topics: int


def _tables(x, y, topic, n_topics, k):
    """One k by k table of counts per topic."""
    out = np.zeros((n_topics, k, k))
    np.add.at(out, (topic, x, y), 1)
    return out.reshape(n_topics, k * k)


def _kappa(tables, k):
    """Quadratic weighted kappa for a stack of flattened tables."""
    t = tables.reshape(-1, k, k)
    weight = (np.subtract.outer(np.arange(k), np.arange(k)) / (k - 1)) ** 2
    row, column, n = t.sum(2), t.sum(1), t.sum((1, 2))
    expected = np.einsum("bi,ij,bj->b", row, weight, column) / n
    if (expected == 0).any():
        raise ValueError("kappa is undefined: both graders gave one and the same level to every text")
    return 1 - np.einsum("bij,ij->b", t, weight) / expected


def _levels(points, scale):
    index = {p: i for i, p in enumerate(scale)}
    return np.vectorize(index.__getitem__, otypes=[int])(points)


def compare(a, b, grader, topics, scale, protocol: Protocol, names) -> dict:
    """a, b, grader: arrays of points, essays in rows and criteria in columns. topics: one label per essay."""
    a, b, grader, topics = map(np.asarray, (a, b, grader, topics))
    if not (a.shape == b.shape == grader.shape == (len(topics), len(names))):
        raise ValueError(f"shapes do not match: {a.shape}, {b.shape}, {grader.shape}, {len(topics)} topics, {len(names)} criteria")
    labels, topic = np.unique(topics, return_inverse=True)
    if len(topics) < protocol.minimum_essays or len(labels) < protocol.minimum_topics:
        raise ValueError(f"the protocol needs {protocol.minimum_essays} essays on {protocol.minimum_topics} topics, got {len(topics)} on {len(labels)}")
    rng = np.random.default_rng(protocol.seed)
    k, m = len(scale), len(labels)
    times = rng.multinomial(m, np.full(m, 1 / m), size=protocol.draws).astype(float)   # whole topics are drawn again, with replacement
    A, B, G = (_levels(v, scale) for v in (a, b, grader))
    alpha, criteria = 100 * (1 - protocol.confidence), {}
    for j, name in enumerate(names):
        pairs = [_tables(x[:, j], y[:, j], topic, m, k) for x, y in ((G, A), (G, B), (A, B))]
        ga, gb, ab = (_kappa(p.sum(0), k)[0] for p in pairs)
        dga, dgb, dab = (_kappa(times @ p, k) for p in pairs)
        low = float(np.percentile((dga + dgb) / 2 - dab, alpha))
        criteria[name] = {"people": float(ab), "grader_with_people": float((ga + gb) / 2), "difference": float((ga + gb) / 2 - ab),
                          "lower_bound": low, "passes": low > -protocol.kappa_margin}

    def third_grader(x, y):
        return ((np.abs(x - y) > protocol.criterion_gap).any(1) | (np.abs(x.sum(1) - y.sum(1)) > protocol.total_gap)).astype(float)
    people, machine = third_grader(a, b), (third_grader(grader, a) + third_grader(grader, b)) / 2
    size, extra = np.bincount(topic, minlength=m), np.bincount(topic, machine - people, minlength=m)
    high = float(np.percentile((times @ extra) / (times @ size), 100 - alpha))
    discrepancy = {"people": float(people.mean()), "grader_with_people": float(machine.mean()), "difference": float((machine - people).mean()),
                   "upper_bound": high, "passes": high < protocol.discrepancy_margin}
    return {"essays": len(topics), "topics": m, "criteria": criteria, "third_grader_needed": discrepancy,
            "comparable": bool(discrepancy["passes"] and all(c["passes"] for c in criteria.values()))}
