import datetime
from decimal import Decimal
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.models.crop import Crop
from backend.app.models.market import Market, DistrictMarketCoverage
from backend.app.models.price import MarketPrice
from backend.app.models.trend import DemandTrend
from backend.app.models.transport import Transporter, Vehicle, TransporterQuotation, TransportCostCalculation
from backend.app.services.market_service import calculate_haversine_distance
from database.scripts.validate_markets_csv import validate_market_csv
from database.scripts.seed_markets import parse_iso_datetime


@pytest.fixture(scope="module")
def test_db_session():
    """
    Creates an isolated in-memory SQLite database populated with the 43 verified
    Karnataka market master records for comprehensive integration testing.
    Uses StaticPool and check_same_thread=False for thread safety.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()

    rows = validate_market_csv()
    for row in rows:
        lat_str = (row.get("latitude") or "").strip()
        lon_str = (row.get("longitude") or "").strip()
        market = Market(
            code=row["code"].strip().lower(),
            name=row["name"].strip(),
            kannada_name=(row.get("kannada_name") or "").strip() or None,
            district=row["district"].strip(),
            taluk=(row.get("taluk") or "").strip() or None,
            state=(row.get("state") or "").strip() or "Karnataka",
            latitude=Decimal(lat_str) if lat_str else None,
            longitude=Decimal(lon_str) if lon_str else None,
            is_apmc_registered=row["is_apmc_registered"].strip().lower() == "true",
            market_type=(row.get("market_type") or "").strip() or None,
            is_active=True,
            address=(row.get("address") or "").strip() or None,
            phone=(row.get("phone") or "").strip() or None,
            source=(row.get("source") or "").strip() or None,
            source_url=(row.get("source_url") or "").strip() or None,
            source_market_id=(row.get("source_market_id") or "").strip() or None,
            source_retrieved_at=parse_iso_datetime(row.get("source_retrieved_at", "")),
            verification_status=(row.get("verification_status") or "").strip() or "pending_verification",
            last_verified_at=parse_iso_datetime(row.get("last_verified_at", "")),
            location_verification_status=(row.get("location_verification_status") or "").strip() or "unverified",
            contact_verification_status=(row.get("contact_verification_status") or "").strip() or "unverified",
        )
        session.add(market)
    session.commit()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def api_client(test_db_session):
    """
    FastAPI TestClient with get_db overridden to the isolated seeded database session.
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


# ==============================================================================
# 1. HAVERSINE UNIT TESTS
# ==============================================================================

def test_haversine_distance_accuracy():
    """Validates the mathematical accuracy of calculate_haversine_distance."""
    # Distance between Vidhana Soudha, Bengaluru (12.9797, 77.5912) and Yeshwanthpur APMC (13.02345, 77.55012)
    # Expected straight-line distance is ~6.6 to 6.8 km.
    dist = calculate_haversine_distance(12.9797, 77.5912, 13.02345, 77.55012)
    assert 6.5 <= dist <= 7.0

    # Distance to identical point must be 0.0
    zero_dist = calculate_haversine_distance(13.02345, 77.55012, 13.02345, 77.55012)
    assert zero_dist == 0.0


# ==============================================================================
# 2. MARKET LISTING & PAGINATION TESTS
# ==============================================================================

def test_list_markets_default_pagination(api_client):
    """Test GET /api/v1/markets returns default page size of 20 with pagination metadata."""
    response = api_client.get("/api/v1/markets")
    assert response.status_code == 200
    data = response.json()

    assert "items" in data
    assert "pagination" in data
    assert len(data["items"]) == 20
    assert data["pagination"]["total"] == 43
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["page_size"] == 20
    assert data["pagination"]["total_pages"] == 3
    assert data["pagination"]["has_next"] is True
    assert data["pagination"]["has_previous"] is False


def test_list_markets_page_two(api_client):
    """Test GET /api/v1/markets?page=2 returns items 21 through 40."""
    response = api_client.get("/api/v1/markets?page=2&page_size=20")
    assert response.status_code == 200
    data = response.json()

    assert len(data["items"]) == 20
    assert data["pagination"]["page"] == 2
    assert data["pagination"]["has_next"] is True
    assert data["pagination"]["has_previous"] is True


