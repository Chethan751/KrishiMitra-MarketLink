import datetime
from decimal import Decimal
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.exc import IntegrityError

from backend.app.db.base import Base
from backend.app.models import Crop, Market, MarketPrice


@pytest.fixture(scope="function")
def db_session():
    """
    Isolated test database session creating all tables and check constraints.
    """
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def base_crop_and_market(db_session: Session):
    crop = Crop(code="tomato", name="Tomato", kannada_name="ಟೊಮ್ಯಾಟೊ", category="Vegetables")
    market = Market(code="kolar-apmc", name="Kolar APMC Market", district="Kolar", is_apmc_registered=True)
    db_session.add_all([crop, market])
    db_session.commit()
    return crop, market


def test_price_model_upgraded_columns(db_session: Session, base_crop_and_market):
    """Test all Phase 6.1 schema upgrade fields on MarketPrice."""
    crop, market = base_crop_and_market
    now = datetime.datetime.now(datetime.timezone.utc)

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        variety="Hybrid (Shiva)",
        grade="FAQ",
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        min_price=Decimal("1200.00"),
        max_price=Decimal("1800.00"),
        modal_price=Decimal("1550.00"),
        unit="₹/Quintal",
        currency="INR",
        arrival_volume=Decimal("450.50"),
        arrival_unit="Tonnes",
        source="AGMARKNET",
        source_url="https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
        raw_reference_id="TEST-REF-001",
        source_retrieved_at=now,
        reported_date=datetime.date(2026, 10, 30),
        verification_status="pending_verification",
        anomaly_reason=None,
        is_correction=False,
    )
    db_session.add(price)
    db_session.commit()

    fetched = db_session.scalar(select(MarketPrice).where(MarketPrice.id == price.id))
    assert fetched is not None
    assert fetched.grade == "FAQ"
    assert fetched.currency == "INR"
    assert fetched.arrival_volume == Decimal("450.50")
    assert fetched.arrival_unit == "Tonnes"
    assert fetched.source_url == "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
    assert fetched.verification_status == "pending_verification"
    assert fetched.is_correction is False
    assert fetched.replaces_record_id is None
    assert fetched.superseded_by_id is None


def test_variety_nullable_without_default(db_session: Session, base_crop_and_market):
    """Verify that unstated variety defaults to None, not 'General'."""
    crop, market = base_crop_and_market

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("1500.00"),
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    db_session.commit()

    fetched = db_session.scalar(select(MarketPrice).where(MarketPrice.id == price.id))
    assert fetched.variety is None  # Must NOT be coerced to 'General'


def test_check_constraint_modal_positive(db_session: Session, base_crop_and_market):
    """Verify modal_price > 0 check constraint."""
    crop, market = base_crop_and_market

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("0.00"),  # Invalid: must be > 0
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_check_constraint_min_non_negative(db_session: Session, base_crop_and_market):
    """Verify min_price >= 0 check constraint."""
    crop, market = base_crop_and_market

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        min_price=Decimal("-10.00"),  # Invalid: negative
        modal_price=Decimal("1500.00"),
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_check_constraint_min_lte_modal(db_session: Session, base_crop_and_market):
    """Verify min_price <= modal_price check constraint."""
    crop, market = base_crop_and_market

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        min_price=Decimal("1600.00"),  # Invalid: min > modal
        modal_price=Decimal("1500.00"),
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_check_constraint_modal_lte_max(db_session: Session, base_crop_and_market):
    """Verify modal_price <= max_price check constraint."""
    crop, market = base_crop_and_market

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("1500.00"),
        max_price=Decimal("1400.00"),  # Invalid: modal > max
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_check_constraint_min_lte_max(db_session: Session, base_crop_and_market):
    """Verify min_price <= max_price check constraint."""
    crop, market = base_crop_and_market

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        min_price=Decimal("1700.00"),
        modal_price=Decimal("1700.00"),
        max_price=Decimal("1600.00"),  # Invalid: min > max
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_check_constraint_no_self_supersede(db_session: Session, base_crop_and_market):
    """Verify record cannot supersede itself."""
    crop, market = base_crop_and_market

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("1500.00"),
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    db_session.commit()

    # Attempt to set superseded_by_id = price.id
    price.superseded_by_id = price.id
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_check_constraint_no_self_replace(db_session: Session, base_crop_and_market):
    """Verify record cannot replace itself."""
    crop, market = base_crop_and_market

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("1500.00"),
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    db_session.commit()

    # Attempt to set replaces_record_id = price.id
    price.replaces_record_id = price.id
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_partial_unique_index_null_variety(db_session: Session, base_crop_and_market):
    """Verify that multiple observations with variety=NULL on same crop, market, date, source violate partial unique index."""
    crop, market = base_crop_and_market

    price1 = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        variety=None,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("1500.00"),
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    price2 = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        variety=None,  # Same NULL variety, same crop, market, date, source
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("1550.00"),
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price1)
    db_session.commit()

    db_session.add(price2)
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_correction_lineage_canonical_relationship(db_session: Session, base_crop_and_market):
    """Test canonical correction lineage between original and corrective records."""
    crop, market = base_crop_and_market

    # 1. Ingest original price record
    orig = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        variety="Local",
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("1400.00"),
        source="ReMS",
        reported_date=datetime.date(2026, 10, 30),
        verification_status="verified",
    )
    db_session.add(orig)
    db_session.commit()

    # 2. Ingest corrective record B replacing A
    corr = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        variety="Local",
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("1450.00"),  # Corrected modal price
        source="ReMS Errata",
        reported_date=datetime.date(2026, 10, 30),
        verification_status="pending_verification",
        is_correction=True,
        replaces_record_id=orig.id,  # Canonical backward pointer
    )
    db_session.add(corr)
    db_session.commit()

    # 3. Update original record's forward pointer
    orig.superseded_by_id = corr.id
    orig.verification_status = "superseded"
    db_session.commit()

    # 4. Verify bidirectional relationships
    refetched_corr = db_session.scalar(select(MarketPrice).where(MarketPrice.id == corr.id))
    refetched_orig = db_session.scalar(select(MarketPrice).where(MarketPrice.id == orig.id))

    assert refetched_corr.replaces_record_id == orig.id
    assert refetched_corr.replaces_record.id == orig.id
    assert refetched_orig.superseded_by_id == corr.id
    assert refetched_orig.superseded_by.id == corr.id
    assert refetched_orig.verification_status == "superseded"


def test_crop_and_market_relationships_and_foreign_keys(db_session: Session, base_crop_and_market):
    """Test foreign key integrity and back_populates relationships."""
    crop, market = base_crop_and_market

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        modal_price=Decimal("1500.00"),
        source="AGMARKNET",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    db_session.commit()

    # Verify back-populated relationship
    assert len(crop.market_prices) == 1
    assert crop.market_prices[0].id == price.id
    assert len(market.market_prices) == 1
    assert market.market_prices[0].id == price.id

