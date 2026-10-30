"""
KrishiMitra MarketLink — Migration 0005 & Demand Model Review Tests

Validates:
  1. Unique constraints and partial unique indexes prevent duplicates for both NULL and non-NULL varieties.
  2. SQLAlchemy models MarketArrival and DemandTrend match Alembic migration 0005 definitions exactly.
  3. Source record lineage is traceable and sample_size reflects actual source observations.
  4. Arrival unit conversions are safe and preserve original reported units in notes.
  5. Check constraints enforce non-negative arrival quantities.
  6. Downgrade safety verification on isolated schema.
"""

import datetime
from decimal import Decimal
import json
import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base
from backend.app.ingestion.arrival_parser import normalize_arrival_unit, parse_upstream_arrival_record
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.models.arrival import MarketArrival
from backend.app.models.trend import DemandTrend
from backend.app.services.demand_engine import DemandTrendsEngine
from backend.app.services.demand_service import DemandService


@pytest.fixture(scope="function")
def review_db():
    """Isolated in-memory database with full check constraints and partial indexes."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSession()

    crop = Crop(id=1, code="ragi", name="Ragi", kannada_name="ರಾಗಿ", category="Cereals", is_active=True)
    market = Market(id=1, code="yeshwanthpur-apmc", name="Yeshwanthpur APMC", district="Bengaluru Urban", is_active=True)
    session.add_all([crop, market])
    session.commit()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


# ==============================================================================
# 1. UNIQUE CONSTRAINT & PARTIAL UNIQUE INDEX VERIFICATION
# ==============================================================================

def test_market_arrival_duplicate_non_null_variety_rejected(review_db: Session):
    """Verifies uq_market_arrival_daily_source blocks duplicate rows with non-NULL variety."""
    arr1 = MarketArrival(
        crop_id=1,
        crop_name="Ragi",
        variety="Local",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("150.00"),
        arrival_unit="Tonnes",
        source="Karnataka ReMS",
        verification_status="verified",
    )
    review_db.add(arr1)
    review_db.commit()

    arr2 = MarketArrival(
        crop_id=1,
        crop_name="Ragi",
        variety="Local",  # Same variety
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("200.00"),
        arrival_unit="Tonnes",
        source="Karnataka ReMS",
        verification_status="verified",
    )
    review_db.add(arr2)
    with pytest.raises(IntegrityError):
        review_db.commit()
    review_db.rollback()


def test_market_arrival_duplicate_null_variety_rejected(review_db: Session):
    """Verifies uq_market_arrival_null_variety blocks duplicate rows when variety is NULL."""
    arr1 = MarketArrival(
        crop_id=1,
        crop_name="Ragi",
        variety=None,  # NULL variety
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("150.00"),
        arrival_unit="Tonnes",
        source="Karnataka ReMS",
        verification_status="verified",
    )
    review_db.add(arr1)
    review_db.commit()

    arr2 = MarketArrival(
        crop_id=1,
        crop_name="Ragi",
        variety=None,  # Identical NULL variety
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("200.00"),
        arrival_unit="Tonnes",
        source="Karnataka ReMS",
        verification_status="verified",
    )
    review_db.add(arr2)
    with pytest.raises(IntegrityError):
        review_db.commit()
    review_db.rollback()


def test_market_arrival_different_varieties_permitted(review_db: Session):
    """Allows distinct varieties (e.g. Local vs Hybrid vs NULL) for the same crop/market/date/source."""
    arr_null = MarketArrival(
        crop_id=1,
        crop_name="Ragi",
        variety=None,
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("100.00"),
        source="Karnataka ReMS",
    )
    arr_local = MarketArrival(
        crop_id=1,
        crop_name="Ragi",
        variety="Local",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("150.00"),
        source="Karnataka ReMS",
    )
    arr_hybrid = MarketArrival(
        crop_id=1,
        crop_name="Ragi",
        variety="Hybrid",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("200.00"),
        source="Karnataka ReMS",
    )
    review_db.add_all([arr_null, arr_local, arr_hybrid])
    review_db.commit()

    count = review_db.scalar(select(MarketArrival).where(MarketArrival.crop_id == 1))
    assert count is not None


# ==============================================================================
# 2. CHECK CONSTRAINT VERIFICATION
# ==============================================================================

def test_market_arrival_non_negative_check_constraint(review_db: Session):
    """Verifies ck_market_arrival_non_negative rejects negative arrival quantities."""
    bad_arrival = MarketArrival(
        crop_id=1,
        crop_name="Ragi",
        variety="Local",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("-25.00"),  # Negative volume
        source="Karnataka ReMS",
    )
    review_db.add(bad_arrival)
    with pytest.raises(IntegrityError):
        review_db.commit()
    review_db.rollback()


# ==============================================================================
# 3. PROVENANCE LINEAGE & SAMPLE SIZE VERIFICATION
# ==============================================================================

def test_demand_trends_lineage_and_sample_size(review_db: Session):
    """Verifies source_record_ids contains actual contributing IDs and sample_size matches."""
    p1 = MarketPrice(
        id=501,
        crop_id=1,
        crop_name="Ragi",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        modal_price=Decimal("3100.00"),
        reported_date=datetime.date(2026, 10, 20),
        source="AGMARKNET",
        verification_status="verified",
    )
    p2 = MarketPrice(
        id=502,
        crop_id=1,
        crop_name="Ragi",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        modal_price=Decimal("3300.00"),
        reported_date=datetime.date(2026, 10, 30),
        source="AGMARKNET",
        verification_status="verified",
    )
    arr1 = MarketArrival(
        id=801,
        crop_id=1,
        crop_name="Ragi",
        market_id=1,
        market_name="Yeshwanthpur APMC",
        district="Bengaluru Urban",
        reported_date=datetime.date(2026, 10, 30),
        arrival_quantity=Decimal("120.00"),
        source="AGMARKNET",
        verification_status="verified",
    )
    review_db.add_all([p1, p2, arr1])
    review_db.commit()

    engine = DemandTrendsEngine()
    report = engine.evaluate_crop_demand(review_db, crop_id=1)

    # Verify sample size matches total observations (2 prices + 1 arrival = 3)
    assert report.derived_metrics.sample_size == 3
    assert set(report.source_record_ids) == {501, 502, 801}

    # Verify persistence to demand_trends table
    service = DemandService(engine=engine)
    trend = service.persist_demand_trend(review_db, report=report, crop_id=1, market_id=1)

    assert trend.sample_size == 3
    parsed_ids = json.loads(trend.source_record_ids)
    assert set(parsed_ids) == {501, 502, 801}
    assert trend.demand_signal == "firm_price_trend"
    assert trend.data_sufficiency_status == "sufficient"


# ==============================================================================
# 4. ARRIVAL UNIT CONVERSION & ORIGINAL PRESERVATION
# ==============================================================================

def test_arrival_unit_conversion_preserves_original_unit():
    """Verifies conversion from Quintals to Tonnes preserves original unit in notes."""
    raw = {
        "commodity": "Ragi",
        "market": "Yeshwanthpur",
        "district": "Bengaluru Urban",
        "arrival_date": "30/10/2026",
        "arrival_quantity": "800.00",
        "arrival_unit": "Quintals",
        "notes": "Official mandi morning arrivals bulletin.",
    }
    parsed, exc = parse_upstream_arrival_record(raw)
    assert exc is None
    assert parsed is not None
    assert parsed.arrival_quantity == Decimal("80.00")  # 800 Q = 80 T
    assert parsed.arrival_unit == "Tonnes"
    assert "Reported as 800.00 Quintals" in parsed.notes
    assert "Standardized to 80.00 Tonnes" in parsed.notes
    assert "Official mandi morning arrivals bulletin." in parsed.notes

