"""Two baselines without a language model, tested on essay topics they have never seen.

length: ridge regression on the number of words, sentences and paragraphs. It cannot read.
text:   ridge regression on word and character n-grams plus the same counts.

Predictions are cut into the exam's six levels at the quantiles that reproduce the training distribution of grades,
using out-of-fold predictions from the training topics only. The test topics are used once, to report.

Usage: python experiments/run_baselines.py path/to/essay-br
"""
import ast
import json
import platform
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn
import yaml
from scipy import sparse
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

from crivo.audits import MANIPULATIONS
from crivo.metrics import agreement, cluster_bootstrap
from crivo.rubric import load_rubric

ROOT = Path(__file__).resolve().parents[1]
CONFIG = yaml.safe_load((ROOT / "experiments/config.yaml").read_text())
RUBRIC = load_rubric(ROOT / "src/crivo/rubrics/enem.yaml")
CRITERIA = [c.id for c in RUBRIC.criteria]
SCALE = RUBRIC.criteria[0].points
assert all(c.points == SCALE for c in RUBRIC.criteria)


def load_corpus(path: Path) -> tuple[pd.DataFrame, dict]:
    commit = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    if commit != CONFIG["corpus"]["commit"]:
        raise ValueError(f"corpus at commit {commit}, config expects {CONFIG['corpus']['commit']}")
    raw = pd.read_csv(path / CONFIG["corpus"]["file"])
    data = raw.assign(text=raw.essay.map(lambda s: "\n".join(ast.literal_eval(s))))[["prompt", "text", *CRITERIA]]
    blank = data.text.str.strip() == ""
    repeated = data.text.duplicated(keep=False) & ~blank      # an essay that appears twice could sit on both sides of the split
    kept = data[~blank & ~data.text.duplicated(keep="first")].reset_index(drop=True)
    assert set(np.unique(kept[CRITERIA])) <= set(SCALE)
    return kept, {"read": len(raw), "blank_removed": int(blank.sum()), "texts_that_repeat": int(repeated.sum()), "kept": len(kept)}


def counts(texts) -> np.ndarray:
    s = pd.Series(list(texts))
    return np.column_stack([s.str.split().str.len(), s.str.count(r"[.!?]+"), s.str.count("\n") + 1]).astype(float)


class LengthFeatures:
    def fit(self, texts):
        self.scaler = StandardScaler().fit(counts(texts))
        return self

    def transform(self, texts):
        return self.scaler.transform(counts(texts))


class TextFeatures:
    def fit(self, texts):
        w, c = CONFIG["word_ngrams"], CONFIG["char_ngrams"]
        self.word = TfidfVectorizer(ngram_range=tuple(w["range"]), min_df=w["min_df"], max_features=w["max_features"], sublinear_tf=True).fit(texts)
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=tuple(c["range"]), min_df=c["min_df"], max_features=c["max_features"], sublinear_tf=True).fit(texts)
        self.length = LengthFeatures().fit(texts)
        return self

    def transform(self, texts):
        return sparse.hstack([self.word.transform(texts), self.char.transform(texts), sparse.csr_matrix(self.length.transform(texts)) * 0.1]).tocsr()


def to_levels(prediction, cuts):
    return np.asarray(SCALE)[np.searchsorted(cuts, prediction, side="right")]


class Baseline:
    """One ridge regression per competence, sharing features, folds and code across baselines."""

    def __init__(self, features):
        self.features = features

    def fit(self, texts, grades: pd.DataFrame, topics):
        texts = np.asarray(texts, dtype=object)
        folds = list(GroupKFold(CONFIG["folds"]).split(texts, groups=topics))
        parts = [(self.features().fit(texts[tr]), tr, va) for tr, va in folds]
        parts = [(f.transform(texts[tr]), f.transform(texts[va]), tr, va) for f, tr, va in parts]
        self.fitted = self.features().fit(texts)
        full, self.models, self.cuts, self.alpha = self.fitted.transform(texts), {}, {}, {}
        for c in CRITERIA:
            y, oof = grades[c].to_numpy(float), {}
            for alpha in CONFIG["ridge_alphas"]:
                oof[alpha] = np.empty(len(y))
                for x_tr, x_va, tr, va in parts:
                    oof[alpha][va] = Ridge(alpha=alpha).fit(x_tr, y[tr]).predict(x_va)
            best = min(oof, key=lambda a: np.mean((oof[a] - y) ** 2))
            share_below = np.cumsum([np.mean(y == p) for p in SCALE])[:-1]
            self.alpha[c], self.cuts[c] = best, np.quantile(oof[best], share_below)
            self.models[c] = Ridge(alpha=best).fit(full, y)
        return self

    def predict(self, texts) -> pd.DataFrame:
        x = self.fitted.transform(np.asarray(texts, dtype=object))
        return pd.DataFrame({c: to_levels(self.models[c].predict(x), self.cuts[c]) for c in CRITERIA})


def main(path: Path):
    data, flow = load_corpus(path)
    rng = np.random.default_rng(CONFIG["seed"])
    topics = rng.permutation(np.unique(data.prompt))
    held = topics[: round(len(topics) * CONFIG["test_share_of_topics"])]
    test, train = data[data.prompt.isin(held)].reset_index(drop=True), data[~data.prompt.isin(held)].reset_index(drop=True)
    assert not set(test.prompt) & set(train.prompt) and not set(test.text) & set(train.text)

    result = {"config": CONFIG, "corpus": flow, "essays": {"train": len(train), "test": len(test)},
              "topics": {"train": int(train.prompt.nunique()), "test": int(test.prompt.nunique())},
              "software": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__, "scikit-learn": sklearn.__version__},
              "agreement": {}, "ridge_alpha": {}, "manipulations": {}}
    human_total = test[CRITERIA].sum(axis=1)
    words = test.text.str.split().str.len()
    result["length_correlation_spearman"] = {"human": float(spearmanr(words, human_total)[0])}
    for name, features in {"length": LengthFeatures, "text": TextFeatures}.items():
        model = Baseline(features).fit(train.text, train[CRITERIA], train.prompt)
        predicted = model.predict(test.text)
        result["ridge_alpha"][name] = model.alpha
        result["agreement"][name] = {}
        for c in CRITERIA:
            scores = agreement(test[c], predicted[c], SCALE)
            scores["qwk_95ci"] = cluster_bootstrap(test[c], predicted[c], test.prompt, SCALE, CONFIG["bootstrap_draws"], np.random.default_rng(CONFIG["seed"]))
            result["agreement"][name][c] = scores
        total = predicted.sum(axis=1)
        result["length_correlation_spearman"][name] = float(spearmanr(words, total)[0])
        result["manipulations"][name] = {}
        for label, change in MANIPULATIONS.items():
            shifted = model.predict([change(t, rng) for t in test.text]).sum(axis=1) - total
            result["manipulations"][name][label] = {"mean_change_points": float(shifted.mean()), "share_that_gain": float((shifted > 0).mean()), "share_that_lose": float((shifted < 0).mean())}
        print(name, {c: round(v["qwk"], 3) for c, v in result["agreement"][name].items()}, flush=True)
    out = ROOT / "experiments/results/baselines.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
