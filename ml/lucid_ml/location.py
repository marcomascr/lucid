"""Read a US state from free-text locations. Unknown stays unknown."""

import re

STATES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA", "colorado": "CO",
    "connecticut": "CT", "delaware": "DE", "district of columbia": "DC", "florida": "FL", "georgia": "GA",
    "hawaii": "HI", "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS",
    "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD", "massachusetts": "MA", "michigan": "MI",
    "minnesota": "MN", "mississippi": "MS", "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV",
    "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY", "north carolina": "NC",
    "north dakota": "ND", "ohio": "OH", "oklahoma": "OK", "oregon": "OR", "pennsylvania": "PA",
    "rhode island": "RI", "south carolina": "SC", "south dakota": "SD", "tennessee": "TN", "texas": "TX",
    "utah": "UT", "vermont": "VT", "virginia": "VA", "washington": "WA", "west virginia": "WV",
    "wisconsin": "WI", "wyoming": "WY",
}
CODES = set(STATES.values())
METROS = {
    "new york city": "NY", "los angeles": "CA", "san francisco": "CA", "san diego": "CA", "sacramento": "CA",
    "dallas": "TX", "houston": "TX", "austin": "TX", "san antonio": "TX", "washington dc": "DC",
    "chicago": "IL", "atlanta": "GA", "denver": "CO", "portland, oregon": "OR", "orlando": "FL", "miami": "FL",
    "tampa": "FL", "jacksonville": "FL", "minneapolis": "MN", "seattle": "WA", "salt lake": "UT", "boston": "MA",
    "detroit": "MI", "st. louis": "MO", "kansas city": "MO", "phoenix": "AZ", "philadelphia": "PA",
    "pittsburgh": "PA", "cleveland": "OH", "cincinnati": "OH", "columbus, ohio": "OH", "charlotte": "NC",
    "raleigh": "NC", "nashville": "TN", "memphis": "TN", "las vegas": "NV", "indianapolis": "IN",
    "milwaukee": "WI", "baltimore": "MD", "new orleans": "LA", "richmond": "VA", "hartford": "CT",
}


def state_of(location: str | None) -> str:
    """Two-letter state code, or '' when the text does not say."""
    if not isinstance(location, str):
        return ""
    for part in reversed(re.split(r"[,|/()]", location)):
        code = re.match(r"\s*([A-Z]{2})\b(?:\s+\d{5})?\s*$", part)
        if code and code.group(1) in CODES:
            return code.group(1)
        name = re.sub(r"\bstate\b|metropolitan area", "", part.lower()).strip()
        if name in STATES:
            return STATES[name]
    low = location.lower()
    return next((state for metro, state in METROS.items() if metro in low), "")


def place_key(location: str | None) -> str:
    """Letters-only location key, e.g. 'austin tx'. '' when only a country is given."""
    if not isinstance(location, str):
        return ""
    low = re.sub(r"united states(?: of america)?|\busa\b|metropolitan|metroplex|greater|\barea\b", " ", location.lower())
    return " ".join(re.findall(r"[a-z]+", low))
