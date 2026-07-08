"""
app.py
------
Flask entry point for the Interactive Travel Destination Recommendation Web
Application. Serves the single-page frontend and exposes a small JSON API
that the frontend JavaScript talks to for search, filtering, quiz-based
recommendations, natural-language search and side-by-side comparison.

All data lives in the built-in dataset (data/destinations.json) -- no
external travel API is used.
"""

from flask import Flask, jsonify, render_template, request

from models.destination import store
from utils.recommendation import recommend
from utils.nlp_parser import parse_query

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Serve the single-page application shell."""
    return render_template("index.html")


# ---------------------------------------------------------------------------
# API: metadata for filter dropdowns
# ---------------------------------------------------------------------------

@app.route("/api/filters", methods=["GET"])
def api_filters():
    return jsonify({"success": True, "data": store.distinct_values()})


# ---------------------------------------------------------------------------
# API: list / filter / paginate destinations
# ---------------------------------------------------------------------------

@app.route("/api/destinations", methods=["GET"])
def api_destinations():
    try:
        budget_max = request.args.get("budget_max", type=int)
        season = request.args.get("season", type=str)
        country = request.args.get("country", type=str)
        state = request.args.get("state", type=str)
        destination_type = request.args.get("type", type=str)
        budget_tier = request.args.get("budget_tier", type=str)
        limit = request.args.get("limit", default=None, type=int)

        results = store.filter(
            budget_max=budget_max,
            season=season,
            country=country,
            state=state,
            destination_type=destination_type,
            budget_tier=budget_tier,
        )
        results = sorted(results, key=lambda d: d["rating"], reverse=True)
        total = len(results)
        if limit:
            results = results[:limit]

        return jsonify({"success": True, "count": total, "data": results})
    except Exception as exc:  # pragma: no cover - defensive
        return jsonify({"success": False, "error": str(exc)}), 400


@app.route("/api/destinations/<int:dest_id>", methods=["GET"])
def api_destination_detail(dest_id):
    dest = store.get_by_id(dest_id)
    if not dest:
        return jsonify({"success": False, "error": f"Destination {dest_id} not found"}), 404
    return jsonify({"success": True, "data": dest})


# ---------------------------------------------------------------------------
# API: name search
# ---------------------------------------------------------------------------

@app.route("/api/search", methods=["GET"])
def api_search():
    query = request.args.get("q", "", type=str)
    if not query.strip():
        return jsonify({"success": True, "count": 0, "data": []})
    results = store.search_by_name(query)
    results = sorted(results, key=lambda d: d["rating"], reverse=True)
    return jsonify({"success": True, "count": len(results), "data": results})


# ---------------------------------------------------------------------------
# API: quiz-based intelligent recommendation
# ---------------------------------------------------------------------------

@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    payload = request.get_json(silent=True) or {}
    try:
        answers = {
            "budget": _to_int(payload.get("budget")),
            "days": _to_int(payload.get("days")),
            "month": payload.get("month"),
            "destination_type": payload.get("destination_type"),
            "companions": payload.get("companions"),
            "activities": payload.get("activities") or [],
        }
        results = recommend(store.all(), answers, top_n=payload.get("top_n", 12))
        return jsonify({"success": True, "count": len(results), "data": results, "answers": answers})
    except Exception as exc:  # pragma: no cover - defensive
        return jsonify({"success": False, "error": str(exc)}), 400


# ---------------------------------------------------------------------------
# API: natural language search
# ---------------------------------------------------------------------------

@app.route("/api/nlp-search", methods=["POST"])
def api_nlp_search():
    payload = request.get_json(silent=True) or {}
    query_text = payload.get("query", "")
    if not query_text.strip():
        return jsonify({"success": False, "error": "Query text is required"}), 400

    parsed = parse_query(query_text)

    candidates = store.all()
    if parsed["states"]:
        candidates = [d for d in candidates if d["state"] in parsed["states"]]
    if parsed["destination_type"]:
        candidates = [d for d in candidates if d["destination_type"] == parsed["destination_type"]]

    answers = {
        "budget": parsed["budget"],
        "days": parsed["days"],
        "month": parsed["month"],
        "destination_type": parsed["destination_type"],
        "companions": parsed["companions"],
        "activities": [],
    }
    results = recommend(candidates, answers, top_n=10)

    return jsonify({
        "success": True,
        "count": len(results),
        "data": results,
        "parsed_query": parsed,
    })


# ---------------------------------------------------------------------------
# API: compare two destinations
# ---------------------------------------------------------------------------

@app.route("/api/compare", methods=["POST"])
def api_compare():
    payload = request.get_json(silent=True) or {}
    id1, id2 = payload.get("id1"), payload.get("id2")
    if id1 is None or id2 is None:
        return jsonify({"success": False, "error": "Both id1 and id2 are required"}), 400

    dest1, dest2 = store.get_by_id(id1), store.get_by_id(id2)
    if not dest1 or not dest2:
        return jsonify({"success": False, "error": "One or both destinations not found"}), 404

    return jsonify({"success": True, "data": {"destination_1": dest1, "destination_2": dest2}})


# ---------------------------------------------------------------------------
# Helpers & error handlers
# ---------------------------------------------------------------------------

def _to_int(value):
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


@app.errorhandler(404)
def not_found(_error):
    return jsonify({"success": False, "error": "Resource not found"}), 404


@app.errorhandler(500)
def server_error(_error):
    return jsonify({"success": False, "error": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
