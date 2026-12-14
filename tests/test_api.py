import os

os.environ["DATABASE_URL"] = "sqlite:///./test_stoic.db"
os.environ["FREE_TIER_TRADE_LIMIT"] = "3"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(engine)


def signup(client, email="a@b.co"):
    r = client.post("/api/auth/register", json={"email": email, "password": "longenough1"})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['token']}"}


TRADE = {"symbol": "XAUUSD", "side": "buy", "pnl": 120.0, "risk": 60.0}


def test_auth_required(client):
    assert client.get("/api/trades").status_code == 401


def test_duplicate_email_and_bad_login(client):
    signup(client)
    dup = client.post("/api/auth/register", json={"email": "A@b.co", "password": "longenough1"})
    assert dup.status_code == 409
    bad = client.post("/api/auth/login", json={"email": "a@b.co", "password": "wrongwrong"})
    assert bad.status_code == 401


def test_tenant_isolation(client):
    alice, bob = signup(client, "alice@x.co"), signup(client, "bob@x.co")
    tid = client.post("/api/trades", json=TRADE, headers=alice).json()["id"]
    assert client.get("/api/trades", headers=bob).json() == []
    assert client.delete(f"/api/trades/{tid}", headers=bob).status_code == 404
    assert client.delete(f"/api/trades/{tid}", headers=alice).status_code == 204


def test_free_tier_limit(client):
    h = signup(client)
    for _ in range(3):
        assert client.post("/api/trades", json=TRADE, headers=h).status_code == 201
    assert client.post("/api/trades", json=TRADE, headers=h).status_code == 402


def test_analytics_and_warning(client):
    h = signup(client)
    client.post("/api/trades", json=TRADE, headers=h)
    client.post("/api/trades", json={**TRADE, "pnl": -60, "followed_plan": False, "emotion": "revenge"}, headers=h)
    r = client.get("/api/analytics", headers=h).json()
    assert r["overall"]["count"] == 2
    assert r["last_emotion_warning"]
    assert r["equity_curve"] == [120.0, 60.0]


def test_validation(client):
    h = signup(client)
    bad = client.post("/api/trades", json={**TRADE, "risk": 0}, headers=h)
    assert bad.status_code == 422