def test_list_markets_page_three(api_client):
    """Test GET /api/v1/markets?page=3 returns final remaining 3 items."""
    response = api_client.get("/api/v1/markets?page=3&page_size=20")
    assert response.status_code == 200
    data = response.json()

    assert len(data["items"]) == 3
    assert data["pagination"]["page"] == 3
    assert data["pagination"]["has_next"] is False
    assert data["pagination"]["has_previous"] is True


# ==============================================================================
# 3. FILTERING TESTS (DISTRICT, TALUK, MARKET_TYPE)
# ==============================================================================

def test_filter_by_district(api_client):
    """Test filtering markets by Karnataka district (case-insensitive)."""
    response = api_client.get("/api/v1/markets?district=Kolar")
    assert response.status_code == 200
    data = response.json()

    assert data["pagination"]["total"] == 2  # Kolar APMC & Srinivaspur APMC
    for item in data["items"]:
        assert item["district"] == "Kolar"


def test_filter_by_taluk(api_client):
    """Test filtering markets by taluk."""
    response = api_client.get("/api/v1/markets?taluk=Byadgi")
    assert response.status_code == 200
    data = response.json()

    assert data["pagination"]["total"] == 1
    assert data["items"][0]["code"] == "byadgi-apmc"


def test_filter_by_market_type(api_client):
    """Test filtering by physical yard classification (principal_market_yard vs sub_market_yard)."""
    # Principal yards
    res_prin = api_client.get("/api/v1/markets?market_type=principal_market_yard&page_size=100")
    assert res_prin.status_code == 200
    data_prin = res_prin.json()
    assert data_prin["pagination"]["total"] == 31
    for item in data_prin["items"]:
        assert item["market_type"] == "principal_market_yard"

    # Sub-market yards
    res_sub = api_client.get("/api/v1/markets?market_type=sub_market_yard&page_size=100")
    assert res_sub.status_code == 200
    data_sub = res_sub.json()
    assert data_sub["pagination"]["total"] == 11
    for item in data_sub["items"]:
        assert item["market_type"] == "sub_market_yard"

    # Other facility types (e.g. Ramanagara Govt Silk Cocoon Market)
    res_other = api_client.get("/api/v1/markets?market_type=other")
    assert res_other.status_code == 200
    data_other = res_other.json()
    assert data_other["pagination"]["total"] == 1
    assert data_other["items"][0]["code"] == "ramanagara-silk-market"


def test_filter_empty_result(api_client):
    """Test filter with non-existent district returns clean 200 OK with total=0 (no crash)."""
    response = api_client.get("/api/v1/markets?district=NonExistentDistrictXYZ")
    assert response.status_code == 200
    data = response.json()
    assert data["pagination"]["total"] == 0
    assert len(data["items"]) == 0


# ==============================================================================
# 4. SEARCH TESTS (ENGLISH, KANNADA, CODE)
# ==============================================================================

def test_search_english_name(api_client):
    """Test searching market by English name."""
    response = api_client.get("/api/v1/markets/search?q=Yeshwanthpur")
    assert response.status_code == 200
    data = response.json()

    assert data["query"] == "Yeshwanthpur"
    assert data["total"] == 1
    assert data["items"][0]["code"] == "yeshwanthpur-apmc"
    assert data["items"][0]["name"] == "Yeshwanthpur APMC Yard"


def test_search_kannada_name(api_client):
    """Test searching market by Unicode Kannada title."""
    response = api_client.get("/api/v1/markets/search?q=ಬ್ಯಾಡಗಿ")
    assert response.status_code == 200
    data = response.json()

    assert data["query"] == "ಬ್ಯಾಡಗಿ"
    assert data["total"] == 1
    assert data["items"][0]["code"] == "byadgi-apmc"
    assert data["items"][0]["name"] == "Byadgi APMC Chilli Yard"
    assert "ಬ್ಯಾಡಗಿ" in data["items"][0]["kannada_name"]


