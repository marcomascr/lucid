import numpy as np
import pandas as pd
import pytest

from lucid_ml.clean import clean, yearly_pay


def post(**kw):
    base = dict(job_id=1, company_name="A", title="Cook", description="Make food", location="Austin, TX",
                min_salary=np.nan, med_salary=np.nan, max_salary=np.nan, pay_period="YEARLY", currency="USD",
                formatted_experience_level=None, listed_time=1)
    return base | kw


@pytest.mark.parametrize("period,low,high,expected", [
    ("HOURLY", 20, 30, 52000), ("WEEKLY", 1000, 1000, 52000), ("BIWEEKLY", 2000, 2000, 52000),
    ("MONTHLY", 4000, 6000, 60000), ("YEARLY", 50000, 70000, 60000)])
def test_yearly_pay(period, low, high, expected):
    assert yearly_pay(pd.DataFrame([post(pay_period=period, min_salary=low, max_salary=high)]))[0] == expected


def test_posted_median_is_used_without_a_range():
    assert yearly_pay(pd.DataFrame([post(med_salary=25, pay_period="HOURLY")]))[0] == 52000


@pytest.mark.parametrize("bad", [
    dict(), dict(med_salary=50000, currency="EUR"), dict(min_salary=50000), dict(med_salary=50000, pay_period=None),
    dict(med_salary=50000, description=" "), dict(med_salary=17), dict(med_salary=50000, pay_period="HOURLY"),
    dict(min_salary=5000, max_salary=600000)])
def test_bad_rows_are_removed(bad):
    out, log = clean(pd.DataFrame([post(**bad)]))
    assert out.empty and log[-1][2] == 0


def test_duplicates_keep_newest_and_other_locations():
    rows = [post(job_id=1, med_salary=40000, listed_time=1),
            post(job_id=2, med_salary=50000, listed_time=2, title="COOK "),
            post(job_id=3, med_salary=60000, location="Reno, NV")]
    out, _ = clean(pd.DataFrame(rows))
    assert sorted(out["job_id"]) == [2, 3]
