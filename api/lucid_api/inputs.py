"""Decide what the model may be asked. No guessing: unknown stays unknown."""

import re

from lucid_ml.location import METROS, place_key, state_of

_LEVELS = [  # agreement with the dataset's own labels on training titles: 89%, 58%, 60%, 79%
    ("Internship", r"\bintern(?:ship)?s?\b"),
    ("Entry level", r"\bentry[- ]level\b|\bjunior\b|\bjr\b|\btrainee\b"),
    ("Executive", r"\bchief\b|\bvice president\b|\b[se]?vp\b|\bc[efot]o\b"),
    ("Director", r"\bdirector\b"),
]
_NO_PLACE = re.compile(
    r"\b(?:remote|hybrid|on-?site|anywhere|work from home|wfh|nationwide|"
    r"united states(?: of america)?|usa|us|u\.s\.a?\.?)(?!\w)", re.I)


_SMALL_WORDS = re.compile(r"\b(?:in|the|within|from)\b")  # lower case only: "IN" is Indiana


def clean_location(location: str | None) -> str:
    """'Remote in Ohio' -> 'Ohio'. '' when no place is named."""
    rest = _SMALL_WORDS.sub(" ", _NO_PLACE.sub(" ", location or ""))
    rest = " ".join(rest.split()).strip(" ,-–|/()")
    return rest if re.search(r"\w", rest) else ""


def level_from_title(title: str) -> str | None:
    return next((level for level, rx in _LEVELS if re.search(rx, title, re.I)), None)


def us_cities(place_features) -> set[str]:
    """City names the model has seen, e.g. 'place=austin tx' -> 'austin'."""
    return {m.group(1) for f in place_features if (m := re.fullmatch(r"place=(.+) [a-z]{2}", f))}


def location_kind(place: str, cities: set[str]) -> str:
    """For a cleaned location: 'us', 'unknown' (none given) or 'outside' (we cannot tie it to the US)."""
    if not place:
        return "unknown"
    if state_of(place) or place_key(place) in cities or any(m in place.lower() for m in METROS):
        return "us"
    return "outside"
