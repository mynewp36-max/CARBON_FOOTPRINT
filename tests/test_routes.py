import pytest

def test_health_check(client):
    """Verify that the health check endpoint returns 200 and success status."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}

def test_home_page(client):
    """Verify the home index calculator page content."""
    response = client.get("/")
    assert response.status_code == 200
    html = response.data.decode("utf-8")
    assert "Carbon Intelligence Platform" in html
    assert "User Identifier" in html

def test_about_page(client):
    """Verify the about methodology page loads successfully."""
    response = client.get("/about")
    assert response.status_code == 200
    html = response.data.decode("utf-8")
    assert "The Standard of Intelligence" in html

def test_history_page_empty(client):
    """Verify the history view with an empty database parameter."""
    response = client.get("/history")
    assert response.status_code == 200
    html = response.data.decode("utf-8")
    assert "No historical calculations found" in html

def test_history_page_search(client):
    """Verify search filter functionality on history ledger page."""
    from app import repository, FootprintRecord
    repository.add(FootprintRecord("test_auditor", "2026-06", 10.0, 20.0, 30.0, 60.0))
    
    response = client.get("/history?user_id=test_auditor")
    assert response.status_code == 200
    html = response.data.decode("utf-8")
    assert "test_auditor" in html
    assert "60.0 kg CO" in html

def test_dashboard_empty_fallback(client):
    """Verify dashboard falls back cleanly to zero values on empty repository."""
    response = client.get("/dashboard?user_id=new_user")
    assert response.status_code == 200
    html = response.data.decode("utf-8")
    assert "0.0" in html
    assert "100" in html  # Fallback Health Score is 100
    assert "Low" in html  # Fallback Risk Level is Low

def test_dashboard_with_history(client):
    """Verify dashboard processes trends and comparisons with multiple historical entries."""
    from app import repository, FootprintRecord
    repository.add(FootprintRecord("user_abc", "2026-05", 20.0, 30.0, 40.0, 90.0))
    repository.add(FootprintRecord("user_abc", "2026-06", 10.0, 15.0, 20.0, 45.0))
    
    response = client.get("/dashboard?user_id=user_abc")
    assert response.status_code == 200
    html = response.data.decode("utf-8")
    assert "45.0" in html  # Current monthly footprint
    assert "-50.0%" in html  # Trend change
    assert "trend-up" in html or "Stable" in html

def test_not_found_error_page(client):
    """Verify that a nonexistent route triggers 404 handler template."""
    response = client.get("/nonexistent-page-route-validation")
    assert response.status_code == 404
    html = response.data.decode("utf-8")
    assert "404" in html
