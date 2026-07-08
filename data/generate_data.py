"""
generate_data.py
-----------------
One-time build script that produces data/destinations.json.

Each destination is defined with hand-curated CORE attributes (name, country,
state, city, type, season, budget tier, companion-fit, adventure level).
Derived, presentation-facing fields (description, activities, attractions,
itinerary, rating, image) are generated from small per-type "content banks"
so every record reads naturally instead of looking machine-stamped.

Run: python generate_data.py   (writes data/destinations.json)
"""

import json
import random

random.seed(42)

# ---------------------------------------------------------------------------
# Content banks: per destination-type flavour text used to compose fields
# ---------------------------------------------------------------------------

TYPE_ACTIVITIES = {
    "Beach": ["Sunbathing", "Snorkeling", "Scuba Diving", "Beach Volleyball", "Jet Skiing",
              "Sunset Cruise", "Seafood Tasting", "Parasailing", "Island Hopping"],
    "Hill Station": ["Trekking", "Nature Walks", "Camping", "Paragliding", "Cable Car Rides",
                      "Tea Garden Tours", "Photography", "Bonfire Nights", "Mountain Biking"],
    "Adventure": ["River Rafting", "Rock Climbing", "Bungee Jumping", "Zip-lining", "Trekking",
                  "Camping", "Off-roading", "Paragliding", "Rappelling"],
    "Historical": ["Heritage Walks", "Monument Tours", "Museum Visits", "Local Cuisine Tasting",
                   "Photography", "Cultural Shows", "Fort Exploration", "Archaeology Tours"],
    "Wildlife": ["Jungle Safari", "Bird Watching", "Nature Photography", "Nature Walks",
                 "Elephant Safari", "Boat Safari", "Camping", "Star Gazing"],
    "City": ["Shopping", "Nightlife", "Street Food Tours", "Museum Visits", "Rooftop Dining",
             "City Sightseeing", "Local Markets", "Live Music"],
    "Spiritual": ["Temple Visits", "Meditation", "Yoga Sessions", "Aarti Ceremony",
                  "Pilgrimage Walks", "Ashram Stay", "River Rituals", "Satsang"],
}

TYPE_DESC = {
    "Beach": "A sun-soaked coastal escape with golden shores, swaying palms and a laid-back rhythm of life.",
    "Hill Station": "A cool, misty retreat in the mountains, perfect for slowing down amid pine forests and valley views.",
    "Adventure": "An adrenaline-charged playground for thrill seekers, packed with rugged terrain and high-octane activities.",
    "Historical": "A living museum of forts, monuments and stories, where every stone has centuries to tell.",
    "Wildlife": "A wild, untamed sanctuary teeming with biodiversity, best explored at dawn from a safari jeep.",
    "City": "A buzzing urban hub of culture, food and nightlife that never really switches off.",
    "Spiritual": "A serene destination steeped in devotion and ritual, drawing seekers of peace and pilgrims alike.",
}

