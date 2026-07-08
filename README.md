# WanderScore — Interactive Travel Destination Recommendation Web App

An interactive, quiz-driven travel recommendation web application built with
**Flask** and a **built-in curated dataset of 106 destinations** — no
external travel APIs are used. Users can take a short quiz, search in plain
English, browse and filter the full atlas, compare destinations side by
side, and save favorites — all backed by a transparent, weighted scoring
algorithm.

> Built as a final-year style university project: clean, modular code,
> a documented scoring model, and a production-quality responsive UI.

---

## ✨ Features

- **Landing page** with an animated "route map" hero and top-rated picks
- **6-step recommendation quiz** (budget, days, month, destination type,
  companions, activities) with a live weighted-scoring match percentage
- **Natural language search** — type things like:
  - `Recommend a beach destination under ₹25,000`
  - `I want a honeymoon trip`
  - `Weekend trip near Bangalore`
  - `Adventure trip for friends`
  - `Family vacation in December`
  - `Historical places in South India`
- **Explore & filter**: by destination type, max budget, state/region, country
- **Search by name**
- **Side-by-side comparison** of any two destinations with highlighted winners
- **Favorites** and **recently viewed**, persisted in the browser (localStorage)
- **Dark / light mode** toggle
- **Fully responsive**, mobile-first layout
- Loading states, empty states and error handling throughout

## 🧠 Intelligent recommendation logic

`utils/recommendation.py` scores every destination against the user's
answers on **six weighted factors** (budget fit, duration fit, seasonal fit,
destination-type match, companion suitability, activity overlap), summing to
a 0–100 **match score**. Results are ranked by score, not randomly chosen —
the breakdown per factor is returned by the API so the UI can show *why* a
place matched.

## 🗣 Natural language parsing

`utils/nlp_parser.py` is a lightweight, dependency-free rule-based parser
(regex + keyword banks) that extracts budget, trip length, month, destination
type, travel companions, and Indian regions/cities from free text. The
parsed structure is fed straight into the same scoring engine used by the
quiz.

## 🏗 Project structure

```
TravelRecommendation/
│
├── app.py                  # Flask app & API routes
├── requirements.txt
├── data/
│   ├── generate_data.py    # Builds destinations.json from curated source data
│   └── destinations.json   # 106 built-in destinations (generated)
├── models/
│   └── destination.py      # In-memory data-access layer (load/filter/search)
├── utils/
│   ├── recommendation.py   # Weighted scoring / ranking engine
│   └── nlp_parser.py       # Rule-based natural-language query parser
├── static/
│   ├── css/style.css       # Design system + all UI styling
│   ├── js/main.js          # SPA logic: routing, quiz, search, compare, etc.
│   └── images/
├── templates/
│   └── index.html          # Single-page application shell
└── README.md
```

## 🚀 Running locally

```bash
cd TravelRecommendation
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

## 🔌 API reference

| Method | Endpoint                  | Description                                   |
|--------|----------------------------|-----------------------------------------------|
| GET    | `/api/filters`             | Distinct values for filter dropdowns          |
| GET    | `/api/destinations`        | List/filter destinations (`budget_max`, `season`, `country`, `state`, `type`, `budget_tier`, `limit`) |
| GET    | `/api/destinations/<id>`   | Single destination detail                     |
| GET    | `/api/search?q=`           | Search by name / city / state / country       |
| POST   | `/api/recommend`           | Quiz-based scored recommendations             |
| POST   | `/api/nlp-search`          | Natural-language query → parsed + scored results |
| POST   | `/api/compare`             | Compare two destinations by id                |

## 🎨 Design

Theme: *"The Atlas"* — ink-navy cartography with brass and teal way-finding
accents, parchment surfaces, and postcard-stamp UI motifs (dashed compass
rings, animated route line, rating stamps). Typefaces: Fraunces (display),
Inter (body), IBM Plex Mono (data/labels).

## 📦 Regenerating the dataset

The dataset is produced by a build script rather than hand-typed JSON, so it
stays consistent and easy to extend:

```bash
cd data
python generate_data.py
```

Edit the `CORE` list in `generate_data.py` to add or adjust destinations —
descriptions, activities, attractions and itineraries are composed
automatically from per-type content banks.
