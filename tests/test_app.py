from fastapi.testclient import TestClient
import pytest

from src.app import app, activities

client = TestClient(app)


def test_get_activities():
    # Arrange: none (use seeded data)
    # Act
    resp = client.get("/activities")

    # Assert
    assert resp.status_code == 200
    data = resp.json()
    assert "Chess Club" in data
    assert "Programming Class" in data


def test_signup_prevents_duplicate():
    # Arrange: Chess Club already seeded with michael@mergington.edu

    # Act
    resp = client.post("/activities/Chess%20Club/signup?email=michael@mergington.edu")

    # Assert
    assert resp.status_code == 400
    body = resp.json()
    assert "already" in body["detail"].lower()


def test_signup_and_unregister_flow():
    # Arrange
    activity = "Programming Class"
    email = "test_user@example.com"
    activities.setdefault(activity, {})
    activities[activity].setdefault("participants", [])
    # Ensure clean state
    activities[activity]["participants"] = [p for p in activities[activity]["participants"] if p.lower() != email.lower()]

    # Act: signup
    signup_resp = client.post(f"/activities/{activity}/signup?email={email}")

    # Assert signup
    assert signup_resp.status_code == 200
    assert email.lower() in [p.lower() for p in activities[activity]["participants"]]

    # Act: unregister
    unregister_resp = client.delete(f"/activities/{activity}/participants?email={email}")

    # Assert unregister
    assert unregister_resp.status_code == 200
    assert email.lower() not in [p.lower() for p in activities[activity]["participants"]]


def test_capacity_enforced():
    # Arrange: create a tiny activity with capacity 2
    activity = "Tiny Activity For Test"
    activities[activity] = {
        "description": "Temp",
        "schedule": "Now",
        "max_participants": 2,
        "participants": [],
    }

    try:
        # Act
        r1 = client.post(f"/activities/{activity}/signup?email=a@x.com")
        r2 = client.post(f"/activities/{activity}/signup?email=b@x.com")
        r3 = client.post(f"/activities/{activity}/signup?email=c@x.com")

        # Assert
        assert r1.status_code == 200
        assert r2.status_code == 200
        assert r3.status_code == 400
        assert "full" in r3.json().get("detail", "").lower()
    finally:
        # Clean up
        activities.pop(activity, None)
