"""Baseline and the LightGBM salary range model."""

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import normalize
from scipy import sparse

from .location import STATES, place_key, state_of
from .text import normalize_title

QUANTILES = (0.1, 0.5, 0.9)
LEVELS = ["Internship", "Entry level", "Associate", "Mid-Senior level", "Director", "Executive"]
_STATE_CODES = {code: i for i, code in enumerate(sorted(STATES.values()))}


class Baseline:
    """Median salary by title; the overall median for titles not seen in training."""

    def fit(self, titles: pd.Series, salary: np.ndarray) -> "Baseline":
        s = pd.Series(np.asarray(salary), index=titles.map(normalize_title).to_numpy())
        self.by_title = s.groupby(level=0).median()
        self.overall = float(np.median(salary))
        return self

    def known(self, titles: pd.Series) -> np.ndarray:
        return titles.map(normalize_title).isin(self.by_title.index).to_numpy()

    def predict(self, titles: pd.Series) -> np.ndarray:
        return titles.map(normalize_title).map(self.by_title).fillna(self.overall).to_numpy()


class Features:
    """Text to numbers. A ridge model reads the full vocabulary; its out-of-fold
    prediction, plus compressed text, state and level, go to LightGBM."""

    def __init__(self, seed: int = 42, title_dims: int = 48, desc_dims: int = 96):
        self.seed = seed
        self.title_words = TfidfVectorizer(ngram_range=(1, 2), min_df=3, sublinear_tf=True, token_pattern=r"[a-z]+", lowercase=True)
        self.title_chars = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=5, max_features=40_000, sublinear_tf=True)
        self.desc_words = TfidfVectorizer(ngram_range=(1, 2), min_df=10, max_df=0.6, max_features=80_000, sublinear_tf=True, token_pattern=r"[a-z]{2,}", dtype=np.float32)
        self.places = CountVectorizer(analyzer=_place_tokens, min_df=5, binary=True)
        self.title_svd = TruncatedSVD(title_dims, random_state=seed)
        self.desc_svd = TruncatedSVD(desc_dims, random_state=seed)

    def _sparse(self, df: pd.DataFrame, fit: bool):
        run = (lambda v, x: v.fit_transform(x)) if fit else (lambda v, x: v.transform(x))
        titles = run(self.title_words, df["title"])
        desc = run(self.desc_words, df["description"])
        parts = [titles, run(self.title_chars, df["title"]), desc,
                 0.5 * run(self.places, df["location"].fillna("")), _level_onehot(df["level"])]
        return titles, desc, sparse.hstack(parts, format="csr", dtype=np.float32)

    def _dense(self, df, titles, desc, ridge_pred, fit: bool) -> np.ndarray:
        t = self.title_svd.fit_transform(titles) if fit else self.title_svd.transform(titles)
        d = self.desc_svd.fit_transform(desc) if fit else self.desc_svd.transform(desc)
        level = df["level"].map({v: i for i, v in enumerate(LEVELS)}).astype(float).to_numpy()
        state = df["location"].map(lambda x: _STATE_CODES.get(state_of(x), np.nan)).astype(float).to_numpy()
        words = np.log1p(df["description"].str.count(" ").to_numpy())
        return np.column_stack([ridge_pred, level, state, words, normalize(t), normalize(d)])

    def fit_transform(self, df: pd.DataFrame, y: np.ndarray, groups: np.ndarray) -> np.ndarray:
        titles, desc, x = self._sparse(df, fit=True)
        oof = np.empty(len(df))
        for fit_idx, out_idx in GroupKFold(5).split(x, y, groups):
            oof[out_idx] = self._ridge().fit(x[fit_idx], y[fit_idx]).predict(x[out_idx])
        self.ridge = self._ridge().fit(x, y)
        return self._dense(df, titles, desc, oof, fit=True)

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        titles, desc, x = self._sparse(df, fit=False)
        return self._dense(df, titles, desc, self.ridge.predict(x), fit=False)

    @staticmethod
    def _ridge() -> Ridge:
        return Ridge(alpha=2.0, solver="sparse_cg", tol=1e-3)


STATE_COLUMN = 2


def _place_tokens(location: str) -> list[str]:
    return [t for t in (f"state={state_of(location)}", f"place={place_key(location)}") if not t.endswith("=")]


def _level_onehot(level: pd.Series):
    return sparse.csr_matrix(np.column_stack([level.eq(v).to_numpy() for v in LEVELS]).astype(np.float32))


def fit_quantile(x, y, x_tune, y_tune, quantile: float, params: dict, threads: int = 4) -> lgb.Booster:
    settings = {"objective": "quantile", "alpha": quantile, "metric": "quantile", "learning_rate": 0.04,
                "feature_fraction": 0.4, "bagging_fraction": 0.8, "bagging_freq": 1, "seed": 42,
                "num_threads": threads, "verbose": -1, "deterministic": True, "force_row_wise": True, **params}
    data = lgb.Dataset(x, y, categorical_feature=[STATE_COLUMN])
    tune = lgb.Dataset(x_tune, y_tune, reference=data)
    return lgb.train(settings, data, 1500, valid_sets=[tune], callbacks=[lgb.early_stopping(60, verbose=False)])


class SalaryModel:
    """Predicts the 10th, 50th and 90th percentile of advertised yearly pay in USD."""

    def __init__(self, features: Features, boosters: list[lgb.Booster]):
        self.features, self.boosters, self.margin = features, boosters, 0.0

    def predict_log(self, x: np.ndarray) -> np.ndarray:
        raw = np.sort(np.column_stack([b.predict(x) for b in self.boosters]), axis=1)
        lo = np.minimum(raw[:, 0] - self.margin, raw[:, 1])
        hi = np.maximum(raw[:, 2] + self.margin, raw[:, 1])
        return np.column_stack([lo, raw[:, 1], hi])

    def calibrate(self, x: np.ndarray, y: np.ndarray, target: float = 0.8) -> None:
        """Conformal step: widen or narrow the range so it covers `target` of unseen posts."""
        self.margin = 0.0
        p = self.predict_log(x)
        miss = np.maximum(p[:, 0] - y, y - p[:, 2])
        rank = min(1.0, np.ceil((len(y) + 1) * target) / len(y))
        self.margin = float(np.quantile(miss, rank, method="higher"))

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """Columns needed: title, description (both through strip_pay), location, level."""
        return np.exp(self.predict_log(self.features.transform(df)))
