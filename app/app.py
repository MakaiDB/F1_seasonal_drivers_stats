import os
from datetime import datetime, timedelta, timezone

import requests
from flask import Flask, jsonify, render_template
from pymongo import MongoClient

app = Flask(__name__)

client = MongoClient(os.environ.get("MONGO_URL", "mongodb://mongo:27017"), tz_aware=True)
db = client[os.environ.get("MONGO_DB", "f1board")]

JOLPICA = "https://api.jolpi.ca/ergast/f1"
CACHE_TTL = timedelta(hours=6)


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


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify(status="ok")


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


@app.route('/api/drivers/<driver_id>/results', methods=['GET'])
def get_driver_results(driver_id):
    driver = db.drivers.find_one({'driver_id': driver_id})
    if not driver:
        return jsonify({"error": "Unknown driver"}), 404

    url = f"https://api.jolpi.ca/ergast/f1/current/drivers/{driver_id}/results.json"
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        race_data = response.json()
        races = race_data['MRData']['RaceTable']['Races']
        results = []
        for race in races:
            result = race['Results'][0]
            results.append({
                "race": race['raceName'],
                "round": int(race['round']),
                "grid": int(result['grid']),
                "position": int(result['position']),
                "points": float(result['points']),
                "status": result['status']
            })
        return jsonify({"driver_id": driver_id, "results": results}), 200
    except requests.RequestException:
        return jsonify({"error": "Could not load race results"}), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")