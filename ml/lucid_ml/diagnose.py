"""Validation-only checks for hidden leaks and weak spots. Never reads test rows."""

import json

import joblib
import numpy as np
import pandas as pd

from .metrics import summary
from .prepare import REPORTS, TABLE
from .train import MODEL


def company_seen(rows: pd.DataFrame, train: pd.DataFrame) -> np.ndarray:
    key = lambda s: s.fillna("").str.lower().str.strip()
    return (key(rows["company_name"]).isin(set(key(train["company_name"])) - {""})).to_numpy()


def main() -> None:
    df = pd.read_pickle(TABLE)
    df = df[df["set"] != "test"]
    train, val = df[df["set"] == "train"], df[df["set"].isin(["tune", "calibrate"])].reset_index(drop=True)
    saved = joblib.load(MODEL)
    model, baseline = saved["model"], saved["baseline"]
    y, pred = val["salary"].to_numpy(), model.predict(val)
    base = np.abs(baseline.predict(val["title"]) - y)
    seen, known = company_seen(val, train), baseline.known(val["title"])
    pay = val["had_pay_in_text"].to_numpy()
    out = {}
    for name, mask in {"company seen in training": seen, "company new": ~seen, "title known to baseline": known,
                       "title new to baseline": ~known, "company new, no pay in text": ~seen & ~pay,
                       "company new, had pay in text": ~seen & pay}.items():
        out[name] = {**summary(y[mask], pred[mask]), "baseline_error": float(np.median(base[mask])),
                     "baseline_pct_error": float(np.median(base[mask] / y[mask]))}
    (REPORTS / "validation_checks.json").write_text(json.dumps(out, indent=2) + "\n")
    print(pd.DataFrame(out).T.round(3).to_string())
    x, _ = None, None
    weights = saved["model"].features
    names = np.concatenate([weights.title_words.get_feature_names_out(), weights.title_chars.get_feature_names_out(),
                            weights.desc_words.get_feature_names_out()])
    a, b = len(weights.title_words.vocabulary_) + len(weights.title_chars.vocabulary_), len(names)
    coef = weights.ridge.coef_[a:b]
    order = np.argsort(coef)
    print("lowest description terms:", list(names[a:b][order[:40]]))
    print("highest description terms:", list(names[a:b][order[-40:]]))


if __name__ == "__main__":
    main()
