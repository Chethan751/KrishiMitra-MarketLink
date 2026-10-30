"""
KrishiMitra MarketLink — Price Ingestion Loader Test Suite (Phase 6.3B)

Comprehensive test suite verifying:
  1. Successful insertion of valid records into market_prices.
  2. Crop and market master entity resolution.
  3. Rejection of unmapped/inactive crop and market codes.
  4. Null variety vs explicit variety idempotency and duplicate detection.
  5. Multi-run idempotency across identical payloads.
  6. Intra-batch duplicate prevention.
  7. Dry-run execution without database side effects.
  8. Configurable batch chunking and transactional safety.
  9. Rollback handling on batch failures.
  10. Default 'pending_verification' status assignment.
  11. Verbatim source provenance preservation.
  12. Integration with IngestionExceptionHandler for error auditing.
"""

import datetime
from decimal import Decimal
from unittest.mock import MagicMock
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.ingestion.loader import PriceIngestionLoader, IngestionLoaderResult
from backend.app.ingestion.parser import ParsedPriceRecord
from backend.app.ingestion.exception_handler import IngestionExceptionHandler


@pytest.fixture
def test_db():
    """
    Creates an isolated in-memory SQLite database populated with active and
    inactive test crops and markets.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()

    # Active Crops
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
    # Inactive Crop (must not be resolved)
    c_inactive = Crop(
        code="inactive-crop",
        name="Inactive Crop",
        kannada_name="ಇನ್ಯಾಕ್ಟಿವ್ ಬೆಳೆ",
        category="Others",
        is_active=False,
        source="Test Source",
        verification_status="verified",
    )
    session.add_all([c_tomato, c_ragi, c_inactive])

    # Active Markets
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
    # Inactive Market (must not be resolved)
    m_inactive = Market(
        code="inactive-apmc",
        name="Inactive APMC Market",
        kannada_name="ಇನ್ಯಾಕ್ಟಿವ್ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ",
        district="Kolar",
        taluk="Kolar",
        state="Karnataka",
        latitude=Decimal("13.1000"),
        longitude=Decimal("78.1000"),
        is_apmc_registered=False,
        market_type="sub_market_yard",
        is_active=False,
        verification_status="verified",
    )
    session.add_all([m_kolar, m_yesh, m_inactive])
    session.commit()

    yield session

    session.close()


def _make_record(
    crop_code: str = "tomato",
    crop_name: str = "Tomato",
    market_code: str = "kolar-apmc",
    market_name: str = "Kolar APMC Market",
    district: str = "Kolar",
    variety: str = None,
    grade: str = "FAQ",
    reported_date: datetime.date = datetime.date(2026, 10, 30),
    min_price: Decimal = Decimal("1200.00"),
    max_price: Decimal = Decimal("1800.00"),
    modal_price: Decimal = Decimal("1500.00"),
    unit: str = "₹/Quintal",
    currency: str = "INR",
    arrival_volume: Decimal = Decimal("45.5"),
    arrival_unit: str = "Tonnes",
    source: str = "data.gov.in (AGMARKNET)",
    raw_reference_id: str = "ref-101",
) -> ParsedPriceRecord:
    """Helper to build a valid ParsedPriceRecord for testing."""
    return ParsedPriceRecord(
        crop_code=crop_code,
        crop_name=crop_name,
        market_code=market_code,
        market_name=market_name,
        district=district,
        variety=variety,
        grade=grade,
        reported_date=reported_date,
        min_price=min_price,
        max_price=max_price,
        modal_price=modal_price,
        unit=unit,
        currency=currency,
        arrival_volume=arrival_volume,
        arrival_unit=arrival_unit,
        source=source,
        raw_reference_id=raw_reference_id,
    )


# ==============================================================================
# 1. Successful Insertion & Verification Status Defaults
# ==============================================================================

def test_successful_insertion(test_db):
    """Verifies that a valid parsed record is persisted with all relationships and fields."""
    loader = PriceIngestionLoader()
    rec = _make_record(variety="Hybrid")

    result = loader.load_records(test_db, [rec])

    assert result.total_records == 1
    assert result.resolved_records == 1
    assert result.inserted_records == 1
    assert result.duplicate_records == 0
    assert result.rejected_records == 0
    assert result.failed_batches == 0
    assert result.dry_run is False

    # Verify persisted database row
    prices = test_db.scalars(select(MarketPrice)).all()
    assert len(prices) == 1
    p = prices[0]
    assert p.crop_id is not None
    assert p.market_id is not None
    assert p.crop_name == "Tomato"
    assert p.market_name == "Kolar APMC Market"
    assert p.variety == "Hybrid"
    assert p.grade == "FAQ"
    assert p.reported_date == datetime.date(2026, 10, 30)
    assert p.min_price == Decimal("1200.00")
    assert p.max_price == Decimal("1800.00")
    assert p.modal_price == Decimal("1500.00")
    assert p.unit == "₹/Quintal"
    assert p.currency == "INR"
    assert p.arrival_volume == Decimal("45.5")
    assert p.arrival_unit == "Tonnes"
    assert p.source == "data.gov.in (AGMARKNET)"
    assert p.raw_reference_id == "ref-101"
    # Verification safety requirement: defaults to pending_verification
    assert p.verification_status == "pending_verification"
    assert p.is_correction is False
    assert p.superseded_by_id is None
    assert p.replaces_record_id is None


def test_custom_verification_status(test_db):
    """Verifies that initial_verification_status can be overridden when explicitly provided."""
    loader = PriceIngestionLoader()
    rec = _make_record(variety="Local")

    result = loader.load_records(
        test_db,
        [rec],
        initial_verification_status="verified",
    )

    assert result.inserted_records == 1
    p = test_db.scalars(select(MarketPrice)).first()
    assert p.verification_status == "verified"


# ==============================================================================
# 2. Master Entity Resolution & Rejections
# ==============================================================================

def test_crop_resolution_failure(test_db):
    """Rejects records with unrecognized crop_code, logging UNRESOLVED_CROP_CODE."""
    handler = IngestionExceptionHandler()
    loader = PriceIngestionLoader()
    rec = _make_record(crop_code="unknown-dragonfruit")

    result = loader.load_records(test_db, [rec], exception_handler=handler)

    assert result.total_records == 1
    assert result.resolved_records == 0
    assert result.inserted_records == 0
    assert result.rejected_records == 1
    assert "unknown-dragonfruit" in result.unresolved_crops
    assert test_db.scalars(select(MarketPrice)).first() is None

    # Exception handler verification
    assert len(handler.exceptions) == 1
    assert handler.exceptions[0].error_code == "UNRESOLVED_CROP_CODE"
    assert "unknown-dragonfruit" in handler.exceptions[0].rejection_reason


def test_inactive_crop_rejection(test_db):
    """Inactive crops must not resolve, preventing stale entity associations."""
    loader = PriceIngestionLoader()
    rec = _make_record(crop_code="inactive-crop")

    result = loader.load_records(test_db, [rec])

    assert result.rejected_records == 1
    assert "inactive-crop" in result.unresolved_crops
    assert result.inserted_records == 0


def test_market_resolution_failure(test_db):
    """Rejects records with unrecognized market_code, logging UNRESOLVED_MARKET_CODE."""
    handler = IngestionExceptionHandler()
    loader = PriceIngestionLoader()
    rec = _make_record(market_code="unknown-mandi")

    result = loader.load_records(test_db, [rec], exception_handler=handler)

    assert result.total_records == 1
    assert result.resolved_records == 0
    assert result.inserted_records == 0
    assert result.rejected_records == 1
    assert "unknown-mandi" in result.unresolved_markets
    assert test_db.scalars(select(MarketPrice)).first() is None

    assert len(handler.exceptions) == 1
    assert handler.exceptions[0].error_code == "UNRESOLVED_MARKET_CODE"
    assert "unknown-mandi" in handler.exceptions[0].rejection_reason


def test_inactive_market_rejection(test_db):
    """Inactive markets must not resolve, preventing ingestion into inactive yards."""
    loader = PriceIngestionLoader()
    rec = _make_record(market_code="inactive-apmc")

    result = loader.load_records(test_db, [rec])

    assert result.rejected_records == 1
    assert "inactive-apmc" in result.unresolved_markets
    assert result.inserted_records == 0


# ==============================================================================
# 3. Idempotency & Null / Non-Null Variety Handling
# ==============================================================================

def test_null_variety_uniqueness_and_idempotency(test_db):
    """
    Verifies that records with variety=None respect the null-variety uniqueness invariant
    (uq_market_price_null_variety). Repeating the same record skips insertion cleanly.
    """
    handler = IngestionExceptionHandler()
    loader = PriceIngestionLoader()
    rec = _make_record(variety=None)

    # First load: succeeds
    res1 = loader.load_records(test_db, [rec], exception_handler=handler)
    assert res1.inserted_records == 1
    assert res1.duplicate_records == 0

    # Second load: detected as database duplicate
    res2 = loader.load_records(test_db, [rec], exception_handler=handler)
    assert res2.inserted_records == 0
    assert res2.duplicate_records == 1

    # Database still contains exactly 1 row
    assert len(test_db.scalars(select(MarketPrice)).all()) == 1

    # Exception handler captured DUPLICATE_RECORD
    dup_excs = [e for e in handler.exceptions if e.error_code == "DUPLICATE_RECORD"]
    assert len(dup_excs) == 1
    assert "already exists in database" in dup_excs[0].rejection_reason


def test_non_null_variety_uniqueness_and_differentiation(test_db):
    """
    Verifies that distinct varieties on the same crop, market, date and source are allowed,
    while repeating the identical variety is rejected as a duplicate.
    """
    loader = PriceIngestionLoader()
    rec_hybrid = _make_record(variety="Hybrid")
    rec_local = _make_record(variety="Local")

    # Ingest Hybrid
    res1 = loader.load_records(test_db, [rec_hybrid])
    assert res1.inserted_records == 1

    # Ingest Local for same crop/market/date/source -> allowed
    res2 = loader.load_records(test_db, [rec_local])
    assert res2.inserted_records == 1

    # Ingest Hybrid again -> rejected as duplicate
    res3 = loader.load_records(test_db, [rec_hybrid])
    assert res3.inserted_records == 0
    assert res3.duplicate_records == 1

    # Database contains exactly 2 rows
    assert len(test_db.scalars(select(MarketPrice)).all()) == 2


def test_intra_batch_duplicate_prevention(test_db):
    """
    Verifies that identical records occurring within the same ingestion payload
    are deduplicated in-memory before database collision.
    """
    handler = IngestionExceptionHandler()
    loader = PriceIngestionLoader()
    rec1 = _make_record(variety="Desi")
    rec2 = _make_record(variety="Desi")  # Duplicate within same batch

    result = loader.load_records(test_db, [rec1, rec2], exception_handler=handler)

    assert result.total_records == 2
    assert result.resolved_records == 2
    assert result.inserted_records == 1
    assert result.duplicate_records == 1

    # Database contains only 1 row
    assert len(test_db.scalars(select(MarketPrice)).all()) == 1

    dup_excs = [e for e in handler.exceptions if e.error_code == "DUPLICATE_RECORD"]
    assert len(dup_excs) == 1
    assert "in current batch" in dup_excs[0].rejection_reason


def test_repeated_bulk_ingestion_idempotence(test_db):
    """
    Re-running an entire ingestion job of multiple records must result in zero new insertions
    and all records flagged as duplicates.
    """
    loader = PriceIngestionLoader()
    records = [
        _make_record(crop_code="tomato", market_code="kolar-apmc", variety="Hybrid"),
        _make_record(crop_code="tomato", market_code="yeshwanthpur-apmc", variety=None),
        _make_record(crop_code="ragi", market_code="kolar-apmc", variety="GPU-28"),
    ]

    # Run 1
    res1 = loader.load_records(test_db, records)
    assert res1.total_records == 3
    assert res1.inserted_records == 3
    assert res1.duplicate_records == 0

    # Run 2
    res2 = loader.load_records(test_db, records)
    assert res2.total_records == 3
    assert res2.inserted_records == 0
    assert res2.duplicate_records == 3

    # Database has exactly 3 records
    assert len(test_db.scalars(select(MarketPrice)).all()) == 3


# ==============================================================================
# 4. Dry Run Execution
# ==============================================================================

def test_dry_run_does_not_modify_database(test_db):
    """
    A dry run must perform all resolution and duplicate checks, reporting prospective
    insertions without mutating the database.
    """
    loader = PriceIngestionLoader()
    rec = _make_record(variety="Roma")

    result = loader.load_records(test_db, [rec], dry_run=True)

    assert result.total_records == 1
    assert result.resolved_records == 1
    assert result.inserted_records == 1
    assert result.duplicate_records == 0
    assert result.dry_run is True

    # Database must remain completely empty
    assert len(test_db.scalars(select(MarketPrice)).all()) == 0


def test_dry_run_identifies_preexisting_duplicates(test_db):
    """Dry run detects when an observation already exists in the database."""
    loader = PriceIngestionLoader()
    rec = _make_record(variety="Roma")

    # Actually insert the record first
    loader.load_records(test_db, [rec], dry_run=False)
    assert len(test_db.scalars(select(MarketPrice)).all()) == 1

    # Now execute dry-run with the same record
    dry_res = loader.load_records(test_db, [rec], dry_run=True)
    assert dry_res.dry_run is True
    assert dry_res.total_records == 1
    assert dry_res.inserted_records == 0
    assert dry_res.duplicate_records == 1


# ==============================================================================
# 5. Batch Transaction & Rollback Behavior
# ==============================================================================

def test_batch_transaction_chunking(test_db):
    """Verifies that records are committed in batches of configured size."""
    loader = PriceIngestionLoader()
    # Create 5 distinct records
    records = [
        _make_record(crop_code="tomato", market_code="kolar-apmc", reported_date=datetime.date(2026, 10, i + 1))
        for i in range(5)
    ]

    # Load with batch_size=2 (expecting 3 batches: 2, 2, 1)
    result = loader.load_records(test_db, records, batch_size=2)

    assert result.total_records == 5
    assert result.inserted_records == 5
    assert result.failed_batches == 0
    assert len(test_db.scalars(select(MarketPrice)).all()) == 5


def test_rollback_on_batch_commit_failure(test_db, monkeypatch):
    """Verifies that an unexpected exception during batch commit rolls back and increments failed_batches."""
    loader = PriceIngestionLoader()
    rec = _make_record()

    # Monkeypatch db.commit to simulate database connection or commit failure
    def mock_commit():
        raise RuntimeError("Simulated transient PostgreSQL commit failure")

    monkeypatch.setattr(test_db, "commit", mock_commit)

    result = loader.load_records(test_db, [rec])

    assert result.failed_batches == 1
    assert result.inserted_records == 0


def test_invalid_batch_size_raises_value_error(test_db):
    """batch_size < 1 must immediately raise ValueError."""
    loader = PriceIngestionLoader()
    rec = _make_record()

    with pytest.raises(ValueError, match="batch_size must be >= 1"):
        loader.load_records(test_db, [rec], batch_size=0)


def test_empty_record_list(test_db):
    """Empty record list returns all-zero IngestionLoaderResult cleanly."""
    loader = PriceIngestionLoader()
    result = loader.load_records(test_db, [])

    assert result.total_records == 0
    assert result.inserted_records == 0
    assert result.duplicate_records == 0
    assert result.rejected_records == 0


# ==============================================================================
# 6. Source Provenance Preservation
# ==============================================================================

def test_source_provenance_preservation(test_db):
    """
    Verifies that verbatim source values (crop name, market name, units, currency,
    source URL, raw reference ID) are accurately preserved on the persisted model.
    """
    loader = PriceIngestionLoader()
    rec = _make_record(
        crop_code="tomato",
        crop_name="Tomato (Horticultural Grade A)",
        market_code="kolar-apmc",
        market_name="Kolar Principal Market Yard",
        district="Kolar",
        variety="Arka Rakshak",
        grade="Super",
        reported_date=datetime.date(2026, 10, 28),
        unit="₹/Quintal",
        currency="INR",
        arrival_volume=Decimal("120.75"),
        arrival_unit="Tonnes",
        source="data.gov.in (AGMARKNET)",
        raw_reference_id="BULLETIN-OCT28-0042",
    )

    custom_url = "https://data.gov.in/resource/custom-bulletin-oct28"
    fixed_retrieved_at = datetime.datetime(2026, 10, 28, 14, 30, tzinfo=datetime.timezone.utc)

    result = loader.load_records(
        test_db,
        [rec],
        source_url=custom_url,
        source_retrieved_at=fixed_retrieved_at,
    )

    assert result.inserted_records == 1
    p = test_db.scalars(select(MarketPrice)).first()
    assert p.crop_name == "Tomato (Horticultural Grade A)"
    assert p.market_name == "Kolar Principal Market Yard"
    assert p.variety == "Arka Rakshak"
    assert p.grade == "Super"
    assert p.reported_date == datetime.date(2026, 10, 28)
    assert p.unit == "₹/Quintal"
    assert p.currency == "INR"
    assert p.arrival_volume == Decimal("120.75")
    assert p.arrival_unit == "Tonnes"
    assert p.source == "data.gov.in (AGMARKNET)"
    assert p.source_url == custom_url
    assert p.raw_reference_id == "BULLETIN-OCT28-0042"
    # SQLite stores datetimes naively; verify timestamp components match
    retrieved_utc = p.source_retrieved_at if p.source_retrieved_at.tzinfo else p.source_retrieved_at.replace(tzinfo=datetime.timezone.utc)
    assert retrieved_utc == fixed_retrieved_at
