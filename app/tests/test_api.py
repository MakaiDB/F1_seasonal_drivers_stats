from datetime import datetime, timedelta, timezone

import requests

import app as app_module

STANDINGS_PAYLOAD = {"MRData": {"StandingsTable": {"StandingsLists": [{
    "season": "2026",
    "DriverStandings": [
        {"position": "1", "points": "100", "wins": "3",
         "Driver": {"driverId": "alpha", "givenName": "Ann", "familyName": "Alpha",
                    "code": "ALP", "permanentNumber": "1", "nationality": "Testish"},
         "Constructors": [{"name": "Team A"}]},
        {"position": "2", "points": "80", "wins": "1",
         "Driver": {"driverId": "bravo", "givenName": "Bob", "familyName": "Bravo",
                    "code": "BRV", "permanentNumber": "2", "nationality": "Testish"},
         "Constructors": [{"name": "Team B"}]},
    ],
}]}}}

RESULTS_PAYLOAD = {"MRData": {"RaceTable": {"Races": [
    {"raceName": "Australian Grand Prix", "round": "1",
     "Results": [{"grid": "2", "position": "2", "points": "18", "status": "Finished"}]},
    {"raceName": "Chinese Grand Prix", "round": "2",
     "Results": [{"grid": "1", "position": "1", "points": "25", "status": "Finished"}]},
]}}}


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


def mock_jolpica(monkeypatch, payload=None, error=None):
    """Fake requests.get. Returns a list recording each URL that was requested."""
    calls = []

    def fake_get(url, timeout=None):
        calls.append(url)
        if error:
            raise error
        return FakeResponse(payload)

    monkeypatch.setattr(app_module.requests, "get", fake_get)
    return calls


# ---------- health ----------

def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


# ---------- /api/drivers ----------

def test_drivers_fetches_and_caches(client, monkeypatch):
    calls = mock_jolpica(monkeypatch, STANDINGS_PAYLOAD)
    r = client.get("/api/drivers")
    body = r.get_json()
    assert r.status_code == 200
    assert body["season"] == "2026"
    assert [d["driver_id"] for d in body["drivers"]] == ["alpha", "bravo"]
    assert "_id" not in body["drivers"][0]
    assert body["warning"] is None

    client.get("/api/drivers")  # second call should hit the cache
    assert len(calls) == 1


def test_drivers_503_when_api_down_and_nothing_cached(client, monkeypatch):
    mock_jolpica(monkeypatch, error=requests.ConnectionError("down"))
    r = client.get("/api/drivers")
    assert r.status_code == 503
    assert "error" in r.get_json()


def test_drivers_serves_stale_cache_with_warning(client, seeded, monkeypatch):
    seeded.meta.insert_one({
        "_id": "standings", "season": "2026",
        "fetched_at": datetime.now(timezone.utc) - timedelta(hours=7),
    })
    mock_jolpica(monkeypatch, error=requests.ConnectionError("down"))
    r = client.get("/api/drivers")
    body = r.get_json()
    assert r.status_code == 200
    assert body["warning"]
    assert len(body["drivers"]) == 2


# ---------- /api/drivers/<id>/results ----------

def test_results_unknown_driver_404(client, seeded):
    r = client.get("/api/drivers/nobody/results")
    assert r.status_code == 404


def test_results_success(client, seeded, monkeypatch):
    calls = mock_jolpica(monkeypatch, RESULTS_PAYLOAD)
    r = client.get("/api/drivers/alpha/results")
    body = r.get_json()
    assert r.status_code == 200
    assert body["driver_id"] == "alpha"
    assert body["results"][0] == {
        "race": "Australian Grand Prix", "round": 1, "grid": 2,
        "position": 2, "points": 18.0, "status": "Finished",
    }
    assert "drivers/alpha/results" in calls[0]


def test_results_503_when_api_fails(client, seeded, monkeypatch):
    mock_jolpica(monkeypatch, error=requests.ConnectionError("down"))
    r = client.get("/api/drivers/alpha/results")
    assert r.status_code == 503


# ---------- favorites CRUD ----------

def test_favorites_list_starts_empty(client):
    r = client.get("/api/favorites")
    assert r.status_code == 200
    assert r.get_json()["favorites"] == []


def test_add_favorite_and_list_it(client, seeded):
    r = client.post("/api/favorites", json={"driver_id": "alpha", "note": "  my pick  "})
    assert r.status_code == 201
    assert r.get_json()["note"] == "my pick"  # whitespace trimmed
    favs = client.get("/api/favorites").get_json()["favorites"]
    assert [f["driver_id"] for f in favs] == ["alpha"]


def test_add_favorite_requires_driver_id(client, seeded):
    assert client.post("/api/favorites", json={}).status_code == 400
    assert client.post("/api/favorites", json={"driver_id": 5}).status_code == 400


def test_add_favorite_unknown_driver_404(client, seeded):
    r = client.post("/api/favorites", json={"driver_id": "nobody"})
    assert r.status_code == 404


def test_add_favorite_duplicate_409(client, seeded):
    client.post("/api/favorites", json={"driver_id": "alpha"})
    r = client.post("/api/favorites", json={"driver_id": "alpha"})
    assert r.status_code == 409


def test_note_validation(client, seeded):
    too_long = "x" * (app_module.MAX_NOTE + 1)
    assert client.post("/api/favorites", json={"driver_id": "alpha", "note": too_long}).status_code == 400
    assert client.post("/api/favorites", json={"driver_id": "alpha", "note": 123}).status_code == 400


def test_update_favorite_note(client, seeded):
    client.post("/api/favorites", json={"driver_id": "alpha"})
    r = client.put("/api/favorites/alpha", json={"note": "updated"})
    assert r.status_code == 200
    assert r.get_json()["note"] == "updated"


def test_update_missing_favorite_404(client, seeded):
    r = client.put("/api/favorites/alpha", json={"note": "x"})
    assert r.status_code == 404


def test_delete_favorite(client, seeded):
    client.post("/api/favorites", json={"driver_id": "alpha"})
    assert client.delete("/api/favorites/alpha").status_code == 204
    assert client.delete("/api/favorites/alpha").status_code == 404