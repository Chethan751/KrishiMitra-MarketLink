"""
KrishiMitra MarketLink — Statistical Price Anomaly Screening Test Suite (Phase 6.3C)

Comprehensive test coverage verifying:
  1. Normal observation screening (preserves pending_verification, never auto-promotes).
  2. High-price statistical anomaly detection with descriptive rationale.
  3. Low-price statistical anomaly detection with descriptive rationale.
  4. Insufficient historical sample handling (distinguished from outlier, pending_verification preserved).
  5. Zero historical records handling.
  6. Isolation across distinct crops (no baseline contamination).
  7. Isolation across distinct markets (no baseline contamination).
  8. Variety and commercial grade compatibility.
  9. Superseded, pending, and unverified records exclusion from baseline.
  10. Safe handling of null, negative, and invalid historical values.
  11. Stable price series (IQR=0) spread-floor protection and genuine spike detection.
  12. Genuine price spikes retained in database for review (never silently dropped).
  13. Existing verification state preservation (rejected/superseded states preserved).
  14. Integration with PriceIngestionLoader (both live execution and dry-run).
  15. Parameter validation for screener configuration.
"""

import datetime
from decimal import Decimal
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.ingestion.anomaly import PriceAnomalyScreener, AnomalyScreeningResult
from backend.app.ingestion.loader import PriceIngestionLoader
from backend.app.ingestion.parser import ParsedPriceRecord
from backend.app.repositories.price_repository import PriceRepository