TYPE_ITINERARY_TEMPLATES = {
    "Beach": [
        "Arrive, settle into your stay, and enjoy a relaxed evening on the beach.",
        "Water sports session in the morning; explore local seafood shacks by the sea in the evening.",
        "Island-hopping or boat cruise, followed by a sunset viewpoint visit.",
        "Leisure day: swimming, beach games, and shopping for souvenirs before departure.",
    ],
    "Hill Station": [
        "Arrive and acclimatise; short evening walk through the town centre.",
        "Full-day trek or nature trail with a packed lunch at a scenic viewpoint.",
        "Visit tea gardens / local attractions and try a cable car or ropeway ride.",
        "Morning photography at sunrise point, leisurely shopping before departure.",
    ],
    "Adventure": [
        "Arrive, safety briefing, and a light warm-up activity in the afternoon.",
        "Full-day core adventure activity (rafting/climbing/trekking) with certified guides.",
        "Second adventure activity plus a scenic recovery hike.",
        "Optional add-on activity in the morning, then departure.",
    ],
    "Historical": [
        "Arrive and visit the main fort or monument complex at sunset.",
        "Full guided heritage walk covering key historical sites and museums.",
        "Explore lesser-known ruins/temples and enjoy a cultural performance in the evening.",
        "Local market and handicraft shopping before departure.",
    ],
    "Wildlife": [
        "Arrive, evening nature walk around the resort/lodge.",
        "Early-morning jungle safari followed by an afternoon bird-watching session.",
        "Second safari (different zone/route) and a naturalist-led talk in the evening.",
        "Relaxed morning safari or nature trail before departure.",
    ],
    "City": [
        "Arrive and explore the main downtown / market area in the evening.",
        "Full-day city sightseeing covering top landmarks and museums.",
        "Shopping, local street-food trail, and a rooftop dinner.",
        "Leisure morning, souvenir shopping, and departure.",
    ],
    "Spiritual": [
        "Arrive and attend the evening aarti / prayer ceremony.",
        "Visit the main temple/shrine complex; optional meditation or yoga session.",
        "Explore nearby sacred sites and the local ashram district.",
        "Morning ritual bath / prayers and departure.",
    ],
}

TYPE_ATTRACTIONS = {
    "Beach": ["main beach promenade", "lighthouse viewpoint", "old fishing harbour", "coral reef", "sunset point"],
    "Hill Station": ["central mall road", "ropeway/cable car", "waterfall", "botanical garden", "sunrise viewpoint"],
    "Adventure": ["river rapids stretch", "base camp", "rock-climbing cliffs", "zip-line circuit", "valley trekking trail"],
    "Historical": ["main fort", "ancient temple complex", "archaeological museum", "old city bazaar", "royal palace"],
    "Wildlife": ["core safari zone", "watchtower", "lake/backwater safari route", "nature interpretation centre", "elephant camp"],
    "City": ["central business district", "iconic skyline viewpoint", "old town market", "waterfront promenade", "art & culture district"],
    "Spiritual": ["main temple/shrine", "riverfront ghats", "ashram complex", "meditation caves", "pilgrim bazaar"],
}

# ---------------------------------------------------------------------------
# Core dataset: (name, country, state, city, type, budget_inr, season,
#                family, couple, solo, adventure_level(1-5), weather, days_min-max)
# ---------------------------------------------------------------------------

