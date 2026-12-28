"""Step 1. Raw CSV -> cleaned, grouped, split table."""

import json
from pathlib import Path

import pandas as pd

from .categories import category_of
from .clean import COLUMNS, clean
from .split import assign_sets, near_duplicate_groups

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw/postings.csv"
TABLE = ROOT / "data/processed/posts.pkl"
REPORTS = ROOT / "ml/reports"


def main() -> None:
    df, log = clean(pd.read_csv(RAW, usecols=COLUMNS))
    digits = df["title"].str.contains(r"[\d$]") | df["description"].str.contains(r"[\d$]")
    assert not digits.any(), "a number survived pay removal"
    df["group"] = near_duplicate_groups(df)
    df["set"] = assign_sets(df["group"].to_numpy())
    df["category"] = df["title_raw"].map(category_of)
    assert df.groupby("group")["set"].nunique().max() == 1
    sizes = df["group"].value_counts()
    info = {
        "rules": [{"rule": r, "removed": a, "left": b} for r, a, b in log],
        "groups": int(len(sizes)), "posts_in_shared_groups": int(sizes[sizes > 1].sum()),
        "largest_groups": sizes.head(5).tolist(), "sets": df["set"].value_counts().to_dict(),
        "salary_percentiles": df["salary"].quantile([.05, .1, .25, .5, .75, .9, .95]).round().to_dict(),
        "categories": df["category"].value_counts().to_dict(),
        "level_missing": float(df["level"].isna().mean()),
        "had_pay_in_text": float(df["had_pay_in_text"].mean()),
    }
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    df.to_pickle(TABLE)
    (REPORTS / "data.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