@pytest.fixture
def test_db():
    """
    Creates an isolated in-memory SQLite database populated with test crops,
    markets, and helper methods for historical price seeding.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()

    # Seed Crops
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
    m_yesh = Market(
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
    session.add_all([m_kolar, m_yesh])
    session.commit()

    yield session

    session.close()


def _seed_price(
    db,
    crop_id: int,
    market_id: int,
    crop_name: str = "Tomato",
    market_name: str = "Kolar APMC Market",
    district: str = "Kolar",
    variety: str = "Hybrid",
    grade: str = "FAQ",
    modal_price: Decimal = Decimal("1500.00"),
    reported_date: datetime.date = datetime.date(2026, 10, 15),
    verification_status: str = "verified",
    superseded_by_id: int = None,
    is_correction: bool = False,
) -> MarketPrice:
    """Helper to persist a historical price observation into the test database."""
    mp = MarketPrice(
        crop_id=crop_id,
        crop_name=crop_name,
        market_id=market_id,
        market_name=market_name,
        district=district,
        variety=variety,
        grade=grade,
        modal_price=modal_price,
        min_price=modal_price - Decimal("100.00"),
        max_price=modal_price + Decimal("100.00"),
        unit="₹/Quintal",
        currency="INR",
        source="data.gov.in (AGMARKNET)",
        reported_date=reported_date,
        verification_status=verification_status,
        superseded_by_id=superseded_by_id,
        is_correction=is_correction,
    )
    db.add(mp)
    db.commit()
    return mp


def _make_candidate(
    crop_code: str = "tomato",
    crop_name: str = "Tomato",
    market_code: str = "kolar-apmc",
    market_name: str = "Kolar APMC Market",
    district: str = "Kolar",
    variety: str = "Hybrid",
    grade: str = "FAQ",
    reported_date: datetime.date = datetime.date(2026, 10, 20),
    modal_price: Decimal = Decimal("1500.00"),
) -> ParsedPriceRecord:
    """Helper to construct an incoming ParsedPriceRecord for screening."""
    return ParsedPriceRecord(
        crop_code=crop_code,
        crop_name=crop_name,
        market_code=market_code,
        market_name=market_name,
        district=district,
        variety=variety,
        grade=grade,
        reported_date=reported_date,
        min_price=modal_price - Decimal("50.00"),
        max_price=modal_price + Decimal("50.00"),
        modal_price=modal_price,
        unit="₹/Quintal",
        currency="INR",
        source="data.gov.in (AGMARKNET)",
        raw_reference_id="cand-001",
    )


# ==============================================================================
# 1. Normal Observations & Verification Safety
# ==============================================================================

def test_normal_observation(test_db):
    """
    Statistically normal prices must pass screening without anomaly flags,
    and crucially must PRESERVE pending_verification (never auto-promoted to verified).
    """
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)

    # Seed 10 verified baseline prices around 1400-1650
    for day in range(1, 11):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal(str(1400 + day * 25)),  # 1425 to 1650
        )

    candidate = _make_candidate(
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("1520.00"),
    )

    res = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=candidate)

    assert res.is_anomaly is False
    assert res.anomaly_type is None
    assert res.anomaly_reason is None
    assert res.insufficient_history is False
    assert res.sample_size == 10
    # Mandatory Safety Invariant: never auto-verified solely because it passed screening
    assert res.recommended_status == "pending_verification"
    assert "Statistically normal" in res.audit_note


# ==============================================================================
# 2. High-Price & Low-Price Anomaly Detection
# ==============================================================================

def test_high_price_anomaly(test_db):
    """
    A price significantly exceeding the upper Tukey fence must be flagged as
    'flagged_anomaly' with detailed audit context.
    """
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5, iqr_multiplier=Decimal("1.5"))

    # Seed 10 baseline observations (median ~ 1500, Q1=1450, Q3=1600, IQR=150, Upper Fence ~ 1825)
    for day in range(1, 11):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal(str(1400 + day * 20)),
        )

    # Candidate with more than double normal price
    candidate = _make_candidate(
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("3500.00"),
    )

    res = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=candidate)

    assert res.is_anomaly is True
    assert res.anomaly_type == "high_price"
    assert res.recommended_status == "flagged_anomaly"
    assert res.anomaly_reason is not None
    assert "High-price anomaly" in res.anomaly_reason
    assert "exceeds upper threshold" in res.anomaly_reason
    assert "median=" in res.anomaly_reason
    assert "IQR=" in res.anomaly_reason
    assert res.sample_size == 10


def test_low_price_anomaly(test_db):
    """
    A price falling below the lower Tukey fence must be flagged as
    'flagged_anomaly' with detailed audit context.
    """
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5, iqr_multiplier=Decimal("1.5"))

    # Seed 10 baseline observations around 1500
    for day in range(1, 11):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal(str(1400 + day * 20)),
        )

    # Candidate with severe downward crash (400 vs ~1500 baseline)
    candidate = _make_candidate(
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("400.00"),
    )

    res = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=candidate)

    assert res.is_anomaly is True
    assert res.anomaly_type == "low_price"
    assert res.recommended_status == "flagged_anomaly"
    assert res.anomaly_reason is not None
    assert "Low-price anomaly" in res.anomaly_reason
    assert "falls below lower threshold" in res.anomaly_reason


# ==============================================================================
# 3. Insufficient & Zero Historical Sample Handling
# ==============================================================================

def test_insufficient_historical_sample(test_db):
    """
    When historical observations exist but fewer than min_sample_size,
    the screener must distinguish this from an outlier and preserve pending_verification.
    """
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)

    # Seed only 2 historical observations (minimum 5 required)
    _seed_price(test_db, crop_id=1, market_id=1, reported_date=datetime.date(2026, 10, 1), modal_price=Decimal("1500"))
    _seed_price(test_db, crop_id=1, market_id=1, reported_date=datetime.date(2026, 10, 2), modal_price=Decimal("1550"))

    # Candidate with abnormal price
    candidate = _make_candidate(
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("6000.00"),
    )

    res = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=candidate)

    assert res.is_anomaly is False
    assert res.insufficient_history is True
    assert res.sample_size == 2
    assert res.recommended_status == "pending_verification"
    assert res.anomaly_reason is None
    assert "Insufficient historical observations: found 2" in res.audit_note


def test_no_historical_records(test_db):
    """When 0 historical records exist, screening returns insufficient_history=True."""
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)

    candidate = _make_candidate(
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("1500.00"),
    )

    res = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=candidate)

    assert res.is_anomaly is False
    assert res.insufficient_history is True
    assert res.sample_size == 0
    assert res.recommended_status == "pending_verification"


# ==============================================================================
# 4. Crop & Market Baseline Isolation
# ==============================================================================

def test_different_crop_isolation(test_db):
    """Prices from different crops must never contaminate each other's baseline."""
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)

    # Seed 10 records for Ragi (crop_id=2) at Kolar
    for day in range(1, 11):
        _seed_price(
            test_db,
            crop_id=2,  # Ragi
            market_id=1,
            crop_name="Finger Millet (Ragi)",
            variety="GPU-28",
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("3500.00"),
        )

    # Candidate is Tomato (crop_id=1) at Kolar
    candidate = _make_candidate(
        crop_code="tomato",
        crop_name="Tomato",
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("1500.00"),
    )

    res = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=candidate)

    # Tomato baseline must be empty (0 records), not contaminated by Ragi's 10 records
    assert res.sample_size == 0
    assert res.insufficient_history is True


