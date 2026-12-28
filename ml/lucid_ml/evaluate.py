"""Step 3. The one and only use of the test set.

Success was defined before running: the model beats the baseline if the 95%
interval for (baseline error - model error) is above zero.
--rehearse runs the same code on validation rows and writes nothing.
"""

import json
import sys
from datetime import date

import joblib
import numpy as np
import pandas as pd

from .diagnose import company_seen
from .metrics import gain_interval, summary
from .prepare import REPORTS, TABLE
from .train import MODEL

RESULT = REPORTS / "test_results.json"


def evaluate(rows: pd.DataFrame, train: pd.DataFrame, model, baseline) -> dict:
    rows = rows.reset_index(drop=True)
    y, pred, base = rows["salary"].to_numpy(), model.predict(rows), baseline.predict(rows["title"])
    base_err = np.abs(base - y)

    def cut(mask) -> dict:
        return {**summary(y[mask], pred[mask]), "baseline_median_abs_error": float(np.median(base_err[mask])),
                "baseline_median_abs_pct_error": float(np.median(base_err[mask] / y[mask]))}

    everything = np.ones(len(rows), bool)
    gain = gain_interval(y, pred[:, 1], base, rows["group"].to_numpy())
    known, seen, pay = baseline.known(rows["title"]), company_seen(rows, train), rows["had_pay_in_text"].to_numpy()
    return {
        "date": date.today().isoformat(), "train_posts": len(train),
        "overall": cut(everything), "error_reduction_95pct_interval": gain, "beats_baseline": gain[0] > 0,
        "slices": {"title known to baseline": cut(known), "title new to baseline": cut(~known),
                   "company seen in training": cut(seen), "company new": cut(~seen),
                   "pay was in the original text": cut(pay), "no pay in the original text": cut(~pay)},
        "by_category": {c: cut(rows["category"].eq(c).to_numpy()) for c in rows["category"].value_counts().index},
    }


def main() -> None:
    rehearse = "--rehearse" in sys.argv
    if RESULT.exists() and not rehearse:
        sys.exit(f"{RESULT.name} already exists. The test set may be used only once.")
    df = pd.read_pickle(TABLE)
    saved = joblib.load(MODEL)
    rows = df[df["set"].isin(["tune", "calibrate"])] if rehearse else df[df["set"] == "test"]
    result = evaluate(rows, df[df["set"] == "train"], saved["model"], saved["baseline"])
    if not rehearse:
        RESULT.write_text(json.dumps(result, indent=2) + "\n")
    print("REHEARSAL ON VALIDATION" if rehearse else "TEST SET")
    print(json.dumps({k: v for k, v in result.items() if k not in ("slices", "by_category")}, indent=2))
    print(pd.DataFrame({**result["slices"], **result["by_category"]}).T.round(3).to_string())


if __name__ == "__main__":
    main()