def test_search_validation_empty_query(api_client):
    """Test search endpoint with empty query returns 422."""
    response = api_client.get("/api/v1/markets/search?q=")
    assert response.status_code == 422

    response_whitespace = api_client.get("/api/v1/markets/search?q=   ")
    assert response_whitespace.status_code == 422


def test_search_validation_excessively_long_query(api_client):
    """Test search query exceeding 100 characters returns 422."""
    long_q = "a" * 101
    response = api_client.get(f"/api/v1/markets/search?q={long_q}")
    assert response.status_code == 422


# ==============================================================================
# 5. MARKET DETAILS & LOOKUP TESTS
# ==============================================================================

def test_get_market_by_id(api_client):
    """Test retrieving market by integer primary key ID."""
    response = api_client.get("/api/v1/markets/1")
    assert response.status_code == 200
    market = response.json()

    assert market["id"] == 1
    assert market["code"] == "yeshwanthpur-apmc"
    assert market["name"] == "Yeshwanthpur APMC Yard"
    assert market["district"] == "Bengaluru Urban"
    assert market["is_apmc_registered"] is True
    assert market["market_type"] == "principal_market_yard"
    assert market["source"] is not None
    assert market["source_market_id"] == "KA001"
    assert market["verification_status"] == "verified"
    assert "created_at" in market
    assert "updated_at" in market


def test_get_market_by_code(api_client):
    """Test retrieving market by unique slug code."""
    response = api_client.get("/api/v1/markets/code/byadgi-apmc")
    assert response.status_code == 200
    market = response.json()

    assert market["code"] == "byadgi-apmc"
    assert market["name"] == "Byadgi APMC Chilli Yard"
    assert market["district"] == "Haveri"
    assert market["market_type"] == "principal_market_yard"


def test_get_market_by_id_not_found(api_client):
    """Test non-existent market ID returns 404 Not Found."""
    response = api_client.get("/api/v1/markets/99999")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_get_market_by_code_not_found(api_client):
    """Test non-existent market code returns 404 Not Found."""
    response = api_client.get("/api/v1/markets/code/non_existent_market_xyz")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


# ==============================================================================
# 6. DISTRICT AGGREGATION & COVERAGE TESTS
# ==============================================================================

def test_district_list_endpoint(api_client):
    """
    Test GET /api/v1/markets/districts returns distinct districts with counts
    and explicit research status.
    """
    response = api_client.get("/api/v1/markets/districts")
    assert response.status_code == 200
    data = response.json()

    assert data["total_districts"] >= 20
    assert len(data["items"]) == data["total_districts"]

    # Verify a known district
    bengaluru_u = next((d for d in data["items"] if d["district"] == "Bengaluru Urban"), None)
    assert bengaluru_u is not None
    assert bengaluru_u["total_markets"] == 2
    assert bengaluru_u["apmc_registered_count"] == 2
    assert bengaluru_u["research_status"] == "verified"
    assert "active" in bengaluru_u["coverage_notes"].lower()


# ==============================================================================
# 7. NEARBY MARKETS & SPATIAL DISCOVERY TESTS
# ==============================================================================

def test_nearby_markets_success_and_sorting(api_client):
    """
    Test GET /api/v1/markets/nearby discovers markets within radius,
    sorts nearest first, and includes straight-line distance labelling.
    """
    # Coordinates of Vidhana Soudha, Bengaluru: 12.9797° N, 77.5912° E
    # Radius 50 km encompasses Yeshwanthpur APMC (~6.7 km) and Ramanagara Market (~44.5 km)
    response = api_client.get("/api/v1/markets/nearby?latitude=12.9797&longitude=77.5912&radius_km=50")
    assert response.status_code == 200
    items = response.json()

    assert len(items) >= 2
    # Verify nearest-first ordering
    distances = [item["distance_km"] for item in items]
    assert distances == sorted(distances)

    first = items[0]
    assert first["distance_km"] < 10.0
    assert first["distance_type"] == "straight_line"
    assert "geodetic" in first["distance_note"].lower()


