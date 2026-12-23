import numpy as np
import pytest
from sklearn.metrics import cohen_kappa_score

from crivo.metrics import agreement, cluster_bootstrap, qwk

SCALE = [0, 40, 80, 120, 160, 200]


def test_perfect_reversed_and_independent_graders():
    human = SCALE * 20
    assert qwk(human, human, SCALE) == 1
    assert qwk(human, [200 - h for h in human], SCALE) == pytest.approx(-1)
    rng = np.random.default_rng(0)
    a, b = rng.choice(SCALE, 200_000), rng.choice(SCALE, 200_000)
    assert abs(qwk(a, b, SCALE)) < 0.01


def test_matches_scikit_learn():
    rng = np.random.default_rng(1)
    human = rng.choice(SCALE, 500)
    grader = np.clip(human + rng.choice([-40, 0, 40], 500), 0, 200)
    assert qwk(human, grader, SCALE) == pytest.approx(cohen_kappa_score(human, grader, labels=SCALE, weights="quadratic"))


def test_known_agreement_figures():
    scores = agreement([0, 40, 80, 200], [0, 80, 80, 120], SCALE)
    assert (scores["exact"], scores["adjacent"], scores["mae_points"], scores["bias_points"]) == (0.5, 0.75, 30, -10)


def test_a_grade_off_the_scale_is_an_error():
    with pytest.raises(KeyError):
        qwk([0, 40], [0, 50], SCALE)


def test_kappa_is_undefined_without_variation():
    with pytest.raises(ValueError):
        qwk([40, 40], [40, 40], SCALE)


def test_interval_is_wider_when_essays_share_topics():
    rng = np.random.default_rng(2)
    topics = np.repeat(np.arange(12), 40)
    human = rng.choice(SCALE, 480)
    quality = np.repeat(rng.choice([0, 1], 12), 40)                      # the grader reads some topics and guesses others
    grader = np.where(quality == 1, human, rng.choice(SCALE, 480))
    by_topic = cluster_bootstrap(human, grader, topics, SCALE, 400, np.random.default_rng(3))
    by_essay = cluster_bootstrap(human, grader, np.arange(480), SCALE, 400, np.random.default_rng(3))
    assert by_topic[1] - by_topic[0] > by_essay[1] - by_essay[0]
