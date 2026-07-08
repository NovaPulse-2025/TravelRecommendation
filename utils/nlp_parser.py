"""
utils/nlp_parser.py
--------------------
Turns free-text queries like "Recommend a beach destination under 25000"
or "Family vacation in December" into a structured filter/answer dict that
can be fed straight into the recommendation engine and the filter helpers.

This is a lightweight, dependency-free rule-based parser (regex + keyword
matching) rather than a full NLP model -- appropriate for a fixed, curated
vocabulary of destination types, companions, seasons and Indian regions.
"""

import re

DESTINATION_TYPES = ["Beach", "Hill Station", "Adventure", "Historical", "Wildlife", "City", "Spiritual"]

MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]

COMPANION_KEYWORDS = {
    "solo": ["solo", "alone", "myself", "single trip"],
    "couple": ["honeymoon", "couple", "romantic", "anniversary", "partner"],
    "family": ["family", "kids", "parents", "children"],
    "friends": ["friends", "group", "buddies", "gang"],
}

REGION_STATES = {
    "south india": ["Tamil Nadu", "Karnataka", "Kerala", "Andhra Pradesh", "Telangana", "Puducherry"],
    "north india": ["Himachal Pradesh", "Uttarakhand", "Punjab", "Delhi", "Jammu & Kashmir", "Ladakh",
                     "Uttar Pradesh", "Chandigarh", "Haryana"],
    "east india": ["West Bengal", "Odisha", "Bihar", "Assam", "Sikkim", "Meghalaya"],
    "west india": ["Maharashtra", "Gujarat", "Rajasthan", "Goa", "Diu"],
}

CITY_TO_STATE = {
    "bangalore": "Karnataka", "bengaluru": "Karnataka", "mumbai": "Maharashtra",
    "delhi": "Delhi", "chennai": "Tamil Nadu", "hyderabad": "Telangana",
    "pune": "Maharashtra", "kolkata": "West Bengal", "ahmedabad": "Gujarat",
    "kochi": "Kerala", "jaipur": "Rajasthan",
}

TYPE_SYNONYMS = {
    "beach": "Beach", "beaches": "Beach",
    "hill station": "Hill Station", "hills": "Hill Station", "mountain": "Hill Station",
    "adventure": "Adventure", "trekking": "Adventure",
    "historical": "Historical", "history": "Historical", "heritage": "Historical", "historic": "Historical",
    "wildlife": "Wildlife", "safari": "Wildlife", "jungle": "Wildlife",
    "city": "City", "urban": "City",
    "spiritual": "Spiritual", "pilgrimage": "Spiritual", "temple": "Spiritual",
}


def _extract_budget(text):
    # Matches "under 25000", "under ₹25,000", "below Rs 20000", "budget of 15k"
    match = re.search(r"(?:under|below|within|budget of|max)\s*(?:₹|rs\.?|inr)?\s*([\d,]+)\s*(k)?", text)
    if match:
        value = int(match.group(1).replace(",", ""))
        if match.group(2):
            value *= 1000
        return value
    match = re.search(r"₹\s*([\d,]+)", text)
    if match:
        return int(match.group(1).replace(",", ""))
    return None


def _extract_days(text):
    if "weekend" in text:
        return 2
    match = re.search(r"(\d+)\s*[- ]?day", text)
    if match:
        return int(match.group(1))
    return None


def _extract_month(text):
    for m in MONTHS:
        if m in text:
            return m.capitalize()
    return None


def _extract_type(text):
    for keyword, dtype in TYPE_SYNONYMS.items():
        if keyword in text:
            return dtype
    return None


def _extract_companions(text):
    for companion, keywords in COMPANION_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                return companion
    return None


def _extract_region_states(text):
    for region, states in REGION_STATES.items():
        if region in text:
            return states
    return None


def _extract_near_city(text):
    match = re.search(r"near\s+([a-zA-Z\s]+)", text)
    if match:
        city = match.group(1).strip().split(".")[0].split(",")[0]
        city_key = city.lower().strip()
        for known_city, state in CITY_TO_STATE.items():
            if known_city in city_key:
                return state
    return None


def parse_query(raw_text: str) -> dict:
    """
    Parse a free-text travel query into a structured dict:
    {
        "budget": int | None,
        "days": int | None,
        "month": str | None,
        "destination_type": str | None,
        "companions": str | None,
        "states": list[str] | None,
        "raw_text": str,
    }
    """
    text = raw_text.lower().strip()

    states = _extract_region_states(text)
    near_state = _extract_near_city(text)
    if near_state and not states:
        states = [near_state]

    return {
        "budget": _extract_budget(text),
        "days": _extract_days(text),
        "month": _extract_month(text),
        "destination_type": _extract_type(text),
        "companions": _extract_companions(text),
        "states": states,
        "raw_text": raw_text,
    }
