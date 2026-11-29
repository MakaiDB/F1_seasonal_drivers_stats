import os
from datetime import datetime, timedelta, timezone

import requests
from flask import Flask, jsonify, render_template, request
from pymongo import MongoClient, ReturnDocument

app = Flask(__name__)

client = MongoClient(
    os.environ.get("MONGO_URL", "mongodb://mongo:27017"),
    tz_aware=True,
    serverSelectionTimeoutMS=5000,
)
db = client[os.environ.get("MONGO_DB", "f1board")]

JOLPICA = "https://api.jolpi.ca/ergast/f1"
CACHE_TTL = timedelta(hours=6)
MAX_NOTE = 500


# ---------- Jolpica + cache ----------

def fetch_standings():
    """Fetch current-season driver standings from Jolpica and normalize them."""
    r = requests.get(f"{JOLPICA}/current/driverStandings.json", timeout=15)
    r.raise_for_status()
    lists = r.json()["MRData"]["StandingsTable"]["StandingsLists"]
    if not lists:
        return None, []
    season = lists[0]["season"]
    drivers = []
    for row in lists[0]["DriverStandings"]:
        d = row["Driver"]
        drivers.append({
            "driver_id": d["driverId"],
            "name": f'{d["givenName"]} {d["familyName"]}',
            "code": d.get("code"),
            "number": d.get("permanentNumber"),
            "nationality": d.get("nationality"),
            "team": row["Constructors"][0]["name"] if row.get("Constructors") else None,
            "position": int(row["position"]),
            "points": float(row["points"]),
            "wins": int(row["wins"]),
        })
    return season, drivers


def refresh_cache():
    season, drivers = fetch_standings()
    db.drivers.delete_many({})
    if drivers:
        db.drivers.insert_many(drivers)
    db.meta.replace_one(
        {"_id": "standings"},
        {"_id": "standings", "season": season, "fetched_at": datetime.now(timezone.utc)},
        upsert=True,
    )


# ---------- Pages and basic routes ----------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify(status="ok")


# ---------- Drivers ----------

@app.route("/api/drivers")
def list_drivers():
    meta = db.meta.find_one({"_id": "standings"})
    stale = meta is None or datetime.now(timezone.utc) - meta["fetched_at"] > CACHE_TTL
    warning = None
    if stale:
        try:
            refresh_cache()
            meta = db.meta.find_one({"_id": "standings"})
        except Exception as e:  # network down, API error, etc.
            app.logger.warning("Jolpica refresh failed: %s", e)
            if meta is None:
                return jsonify(error="Could not load F1 data and nothing is cached yet."), 503
            warning = "Showing cached data (live source unavailable)."
    drivers = list(db.drivers.find({}, {"_id": 0}).sort("position", 1))
    return jsonify(
        season=meta["season"],
        fetched_at=meta["fetched_at"].isoformat(),
        warning=warning,
        drivers=drivers,
    )


@app.route("/api/drivers/<driver_id>/results")
def driver_results(driver_id):
    if not db.drivers.find_one({"driver_id": driver_id}):
        return jsonify(error="Unknown driver"), 404
    try:
        r = requests.get(f"{JOLPICA}/current/drivers/{driver_id}/results.json", timeout=15)
        r.raise_for_status()
        races = r.json()["MRData"]["RaceTable"]["Races"]
    except (requests.RequestException, KeyError, ValueError):
        return jsonify(error="Could not load race results"), 503
    results = []
    for race in races:
        res = race["Results"][0]
        results.append({
            "race": race["raceName"],
            "round": int(race["round"]),
            "grid": int(res["grid"]),
            "position": int(res["position"]),
            "points": float(res["points"]),
            "status": res["status"],
        })
    return jsonify(driver_id=driver_id, results=results)


# ---------- Favorites (CRUD) ----------

def clean_note(value):
    """Validate an optional note. Returns (note, error_message)."""
    if value is None:
        return "", None
    if not isinstance(value, str):
        return None, "note must be a string"
    value = value.strip()
    if len(value) > MAX_NOTE:
        return None, f"note must be at most {MAX_NOTE} characters"
    return value, None


def fav_json(doc):
    return {
        "driver_id": doc["driver_id"],
        "note": doc["note"],
        "created_at": doc["created_at"].isoformat(),
        "updated_at": doc["updated_at"].isoformat(),
    }


@app.route("/api/favorites", methods=["GET"])
def list_favorites():
    docs = db.favorites.find({}).sort("created_at", 1)
    return jsonify(favorites=[fav_json(d) for d in docs])


@app.route("/api/favorites", methods=["POST"])
def add_favorite():
    data = request.get_json(silent=True) or {}
    driver_id = data.get("driver_id")
    if not isinstance(driver_id, str) or not driver_id:
        return jsonify(error="driver_id is required"), 400
    note, err = clean_note(data.get("note"))
    if err:
        return jsonify(error=err), 400
    if not db.drivers.find_one({"driver_id": driver_id}):
        return jsonify(error="Unknown driver"), 404
    if db.favorites.find_one({"driver_id": driver_id}):
        return jsonify(error="Already a favorite"), 409
    now = datetime.now(timezone.utc)
    doc = {"driver_id": driver_id, "note": note, "created_at": now, "updated_at": now}
    db.favorites.insert_one(doc)
    return jsonify(fav_json(doc)), 201


@app.route("/api/favorites/<driver_id>", methods=["PUT"])
def update_favorite(driver_id):
    data = request.get_json(silent=True) or {}
    note, err = clean_note(data.get("note"))
    if err:
        return jsonify(error=err), 400
    doc = db.favorites.find_one_and_update(
        {"driver_id": driver_id},
        {"$set": {"note": note, "updated_at": datetime.now(timezone.utc)}},
        return_document=ReturnDocument.AFTER,
    )
    if not doc:
        return jsonify(error="Favorite not found"), 404
    return jsonify(fav_json(doc))


@app.route("/api/favorites/<driver_id>", methods=["DELETE"])
def delete_favorite(driver_id):
    result = db.favorites.delete_one({"driver_id": driver_id})
    if result.deleted_count == 0:
        return jsonify(error="Favorite not found"), 404
    return "", 204


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")