"""Turn raw postings into a training table. Every rule is counted in the report."""

import pandas as pd

from .text import strip_pay

HOURS_PER_YEAR = 2080  # 40 hours x 52 weeks
PERIODS_PER_YEAR = {"HOURLY": HOURS_PER_YEAR, "WEEKLY": 52, "BIWEEKLY": 26, "MONTHLY": 12, "YEARLY": 1}
MIN_YEARLY = 7.25 * HOURS_PER_YEAR  # US federal minimum wage, full time: $15,080
MAX_YEARLY = 1_000_000
MAX_RANGE_RATIO = 3  # a wider range says too little about the pay

COLUMNS = ["job_id", "company_name", "title", "description", "location", "min_salary", "med_salary",
           "max_salary", "pay_period", "currency", "formatted_experience_level", "listed_time"]


def yearly_pay(df: pd.DataFrame) -> pd.Series:
    """Midpoint of the posted range (or the posted median) as a yearly amount."""
    mid = ((df["min_salary"] + df["max_salary"]) / 2).fillna(df["med_salary"])
    return mid * df["pay_period"].map(PERIODS_PER_YEAR)


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[tuple[str, int, int]]]:
    """Return (clean rows, [(rule, rows removed, rows left), ...])."""
    log: list[tuple[str, int, int]] = [("Raw rows", 0, len(raw))]

    def keep(df: pd.DataFrame, mask: pd.Series, rule: str) -> pd.DataFrame:
        out = df[mask]
        log.append((rule, len(df) - len(out), len(out)))
        return out

    df = raw.copy()
    df = keep(df, df[["min_salary", "med_salary", "max_salary"]].notna().any(axis=1), "No salary")
    df = keep(df, df["currency"].eq("USD"), "Currency is not USD")
    df = df.assign(salary=yearly_pay(df))
    df = keep(df, df["salary"].notna(), "Unknown pay period or half a range")
    has_text = df["title"].fillna("").str.strip().ne("") & df["description"].fillna("").str.strip().ne("")
    df = keep(df, has_text, "No title or no description")
    df = keep(df, df["salary"].ge(MIN_YEARLY), f"Below ${MIN_YEARLY:,.0f} a year (usually a wrong pay period)")
    df = keep(df, df["salary"].le(MAX_YEARLY), f"Above ${MAX_YEARLY:,.0f} a year (usually a wrong pay period)")
    too_wide = df["max_salary"] > MAX_RANGE_RATIO * df["min_salary"]
    df = keep(df, ~too_wide, f"Range maximum over {MAX_RANGE_RATIO}x its minimum")

    key = pd.DataFrame({c: df[c].fillna("").str.lower().str.split().str.join(" ")
                        for c in ("title", "description", "location")})
    newest_first = df["listed_time"].sort_values(ascending=False, kind="stable").index
    duplicate = key.loc[newest_first].duplicated().reindex(df.index)
    df = keep(df, ~duplicate, "Duplicate title, description and location (newest kept)")

    df = df.assign(
        had_pay_in_text=df["description"].str.contains(r"\$\s?\d|\d\s?usd\b", case=False, regex=True),
        title_raw=df["title"],
        title=df["title"].map(lambda t: strip_pay(t, keep_level=True)),
        description=df["description"].map(strip_pay),
        level=df["formatted_experience_level"],
    )
    cols = ["job_id", "company_name", "title_raw", "title", "description", "location", "level",
            "salary", "had_pay_in_text"]
    return df[cols].reset_index(drop=True), log
