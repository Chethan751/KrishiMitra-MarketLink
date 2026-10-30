from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_health_check_endpoint():
    """
    Test that GET /api/v1/health returns 200 OK and healthy status
    without requiring a live database connection.
    """
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "KrishiMitra MarketLink API"
    assert data["version"] == "0.1.0"
    assert "database_status" in data


def test_root_endpoint():
    """
    Test that GET / returns the welcome payload and health check route.
    """
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "KrishiMitra" in data["message"]
    assert data["health_check"] == "/api/v1/health"

