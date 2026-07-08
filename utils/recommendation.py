"""
utils/recommendation.py
------------------------
Core intelligent-recommendation logic. Instead of returning random or
alphabetical results, every destination is scored against the user's quiz
answers on five weighted factors, then ranked by total compatibility score
(0-100). The breakdown is returned alongside each result so the frontend can
explain *why* a place was recommended.
"""

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# Relative weight of each scoring factor (must sum to 100)
WEIGHTS = {
    "budget": 25,
    "duration": 15,
    "season": 20,
    "type": 20,
    "companions": 12,
    "activities": 8,
}


def _month_index(month_str):
    if not month_str:
        return None
    month_str = month_str.strip()[:3].title()
    return MONTHS.index(month_str) if month_str in MONTHS else None


def _season_range(best_season):
    """Parse a 'Nov-Feb' style string into a list of month indices, handling wraparound."""
    try:
        start_s, end_s = [m.strip()[:3].title() for m in best_season.split("-")]
        start, end = MONTHS.index(start_s), MONTHS.index(end_s)
    except (ValueError, AttributeError):
        return list(range(12))
    if start <= end:
        return list(range(start, end + 1))
    return list(range(start, 12)) + list(range(0, end + 1))


def _score_budget(dest, user_budget):
    if not user_budget:
        return WEIGHTS["budget"] * 0.6  # neutral score when unspecified
    dest_budget = dest["budget_inr"]
    if dest_budget <= user_budget:
        # Reward destinations that use the budget efficiently without being far under it
        ratio = dest_budget / user_budget
        return WEIGHTS["budget"] * (0.7 + 0.3 * ratio)
    # Over budget: scaled penalty, floor at 0
    overshoot = (dest_budget - user_budget) / user_budget
    return max(0, WEIGHTS["budget"] * (1 - overshoot))


def _score_duration(dest, user_days):
    if not user_days:
        return WEIGHTS["duration"] * 0.6
    diff = abs(dest["duration_days"] - user_days)
    if diff == 0:
        return WEIGHTS["duration"]
    if diff == 1:
        return WEIGHTS["duration"] * 0.75
    if diff == 2:
        return WEIGHTS["duration"] * 0.5
    return WEIGHTS["duration"] * 0.2


def _score_season(dest, user_month):
    idx = _month_index(user_month)
    if idx is None:
        return WEIGHTS["season"] * 0.6
    return WEIGHTS["season"] if idx in _season_range(dest["best_season"]) else WEIGHTS["season"] * 0.15


def _score_type(dest, user_type):
    if not user_type:
        return WEIGHTS["type"] * 0.6
    return WEIGHTS["type"] if dest["destination_type"].lower() == user_type.lower() else WEIGHTS["type"] * 0.1


def _score_companions(dest, companions):
    if not companions:
        return WEIGHTS["companions"] * 0.6
    key_map = {
        "solo": "solo_friendly",
        "friends": "friends_friendly",
        "family": "family_friendly",
        "couple": "couple_friendly",
    }
    key = key_map.get(companions.lower())
    if key is None:
        return WEIGHTS["companions"] * 0.6
    return WEIGHTS["companions"] if dest.get(key) else WEIGHTS["companions"] * 0.15


def _score_activities(dest, wanted_activities):
    if not wanted_activities:
        return WEIGHTS["activities"] * 0.6
    wanted = {a.strip().lower() for a in wanted_activities if a.strip()}
    if not wanted:
        return WEIGHTS["activities"] * 0.6
    have = {a.lower() for a in dest["activities"]}
    overlap = len(wanted & have)
    if overlap == 0:
        return WEIGHTS["activities"] * 0.1
    return WEIGHTS["activities"] * min(1.0, overlap / len(wanted))


def score_destination(dest, answers):
    """Return (total_score, breakdown_dict) for a single destination."""
    breakdown = {
        "budget": round(_score_budget(dest, answers.get("budget")), 1),
        "duration": round(_score_duration(dest, answers.get("days")), 1),
        "season": round(_score_season(dest, answers.get("month")), 1),
        "type": round(_score_type(dest, answers.get("destination_type")), 1),
        "companions": round(_score_companions(dest, answers.get("companions")), 1),
        "activities": round(_score_activities(dest, answers.get("activities")), 1),
    }
    total = round(sum(breakdown.values()), 1)
    return total, breakdown


def recommend(destinations, answers, top_n=12):
    """
    Score every destination against the quiz answers and return the
    top_n results sorted by compatibility score (descending).

    answers = {
        "budget": int | None,
        "days": int | None,
        "month": str | None,        # e.g. "December"
        "destination_type": str | None,
        "companions": str | None,   # solo | friends | family | couple
        "activities": list[str] | None,
    }
    """
    scored = []
    for dest in destinations:
        total, breakdown = score_destination(dest, answers)
        entry = dict(dest)
        entry["match_score"] = total
        entry["match_breakdown"] = breakdown
        scored.append(entry)

    scored.sort(key=lambda d: d["match_score"], reverse=True)
    return scored[:top_n]
