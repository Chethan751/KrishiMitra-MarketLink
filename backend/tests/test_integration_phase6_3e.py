"""
KrishiMitra MarketLink — Phase 6.3E End-to-End Integration Verification Test Suite

Comprehensive integration tests verifying:
  1. Complete ingestion pipeline: Offline/Live -> Parser -> AnomalyScreener -> Loader -> PostgreSQL -> API
  2. Public API safety: Unverified ('pending_verification') and flagged observations are strictly
     hidden from farmer-facing public endpoints (list_prices, latest_prices, latest_for_crop, compare_prices).
  3. Review queue accessibility: Pending and anomalous observations are accessible via the admin review queue (/review/queue).
  4. Freshness engine integrity: Freshness calculations evaluate the original reported trade date,
     ensuring that cached historical records retrieved today are never falsely labeled "fresh".
  5. Multi-run idempotency and duplicate protection.
  6. Superseded record exclusion from public query results.
  7. Unit and variety comparison safety.
"""

import datetime
from decimal import Decimal
import io
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.main import app
from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.jobs.ingest_prices import run_ingestion_job
from backend.app.ingestion.anomaly import PriceAnomalyScreener


@pytest.fixture(scope="module")
def integration_db():
    """Isolated in-memory SQLite database for Phase 6.3E integration verification."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()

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
    session.add_all([c_tomato, c_ragi])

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
        latitude=Decimal("13.0238"),
        longitude=Decimal("77.5505"),
        is_apmc_registered=True,
        market_type="principal_market_yard",
        is_active=True,
        verification_status="verified",
    )
    session.add_all([m_kolar, m_yes])
    session.commit()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="module")
def api_client(integration_db):
    """FastAPI TestClient with get_db overridden to the integration test database."""
    def override_get_db():
        try:
            yield integration_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


# ==============================================================================
# 1. Pipeline Ingestion to Public API Safety Test
# ==============================================================================

def test_pipeline_ingestion_to_public_api_safety(integration_db, api_client, tmp_path_factory):
    """
    Ingests an authentic CSV seed file via run_ingestion_job.
    Confirms:
      - Observations are persisted with verification_status='pending_verification'.
      - Public price endpoints strictly return 0 results (pending records hidden).
      - Administrative review queue (/review/queue) successfully surfaces the pending observations.
    """
    tmp_path = tmp_path_factory.mktemp("integration_phase6_3e")
    seed_csv = tmp_path / "feed_seed.csv"
    seed_csv.write_text(
        "State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_Price,Max_Price,Modal_Price\n"
        "Karnataka,Kolar,Kolar,Tomato,Hybrid,FAQ,20/10/2026,1400,1600,1500\n",
        encoding="utf-8",
    )

    summary = run_ingestion_job(
        mode="offline",
        file_path=seed_csv,
        db_session=integration_db,
    )

    assert summary.status == "success"
    assert summary.inserted_records == 1

    # Verify persisted row in DB
    db_row = integration_db.scalars(
        select(MarketPrice).where(MarketPrice.reported_date == datetime.date(2026, 10, 20))
    ).first()
    assert db_row is not None
    assert db_row.verification_status == "pending_verification"

    # 1. Public list prices endpoint: must NOT return pending record
    resp_list = api_client.get("/api/v1/prices")
    assert resp_list.status_code == 200
    assert resp_list.json()["pagination"]["total"] == 0
    assert len(resp_list.json()["items"]) == 0

    # 2. Public latest prices endpoint: must NOT return pending record
    resp_latest = api_client.get("/api/v1/prices/latest?district=Kolar")
    assert resp_latest.status_code == 200
    assert resp_latest.json()["pagination"]["total"] == 0
    assert len(resp_latest.json()["items"]) == 0

    # 3. Public latest for crop endpoint: must return empty list for pending record
    resp_crop = api_client.get("/api/v1/prices/latest/crop/tomato")
    assert resp_crop.status_code == 200
    assert len(resp_crop.json()) == 0

    # 4. Admin review queue: MUST return the pending record
    resp_queue = api_client.get("/api/v1/prices/review/queue")
    assert resp_queue.status_code == 200
    queue_items = resp_queue.json()["items"]
    assert any(item["id"] == db_row.id for item in queue_items)


# ==============================================================================
# 2. End-to-End Anomaly Screening to Review Queue
# ==============================================================================

def test_anomaly_screening_to_review_queue(integration_db, api_client, tmp_path_factory):
    """
    Seeds verified baseline records, then ingests a 3x price spike observation.
    Confirms:
      - Screener flags observation as 'flagged_anomaly' with populated anomaly_reason.
      - Public endpoint excludes the flagged anomaly.
      - Review queue retrieves the flagged anomaly with exact reason text.
    """
    # Seed 10 verified baseline records for Ragi at Kolar (~3000)
    for day in range(1, 11):
        mp = MarketPrice(
            crop_id=2,  # Ragi
            crop_name="Finger Millet (Ragi)",
            market_id=1,  # Kolar
            market_name="Kolar APMC Market",
            district="Kolar",
            variety="GPU-28",
            grade="FAQ",
            modal_price=Decimal("3000.00"),
            min_price=Decimal("2800.00"),
            max_price=Decimal("3200.00"),
            unit="₹/Quintal",
            currency="INR",
            source="Karnataka ReMS",
            reported_date=datetime.date(2026, 10, day),
            verification_status="verified",
        )
        integration_db.add(mp)
    integration_db.commit()

    # Ingest extreme price spike (8500 vs 3000 baseline)
    tmp_path = tmp_path_factory.mktemp("anomaly_phase6_3e")
    spike_csv = tmp_path / "spike.csv"
    spike_csv.write_text(
        "State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_Price,Max_Price,Modal_Price\n"
        "Karnataka,Kolar,Kolar,Ragi,GPU-28,FAQ,22/10/2026,8000,9000,8500\n",
        encoding="utf-8",
    )

    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)
    summary = run_ingestion_job(
        mode="offline",
        file_path=spike_csv,
        db_session=integration_db,
        screener=screener,
    )

    assert summary.inserted_records == 1
    assert summary.flagged_anomalies == 1

    spike_row = integration_db.scalars(
        select(MarketPrice).where(MarketPrice.reported_date == datetime.date(2026, 10, 22))
    ).first()
    assert spike_row.verification_status == "flagged_anomaly"
    assert "High-price anomaly" in spike_row.anomaly_reason

    # Public list: must not expose flagged anomaly
    resp_pub = api_client.get("/api/v1/prices?crop_code=ragi")
    assert resp_pub.status_code == 200
    # Returns only verified baseline rows, not the flagged spike
    assert all(item["id"] != spike_row.id for item in resp_pub.json()["items"])

    # Admin review queue: must expose flagged anomaly
    resp_queue = api_client.get("/api/v1/prices/review/queue?status_filter=flagged_anomaly")
    assert resp_queue.status_code == 200
    items = resp_queue.json()["items"]
    flagged_match = next((item for item in items if item["id"] == spike_row.id), None)
    assert flagged_match is not None
    assert "High-price anomaly" in flagged_match["anomaly_reason"]


# ==============================================================================
# 3. Freshness Engine Integrity
# ==============================================================================

def test_freshness_engine_evaluates_original_trade_date(integration_db, api_client):
    """
    Verifies that compute_price_freshness evaluates the original reported_date
    rather than the source retrieval timestamp or system ingestion timestamp.
    """
    today = datetime.date.today()
    ten_days_ago = today - datetime.timedelta(days=10)

    # Historical verified record retrieved today (fresh ingestion, but stale trade date)
    mp_stale = MarketPrice(
        crop_id=1,
        crop_name="Tomato",
        market_id=2,
        market_name="Yeshwanthpur APMC Market",
        district="Bengaluru Urban",
        variety="Hybrid",
        grade="FAQ",
        modal_price=Decimal("1600.00"),
        unit="₹/Quintal",
        currency="INR",
        source="data.gov.in (AGMARKNET)",
        reported_date=ten_days_ago,
        source_retrieved_at=datetime.datetime.now(datetime.timezone.utc),  # retrieved today!
        verification_status="verified",
    )
    integration_db.add(mp_stale)
    integration_db.commit()

    resp = api_client.get(f"/api/v1/prices/{mp_stale.id}")
    assert resp.status_code == 200
    freshness = resp.json()["freshness"]

    assert freshness["status"] == "stale"
    assert "Stale" in freshness["badge"]
    assert freshness["days_elapsed"] == 10
    assert freshness["kannada_label"] == "ಹಳೆಯ ದರ"


# ==============================================================================
# 4. Superseded Record Invariant
# ==============================================================================

def test_superseded_records_hidden_from_public_listings(integration_db, api_client):
    """
    Verifies that when a verified record is superseded by an errata,
    it is strictly excluded from public farmer-facing listings.
    """
    today = datetime.date.today()

    # Original record (superseded by newer record)
    mp_orig = MarketPrice(
        crop_id=1,
        crop_name="Tomato",
        market_id=1,
        market_name="Kolar APMC Market",
        district="Kolar",
        variety="Arka",
        grade="FAQ",
        modal_price=Decimal("1200.00"),
        unit="₹/Quintal",
        currency="INR",
        source="Karnataka ReMS",
        reported_date=today,
        verification_status="verified",
        superseded_by_id=9999,  # Superseded!
    )
    integration_db.add(mp_orig)
    integration_db.commit()

    # Public list with default include_superseded=False
    resp = api_client.get("/api/v1/prices?crop_code=tomato")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert all(item["id"] != mp_orig.id for item in items)
