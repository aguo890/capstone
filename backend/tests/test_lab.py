import pytest
import requests
from typing import Dict, Any, List

# Constants based on seeded data
ADMIN_GWID = "A00000001"
PROF_GWID = "P00000001"
STUDENT_GWID = "S00000001"

# --- Test Lab CRUD/Management Endpoints ---


def test_get_room_layout(admin_session: requests.Session, api_url):
    """Verify the room layout can be retrieved."""
    response = admin_session.get(f"{api_url}/api/layout")
    # If the database functions are implemented correctly, this should pass 200
    assert response.status_code == 200
    data = response.json()
    assert "layout" in data
    assert isinstance(data["layout"], list)


def test_admin_can_update_room_layout(admin_session: requests.Session, api_url):
    """
    Verify admin can update the physical lab layout configuration.
    (Fix: Removed non-existent 'db' fixture dependency)
    """
    update_payload = [
        {"name": "Bench 10", "position_x": 10, "position_y": 10},
        {"name": "Bench 20", "position_x": 20, "position_y": 10},
    ]

    # 1. Action: Update the layout (Requires Admin due to fix)
    response = admin_session.post(f"{api_url}/api/layout/update", json=update_payload)
    assert response.status_code == 200
    assert response.json()["success"] is True

    # 2. Verification: Check if the update is visible
    check_response = admin_session.get(f"{api_url}/api/layout")
    layout_names = [item["name"] for item in check_response.json()["layout"]]
    assert "Bench 10" in layout_names
    assert "Bench 20" in layout_names


def test_student_cannot_update_room_layout(student_session: requests.Session, api_url):
    """Students should be forbidden from updating room layouts (401/403)."""
    update_payload = [{"name": "Hacker Bench", "position_x": 0, "position_y": 0}]

    # After applying the `require_admin` fix in lab.py, this should fail with 403
    response = student_session.post(f"{api_url}/api/layout/update", json=update_payload)
    assert response.status_code == 403 or response.status_code == 401


def test_get_devices_by_section_id(
    admin_session: requests.Session, api_url, managed_test_session: Dict[str, Any]
):
    """Test retrieval of device list, filtered by section (if section_id is supported)."""
    section_id = managed_test_session["section_id"]

    response = admin_session.get(
        f"{api_url}/get_devices", params={"section_id": section_id}
    )

    # Assuming database interaction succeeds
    assert response.status_code == 200
    data = response.json()
    assert "devices" in data
    assert isinstance(data["devices"], list)


# --- Simulation Endpoints Tests ---


def test_simulate_single_event(admin_session: requests.Session, api_url):
    """Test the single event simulation endpoint with default section 1 (Requires Admin)."""

    response = admin_session.post(
        f"{api_url}/api/simulate/event", params={"section_id": 1}
    )
    # Assuming database interaction succeeds
    assert response.status_code == 200
    assert (
        "success" in response.json().get("status", "").lower()
        or "simulated" in response.json().get("message", "").lower()
    )


def test_simulate_bulk_events(admin_session: requests.Session, api_url):
    """Test the bulk event simulation endpoint (Requires Admin)."""

    response = admin_session.post(
        f"{api_url}/api/simulate/bulk",
        params={"action": "login_surge", "count": 2, "section_id": 1},
    )
    # Assuming database interaction succeeds
    assert response.status_code == 200
    assert (
        "success" in response.json().get("status", "").lower()
        or "processed" in response.json().get("message", "").lower()
    )


def test_get_student_activity(admin_session: requests.Session, api_url):
    """Verify live student activity can be retrieved."""
    response = admin_session.get(f"{api_url}/api/activity/students")
    # Assuming database interaction succeeds
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_unauthenticated_cannot_simulate(api_url):
    """Simulation endpoints should require authentication (401)."""

    # Use a raw request without session/token
    response = requests.post(f"{api_url}/api/simulate/event", params={"section_id": 1})
    # Must fail with 401 due to missing auth header, as it hits `require_admin` first.
    assert response.status_code == 401


# --- Admin Action Tests ---


def test_admin_flush_lab_room(admin_session: requests.Session, api_url):
    """Test the administrative action to clear all active connections (Requires Admin)."""

    response = admin_session.post(f"{api_url}/api/admin/actions/flush_room")

    # Assuming database interaction succeeds
    assert response.status_code == 200
    assert "active connections cleared" in response.json()["message"]

    # Verification (Indirect): Check if the activity is cleared
    check_response = admin_session.get(f"{api_url}/api/activity/students")
    assert check_response.status_code == 200
    assert check_response.json() == []
