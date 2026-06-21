import pytest
import json

def test_calculate_api_valid(client):
    """Verify that calculation requests with correct parameters return a fully populated JSON schema."""
    payload = {
        "user_id": "test_user_api",
        "month_label": "2026-06",
        "distance_km": 150.0,
        "transport_mode": "petrol car",
        "electricity_kwh": 200.0,
        "efficiency_tier": "high efficiency",
        "diet_days": 30,
        "diet_type": "vegan"
    }
    response = client.post(
        "/calculate",
        data=json.dumps(payload),
        content_type="application/json"
    )
    assert response.status_code == 200
    data = response.get_json()
    assert "analytics" in data
    assert "history_summary" in data
    assert "recommendation" in data
    assert "monthly_summary" in data
    
    # Assert absence of null or empty values
    assert data["history_summary"]["previous_total"] == 0.0
    assert data["history_summary"]["historical_average"] >= 0.0
    assert len(data["history_summary"]["trend_labels"]) > 0
    assert len(data["history_summary"]["trend_values"]) > 0

def test_calculate_api_missing_fields(client):
    """Verify that calculation endpoint returns 400 Bad Request on missing fields."""
    payload = {
        "user_id": "test_user_api",
        # missing month_label and calculations
        "distance_km": 150.0,
    }
    response = client.post(
        "/calculate",
        data=json.dumps(payload),
        content_type="application/json"
    )
    assert response.status_code == 400

def test_calculate_api_invalid_values(client):
    """Verify that calculation endpoint rejects invalid types, formats or values."""
    payload = {
        "user_id": "invalid@user!!",  # invalid characters
        "month_label": "2026-06",
        "distance_km": -50.0,  # negative distance
        "transport_mode": "rocketship",  # invalid choice
        "electricity_kwh": 200.0,
        "efficiency_tier": "high efficiency",
        "diet_days": 30,
        "diet_type": "vegan"
    }
    response = client.post(
        "/calculate",
        data=json.dumps(payload),
        content_type="application/json"
    )
    assert response.status_code == 400

def test_what_if_api_no_context(client):
    """Verify that a user with no previous calculation session triggers a 400 error."""
    payload = {
        "user_id": "user_with_no_context"
    }
    response = client.post(
        "/what-if",
        data=json.dumps(payload),
        content_type="application/json"
    )
    assert response.status_code == 400

def test_what_if_api_success(client):
    """Verify that simulated what-if alternatives succeed and only output positive savings options."""
    calc_payload = {
        "user_id": "user_what_if",
        "month_label": "2026-06",
        "distance_km": 200.0,
        "transport_mode": "petrol car",
        "electricity_kwh": 300.0,
        "efficiency_tier": "low efficiency",
        "diet_days": 30,
        "diet_type": "meat-heavy"
    }
    client.post(
        "/calculate",
        data=json.dumps(calc_payload),
        content_type="application/json"
    )
    
    payload = {
        "user_id": "user_what_if"
    }
    response = client.post(
        "/what-if",
        data=json.dumps(payload),
        content_type="application/json"
    )
    assert response.status_code == 200
    data = response.get_json()
    assert "scenarios" in data
    # Ensure negative savings are filtered out
    for scenario in data["scenarios"]:
        assert scenario["savings"] > 0.0