CORE = [
    # --- Beaches ---
    ("Goa", "India", "Goa", "Panaji", "Beach", 18000, "Nov-Feb", True, True, True, 2, "Tropical", (2, 5)),
    ("Havelock Island", "India", "Andaman & Nicobar", "Havelock", "Beach", 32000, "Oct-May", True, True, False, 3, "Tropical", (3, 6)),
    ("Gokarna", "India", "Karnataka", "Gokarna", "Beach", 12000, "Oct-Mar", False, True, True, 2, "Tropical", (2, 4)),
    ("Varkala", "India", "Kerala", "Varkala", "Beach", 15000, "Nov-Feb", True, True, True, 2, "Tropical", (2, 4)),
    ("Diu", "India", "Diu", "Diu", "Beach", 10000, "Oct-Mar", True, True, False, 1, "Coastal", (2, 3)),
    ("Puri", "India", "Odisha", "Puri", "Beach", 9000, "Oct-Feb", True, False, False, 1, "Coastal", (2, 3)),
    ("Mahabalipuram", "India", "Tamil Nadu", "Mahabalipuram", "Beach", 11000, "Nov-Feb", True, True, True, 1, "Tropical", (2, 3)),
    ("Andaman Radhanagar Beach", "India", "Andaman & Nicobar", "Port Blair", "Beach", 35000, "Nov-Apr", True, True, False, 2, "Tropical", (4, 6)),
    ("Lakshadweep", "India", "Lakshadweep", "Kavaratti", "Beach", 45000, "Oct-May", False, True, False, 3, "Tropical", (3, 5)),
    ("Rameswaram", "India", "Tamil Nadu", "Rameswaram", "Beach", 10000, "Oct-Mar", True, False, True, 1, "Coastal", (2, 3)),
    ("Bali", "Indonesia", "Bali", "Denpasar", "Beach", 60000, "Apr-Oct", True, True, True, 3, "Tropical", (5, 8)),
    ("Maldives", "Maldives", "Kaafu Atoll", "Male", "Beach", 120000, "Nov-Apr", False, True, False, 2, "Tropical", (4, 6)),
    ("Phuket", "Thailand", "Phuket", "Phuket City", "Beach", 55000, "Nov-Mar", True, True, True, 3, "Tropical", (4, 6)),

    # --- Hill Stations ---
    ("Manali", "India", "Himachal Pradesh", "Manali", "Hill Station", 16000, "Mar-Jun", True, True, True, 3, "Alpine", (3, 6)),
    ("Shimla", "India", "Himachal Pradesh", "Shimla", "Hill Station", 14000, "Mar-Jun", True, True, True, 2, "Temperate", (2, 4)),
    ("Ooty", "India", "Tamil Nadu", "Ooty", "Hill Station", 12000, "Oct-May", True, True, False, 1, "Temperate", (2, 4)),
    ("Munnar", "India", "Kerala", "Munnar", "Hill Station", 13000, "Sep-May", True, True, True, 2, "Temperate", (2, 4)),
    ("Coorg", "India", "Karnataka", "Madikeri", "Hill Station", 12000, "Oct-Mar", True, True, True, 2, "Temperate", (2, 4)),
    ("Darjeeling", "India", "West Bengal", "Darjeeling", "Hill Station", 14000, "Mar-May", True, True, True, 2, "Temperate", (2, 4)),
    ("Gangtok", "India", "Sikkim", "Gangtok", "Hill Station", 18000, "Mar-Jun", True, True, False, 3, "Alpine", (3, 5)),
    ("Mussoorie", "India", "Uttarakhand", "Mussoorie", "Hill Station", 11000, "Mar-Jun", True, True, True, 1, "Temperate", (2, 3)),
    ("Nainital", "India", "Uttarakhand", "Nainital", "Hill Station", 10000, "Mar-Jun", True, True, False, 1, "Temperate", (2, 3)),
    ("Mahabaleshwar", "India", "Maharashtra", "Mahabaleshwar", "Hill Station", 9000, "Oct-May", True, True, False, 1, "Temperate", (2, 3)),
    ("Lonavala", "India", "Maharashtra", "Lonavala", "Hill Station", 7000, "Jun-Sep", True, True, True, 1, "Temperate", (1, 2)),
    ("Kodaikanal", "India", "Tamil Nadu", "Kodaikanal", "Hill Station", 11000, "Sep-May", True, True, False, 1, "Temperate", (2, 4)),
    ("Chikmagalur", "India", "Karnataka", "Chikmagalur", "Hill Station", 9000, "Oct-May", True, True, True, 2, "Temperate", (2, 3)),
    ("Kausani", "India", "Uttarakhand", "Kausani", "Hill Station", 10000, "Mar-Jun", False, True, True, 2, "Temperate", (2, 3)),
    ("Dalhousie", "India", "Himachal Pradesh", "Dalhousie", "Hill Station", 11000, "Mar-Jun", True, True, False, 1, "Temperate", (2, 4)),
    ("McLeod Ganj", "India", "Himachal Pradesh", "Dharamshala", "Hill Station", 10000, "Mar-Jun", False, True, True, 2, "Temperate", (2, 4)),
    ("Shillong", "India", "Meghalaya", "Shillong", "Hill Station", 15000, "Sep-May", True, True, True, 2, "Temperate", (3, 5)),
    ("Yumthang / Pelling", "India", "Sikkim", "Pelling", "Hill Station", 16000, "Mar-May", False, True, False, 3, "Alpine", (3, 5)),
    ("Ranikhet", "India", "Uttarakhand", "Ranikhet", "Hill Station", 10000, "Mar-Jun", True, True, False, 1, "Temperate", (2, 3)),
    ("Matheran", "India", "Maharashtra", "Matheran", "Hill Station", 6000, "Oct-May", True, True, True, 1, "Temperate", (1, 2)),
    ("Panchgani", "India", "Maharashtra", "Panchgani", "Hill Station", 8000, "Oct-May", True, True, False, 1, "Temperate", (2, 3)),
    ("Interlaken", "Switzerland", "Bern", "Interlaken", "Hill Station", 150000, "Jun-Sep", True, True, False, 3, "Alpine", (4, 6)),

    # --- Adventure ---
    ("Rishikesh", "India", "Uttarakhand", "Rishikesh", "Adventure", 9000, "Sep-Jun", False, True, True, 3, "Temperate", (2, 4)),
    ("Leh-Ladakh", "India", "Ladakh", "Leh", "Adventure", 35000, "May-Sep", False, True, True, 5, "Cold Desert", (5, 8)),
    ("Spiti Valley", "India", "Himachal Pradesh", "Kaza", "Adventure", 28000, "May-Sep", False, True, True, 5, "Cold Desert", (5, 7)),
    ("Auli", "India", "Uttarakhand", "Auli", "Adventure", 15000, "Dec-Mar", True, True, True, 4, "Alpine", (2, 4)),
    ("Bir Billing", "India", "Himachal Pradesh", "Bir", "Adventure", 12000, "Mar-Jun", False, True, True, 4, "Temperate", (2, 3)),
    ("Kasol", "India", "Himachal Pradesh", "Kasol", "Adventure", 10000, "Mar-Jun", False, True, True, 3, "Temperate", (3, 5)),
    ("Chopta", "India", "Uttarakhand", "Chopta", "Adventure", 9000, "Apr-Jun", False, True, True, 4, "Alpine", (2, 4)),
    ("Valley of Flowers", "India", "Uttarakhand", "Chamoli", "Adventure", 14000, "Jul-Sep", False, True, True, 4, "Alpine", (3, 5)),
    ("Coorg River Rafting", "India", "Karnataka", "Kushalnagar", "Adventure", 10000, "Jul-Sep", False, True, True, 3, "Temperate", (1, 2)),
    ("Rishikesh Rafting Trail", "India", "Uttarakhand", "Shivpuri", "Adventure", 8000, "Sep-Jun", False, True, True, 3, "Temperate", (1, 2)),

    # --- Historical ---
    ("Agra", "India", "Uttar Pradesh", "Agra", "Historical", 9000, "Oct-Mar", True, True, True, 1, "Subtropical", (1, 2)),
    ("Jaipur", "India", "Rajasthan", "Jaipur", "Historical", 12000, "Oct-Mar", True, True, True, 1, "Semi-Arid", (2, 4)),
    ("Udaipur", "India", "Rajasthan", "Udaipur", "Historical", 15000, "Oct-Mar", True, True, False, 1, "Semi-Arid", (2, 4)),
    ("Jodhpur", "India", "Rajasthan", "Jodhpur", "Historical", 12000, "Oct-Mar", True, True, True, 1, "Arid", (2, 3)),
    ("Jaisalmer", "India", "Rajasthan", "Jaisalmer", "Historical", 14000, "Oct-Mar", True, True, True, 2, "Arid", (2, 4)),
    ("Hampi", "India", "Karnataka", "Hampi", "Historical", 8000, "Oct-Feb", False, True, True, 2, "Semi-Arid", (2, 3)),
    ("Khajuraho", "India", "Madhya Pradesh", "Khajuraho", "Historical", 8000, "Oct-Mar", False, True, True, 1, "Subtropical", (1, 2)),
    ("Hyderabad Heritage", "India", "Telangana", "Hyderabad", "Historical", 10000, "Oct-Feb", True, True, True, 1, "Subtropical", (2, 3)),
    ("Orchha", "India", "Madhya Pradesh", "Orchha", "Historical", 7000, "Oct-Mar", True, False, True, 1, "Subtropical", (1, 2)),
    ("Gwalior", "India", "Madhya Pradesh", "Gwalior", "Historical", 7000, "Oct-Mar", True, False, True, 1, "Subtropical", (1, 2)),
    ("Ajanta & Ellora", "India", "Maharashtra", "Aurangabad", "Historical", 9000, "Oct-Mar", True, True, True, 1, "Semi-Arid", (2, 3)),
    ("Konark", "India", "Odisha", "Konark", "Historical", 7000, "Oct-Feb", True, False, True, 1, "Coastal", (1, 2)),
    ("Amritsar", "India", "Punjab", "Amritsar", "Historical", 9000, "Oct-Mar", True, False, True, 1, "Continental", (1, 2)),
    ("Mysuru Palace", "India", "Karnataka", "Mysuru", "Historical", 8000, "Oct-Feb", True, True, True, 1, "Tropical", (1, 2)),
    ("Bikaner", "India", "Rajasthan", "Bikaner", "Historical", 9000, "Oct-Mar", True, False, True, 1, "Arid", (1, 2)),
    ("Bundi", "India", "Rajasthan", "Bundi", "Historical", 8000, "Oct-Mar", False, True, True, 1, "Semi-Arid", (1, 2)),
    ("Sanchi", "India", "Madhya Pradesh", "Sanchi", "Historical", 6000, "Oct-Mar", False, False, True, 1, "Subtropical", (1, 2)),
    ("Rome", "Italy", "Lazio", "Rome", "Historical", 120000, "Apr-Jun", True, True, True, 1, "Mediterranean", (4, 6)),
    ("Angkor / Siem Reap", "Cambodia", "Siem Reap", "Siem Reap", "Historical", 45000, "Nov-Feb", True, True, True, 2, "Tropical", (3, 4)),

    # --- Wildlife ---
    ("Jim Corbett", "India", "Uttarakhand", "Ramnagar", "Wildlife", 14000, "Nov-Jun", True, True, False, 2, "Subtropical", (2, 3)),
    ("Ranthambore", "India", "Rajasthan", "Sawai Madhopur", "Wildlife", 16000, "Oct-Jun", True, True, False, 2, "Semi-Arid", (2, 3)),
    ("Kaziranga", "India", "Assam", "Golaghat", "Wildlife", 15000, "Nov-Apr", True, True, False, 2, "Subtropical", (2, 3)),
    ("Bandhavgarh", "India", "Madhya Pradesh", "Umaria", "Wildlife", 15000, "Oct-Jun", True, True, False, 2, "Subtropical", (2, 3)),
    ("Kanha", "India", "Madhya Pradesh", "Mandla", "Wildlife", 15000, "Oct-Jun", True, True, False, 2, "Subtropical", (2, 3)),
    ("Periyar", "India", "Kerala", "Thekkady", "Wildlife", 12000, "Sep-May", True, True, True, 2, "Tropical", (2, 3)),
    ("Sundarbans", "India", "West Bengal", "Gosaba", "Wildlife", 13000, "Oct-Mar", True, True, False, 2, "Tropical", (2, 3)),
    ("Gir National Park", "India", "Gujarat", "Sasan Gir", "Wildlife", 13000, "Dec-Apr", True, True, False, 2, "Semi-Arid", (2, 3)),
    ("Nagarhole", "India", "Karnataka", "Kodagu", "Wildlife", 12000, "Oct-May", True, True, False, 2, "Tropical", (2, 3)),
    ("Pench National Park", "India", "Madhya Pradesh", "Seoni", "Wildlife", 13000, "Nov-Jun", True, True, False, 2, "Subtropical", (2, 3)),

    # --- City ---
    ("Mumbai", "India", "Maharashtra", "Mumbai", "City", 15000, "Nov-Feb", True, True, True, 1, "Tropical", (2, 4)),
    ("Delhi", "India", "Delhi", "New Delhi", "City", 13000, "Oct-Mar", True, True, True, 1, "Subtropical", (2, 4)),
    ("Bengaluru", "India", "Karnataka", "Bengaluru", "City", 12000, "Oct-Feb", True, True, True, 1, "Tropical", (2, 3)),
    ("Kolkata", "India", "West Bengal", "Kolkata", "City", 11000, "Oct-Feb", True, True, True, 1, "Subtropical", (2, 3)),
    ("Chennai", "India", "Tamil Nadu", "Chennai", "City", 12000, "Nov-Feb", True, True, True, 1, "Tropical", (2, 3)),
    ("Pune", "India", "Maharashtra", "Pune", "City", 10000, "Oct-Feb", True, True, True, 1, "Tropical", (2, 3)),
    ("Ahmedabad", "India", "Gujarat", "Ahmedabad", "City", 9000, "Nov-Feb", True, False, True, 1, "Semi-Arid", (2, 3)),
    ("Lucknow", "India", "Uttar Pradesh", "Lucknow", "City", 9000, "Oct-Mar", True, False, True, 1, "Subtropical", (2, 3)),
    ("Chandigarh", "India", "Chandigarh", "Chandigarh", "City", 10000, "Oct-Mar", True, True, True, 1, "Subtropical", (1, 2)),
    ("Pondicherry", "India", "Puducherry", "Pondicherry", "City", 11000, "Nov-Feb", True, True, True, 1, "Tropical", (2, 3)),
    ("Dubai", "UAE", "Dubai", "Dubai", "City", 90000, "Nov-Mar", True, True, True, 2, "Desert", (4, 6)),
    ("Singapore", "Singapore", "Singapore", "Singapore", "City", 95000, "Feb-Apr", True, True, True, 1, "Tropical", (4, 6)),
    ("Bangkok", "Thailand", "Bangkok", "Bangkok", "City", 50000, "Nov-Feb", True, True, True, 1, "Tropical", (3, 5)),
    ("Kuala Lumpur", "Malaysia", "Kuala Lumpur", "Kuala Lumpur", "City", 55000, "Dec-Feb", True, True, True, 1, "Tropical", (3, 5)),
    ("Tokyo", "Japan", "Tokyo", "Tokyo", "City", 140000, "Mar-May", True, True, True, 1, "Temperate", (5, 8)),
    ("Paris", "France", "Ile-de-France", "Paris", "City", 150000, "Apr-Jun", True, True, True, 1, "Temperate", (4, 7)),
    ("London", "United Kingdom", "England", "London", "City", 160000, "May-Sep", True, True, True, 1, "Temperate", (4, 7)),
    ("New York", "USA", "New York", "New York City", "City", 170000, "Apr-Jun", True, True, True, 1, "Temperate", (4, 7)),
    ("Hanoi", "Vietnam", "Hanoi", "Hanoi", "City", 45000, "Oct-Dec", True, True, True, 1, "Tropical", (3, 5)),

    # --- Spiritual ---
    ("Varanasi", "India", "Uttar Pradesh", "Varanasi", "Spiritual", 8000, "Oct-Mar", True, False, True, 1, "Subtropical", (2, 3)),
    ("Rishikesh Ashrams", "India", "Uttarakhand", "Rishikesh", "Spiritual", 7000, "Sep-Apr", False, False, True, 1, "Temperate", (2, 4)),
    ("Amarnath / Pahalgam", "India", "Jammu & Kashmir", "Pahalgam", "Spiritual", 20000, "Jun-Aug", False, False, True, 4, "Alpine", (3, 5)),
    ("Pushkar", "India", "Rajasthan", "Pushkar", "Spiritual", 8000, "Oct-Mar", True, True, True, 1, "Semi-Arid", (1, 2)),
    ("Tirupati", "India", "Andhra Pradesh", "Tirupati", "Spiritual", 8000, "Sep-Feb", True, False, True, 1, "Subtropical", (1, 2)),
    ("Shirdi", "India", "Maharashtra", "Shirdi", "Spiritual", 7000, "Oct-Mar", True, False, True, 1, "Semi-Arid", (1, 2)),
    ("Bodh Gaya", "India", "Bihar", "Gaya", "Spiritual", 7000, "Oct-Mar", False, False, True, 1, "Subtropical", (1, 2)),
    ("Amritsar Golden Temple", "India", "Punjab", "Amritsar", "Spiritual", 8000, "Oct-Mar", True, False, True, 1, "Continental", (1, 2)),
    ("Haridwar", "India", "Uttarakhand", "Haridwar", "Spiritual", 7000, "Sep-Apr", True, False, True, 1, "Subtropical", (1, 2)),
    ("Dwarka", "India", "Gujarat", "Dwarka", "Spiritual", 9000, "Oct-Mar", True, False, True, 1, "Coastal", (1, 2)),
    ("Kedarnath", "India", "Uttarakhand", "Kedarnath", "Spiritual", 15000, "May-Oct", False, False, True, 4, "Alpine", (2, 4)),
    ("Bhutan - Thimphu", "Bhutan", "Thimphu", "Thimphu", "Spiritual", 60000, "Mar-May", True, True, True, 2, "Alpine", (4, 6)),
    ("Kathmandu / Pokhara", "Nepal", "Bagmati", "Kathmandu", "Spiritual", 35000, "Oct-Nov", True, True, True, 2, "Temperate", (3, 5)),
]

