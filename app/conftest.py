import mongomock
import pytest

import app as app_module


@pytest.fixture
def db(monkeypatch):
    """Replace the real Mongo database with an in-memory fake for each test."""
    test_db = mongomock.MongoClient(tz_aware=True)["f1test"]
    monkeypatch.setattr(app_module, "db", test_db)
    return test_db


@pytest.fixture
def client(db):
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


@pytest.fixture
def seeded(db):
    """A database that already has two cached drivers."""
    db.drivers.insert_many([
        {"driver_id": "alpha", "name": "Ann Alpha", "team": "Team A",
         "position": 1, "points": 100.0, "wins": 3},
        {"driver_id": "bravo", "name": "Bob Bravo", "team": "Team B",
         "position": 2, "points": 80.0, "wins": 1},
    ])
    return db