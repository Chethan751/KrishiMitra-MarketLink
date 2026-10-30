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
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.services.price_service import PriceService, compute_price_freshness


@pytest.fixture(scope="module")
def test_db_session():
    """
    Creates an isolated in-memory SQLite database populated with test crops,
    markets, and test price observations covering verification states, freshness,
    lineage, and anomalies.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()

    # Seed Crops (Tomato, Ragi, Potato - Potato will have NO prices to test empty state)
    c_tomato = Crop(
        code="tomato",
        name="Tomato",
        kannada_name="ಟೊಮ್ಯಾಟೊ",
        category="Vegetables",
        is_active=True,
        source="Karnataka State Horticulture Department",
        verification_status="verified",
    )
    c_ragi = Crop(
        code="ragi",
        name="Finger Millet (Ragi)",
        kannada_name="ರಾಗಿ",
        category="Cereals",
        is_active=True,
        source="Karnataka State Department of Agriculture",
        verification_status="verified",
    )
    c_potato = Crop(
        code="potato",
        name="Potato",
        kannada_name="ಆಲೂಗಡ್ಡೆ",
        category="Vegetables",
        is_active=True,
        source="Karnataka State Horticulture Department",
        verification_status="verified",
    )
    session.add_all([c_tomato, c_ragi, c_potato])
    session.commit()

    # Seed Markets
    m_kolar = Market(
        code="kolar-apmc",
        name="Kolar APMC Market",
        kannada_name="ಕೋಲಾರ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ",
        district="Kolar",
        taluk="Kolar",
        state="Karnataka",
        latitude=Decimal("13.1362"),
        longitude=Decimal("78.1292"),
        is_apmc_registered=True,
        market_type="principal_market_yard",
        is_active=True,
        verification_status="verified",
    )
    m_yes = Market(
        code="yeshwanthpur-apmc",
        name="Yeshwanthpur APMC Market",
        kannada_name="ಯಶವಂತಪುರ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ",
        district="Bengaluru Urban",
        taluk="Bengaluru North",
        state="Karnataka",
        latitude=Decimal("13.02345"),
        longitude=Decimal("77.55012"),
        is_apmc_registered=True,
        market_type="principal_market_yard",
        is_active=True,
        verification_status="verified",
    )
    m_mysuru = Market(
        code="mysuru-bandipalya-apmc",
        name="Mysuru (Bandipalya) APMC Market",
        kannada_name="ಮೈಸೂರು (ಬಂಡಿಪಾಳ್ಯ) ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ",
        district="Mysuru",
        taluk="Mysuru",
        state="Karnataka",
        latitude=Decimal("12.2812"),
        longitude=Decimal("76.6698"),
        is_apmc_registered=True,
        market_type="principal_market_yard",
        is_active=True,
        verification_status="verified",
    )
    m_hubballi = Market(
        code="hubballi-apmc",
        name="Hubballi APMC Market",
        kannada_name="ಹುಬ್ಬಳ್ಳಿ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ",
        district="Dharwad",
        taluk="Hubballi",
        state="Karnataka",
        latitude=Decimal("15.3647"),
        longitude=Decimal("75.1240"),
        is_apmc_registered=True,
        market_type="principal_market_yard",
        is_active=True,
        verification_status="verified",
    )
    session.add_all([m_kolar, m_yes, m_mysuru, m_hubballi])
    session.commit()

    today = datetime.date.today()
    day_minus_1 = today - datetime.timedelta(days=1)
    day_minus_3 = today - datetime.timedelta(days=3)
    day_minus_10 = today - datetime.timedelta(days=10)

    # 1. Verified observation for Tomato at Kolar (Today)
    p_tom_kol_today = MarketPrice(
        crop_id=c_tomato.id,
        crop_name=c_tomato.name,
        variety="Hybrid",
        grade="FAQ",
        market_id=m_kolar.id,
        market_name=m_kolar.name,
        district=m_kolar.district,
        min_price=Decimal("1200.00"),
        max_price=Decimal("1800.00"),
        modal_price=Decimal("1550.00"),
        unit="₹/Quintal",
        currency="INR",
        arrival_volume=Decimal("450.50"),
        arrival_unit="Tonnes",
        source="AGMARKNET",
        reported_date=today,
        verification_status="verified",
    )

    # 2. Verified observation for Tomato at Kolar (3 days ago - historical)
    p_tom_kol_past = MarketPrice(
        crop_id=c_tomato.id,
        crop_name=c_tomato.name,
        variety="Hybrid",
        grade="FAQ",
        market_id=m_kolar.id,
        market_name=m_kolar.name,
        district=m_kolar.district,
        min_price=Decimal("1100.00"),
        max_price=Decimal("1700.00"),
        modal_price=Decimal("1400.00"),
        unit="₹/Quintal",
        currency="INR",
        source="AGMARKNET",
        reported_date=day_minus_3,
        verification_status="verified",
    )

    # 3. Verified observation for Tomato at Yeshwanthpur (Yesterday - higher modal)
    p_tom_yes = MarketPrice(
        crop_id=c_tomato.id,
        crop_name=c_tomato.name,
        variety="Hybrid",
        grade="FAQ",
        market_id=m_yes.id,
        market_name=m_yes.name,
        district=m_yes.district,
        min_price=Decimal("1400.00"),
        max_price=Decimal("2000.00"),
        modal_price=Decimal("1800.00"),
        unit="₹/Quintal",
        currency="INR",
        arrival_volume=Decimal("320.00"),
        arrival_unit="Tonnes",
        source="Karnataka ReMS",
        reported_date=day_minus_1,
        verification_status="verified",
    )

    # 4. Verified observation for Tomato at Mysuru (stale - 10 days ago)
    p_tom_mys = MarketPrice(
        crop_id=c_tomato.id,
        crop_name=c_tomato.name,
        variety="Hybrid",
        grade="FAQ",
        market_id=m_mysuru.id,
        market_name=m_mysuru.name,
        district=m_mysuru.district,
        min_price=Decimal("1300.00"),
        max_price=Decimal("1900.00"),
        modal_price=Decimal("1600.00"),
        unit="₹/Quintal",
        currency="INR",
        source="AGMARKNET",
        reported_date=day_minus_10,
        verification_status="verified",
    )

    # 5. Verified observation for Ragi at Kolar (Null variety and grade preserved)
    p_rag_kol = MarketPrice(
        crop_id=c_ragi.id,
        crop_name=c_ragi.name,
        variety=None,
        grade=None,
        market_id=m_kolar.id,
        market_name=m_kolar.name,
        district=m_kolar.district,
        min_price=None,
        max_price=None,
        modal_price=Decimal("3250.00"),
        unit="₹/Quintal",
        currency="INR",
        source="Karnataka ReMS",
        reported_date=today,
        verification_status="verified",
    )

    # 6. PENDING VERIFICATION observation (must NOT appear in public farmer responses)
    p_pending = MarketPrice(
        crop_id=c_tomato.id,
        crop_name=c_tomato.name,
        variety="Local",
        grade="FAQ",
        market_id=m_kolar.id,
        market_name=m_kolar.name,
        district=m_kolar.district,
        min_price=Decimal("900.00"),
        max_price=Decimal("1300.00"),
        modal_price=Decimal("1100.00"),
        unit="₹/Quintal",
        currency="INR",
        source="Citizen Report",
        reported_date=today,
        verification_status="pending_verification",
    )

    # 7. FLAGGED ANOMALY observation (must NOT appear in public farmer responses)
    p_anomaly = MarketPrice(
        crop_id=c_tomato.id,
        crop_name=c_tomato.name,
        variety="Hybrid",
        grade="FAQ",
        market_id=m_yes.id,
        market_name=m_yes.name,
        district=m_yes.district,
        min_price=Decimal("50.00"),
        max_price=Decimal("99999.00"),
        modal_price=Decimal("50000.00"),
        unit="₹/Quintal",
        currency="INR",
        source="AGMARKNET",
        reported_date=today,
        verification_status="flagged_anomaly",
        anomaly_reason="Price exceeds historical 99th percentile spike boundary",
    )

    # 8. REJECTED observation (must NOT appear in public farmer responses)
    p_rejected = MarketPrice(
        crop_id=c_ragi.id,
        crop_name=c_ragi.name,
        variety="Local",
        grade="FAQ",
        market_id=m_yes.id,
        market_name=m_yes.name,
        district=m_yes.district,
        min_price=Decimal("100.00"),
        max_price=Decimal("200.00"),
        modal_price=Decimal("150.00"),
        unit="₹/Quintal",
        currency="INR",
        source="Unverified Bulletin",
        reported_date=today,
        verification_status="rejected",
    )

    # 9. SUPERSEDED historical observation replaced by corrective record
    p_superseded = MarketPrice(
        crop_id=c_tomato.id,
        crop_name=c_tomato.name,
        variety="Local",
        grade="FAQ",
        market_id=m_mysuru.id,
        market_name=m_mysuru.name,
        district=m_mysuru.district,
        min_price=Decimal("1000.00"),
        max_price=Decimal("1500.00"),
        modal_price=Decimal("1200.00"),
        unit="₹/Quintal",
        currency="INR",
        source="AGMARKNET",
        reported_date=day_minus_1,
        verification_status="superseded",
        superseded_by_id=1,
    )

    # 10. Verified observation with mismatched unit (₹/Kg) at Hubballi to test comparison error handling
    p_tom_hub_kg = MarketPrice(
        crop_id=c_tomato.id,
        crop_name=c_tomato.name,
        variety="Hybrid",
        grade="FAQ",
        market_id=m_hubballi.id,
        market_name=m_hubballi.name,
        district=m_hubballi.district,
        min_price=Decimal("12.00"),
        max_price=Decimal("18.00"),
        modal_price=Decimal("15.00"),
        unit="₹/Kg",
        currency="INR",
        source="Retail Board",
        reported_date=today,
        verification_status="verified",
    )

    session.add_all([
        p_tom_kol_today,
        p_tom_kol_past,
        p_tom_yes,
        p_tom_mys,
        p_rag_kol,
        p_pending,
        p_anomaly,
        p_rejected,
        p_superseded,
        p_tom_hub_kg,
    ])
    session.commit()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def api_client(test_db_session):
    """FastAPI TestClient overriding get_db to the test database session."""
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
# 1. EMPTY RESULTS & FILTERING TESTS
# ==============================================================================

def test_list_prices_empty_crop(api_client):
    """When querying a crop with no prices (Potato), returns empty items with 0 total."""
    res = api_client.get("/api/v1/prices?crop_code=potato")
    assert res.status_code == 200
    data = res.json()
    assert data["items"] == []
    assert data["pagination"]["total"] == 0
    assert data["pagination"]["total_pages"] == 0
    assert data["pagination"]["has_next"] is False
    assert data["pagination"]["has_previous"] is False


def test_latest_prices_empty_district(api_client):
    """When querying a district with no prices, returns empty items with 0 total."""
    res = api_client.get("/api/v1/prices/latest?district=Chamarajanagar")
    assert res.status_code == 200
    data = res.json()
    assert data["items"] == []
    assert data["pagination"]["total"] == 0


def test_latest_for_crop_without_prices(api_client):
    """When querying an existing crop that has no reported prices, returns empty list."""
    res = api_client.get("/api/v1/prices/latest/crop/potato")
    assert res.status_code == 200
    assert res.json() == []


def test_get_price_by_id_not_found(api_client):
    """Querying a non-existent price ID returns 404."""
    res = api_client.get("/api/v1/prices/99999")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_latest_for_crop_not_found(api_client):
    """Querying latest prices for unknown crop code returns 404."""
    res = api_client.get("/api/v1/prices/latest/crop/nonexistent-crop")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_latest_for_market_not_found(api_client):
    """Querying latest prices for unknown market code returns 404."""
    res = api_client.get("/api/v1/prices/latest/market/nonexistent-market")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


# ==============================================================================
# 2. FRESHNESS CALCULATION UNIT TESTS
# ==============================================================================

def test_compute_freshness_logic():
    """Validates the business thresholds for dynamic freshness evaluation."""
    today = datetime.date(2026, 10, 30)

    # 0 days elapsed -> Fresh
    f0 = compute_price_freshness(reported_date=datetime.date(2026, 10, 30), as_of=today)
    assert f0.status == "fresh"
    assert f0.badge == "🟢 Fresh"
    assert f0.kannada_label == "ಇಂದಿನ ದರ"
    assert f0.days_elapsed == 0

    # 1 day elapsed -> Fresh
    f1 = compute_price_freshness(reported_date=datetime.date(2026, 10, 29), as_of=today)
    assert f1.status == "fresh"
    assert f1.days_elapsed == 1

    # 2 days elapsed -> Delayed
    f2 = compute_price_freshness(reported_date=datetime.date(2026, 10, 28), as_of=today)
    assert f2.status == "delayed"
    assert f2.badge == "🟡 Delayed"
    assert f2.kannada_label == "ವಿಳಂಬಿತ ದರ"
    assert f2.days_elapsed == 2

    # 4 days elapsed -> Delayed
    f4 = compute_price_freshness(reported_date=datetime.date(2026, 10, 26), as_of=today)
    assert f4.status == "delayed"
    assert f4.days_elapsed == 4

    # 5 days elapsed -> Stale
    f5 = compute_price_freshness(reported_date=datetime.date(2026, 10, 25), as_of=today)
    assert f5.status == "stale"
    assert f5.badge == "🔴 Stale"
    assert f5.kannada_label == "ಹಳೆಯ ದರ"
    assert f5.days_elapsed == 5


# ==============================================================================
# 3. FARMER-FACING EXCLUSION INVARIANT & WINDOW RANKING
# ==============================================================================

def test_public_endpoints_strictly_exclude_unverified_and_superseded(api_client):
    """
    Critical Invariant:
    Public farmer-facing listings must ONLY return verification_status == 'verified'
    and superseded_by_id IS NULL.
    Pending, anomaly, rejected, and superseded records MUST be excluded.
    """
    res = api_client.get("/api/v1/prices?page_size=50")
    assert res.status_code == 200
    data = res.json()

    for item in data["items"]:
        assert item["verification_status"] == "verified"
        assert item["superseded_by_id"] is None

    # Total verified non-superseded count: 6 (Tomato Kolar Today, Tomato Kolar Past, Tomato Yesh, Tomato Mys, Ragi Kolar, Tomato Hubballi)
    assert data["pagination"]["total"] == 6


def test_latest_prices_windowed_partition(api_client):
    """
    Tests that /prices/latest returns only the newest verified price per (crop, market).
    For (Tomato, Kolar), it should return today's price (1550.00), NOT past price (1400.00).
    Total unique pairs: (Tomato, Kolar), (Tomato, Yeshwanthpur), (Tomato, Mysuru), (Tomato, Hubballi), (Ragi, Kolar) = 5.
    """
    res = api_client.get("/api/v1/prices/latest")
    assert res.status_code == 200
    data = res.json()
    assert data["pagination"]["total"] == 5

    # Verify that Tomato at Kolar is the newest observation
    kolar_tom = next(
        item for item in data["items"]
        if item["crop_code"] == "tomato" and item["market_code"] == "kolar-apmc"
    )
    assert Decimal(str(kolar_tom["modal_price"])) == Decimal("1550.00")


def test_get_price_by_id_success(api_client):
    """Retrieves an existing verified price by ID with all embedded relations and freshness."""
    res = api_client.get("/api/v1/prices/1")
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == 1
    assert data["crop_code"] == "tomato"
    assert data["market_code"] == "kolar-apmc"
    assert data["crop"]["name"] == "Tomato"
    assert data["market"]["district"] == "Kolar"
    assert "freshness" in data
    assert data["freshness"]["status"] == "fresh"


def test_null_price_and_variety_preservation(api_client):
    """
    Validates that:
    - Missing min_price / max_price remain None/null (never converted to 0.0).
    - Unstated variety remains None/null (never defaulted to 'General').
    """
    res = api_client.get("/api/v1/prices?crop_code=ragi")
    assert res.status_code == 200
    data = res.json()
    assert data["pagination"]["total"] == 1
    item = data["items"][0]
    assert item["min_price"] is None
    assert item["max_price"] is None
    assert item["variety"] is None
    assert item["grade"] is None
    assert Decimal(str(item["modal_price"])) == Decimal("3250.00")


# ==============================================================================
# 4. CROSS-MANDI PRICE COMPARISON TESTS
# ==============================================================================

def test_compare_prices_success(api_client):
    """
    Compares Tomato prices across Kolar and Yeshwanthpur.
    Yeshwanthpur (1800.00) is higher than Kolar (1550.00), so Yeshwanthpur should
    have is_best_price = True and appear first.
    """
    res = api_client.get("/api/v1/prices/compare?crop_code=tomato&market_codes=kolar-apmc&market_codes=yeshwanthpur-apmc")
    assert res.status_code == 200
    data = res.json()
    assert data["crop_code"] == "tomato"
    assert data["total_compared"] == 2
    assert len(data["markets"]) == 2

    first_market = data["markets"][0]
    second_market = data["markets"][1]

    assert first_market["market_code"] == "yeshwanthpur-apmc"
    assert Decimal(str(first_market["modal_price"])) == Decimal("1800.00")
    assert first_market["is_best_price"] is True

    assert second_market["market_code"] == "kolar-apmc"
    assert Decimal(str(second_market["modal_price"])) == Decimal("1550.00")
    assert second_market["is_best_price"] is False


def test_compare_prices_unit_incompatibility_error(api_client):
    """
    Comparing Kolar (₹/Quintal) and Hubballi (₹/Kg) must fail with HTTP 400 Bad Request
    explaining that units mismatch.
    """
    res = api_client.get("/api/v1/prices/compare?crop_code=tomato&market_codes=kolar-apmc,hubballi-apmc")
    assert res.status_code == 400
    detail = res.json()["detail"].lower()
    assert "mismatched units" in detail
    assert "unit normalization required" in detail


def test_compare_prices_comma_separated_market_codes(api_client):
    """Supports comma-delimited market codes query parameter."""
    res = api_client.get("/api/v1/prices/compare?crop_code=tomato&market_codes=kolar-apmc,yeshwanthpur-apmc")
    assert res.status_code == 200
    data = res.json()
    assert data["total_compared"] == 2


def test_compare_prices_nonexistent_crop(api_client):
    """Comparing prices for a non-existent crop returns 404."""
    res = api_client.get("/api/v1/prices/compare?crop_code=nonexistent&market_codes=kolar-apmc")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_compare_prices_nonexistent_market(api_client):
    """Comparing prices with an unknown market returns 404."""
    res = api_client.get("/api/v1/prices/compare?crop_code=tomato&market_codes=nonexistent-market")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


# ==============================================================================
# 5. HISTORICAL TIME-SERIES & TRENDS TESTS
# ==============================================================================

def test_price_history_date_range_and_aggregations(api_client):
    """
    Tests historical price observations and summary statistics (min, max, avg).
    Tomato at Kolar has two verified observations:
    - 3 days ago: 1400.00
    - Today: 1550.00
    """
    today = datetime.date.today()
    from_date = today - datetime.timedelta(days=7)

    res = api_client.get(
        f"/api/v1/prices/history?crop_code=tomato&market_code=kolar-apmc&date_from={from_date.isoformat()}&date_to={today.isoformat()}"
    )
    assert res.status_code == 200
    data = res.json()
    assert data["crop_code"] == "tomato"
    assert data["market_code"] == "kolar-apmc"
    assert data["total_observations"] == 2
    assert Decimal(str(data["min_recorded_modal"])) == Decimal("1400.00")
    assert Decimal(str(data["max_recorded_modal"])) == Decimal("1550.00")
    assert Decimal(str(data["avg_recorded_modal"])) == Decimal("1475.00")

    # Chronologically ascending order
    assert data["items"][0]["modal_price"] == "1400.00"
    assert data["items"][1]["modal_price"] == "1550.00"


def test_price_history_invalid_date_order(api_client):
    """When date_from is after date_to, history endpoint returns 400 Bad Request."""
    res = api_client.get(
        "/api/v1/prices/history?crop_code=tomato&market_code=kolar-apmc&date_from=2026-10-30&date_to=2026-10-01"
    )
    assert res.status_code == 400
    assert "cannot be after" in res.json()["detail"].lower()


# ==============================================================================
# 6. ADMINISTRATIVE REVIEW QUEUE TESTS
# ==============================================================================

def test_review_queue_retrieves_pending_and_anomalies(api_client):
    """
    Internal screening queue must retrieve observations that require verification or audit:
    pending_verification, flagged_anomaly, rejected.
    """
    res = api_client.get("/api/v1/prices/review/queue")
    assert res.status_code == 200
    data = res.json()
    assert data["pagination"]["total"] == 3  # pending, anomaly, rejected

    statuses = {item["verification_status"] for item in data["items"]}
    assert "pending_verification" in statuses
    assert "flagged_anomaly" in statuses
    assert "rejected" in statuses


def test_review_queue_filter_by_status(api_client):
    """Review queue can be filtered specifically by verification status."""
    res = api_client.get("/api/v1/prices/review/queue?status_filter=flagged_anomaly")
    assert res.status_code == 200
    data = res.json()
    assert data["pagination"]["total"] == 1
    assert data["items"][0]["verification_status"] == "flagged_anomaly"
    assert "exceeds historical 99th percentile" in data["items"][0]["anomaly_reason"]


def test_review_queue_access_denied_for_ordinary_users(api_client):
    """Ordinary users (e.g. 'farmer' or 'user') cannot access the review queue."""
    res_user = api_client.get("/api/v1/prices/review/queue", headers={"X-Role": "user"})
    assert res_user.status_code == 403
    assert "administrative reviewer" in res_user.json()["detail"].lower()

    res_farmer = api_client.get("/api/v1/prices/review/queue", headers={"X-Role": "farmer"})
    assert res_farmer.status_code == 403


def test_review_action_approve_observation(api_client):
    """Authorized reviewers can approve a pending observation into verified status."""
    # Price ID 6 is pending_verification
    # Attempt with ordinary user role -> 403 Forbidden
    res_unauth = api_client.post("/api/v1/prices/review/6/approve", headers={"X-Role": "user"})
    assert res_unauth.status_code == 403

    # Attempt with reviewer role -> 200 OK
    res = api_client.post("/api/v1/prices/review/6/approve", headers={"X-Role": "reviewer"})
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == 6
    assert data["verification_status"] == "verified"

    # Now verify that record 6 is returned on public endpoints
    res_pub = api_client.get("/api/v1/prices?crop_code=tomato")
    assert res_pub.status_code == 200
    items = res_pub.json()["items"]
    assert any(item["id"] == 6 for item in items)


def test_review_action_reject_observation(api_client):
    """Authorized reviewers can reject an observation with mandatory audit rationale."""
    # Attempt with ordinary user role -> 403 Forbidden
    res_unauth = api_client.post(
        "/api/v1/prices/review/7/reject",
        headers={"X-Role": "farmer"},
        json={"rejection_reason": "Price spike confirmed invalid by APMC secretary"}
    )
    assert res_unauth.status_code == 403

    # Attempt with reviewer role -> 200 OK
    res = api_client.post(
        "/api/v1/prices/review/7/reject",
        headers={"X-Role": "reviewer"},
        json={"rejection_reason": "Price spike confirmed invalid by APMC secretary"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == 7
    assert data["verification_status"] == "rejected"
    assert data["anomaly_reason"] == "Price spike confirmed invalid by APMC secretary"



# ==============================================================================
# 7. CORRECTION LINEAGE CYCLE DETECTION TESTS
# ==============================================================================

def test_lineage_cycle_detection(test_db_session):
    """
    Validates that PriceRepository and PriceService prevent cyclic replacement chains.
    A -> B -> A must be flagged as a cycle.
    """
    service = PriceService()

    # Self-cycle
    with pytest.raises(Exception) as excinfo:
        service.validate_correction_lineage(test_db_session, candidate_record_id=1, target_replaced_id=1)
    assert "cycle detected" in str(excinfo.value).lower()