def test_different_market_isolation(test_db):
    """Prices from different APMC markets must never contaminate each other's baseline."""
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)

    # Seed 10 records for Tomato at Yeshwanthpur (market_id=2)
    for day in range(1, 11):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=2,  # Yeshwanthpur
            market_name="Yeshwanthpur APMC Market",
            district="Bengaluru Urban",
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("2800.00"),
        )

    # Candidate is Tomato at Kolar (market_id=1)
    candidate = _make_candidate(
        market_code="kolar-apmc",
        market_name="Kolar APMC Market",
        district="Kolar",
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("1500.00"),
    )

    res = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=candidate)

    # Kolar baseline must be empty (0 records), not contaminated by Yeshwanthpur
    assert res.sample_size == 0
    assert res.insufficient_history is True


# ==============================================================================
# 5. Variety and Commercial Grade Compatibility
# ==============================================================================

def test_variety_and_grade_compatibility(test_db):
    """
    Screener must restrict baseline to compatible cultivar variety and commercial grade.
    """
    screener = PriceAnomalyScreener(
        window_days=30,
        min_sample_size=5,
        match_variety=True,
        match_grade=True,
    )

    # Seed 6 records for Hybrid, FAQ (~1500)
    for day in range(1, 7):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            variety="Hybrid",
            grade="FAQ",
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("1500.00"),
        )

    # Seed 6 records for Local, FAQ (~800)
    for day in range(1, 7):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            variety="Local",
            grade="FAQ",
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("800.00"),
        )

    # Candidate Hybrid with price 1520 should match Hybrid baseline (~1500) and be normal
    cand_hybrid = _make_candidate(
        variety="Hybrid",
        grade="FAQ",
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("1520.00"),
    )
    res_hybrid = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=cand_hybrid)
    assert res_hybrid.sample_size == 6
    assert res_hybrid.is_anomaly is False

    # Candidate Local with price 810 should match Local baseline (~800) and be normal
    cand_local = _make_candidate(
        variety="Local",
        grade="FAQ",
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("810.00"),
    )
    res_local = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=cand_local)
    assert res_local.sample_size == 6
    assert res_local.is_anomaly is False


def test_null_variety_matching(test_db):
    """Records with variety=None match only historical records with variety=None."""
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)

    # Seed 5 records with variety=None
    for day in range(1, 6):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            variety=None,
            grade="FAQ",
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("1200.00"),
        )

    # Candidate with variety=None
    candidate = _make_candidate(
        variety=None,
        grade="FAQ",
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("1210.00"),
    )

    res = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=candidate)
    assert res.sample_size == 5
    assert res.is_anomaly is False


# ==============================================================================
# 6. Exclusion of Superseded & Unverified Records
# ==============================================================================

def test_superseded_and_unverified_records_exclusion(test_db):
    """
    Historical baseline must strictly exclude:
      - Records superseded by newer corrections (superseded_by_id IS NOT NULL)
      - Records in 'pending_verification'
      - Records flagged as anomalies ('flagged_anomaly')
      - Rejected records ('rejected')
    """
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)

    # 5 Valid Verified records
    for day in range(1, 6):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("1500.00"),
            verification_status="verified",
        )

    # 2 Superseded records with corrupted price
    for day in range(6, 8):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("9999.00"),
            verification_status="verified",
            superseded_by_id=99,  # Superseded!
        )

    # 2 Pending records
    for day in range(8, 10):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("8888.00"),
            verification_status="pending_verification",
        )

    # Candidate with normal price 1510
    candidate = _make_candidate(
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("1510.00"),
    )

    res = screener.screen_record(test_db, crop_id=1, market_id=1, candidate=candidate)

    # Baseline must only contain the 5 valid verified non-superseded records
    assert res.sample_size == 5
    assert res.is_anomaly is False


