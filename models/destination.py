"""
models/destination.py
----------------------
Loads the curated destination dataset once at startup and exposes simple,
read-only query helpers used by the rest of the application. Keeping data
access isolated here means app.py and the recommendation engine never touch
the raw JSON file directly.
"""

import json
import os
from functools import lru_cache

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "destinations.json")


class DestinationStore:
    """In-memory store for the built-in destination dataset."""

    def __init__(self, path: str = DATA_PATH):
        self.path = path
        self._destinations = self._load()

    def _load(self):
        with open(self.path, "r", encoding="utf-8") as f:
            return json.load(f)

    def all(self):
        """Return every destination record."""
        return self._destinations

    def get_by_id(self, dest_id: int):
        """Return a single destination by its integer id, or None."""
        for d in self._destinations:
            if d["id"] == int(dest_id):
                return d
        return None

    def search_by_name(self, query: str):
        """Case-insensitive substring match on name / city / state / country."""
        q = query.strip().lower()
        if not q:
            return []
        results = []
        for d in self._destinations:
            haystack = " ".join([d["name"], d["city"], d["state"], d["country"]]).lower()
            if q in haystack:
                results.append(d)
        return results

    def filter(self, budget_max=None, season=None, country=None, state=None,
               destination_type=None, budget_tier=None):
        """Apply optional equality/range filters and return matching records."""
        results = self._destinations
        if budget_max is not None:
            results = [d for d in results if d["budget_inr"] <= budget_max]
        if season:
            results = [d for d in results if season.lower() in d["best_season"].lower()]
        if country:
            results = [d for d in results if d["country"].lower() == country.lower()]
        if state:
            results = [d for d in results if d["state"].lower() == state.lower()]
        if destination_type:
            results = [d for d in results if d["destination_type"].lower() == destination_type.lower()]
        if budget_tier:
            results = [d for d in results if d["budget_tier"].lower() == budget_tier.lower()]
        return results

    @lru_cache(maxsize=1)
    def distinct_values(self):
        """Return distinct filter-menu values, cached for the lifetime of the process."""
        countries = sorted({d["country"] for d in self._destinations})
        states = sorted({d["state"] for d in self._destinations})
        types = sorted({d["destination_type"] for d in self._destinations})
        seasons = sorted({d["best_season"] for d in self._destinations})
        tiers = sorted({d["budget_tier"] for d in self._destinations})
        return {
            "countries": countries,
            "states": states,
            "destination_types": types,
            "seasons": seasons,
            "budget_tiers": tiers,
        }


# Singleton instance used across the app
store = DestinationStore()
