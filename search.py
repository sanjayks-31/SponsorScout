"""The LLM picks which kinds of business suit the event; OpenStreetMap finds them."""
import json

import requests

import tools

CATEGORIES = {
    "food": '["amenity"~"^(restaurant|cafe|fast_food)$"]',
    "education": '["amenity"~"^(college|language_school|driving_school|prep_school)$"]',
    "electronics": '["shop"~"^(electronics|computer|mobile_phone)$"]',
    "fashion": '["shop"~"^(clothes|shoes|jewelry)$"]',
    "banks": '["amenity"="bank"]',
    "health": '["leisure"~"^(fitness_centre|sports_centre)$"]',
    "books": '["shop"~"^(books|stationery)$"]',
    "vehicles": '["shop"~"^(car|motorcycle|bicycle)$"]',
    "offices": '["office"~"^(it|company|insurance|coworking)$"]',
}


def plan(event, history):
    """Return (category names, reason)."""
    try:
        out = tools.ask_llm(f"""Pick up to 4 business categories likely to sponsor this event.
Event: {json.dumps(event)}
Past results by category: {json.dumps(history)}
Allowed: {list(CATEGORIES)}
Reply only with JSON: {{"categories":["food"],"reason":""}}""")
        chosen = [c for c in out["categories"] if c in CATEGORIES][:4]
        if chosen:
            return chosen, out.get("reason", "")
        raise ValueError("no valid category")
    except Exception as e:
        return ["food", "education", "electronics"], f"Default categories, LLM not used ({type(e).__name__})"


def find(categories, lat, lon, radius_m):
    around = f"(around:{int(radius_m)},{float(lat)},{float(lon)})"
    body = "".join(f'nwr{CATEGORIES[c]}["name"]{around};' for c in categories)
    r = requests.post("https://overpass-api.de/api/interpreter",
                      data={"data": f"[out:json][timeout:60];({body});out tags;"},
                      headers={"User-Agent": "sponsorscout-student-project"}, timeout=90)
    r.raise_for_status()
    return [to_company(e["tags"], categories) for e in r.json()["elements"]]


def to_company(t, categories):
    value = t.get("shop") or t.get("amenity") or t.get("leisure") or t.get("office") or ""
    key = next(k for k in ("shop", "amenity", "leisure", "office") if t.get(k)) if value else ""
    category = next((c for c in categories
                     if f'"{key}"' in CATEGORIES[c] and value in CATEGORIES[c]), value)
    return {"name": t["name"], "category": category,
            "area": t.get("addr:suburb") or t.get("addr:street") or "",
            "website": t.get("website") or t.get("contact:website") or "",
            "email": t.get("email") or t.get("contact:email") or ""}