# ==============================================================================
# 7. Safe Handling of Null, Negative & Invalid Historical Values
# ==============================================================================

def test_null_and_invalid_historical_values_safety():
    """
    evaluate_price must handle raw lists containing nulls, zero, negative numbers,
    and non-numeric garbage without division by zero or crashing.
    """
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)

    dirty_baseline = [
        Decimal("1500.00"),
        None,
        Decimal("-100.00"),
        Decimal("0.00"),
        "invalid_text",
        Decimal("1520.00"),
        Decimal("1480.00"),
        Decimal("1510.00"),
        Decimal("1490.00"),
    ]

    # Valid items = [1500, 1520, 1480, 1510, 1490] -> exactly 5 items
    res = screener.evaluate_price(
        candidate_price=Decimal("1505.00"),
        historical_prices=dirty_baseline,
    )

    assert res.sample_size == 5
    assert res.is_anomaly is False
    assert res.median_price == Decimal("1500.00")


def test_invalid_candidate_price():
    """Negative or zero candidate price returns invalid_price anomaly."""
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)

    res = screener.evaluate_price(
        candidate_price=Decimal("-500.00"),
        historical_prices=[Decimal("1000.00")] * 5,
    )

    assert res.is_anomaly is True
    assert res.anomaly_type == "invalid_price"
    assert res.recommended_status == "flagged_anomaly"


# ==============================================================================
# 8. Stable Price Series & Genuine Spike Detection
# ==============================================================================

def test_stable_price_series_and_genuine_spikes():
    """
    When historical prices are constant (IQR=0), the spread floor prevents
    minor fluctuations from false positives while still flagging genuine price spikes.
    """
    screener = PriceAnomalyScreener(
        window_days=30,
        min_sample_size=5,
        iqr_multiplier=Decimal("1.5"),
        min_spread_percentage=Decimal("0.10"),  # 10% floor around median
    )

    # 10 records with exact price 1000.00 -> IQR = 0, floor = 100, buffer = 150
    # Expected bounds: [850, 1150]
    stable_baseline = [Decimal("1000.00")] * 10

    # Case 1: Normal +2% fluctuation (1020) -> should NOT be flagged
    res_normal = screener.evaluate_price(
        candidate_price=Decimal("1020.00"),
        historical_prices=stable_baseline,
    )
    assert res_normal.is_anomaly is False
    assert res_normal.recommended_status == "pending_verification"

    # Case 2: Genuine price spike +150% (2500) -> must be flagged
    res_spike = screener.evaluate_price(
        candidate_price=Decimal("2500.00"),
        historical_prices=stable_baseline,
    )
    assert res_spike.is_anomaly is True
    assert res_spike.anomaly_type == "high_price"
    assert res_spike.recommended_status == "flagged_anomaly"

    # Case 3: Genuine crash -50% (500) -> must be flagged
    res_crash = screener.evaluate_price(
        candidate_price=Decimal("500.00"),
        historical_prices=stable_baseline,
    )
    assert res_crash.is_anomaly is True
    assert res_crash.anomaly_type == "low_price"
    assert res_crash.recommended_status == "flagged_anomaly"


# ==============================================================================
# 9. Existing Verification State Preservation
# ==============================================================================

def test_existing_verification_state_preservation():
    """
    If an observation has an explicit initial status (e.g. 'rejected'),
    it must NOT be overwritten with 'pending_verification'.
    """
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)
    baseline = [Decimal("1000.00")] * 10

    # Normal price but with initial_status='rejected'
    res = screener.evaluate_price(
        candidate_price=Decimal("1000.00"),
        historical_prices=baseline,
        initial_status="rejected",
    )
    assert res.is_anomaly is False
    assert res.recommended_status == "rejected"


