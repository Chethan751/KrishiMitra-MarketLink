import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.models.crop import Crop
from database.scripts.seed_crops import load_and_validate_csv


@pytest.fixture(scope="module")
def test_db_session():
    """
    Creates an isolated in-memory database with the full 36 crop dataset
    loaded from crop_master.csv for complete integration testing.
    Uses StaticPool and check_same_thread=False for thread-safe in-memory SQLite.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()

    rows = load_and_validate_csv()
    for row in rows:
        crop = Crop(
            code=row["code"].strip().lower(),
            name=row["name"].strip(),
            kannada_name=row["kannada_name"].strip(),
            category=row["category"].strip(),
            is_active=True,
            source=(row.get("source") or "").strip() or None,
            verification_status=(row.get("verification_status") or "").strip() or None,
            scientific_name=(row.get("scientific_name") or "").strip() or None,
            source_page=(row.get("source_page") or "").strip() or None,
            kannada_source=(row.get("kannada_source") or "").strip() or None,
        )
        session.add(crop)
    session.commit()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def api_client(test_db_session):
    """
    FastAPI TestClient with get_db dependency overridden to the isolated seeded database.
    """
    def override_get_db():
        try:
            yield test_db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_list_crops_default_pagination(api_client):
    """Test GET /api/v1/crops default listing with 20 items and valid pagination metadata."""
    response = api_client.get("/api/v1/crops")
    assert response.status_code == 200
    data = response.json()

    assert "items" in data
    assert "pagination" in data
    assert len(data["items"]) == 20
    assert data["pagination"]["total"] == 36
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["page_size"] == 20
    assert data["pagination"]["total_pages"] == 2
    assert data["pagination"]["has_next"] is True
    assert data["pagination"]["has_previous"] is False


def test_list_crops_page_two(api_client):
    """Test GET /api/v1/crops?page=2 returns remaining 16 items with correct pagination flags."""
    response = api_client.get("/api/v1/crops?page=2&page_size=20")
    assert response.status_code == 200
    data = response.json()

    assert len(data["items"]) == 16
    assert data["pagination"]["page"] == 2
    assert data["pagination"]["has_next"] is False
    assert data["pagination"]["has_previous"] is True


def test_list_crops_custom_page_size(api_client):
    """Test GET /api/v1/crops?page_size=10 returns 10 items and 4 total pages."""
    response = api_client.get("/api/v1/crops?page=1&page_size=10")
    assert response.status_code == 200
    data = response.json()

    assert len(data["items"]) == 10
    assert data["pagination"]["total_pages"] == 4
    assert data["pagination"]["has_next"] is True


def test_category_filtering(api_client):
    """Test category filtering e.g. cereals, pulses, horticulture."""
    # Test cereals
    res_cereals = api_client.get("/api/v1/crops?category=cereals")
    assert res_cereals.status_code == 200
    data_cereals = res_cereals.json()
    assert data_cereals["pagination"]["total"] == 7
    for item in data_cereals["items"]:
        assert item["category"] == "cereals"

    # Test pulses (tur, bengal_gram, horse_gram, black_gram, green_gram, cowpea = 6)
    res_pulses = api_client.get("/api/v1/crops?category=pulses")
    assert res_pulses.status_code == 200
    data_pulses = res_pulses.json()
    assert data_pulses["pagination"]["total"] == 6
    for item in data_pulses["items"]:
        assert item["category"] == "pulses"


def test_search_english_name(api_client):
    """Test searching crop by English name via /search endpoint."""
    response = api_client.get("/api/v1/crops/search?q=Ragi")
    assert response.status_code == 200
    data = response.json()

    assert data["query"] == "Ragi"
    assert data["total"] >= 1
    found = next((item for item in data["items"] if item["code"] == "ragi"), None)
    assert found is not None
    assert found["name"] == "Ragi"
    assert found["kannada_name"] == "ರಾಗಿ"


def test_search_kannada_name(api_client):
    """Test searching crop by Unicode Kannada script name via /search endpoint."""
    response = api_client.get("/api/v1/crops/search?q=ಅಕ್ಕಿ")
    assert response.status_code == 200
    data = response.json()

    assert data["query"] == "ಅಕ್ಕಿ"
    assert data["total"] == 1
    item = data["items"][0]
    assert item["code"] == "rice"
    assert item["name"] == "Rice"
    assert item["kannada_name"] == "ಅಕ್ಕಿ"


def test_search_crop_code(api_client):
    """Test searching crop by alphanumeric code slug."""
    response = api_client.get("/api/v1/crops/search?q=groundnut")
    assert response.status_code == 200
    data = response.json()

    assert data["total"] == 1
    item = data["items"][0]
    assert item["code"] == "groundnut"
    assert item["name"] == "Groundnut"
    assert item["kannada_name"] == "ಶೇಂಗಾ"


def test_get_crop_by_id(api_client):
    """Test retrieving an individual crop by primary key ID."""
    # Retrieve crop ID 1 (rice)
    response = api_client.get("/api/v1/crops/1")
    assert response.status_code == 200
    crop = response.json()

    assert crop["id"] == 1
    assert crop["code"] == "rice"
    assert crop["name"] == "Rice"
    assert crop["kannada_name"] == "ಅಕ್ಕಿ"
    assert crop["category"] == "cereals"
    assert crop["source"] == "Karnataka.pdf - ICAR CAFRI 2024"
    assert crop["verification_status"] == "kannada_name_verified"
    assert crop["source_page"] == "Page 6"
    assert "Karnataka Legislative Council" in crop["kannada_source"]
    assert "created_at" in crop
    assert "updated_at" in crop


def test_get_crop_by_code(api_client):
    """Test retrieving an individual crop by code slug."""
    response = api_client.get("/api/v1/crops/code/ragi")
    assert response.status_code == 200
    crop = response.json()

    assert crop["code"] == "ragi"
    assert crop["name"] == "Ragi"
    assert crop["kannada_name"] == "ರಾಗಿ"
    assert crop["verification_status"] == "kannada_name_verified"


def test_get_crop_by_id_not_found(api_client):
    """Test retrieving a non-existent crop ID returns 404 Not Found."""
    response = api_client.get("/api/v1/crops/99999")
    assert response.status_code == 404
    data = response.json()
    assert "not found" in data["detail"].lower()


def test_get_crop_by_code_not_found(api_client):
    """Test retrieving a non-existent crop code returns 404 Not Found."""
    response = api_client.get("/api/v1/crops/code/non_existent_crop_xyz")
    assert response.status_code == 404
    data = response.json()
    assert "not found" in data["detail"].lower()


def test_search_validation_empty_query(api_client):
    """Test search endpoint with empty/whitespace query returns 422 Unprocessable Entity."""
    response = api_client.get("/api/v1/crops/search?q=")
    assert response.status_code == 422

    response_space = api_client.get("/api/v1/crops/search?q=   ")
    assert response_space.status_code == 422


def test_search_validation_excessively_long_query(api_client):
    """Test search endpoint with query exceeding 100 characters returns 422."""
    long_query = "a" * 101
    response = api_client.get(f"/api/v1/crops/search?q={long_query}")
    assert response.status_code == 422


def test_provenance_and_verification_counts(api_client):
    """
    Validates provenance completeness across all 36 crops:
    - Exactly 6 verified Kannada names
    - Exactly 30 pending verification Kannada names
    """
    response = api_client.get("/api/v1/crops?page_size=100")
    assert response.status_code == 200
    items = response.json()["items"]

    assert len(items) == 36

    verified_count = sum(1 for c in items if c["verification_status"] == "kannada_name_verified")
    pending_count = sum(
        1 for c in items if c["verification_status"] == "kannada_name_user_approved_pending_source_verification"
    )

    assert verified_count == 6
    assert pending_count == 30

    # Ensure every single record has source attribution
    for crop in items:
        assert crop["source"] is not None and len(crop["source"]) > 0
        assert crop["kannada_source"] is not None and len(crop["kannada_source"]) > 0


def test_existing_health_endpoint_still_works(api_client):
    """Validates that GET /api/v1/health continues to function as expected."""
    response = api_client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "KrishiMitra MarketLink API"


def test_existing_db_health_endpoint_still_works(api_client):
    """Validates that GET /api/v1/db-health continues to function as expected."""
    response = api_client.get("/api/v1/db-health")
    assert response.status_code == 200
    data = response.json()
    assert "database_configured" in data
    assert "database_connected" in data
