from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_demo_catalogue_is_marked():
    r = client.get("/operators")
    assert r.status_code == 200
    assert all(x["is_demo"] is True for x in r.json())

def test_availability_never_fabricated():
    r = client.get("/availability/1")
    assert r.status_code == 200
    assert r.json()["status"] == "UNKNOWN_NOT_CONNECTED"