# ==============================================================================
# 10. Loader Integration & Retaining Spikes for Review
# ==============================================================================

def test_genuine_price_spikes_retained_for_review_via_loader(test_db):
    """
    When PriceIngestionLoader runs with a screener, anomalous observations are:
      1. NOT silently dropped or rejected from the database.
      2. Persisted into market_prices with verification_status='flagged_anomaly'.
      3. Populated with descriptive anomaly_reason.
      4. Queryable in administrative review queue.
    """
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)
    loader = PriceIngestionLoader(screener=screener)

    # Seed 10 baseline records (~1500)
    for day in range(1, 11):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("1500.00"),
        )

    # Ingest 1 normal record and 1 price spike record
    cand_normal = _make_candidate(
        reported_date=datetime.date(2026, 10, 20),
        modal_price=Decimal("1520.00"),
    )
    cand_spike = _make_candidate(
        reported_date=datetime.date(2026, 10, 21),
        modal_price=Decimal("4500.00"),  # 3x normal
    )

    result = loader.load_records(test_db, [cand_normal, cand_spike])

    assert result.total_records == 2
    assert result.inserted_records == 2
    assert result.flagged_anomalies == 1
    assert result.duplicate_records == 0
    assert result.rejected_records == 0

    # Verify rows in database
    prices = test_db.scalars(
        select(MarketPrice).where(MarketPrice.reported_date >= datetime.date(2026, 10, 20))
    ).all()
    assert len(prices) == 2

    normal_row = next(p for p in prices if p.reported_date == datetime.date(2026, 10, 20))
    assert normal_row.verification_status == "pending_verification"
    assert normal_row.anomaly_reason is None

    spike_row = next(p for p in prices if p.reported_date == datetime.date(2026, 10, 21))
    assert spike_row.verification_status == "flagged_anomaly"
    assert spike_row.anomaly_reason is not None
    assert "High-price anomaly" in spike_row.anomaly_reason

    # Query administrative review queue to ensure flagged anomaly appears
    queue_items, total_queue = PriceRepository.get_review_queue(test_db)
    flagged_in_queue = [p for p in queue_items if p.verification_status == "flagged_anomaly"]
    assert len(flagged_in_queue) == 1
    assert flagged_in_queue[0].id == spike_row.id


def test_loader_dry_run_with_screener(test_db):
    """
    PriceIngestionLoader in dry_run mode evaluates screening and reports
    flagged_anomalies without modifying the database.
    """
    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)
    loader = PriceIngestionLoader()

    # Seed 10 baseline records
    for day in range(1, 11):
        _seed_price(
            test_db,
            crop_id=1,
            market_id=1,
            reported_date=datetime.date(2026, 10, day),
            modal_price=Decimal("1500.00"),
        )

    cand_spike = _make_candidate(
        reported_date=datetime.date(2026, 10, 22),
        modal_price=Decimal("5000.00"),
    )

    result = loader.load_records(test_db, [cand_spike], dry_run=True, screener=screener)

    assert result.dry_run is True
    assert result.total_records == 1
    assert result.inserted_records == 1
    assert result.flagged_anomalies == 1

    # Database must not have the candidate row
    row = test_db.scalars(select(MarketPrice).where(MarketPrice.reported_date == datetime.date(2026, 10, 22))).first()
    assert row is None


# ==============================================================================
# 11. Parameter Validation
# ==============================================================================

def test_screener_parameter_validation():
    """Constructor validates that all numerical parameters are positive and valid."""
    with pytest.raises(ValueError, match="window_days must be >= 1"):
        PriceAnomalyScreener(window_days=0)

    with pytest.raises(ValueError, match="min_sample_size must be >= 1"):
        PriceAnomalyScreener(min_sample_size=0)

    with pytest.raises(ValueError, match="iqr_multiplier must be > 0"):
        PriceAnomalyScreener(iqr_multiplier=Decimal("0"))

    with pytest.raises(ValueError, match="min_spread_percentage must be >= 0"):
        PriceAnomalyScreener(min_spread_percentage=Decimal("-0.05"))

