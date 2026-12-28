import re

import pytest

from lucid_ml.text import normalize_title, strip_pay


@pytest.mark.parametrize("text", [
    "base salary range is 204,000 USD - 310,500 USD.",
    "Pay: up to 19.64/hr.Schedule – Full Time",
    "The base salary for this role is between $65K -90K dependent on experience",
    "Salary: $24-40+ per hour (Tier III)",
    "between $90,000 - $115,00, may vary",
    "Compensation 95k to 110K annually",
    "Rate 45/hour W2, or 1.2M total",
    "Salary $65-70 year",
    "Senior Dev ($50k base + commission)",
])
def test_no_pay_survives(text):
    for level in (True, False):
        out = strip_pay(text, keep_level=level)
        assert not re.search(r"[\d$]", out)
        assert not re.search(r"usd|per hour|/hr|hourly|annually|yrsexp|level[a-e]", out, re.I)


def test_same_text_for_different_pay():
    a = "Nurse in Austin. Pay: $30.50 - $42/hr. 401(k). 3+ years required."
    b = "Nurse in Austin. Pay: $90,000 per year. 401(k). 3+ years required."
    assert strip_pay(a).replace("- ", "") == strip_pay(b).replace("- ", "")


def test_keeps_experience_and_retirement_plan():
    out = strip_pay("Needs 5+ years of sales, 3-5 yrs preferred. 401k and 403(b) match")
    assert "yrsexpf" in out and "yrsexpd" in out and out.count("retirementplan") == 2


def test_level_only_in_titles():
    assert strip_pay("Engineer 2", keep_level=True) == "Engineer levelb"
    assert strip_pay("Engineer 2") == "Engineer"


def test_missing_text_and_title_key():
    assert strip_pay(None) == "" and strip_pay(float("nan")) == ""
    assert normalize_title("Senior  ACCOUNTANT - $80k") == "senior accountant"
