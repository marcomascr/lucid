"""Step 2. Train, choose settings on the tune half of validation, calibrate the
range on the other half. This script never reads the test rows."""

import json
import time
from concurrent.futures import ThreadPoolExecutor

import joblib
import numpy as np
import pandas as pd

from .metrics import summary
from .model import QUANTILES, Baseline, Features, SalaryModel, fit_quantile
from .prepare import REPORTS, ROOT, TABLE

MODEL = ROOT / "data/processed/model.joblib"
CANDIDATES = [
    {"num_leaves": 15, "min_data_in_leaf": 40},
    {"num_leaves": 31, "min_data_in_leaf": 40},
    {"num_leaves": 63, "min_data_in_leaf": 80},
]


def pinball(y, p, q):
    return float(np.mean(np.maximum(q * (y - p), (q - 1) * (y - p))))


def main() -> None:
    start = time.time()
    df = pd.read_pickle(TABLE)
    df = df[df["set"] != "test"]
    part = {name: rows.reset_index(drop=True) for name, rows in df.groupby("set")}
    train, tune, cal = part["train"], part["tune"], part["calibrate"]
    logs = {k: np.log(v["salary"].to_numpy()) for k, v in part.items()}

    features = Features()
    x = features.fit_transform(train, logs["train"], train["group"].to_numpy())
    x_tune, x_cal = features.transform(tune), features.transform(cal)
    print(f"features {x.shape} {time.time() - start:.0f}s", flush=True)

    jobs = [(c, q) for c in CANDIDATES for q in QUANTILES]
    with ThreadPoolExecutor(4) as pool:
        fitted = list(pool.map(lambda j: fit_quantile(x, logs["train"], x_tune, logs["tune"], j[1], j[0], threads=2), jobs))
    boosters, chosen = [], []
    for q in QUANTILES:
        scored = [(pinball(logs["tune"], b.predict(x_tune), q), i) for i, (b, (_, jq)) in enumerate(zip(fitted, jobs)) if jq == q]
        loss, best = min(scored)
        boosters.append(fitted[best])
        chosen.append({"quantile": q, **jobs[best][0], "trees": fitted[best].best_iteration, "tune_loss": loss,
                       "all_losses": [s for s, _ in scored]})
    model = SalaryModel(features, boosters)
    before = summary(cal["salary"].to_numpy(), np.exp(model.predict_log(x_cal)))
    model.calibrate(x_cal, logs["calibrate"])
    baseline = Baseline().fit(train["title"], train["salary"].to_numpy())

    val = pd.concat([tune, cal], ignore_index=True)
    y = val["salary"].to_numpy()

    def report(frame: pd.DataFrame, mask=slice(None)) -> dict:
        return summary(y[mask], model.predict(frame)[mask])

    pay = val["had_pay_in_text"].to_numpy()
    base = np.abs(baseline.predict(val["title"]) - y)
    result = {
        "note": "Validation only. Settings were chosen on these rows, so expect slightly worse results on the test set.",
        "chosen": chosen, "calibration_margin_log": model.margin,
        "range_before_calibration": before["inside_range"],
        "baseline_median_abs_error": float(np.median(base)),
        "ridge_only_median_abs_error": float(np.median(np.abs(np.exp(np.concatenate([x_tune[:, 0], x_cal[:, 0]])) - y))),
        "model": report(val),
        "posts_that_had_pay_in_text": {**report(val, pay), "baseline_error": float(np.median(base[pay]))},
        "posts_without_pay_in_text": {**report(val, ~pay), "baseline_error": float(np.median(base[~pay]))},
        "experience_level_hidden": report(val.assign(level=None)),
        "location_hidden": report(val.assign(location="")),
        "description_hidden": report(val.assign(description="")),
    }
    joblib.dump({"model": model, "baseline": baseline}, MODEL, compress=3)
    (REPORTS / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    print(f"model file {MODEL.stat().st_size / 1e6:.0f} MB, {time.time() - start:.0f}s")


if __name__ == "__main__":
    main()
