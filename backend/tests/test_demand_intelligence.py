"""
KrishiMitra MarketLink — Phase 7 Demand Trends Intelligence Tests

Covers:
  1. Arrival Model & Migration Integrity (Constraints & Partial Indexes)
  2. Upstream Arrival Parser (Unit conversion, validation, date parsing)
  3. Arrival Database Loader (Idempotency, Master resolution, duplicate protection)
  4. Demand Intelligence Engine (Single observation rule, zero fabrication, rule-based signals)
  5. API Endpoints (/overview, /crops, /crops/{code}, /markets, /compare, /coverage)
  6. Tumakuru APMC vs Tiptur APMC Decoupled Integrity & Honest Data Absence
"""

import datetime
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.ingestion.arrival_loader import ArrivalIngestionLoader
from backend.app.ingestion.arrival_parser import (
    ParsedArrivalRecord,
    normalize_arrival_unit,
    parse_upstream_arrival_record,
)
from backend.app.main import app
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.models.arrival import MarketArrival
from backend.app.services.demand_engine import DemandTrendsEngine
from backend.app.services.demand_service import DemandService


# ==============================================================================
# 1. DATABASE FIXTURE
# ==============================================================================

@pytest.fixture(scope="function")
def demand_db():
    """In-memory SQLite database pre-seeded with Master crops and markets."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSession()

    # Seed Canonical Crops
    c1 = Crop(id=1, code="ragi", name="Ragi", kannada_name="ರಾಗಿ", category="Cereals", is_active=True)
    c2 = Crop(id=2, code="potato", name="Potato", kannada_name="ಆಲೂಗಡ್ಡೆ", category="Vegetables", is_active=True)
    c3 = Crop(id=3, code="bengal_gram", name="Bengal gram", kannada_name="ಕಡಲೆ", category="Pulses", is_active=True)
    c4 = Crop(id=4, code="groundnut", name="Groundnut", kannada_name="ಕಡಲೆಕಾಯಿ", category="Oilseeds", is_active=True)

    # Seed Canonical Markets (including Tumakuru APMC and Tiptur APMC decoupled)
    m1 = Market(
        id=1,
        code="yeshwanthpur-apmc",
        name="Yeshwanthpur APMC Market",
        kannada_name="ಯಶವಂತಪುರ ಎಪಿಎಂಸಿ",
        district="Bengaluru Urban",
        taluk="Bengaluru North",
        is_apmc_registered=True,
        is_active=True,
    )
    m2 = Market(
        id=2,
        code="kolar-apmc",
        name="Kolar APMC Market",
        kannada_name="ಕೋಲಾರ ಎಪಿಎಂಸಿ",
        district="Kolar",
        taluk="Kolar",
        is_apmc_registered=True,
        is_active=True,
    )
    m7 = Market(
        id=7,
        code="tumakuru-apmc",
        name="Tumakuru APMC Market Yard",
        kannada_name="ತುಮಕೂರು ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಆವರಣ",
        district="Tumakuru",
        taluk="Tumakuru",
        is_apmc_registered=True,
        is_active=True,
    )
    m8 = Market(
        id=8,
        code="tiptur-apmc",
        name="Tiptur APMC Copra Yard",
        kannada_name="ತಿಪಟೂರು ಎಪಿಎಂಸಿ ಕೊಬ್ಬರಿ ಮಾರುಕಟ್ಟೆ",
        district="Tumakuru",
        taluk="Tiptur",
        is_apmc_registered=True,
        is_active=True,
    )

    db.add_all([c1, c2, c3, c4, m1, m2, m7, m8])
    db.commit()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(demand_db):
    """FastAPI TestClient with overridden database session."""
    def override_get_db():
        try:
            yield demand_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# ==============================================================================
# 2. ARRIVAL PARSER & UNIT NORMALIZATION TESTS
# ==============================================================================

def test_normalize_arrival_unit_tonnes():
    unit, mult = normalize_arrival_unit("Tonnes")
    assert unit == "Tonnes"
    assert mult == Decimal("1.0")

    unit, mult = normalize_arrival_unit("MT")
    assert unit == "Tonnes"
    assert mult == Decimal("1.0")


def test_normalize_arrival_unit_quintals():
    unit, mult = normalize_arrival_unit("Quintals")
    assert unit == "Tonnes"
    assert mult == Decimal("0.1")


def test_normalize_arrival_unit_incompatible():
    with pytest.raises(ValueError) as exc:
        normalize_arrival_unit("Bags")
    assert "Incompatible or unsupported" in str(exc.value)


def test_parse_upstream_arrival_record_valid():
    raw = {
        "commodity": "Ragi",
        "market": "Yeshwanthpur",
        "district": "Bengaluru Urban",
        "arrival_date": "30/10/2026",
        "arrival_quantity": "500",
        "arrival_unit": "Quintals",  # 500 Quintals = 50.00 Tonnes
        "variety": "Local",
    }
    parsed, exc = parse_upstream_arrival_record(raw)
    assert exc is None
    assert parsed is not None
    assert parsed.crop_code == "ragi"
    assert parsed.market_code == "yeshwanthpur-apmc"
    assert parsed.district == "Bengaluru Urban"
    assert parsed.arrival_quantity == Decimal("50.00")
    assert parsed.arrival_unit == "Tonnes"
    assert parsed.reported_date == datetime.date(2026, 10, 30)


def test_parse_upstream_arrival_negative_quantity_rejected():
    raw = {
        "commodity": "Ragi",
        "market": "Yeshwanthpur",
        "district": "Bengaluru Urban",
        "arrival_date": "30/10/2026",
        "arrival_quantity": "-10",
    }
    parsed, exc = parse_upstream_arrival_record(raw)
    assert parsed is None
    assert exc is not None
    assert exc.error_code == "INVALID_ARRIVAL_CONSTRAINT"


def test_parse_upstream_arrival_unmapped_commodity():
    raw = {
        "commodity": "UnknownExoticFruit123",
        "market": "Yeshwanthpur",
        "district": "Bengaluru Urban",
        "arrival_date": "30/10/2026",
        "arrival_quantity": "100",
    }
    parsed, exc = parse_upstream_arrival_record(raw)
    assert parsed is None
    assert exc is not None
    assert exc.error_code == "UNMAPPED_COMMODITY"


# ==============================================================================
# 3. ARRIVAL LOADER & IDEMPOTENCY TESTS
# ==============================================================================

def test_arrival_loader_idempotent(demand_db):
    loader = ArrivalIngestionLoader()

    rec1 = ParsedArrivalRecord(
        crop_code="ragi",
        crop_name="Ragi",
        market_code="yeshwanthpur-apmc",
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        variety=None,
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("120.50"),
        arrival_unit="Tonnes",
        source="Karnataka ReMS",
    )

    # First load
    res1 = loader.load_records(demand_db, [rec1], verification_status="verified")
    assert res1.inserted_records == 1
    assert res1.duplicate_records == 0

    # Second load with identical key (must detect duplicate and skip)
    res2 = loader.load_records(demand_db, [rec1], verification_status="verified")
    assert res2.inserted_records == 0
    assert res2.duplicate_records == 1

    # Verify database contains exactly 1 row
    db_count = demand_db.scalar(select(func.count(MarketArrival.id)))
    assert db_count == 1


# ==============================================================================
# 4. DEMAND INTELLIGENCE ENGINE TESTS
# ==============================================================================

def test_demand_engine_zero_observations(demand_db):
    """When zero records exist for a crop, reports 'no_data' without fabricating data."""
    engine = DemandTrendsEngine()
    report = engine.evaluate_crop_demand(demand_db, crop_id=1)  # Ragi

    assert report.inferred_intelligence.demand_signal == "no_data"
    assert report.inferred_intelligence.data_sufficiency_status == "no_data"
    assert report.observed_facts.latest_modal_price is None
    assert report.observed_facts.latest_arrival_quantity is None
    assert report.derived_metrics.sample_size == 0


def test_demand_engine_single_observation_rule(demand_db):
    """
    Mandatory Rule 3: Never describe a single observation as an increasing/decreasing trend.
    Must return 'single_observation_only' and None for rate of change deltas.
    """
    engine = DemandTrendsEngine()

    p = MarketPrice(
        crop_id=1,
        crop_name="Ragi",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        modal_price=Decimal("3200.00"),
        reported_date=datetime.date(2026, 10, 30),
        source="AGMARKNET",
        verification_status="verified",
    )
    demand_db.add(p)
    demand_db.commit()

    report = engine.evaluate_crop_demand(demand_db, crop_id=1)

    assert report.inferred_intelligence.demand_signal == "single_observation_only"
    assert report.inferred_intelligence.data_sufficiency_status == "single_observation_only"
    assert report.derived_metrics.price_change_percentage is None
    assert report.derived_metrics.arrival_change_percentage is None
    assert report.observed_facts.latest_modal_price == Decimal("3200.00")
    assert "single observation represents a point-in-time baseline" in report.inferred_intelligence.rationale


def test_demand_engine_multi_session_delta(demand_db):
    """With two distinct trade dates, accurately calculates price delta and rule-based signal."""
    engine = DemandTrendsEngine()

    p1 = MarketPrice(
        crop_id=1,
        crop_name="Ragi",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        modal_price=Decimal("3000.00"),
        reported_date=datetime.date(2026, 10, 20),
        source="AGMARKNET",
        verification_status="verified",
    )
    p2 = MarketPrice(
        crop_id=1,
        crop_name="Ragi",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        modal_price=Decimal("3300.00"),  # +10% price delta
        reported_date=datetime.date(2026, 10, 30),
        source="AGMARKNET",
        verification_status="verified",
    )
    demand_db.add_all([p1, p2])
    demand_db.commit()

    report = engine.evaluate_crop_demand(demand_db, crop_id=1)

    assert report.inferred_intelligence.data_sufficiency_status == "sufficient"
    assert report.derived_metrics.price_change_percentage == Decimal("10.0")
    assert report.inferred_intelligence.demand_signal == "firm_price_trend"
    assert report.observed_facts.latest_modal_price == Decimal("3300.00")


# ==============================================================================
# 5. FASTAPI API ROUTE TESTS
# ==============================================================================

def test_api_demand_overview(client, demand_db):
    # Add a verified price
    p = MarketPrice(
        crop_id=1,
        crop_name="Ragi",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        modal_price=Decimal("3200.00"),
        reported_date=datetime.date(2026, 10, 30),
        source="AGMARKNET",
        verification_status="verified",
    )
    demand_db.add(p)
    demand_db.commit()

    resp = client.get("/api/v1/demand/overview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_canonical_crops"] == 4
    assert data["reporting_crops_count"] == 1
    assert data["latest_reporting_date"] == "2026-10-30"
    assert "data_reality_note" in data
    assert "single_observation_only" in data["data_sufficiency_breakdown"]


def test_api_demand_crops_list(client, demand_db):
    resp = client.get("/api/v1/demand/crops")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 4
    assert len(data["items"]) == 4
    crop_codes = [it["crop_code"] for it in data["items"]]
    assert "ragi" in crop_codes


def test_api_demand_single_crop(client, demand_db):
    resp = client.get("/api/v1/demand/crops/ragi")
    assert resp.status_code == 200
    data = resp.json()
    assert data["crop_code"] == "ragi"
    assert data["crop_name"] == "Ragi"
    assert data["crop_kannada_name"] == "ರಾಗಿ"


def test_api_demand_single_crop_404(client):
    resp = client.get("/api/v1/demand/crops/nonexistent_crop_xyz")
    assert resp.status_code == 404


def test_api_demand_markets_decoupled(client, demand_db):
    """Verifies Tumakuru APMC and Tiptur APMC remain distinctly listed."""
    resp = client.get("/api/v1/demand/markets")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 4

    market_codes = {it["market_code"] for it in data["items"]}
    assert "tumakuru-apmc" in market_codes
    assert "tiptur-apmc" in market_codes

    # Check Tumakuru market properties
    tumakuru_item = next(it for it in data["items"] if it["market_code"] == "tumakuru-apmc")
    assert tumakuru_item["district"] == "Tumakuru"
    assert tumakuru_item["has_active_observations"] is False
    assert tumakuru_item["data_sufficiency_status"] == "no_data"


def test_api_demand_compare_markets(client, demand_db):
    p1 = MarketPrice(
        crop_id=1,
        crop_name="Ragi",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        modal_price=Decimal("3000.00"),
        reported_date=datetime.date(2026, 10, 30),
        source="AGMARKNET",
        verification_status="verified",
    )
    p2 = MarketPrice(
        crop_id=1,
        crop_name="Ragi",
        market_id=2,
        market_name="Kolar APMC",
        district="Kolar",
        modal_price=Decimal("3200.00"),
        reported_date=datetime.date(2026, 10, 30),
        source="AGMARKNET",
        verification_status="verified",
    )
    demand_db.add_all([p1, p2])
    demand_db.commit()

    resp = client.get("/api/v1/demand/compare?crop_code=ragi")
    assert resp.status_code == 200
    data = resp.json()
    assert data["crop_code"] == "ragi"
    assert data["markets_compared_count"] == 2
    assert Decimal(str(data["mean_modal_price"])) == Decimal("3100.00")
    assert len(data["items"]) == 2


def test_api_demand_coverage_audit(client, demand_db):
    resp = client.get("/api/v1/demand/coverage")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_districts"] == 31
    assert "tumakuru_diagnostic_note" in data
    assert "Tumakuru District Coverage Status" in data["tumakuru_diagnostic_note"]
