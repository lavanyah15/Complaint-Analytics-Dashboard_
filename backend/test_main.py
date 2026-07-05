# backend/test_main.py
"""End-to-end tests — run with: pytest test_main.py -v"""

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

ADMIN_HEADERS = {"x-role": "admin", "x-token": "admin123"}

SAMPLE = {
    "citizen_name": "Test Citizen",
    "phone_number": "9876543210",
    "area": "Anna Nagar",
    "complaint_type": "Road Damage",
    "priority_level": "High",
    "status": "Open",
    "assigned_department": "Public Works",
    "complaint_description": "Large pothole near bus stop.",
}

def test_home():
    r = client.get("/")
    assert r.status_code == 200
    assert "message" in r.json()

def test_get_complaints():
    r = client.get("/complaints")
    assert r.status_code == 200
    assert isinstance(r.json(), list)

def test_create_complaint_as_admin():
    r = client.post("/complaints", json=SAMPLE, headers=ADMIN_HEADERS)
    assert r.status_code == 200

def test_create_complaint_as_viewer_blocked():
    r = client.post("/complaints", json=SAMPLE,
                    headers={"x-role": "viewer", "x-token": "wrong"})
    assert r.status_code == 403

def test_invalid_status():
    bad = {**SAMPLE, "status": "Unknown"}
    r = client.post("/complaints", json=bad, headers=ADMIN_HEADERS)
    assert r.status_code == 400

def test_short_name():
    bad = {**SAMPLE, "citizen_name": "AB"}
    r = client.post("/complaints", json=bad, headers=ADMIN_HEADERS)
    assert r.status_code == 422

def test_export_csv():
    r = client.get("/export/csv")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]