# ---------------------------------------------------------------------------
# Build final records
# ---------------------------------------------------------------------------

def make_rating(adventure_level, budget):
    base = 4.1 + (adventure_level * 0.03) + random.uniform(-0.2, 0.35)
    return round(min(max(base, 3.6), 4.9), 1)


def make_activities(dtype):
    bank = TYPE_ACTIVITIES[dtype]
    n = min(len(bank), 6)
    return random.sample(bank, n)


def make_attractions(name, dtype):
    bank = TYPE_ATTRACTIONS[dtype]
    picks = random.sample(bank, min(4, len(bank)))
    return [f"{name} {p}" for p in picks]


def make_itinerary(name, dtype, days_range):
    template = TYPE_ITINERARY_TEMPLATES[dtype]
    min_d, max_d = days_range
    n_days = min_d if min_d == max_d else random.randint(min_d, max_d)
    n_days = max(1, min(n_days, len(template)))
    itinerary = []
    for i in range(n_days):
        itinerary.append({"day": i + 1, "plan": template[i % len(template)]})
    return itinerary, n_days


def make_description(name, dtype, state, country):
    flavour = TYPE_DESC[dtype]
    return f"{name}, {state + ', ' if state and state != name else ''}{country} — {flavour}"


def budget_tier(amount):
    if amount <= 10000:
        return "Budget"
    if amount <= 25000:
        return "Mid-range"
    if amount <= 60000:
        return "Premium"
    return "Luxury"


def build_dataset():
    records = []
    for idx, item in enumerate(CORE, start=1):
        (name, country, state, city, dtype, budget, season, family, couple,
         solo, adv_level, weather, days_range) = item

        itinerary, n_days = make_itinerary(name, dtype, days_range)

        record = {
            "id": idx,
            "name": name,
            "country": country,
            "state": state,
            "city": city,
            "destination_type": dtype,
            "budget_inr": budget,
            "budget_tier": budget_tier(budget),
            "best_season": season,
            "activities": make_activities(dtype),
            "family_friendly": family,
            "couple_friendly": couple,
            "solo_friendly": solo,
            "friends_friendly": True if adv_level >= 2 or dtype in ("Adventure", "Beach", "City") else family,
            "adventure_level": adv_level,
            "weather": weather,
            "duration_days": n_days,
            "rating": make_rating(adv_level, budget),
            "description": make_description(name, dtype, state, country),
            "attractions": make_attractions(name, dtype),
            "itinerary": itinerary,
            "image_url": f"https://picsum.photos/seed/{idx}-{name.split()[0].lower()}/640/480",
        }
        records.append(record)
    return records


if __name__ == "__main__":
    data = build_dataset()
    with open("destinations.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Generated {len(data)} destinations -> destinations.json")
