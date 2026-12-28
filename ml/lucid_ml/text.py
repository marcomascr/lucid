"""Remove pay from text, so the answer cannot leak into the model input.

The rule is deliberately blunt: every number is removed. The only facts kept are
years of experience and (in titles) a level such as "Engineer 2", both rewritten
as letter-only tokens. The output therefore never contains a digit.
"""

import re

_RETIREMENT = re.compile(r"(?<!\d)4(?:01|03|57)\s*\(?\s*[kb]\b\s*\)?", re.I)
_NUM = r"\d[\d,.]*\s*(?:[km]\b)?"
_MONEY = re.compile(
    rf"(?:\$|\busd\b)\s*{_NUM}(?:\s*\+)?(?:\s*(?:-|–|—|to|and)\s*\$?\s*{_NUM})?", re.I
)
_YEARS = re.compile(
    r"(?<![\d,.$])(\d{1,2})\s*\+?\s*(?:(?:-|–|—|to)\s*\d{1,2}\s*\+?\s*)?(?:years?|yrs?)\b", re.I
)
_LEVEL = re.compile(r"(?<![\w.,$/-])([1-5])(?![\w%]|\s*(?:[-–—/]|to\b|per\b|hr|hour|[.,]\d))", re.I)
_ANY_NUMBER = re.compile(r"\d[\d,.]*(?:\s*[km]\b)?", re.I)
_PAY_UNITS = re.compile(
    r"(?:/|\bper\b|\ban?\b)\s*(?:hr|hour|yr|year|annum|week|wk|month|mo)\b\.?"
    r"|hourly|\bannual(?:ly|ized)?\b|\byearly\b|\bbi-?weekly\b|\busd\b"
    r"|\b(?:five|six|seven)[- ]figures?\b|\$",
    re.I,
)
_SPACE = re.compile(r"\s+")
_MAX_YEARS = 20


def _years_token(match: re.Match) -> str:
    years = int(match.group(1))
    return f" yrsexp{chr(ord('a') + years)} " if years <= _MAX_YEARS else " "


def strip_pay(text: str | None, *, keep_level: bool = False) -> str:
    """Return text with all pay figures, pay units and other numbers removed."""
    if not isinstance(text, str):
        return ""
    text = _RETIREMENT.sub(" retirementplan ", text)
    text = _MONEY.sub(" ", text)
    text = _YEARS.sub(_years_token, text)
    if keep_level:
        text = _LEVEL.sub(lambda m: f" level{'abcde'[int(m.group(1)) - 1]} ", text)
    text = _ANY_NUMBER.sub(" ", text)
    text = _PAY_UNITS.sub(" ", text)
    return _SPACE.sub(" ", text).strip()


def normalize_title(title: str | None) -> str:
    """Title key for the baseline: pay removed, lower case, letters only."""
    return " ".join(re.findall(r"[a-z]+", strip_pay(title, keep_level=True).lower()))
