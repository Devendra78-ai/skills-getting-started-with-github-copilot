from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def isolated_activities():
    original_activities = deepcopy(activities)
    activities.clear()
    activities["Test Activity"] = {
        "description": "A test activity",
        "schedule": "Mondays, 3:00 PM - 4:00 PM",
        "max_participants": 10,
        "participants": ["existing@example.com"],
    }

    yield activities

    activities.clear()
    activities.update(original_activities)


def test_get_activities_returns_activity_data(client, isolated_activities):
    # Arrange
    expected = {
        "Test Activity": {
            "description": "A test activity",
            "schedule": "Mondays, 3:00 PM - 4:00 PM",
            "max_participants": 10,
            "participants": ["existing@example.com"],
        }
    }

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == expected


def test_signup_adds_a_new_participant(client, isolated_activities):
    # Arrange
    email = "new@example.com"

    # Act
    response = client.post(
        "/activities/Test%20Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": "Signed up new@example.com for Test Activity"
    }
    assert isolated_activities["Test Activity"]["participants"] == [
        "existing@example.com",
        "new@example.com",
    ]


def test_signup_rejects_a_duplicate_participant(client, isolated_activities):
    # Arrange
    email = "existing@example.com"

    # Act
    response = client.post(
        "/activities/Test%20Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert response.json() == {
        "detail": "Student already signed up for this activity"
    }
    assert isolated_activities["Test Activity"]["participants"] == [email]


def test_signup_returns_not_found_for_an_unknown_activity(client, isolated_activities):
    # Arrange
    unknown_activity = "Unknown Activity"

    # Act
    response = client.post(
        "/activities/Unknown%20Activity/signup",
        params={"email": "student@example.com"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}
    assert unknown_activity not in isolated_activities


def test_unregister_removes_a_participant(client, isolated_activities):
    # Arrange
    email = "existing@example.com"

    # Act
    response = client.delete(
        "/activities/Test%20Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered existing@example.com from Test Activity"
    }
    assert isolated_activities["Test Activity"]["participants"] == []


def test_unregister_returns_not_found_when_participant_is_not_registered(
    client, isolated_activities
):
    # Arrange
    email = "missing@example.com"

    # Act
    response = client.delete(
        "/activities/Test%20Activity/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {
        "detail": "Student not signed up for this activity"
    }
    assert isolated_activities["Test Activity"]["participants"] == [
        "existing@example.com"
    ]


def test_unregister_returns_not_found_for_an_unknown_activity(
    client, isolated_activities
):
    # Arrange
    unknown_activity = "Unknown Activity"

    # Act
    response = client.delete(
        "/activities/Unknown%20Activity/signup",
        params={"email": "student@example.com"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json() == {"detail": "Activity not found"}
    assert unknown_activity not in isolated_activities


def test_root_redirects_to_the_static_frontend(client):
    # Arrange
    expected_location = "/static/index.html"

    # Act
    response = client.get("/", follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == expected_location