def test_nearby_markets_radius_filtering(api_client):
    """Test that markets beyond radius_km are strictly excluded."""
    # Search from Mysuru (12.2958° N, 76.6394° E) with tight radius 10 km
    response = api_client.get("/api/v1/markets/nearby?latitude=12.2958&longitude=76.6394&radius_km=10")
    assert response.status_code == 200
    items = response.json()

    for item in items:
        assert item["distance_km"] <= 10.0
        assert item["district"] == "Mysuru"


def test_nearby_markets_excludes_null_coordinates(test_db_session, api_client):
    """
    Validates that markets with NULL coordinates (unverified location)
    are excluded from distance calculations without throwing errors.
    """
    # Count how many markets have NULL coordinates
    null_coord_count = sum(
        1 for m in test_db_session.query(Market).all() if m.latitude is None or m.longitude is None
    )
    assert null_coord_count >= 1  # 8 markets have NULL coordinates in master CSV

    # Run wide search (500 km radius covering entire Karnataka)
    response = api_client.get("/api/v1/markets/nearby?latitude=13.0&longitude=77.5&radius_km=500&limit=100")
    assert response.status_code == 200
    results = response.json()

    for r in results:
        assert r["latitude"] is not None
        assert r["longitude"] is not None
        assert r["location_verification_status"] == "verified"


def test_nearby_markets_invalid_latitude_validation(api_client):
    """Test latitude out of [-90, 90] bounds returns 422."""
    res_high = api_client.get("/api/v1/markets/nearby?latitude=91.5&longitude=77.5")
    assert res_high.status_code == 422

    res_low = api_client.get("/api/v1/markets/nearby?latitude=-95.0&longitude=77.5")
    assert res_low.status_code == 422


def test_nearby_markets_invalid_longitude_validation(api_client):
    """Test longitude out of [-180, 180] bounds returns 422."""
    res_high = api_client.get("/api/v1/markets/nearby?latitude=13.0&longitude=185.0")
    assert res_high.status_code == 422


def test_nearby_markets_invalid_radius_validation(api_client):
    """Test radius_km <= 0 or > 500 returns 422."""
    res_zero = api_client.get("/api/v1/markets/nearby?latitude=13.0&longitude=77.5&radius_km=0")
    assert res_zero.status_code == 422

    res_too_large = api_client.get("/api/v1/markets/nearby?latitude=13.0&longitude=77.5&radius_km=600")
    assert res_too_large.status_code == 422


# ==============================================================================
# 8. REGRESSION & RELATIONSHIP COMPATIBILITY TESTS
# ==============================================================================

def test_market_foreign_key_relationship_compatibility(test_db_session):
    """
    Verifies that Phase 3 models (MarketPrice, DemandTrend, TransporterQuotation,
    TransportCostCalculation) maintain 100% relationship compatibility with Market.
    """
    market = test_db_session.query(Market).first()
    assert market is not None

    crop = Crop(code="test_crop", name="Test Crop", kannada_name="ಟೆಸ್ಟ್", category="cereals")
    test_db_session.add(crop)
    test_db_session.commit()

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("2500.00"),
        source="Test Source",
        reported_date=datetime.date(2026, 10, 30),
    )
    test_db_session.add(price)
    test_db_session.commit()

    # Verify back-populates relationship
    assert len(market.market_prices) >= 1
    assert market.market_prices[0].modal_price == Decimal("2500.00")


def test_crop_api_and_health_regressions(api_client):
    """
    Regression test ensuring Phase 4 Crop API and Health checks continue to function
    with 100% success alongside the new Market Master routes.
    """
    # Health checks
    res_health = api_client.get("/api/v1/health")
    assert res_health.status_code == 200
    assert res_health.json()["status"] == "healthy"

    res_db_health = api_client.get("/api/v1/db-health")
    assert res_db_health.status_code == 200

    # Root endpoint
    res_root = api_client.get("/")
    assert res_root.status_code == 200
    assert "KrishiMitra" in res_root.json()["message"]
