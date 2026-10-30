import datetime
from decimal import Decimal
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.exc import IntegrityError
from fastapi.testclient import TestClient

from backend.app.db.base import Base
from backend.app.models import (
    Crop,
    Market,
    MarketPrice,
    DemandTrend,
    Buyer,
    BuyerRequirement,
    BuyerOffer,
    Transporter,
    Vehicle,
    TransportRateCard,
    TransporterQuotation,
    TransportCostCalculation,
    FarmerProduceLot,
)
from backend.app.main import app

client = TestClient(app)


@pytest.fixture(scope="function")
def db_session():
    """
    In-memory isolated SQLite test database engine for fast, isolated model validation.
    Creates all tables via Base.metadata and yields a fresh session per test.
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


def test_area1_market_prices_model(db_session: Session):
    """
    Area 1: Market Prices
    Store crop, variety where available, market, district, reported price, unit,
    source, reporting date and ingestion timestamp.
    """
    crop = Crop(
        code="tomato",
        name="Tomato",
        kannada_name="ಟೊಮ್ಯಾಟೊ",
        category="Vegetables",
    )
    market = Market(
        code="kolar-apmc",
        name="Kolar APMC Market",
        kannada_name="ಕೋಲಾರ ಎಪಿಎಂಸಿ",
        district="Kolar",
        taluk="Kolar",
        is_apmc_registered=True,
    )
    db_session.add_all([crop, market])
    db_session.commit()

    price = MarketPrice(
        crop_id=crop.id,
        crop_name=crop.name,
        variety="Hybrid (Shiva)",
        market_id=market.id,
        market_name=market.name,
        district=market.district,
        min_price=Decimal("1100.00"),
        max_price=Decimal("1650.00"),
        modal_price=Decimal("1420.50"),
        unit="₹/Quintal",
        source="Karnataka ReMS",
        reported_date=datetime.date(2026, 10, 30),
    )
    db_session.add(price)
    db_session.commit()

    fetched = db_session.scalar(select(MarketPrice).where(MarketPrice.id == price.id))
    assert fetched is not None
    assert fetched.crop_name == "Tomato"
    assert fetched.variety == "Hybrid (Shiva)"
    assert fetched.market_name == "Kolar APMC Market"
    assert fetched.district == "Kolar"
    assert fetched.modal_price == Decimal("1420.50")
    assert fetched.unit == "₹/Quintal"
    assert fetched.source == "Karnataka ReMS"
    assert fetched.reported_date == datetime.date(2026, 10, 30)
    assert fetched.ingestion_timestamp is not None
    assert fetched.crop.name == "Tomato"
    assert fetched.market.name == "Kolar APMC Market"


def test_area2_demand_trends_model_no_fabricated_forecasts(db_session: Session):
    """
    Area 2: Demand Trends
    Store historical records or derived indicators with calculation methodology
    and source references. Do not create fabricated forecasts.
    """
    crop = Crop(code="ragi", name="Ragi", kannada_name="ರಾಗಿ", category="Grains")
    market = Market(code="mandya-apmc", name="Mandya APMC", district="Mandya")
    db_session.add_all([crop, market])
    db_session.commit()

    trend = DemandTrend(
        crop_id=crop.id,
        market_id=market.id,
        district="Mandya",
        period_start=datetime.date(2026, 10, 1),
        period_end=datetime.date(2026, 10, 28),
        period_type="weekly_rolling",
        average_modal_price=Decimal("3820.00"),
        total_arrival_volume=Decimal("4500.50"),
        volume_unit="Quintals",
        price_change_percentage=Decimal("4.25"),
        trend_direction="up",
        calculation_methodology="4-week moving average of official KSAMB trade settlement prices",
        source_reference="Karnataka State Agricultural Marketing Board (KSAMB) e-Mandi Daily Arrivals",
        is_forecast=False,  # Strictly False: no fabricated forecasts
        notes="Computed from 28 verified trading sessions. No synthetic estimates included.",
    )
    db_session.add(trend)
    db_session.commit()

    fetched = db_session.scalar(select(DemandTrend).where(DemandTrend.crop_id == crop.id))
    assert fetched is not None
    assert fetched.is_forecast is False
    assert fetched.trend_direction == "up"
    assert fetched.price_change_percentage == Decimal("4.25")
    assert "KSAMB" in fetched.source_reference
    assert "moving average" in fetched.calculation_methodology


def test_area3_nearby_buyers_verified_distinction(db_session: Session):
    """
    Area 3: Nearby Buyers
    Store buyer profiles, locations, contact details where verified, produce
    requirements and purchase offers. Distinguish verified and unverified records.
    """
    crop = Crop(code="onion", name="Onion", kannada_name="ಈರುಳ್ಳಿ", category="Vegetables")
    db_session.add(crop)
    db_session.commit()

    # 1. Verified Buyer
    verified_buyer = Buyer(
        business_name="Kolar Horticulture Farmer Producer Co.",
        business_type="FPO Aggregator",
        district="Kolar",
        taluk="Kolar",
        is_verified=True,  # Explicitly verified
        verification_badge="APMC Licensed Aggregator",
        verification_source="APMC Trader Reg #KA-KLR-2024-88",
        contact_person="Ravi Kumar",
        contact_phone="+91 98450 12345",
    )

    # 2. Unverified Buyer
    unverified_buyer = Buyer(
        business_name="Local Direct Trader",
        business_type="Wholesale Trader",
        district="Kolar",
        is_verified=False,  # Unverified
        verification_badge="Pending Verification",
        contact_person=None,  # Not displayed until verified
        contact_phone=None,
    )

    db_session.add_all([verified_buyer, unverified_buyer])
    db_session.commit()

    # Create Requirement and Offer for verified buyer
    req = BuyerRequirement(
        buyer_id=verified_buyer.id,
        crop_id=crop.id,
        quality_grade="Grade A",
        minimum_quantity=Decimal("50.00"),
        maximum_quantity=Decimal("500.00"),
        unit="Quintals",
    )
    offer = BuyerOffer(
        buyer_id=verified_buyer.id,
        crop_id=crop.id,
        offered_price=Decimal("1750.00"),
        unit="₹/Quintal",
        payment_terms="Immediate Bank Transfer (NEFT/RTGS)",
        is_verified_offer=True,
        valid_until=datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=7),
    )
    db_session.add_all([req, offer])
    db_session.commit()

    # Verify query distinguishes verified vs unverified
    verified_list = db_session.scalars(select(Buyer).where(Buyer.is_verified.is_(True))).all()
    assert len(verified_list) == 1
    assert verified_list[0].business_name == "Kolar Horticulture Farmer Producer Co."
    assert verified_list[0].contact_phone == "+91 98450 12345"

    unverified_list = db_session.scalars(select(Buyer).where(Buyer.is_verified.is_(False))).all()
    assert len(unverified_list) == 1
    assert unverified_list[0].contact_phone is None

    # Verify relationship
    assert len(verified_buyer.requirements) == 1
    assert len(verified_buyer.offers) == 1
    assert verified_buyer.offers[0].offered_price == Decimal("1750.00")
    assert verified_buyer.offers[0].is_verified_offer is True


def test_area4_transportation_hybrid_approach(db_session: Session):
    """
    Area 4: Transportation
    Implement the approved hybrid approach:
    1. Valid verified transporter quotations have priority.
    2. If no suitable quotation exists, use configured vehicle rates and road distance.
    3. Store calculation method, source, timestamp and charge breakdown.
    4. Prevent double-counting.
    """
    market = Market(code="kr-market", name="K.R. Market", district="Bengaluru Urban")
    db_session.add(market)
    db_session.commit()

    # 1. Transporter & Vehicle
    transporter = Transporter(
        name="Gowda Rural Logistics",
        operating_district="Bengaluru Rural",
        contact_phone="+91 99000 55555",
        is_verified=True,
        verification_details="Commercial Carrier Permit KA-04-TR-2022",
    )
    db_session.add(transporter)
    db_session.commit()

    vehicle = Vehicle(
        transporter_id=transporter.id,
        vehicle_type="Small Commercial (Bolero Maxi)",
        capacity_quintals=Decimal("30.00"),
        registration_number="KA-04-D-1234",
    )
    db_session.add(vehicle)
    db_session.commit()

    # 2. Rate Card (Fallback Benchmark)
    rate_card = TransportRateCard(
        vehicle_type="Small Commercial (Bolero Maxi)",
        base_charge=Decimal("600.00"),
        per_km_rate=Decimal("22.50"),
        loading_unloading_charge=Decimal("350.00"),
        effective_from=datetime.date(2026, 1, 1),
        source="Karnataka State Goods Transport Association Benchmark Schedule",
    )
    db_session.add(rate_card)
    db_session.commit()

    # 3. Verified Quotation (Priority)
    valid_until = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=10)
    quotation = TransporterQuotation(
        transporter_id=transporter.id,
        vehicle_id=vehicle.id,
        origin_district="Bengaluru Rural",
        origin_taluk="Nelamangala",
        destination_market_id=market.id,
        quoted_price=Decimal("1650.00"),
        max_weight_quintals=Decimal("30.00"),
        is_verified_quotation=True,  # Priority quote
        valid_from=datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1),
        valid_until=valid_until,
    )
    db_session.add(quotation)
    db_session.commit()

    # Case A: Hybrid Calculation using Priority Verified Quotation
    calc_quote = TransportCostCalculation(
        origin_location="Nelamangala Village",
        origin_district="Bengaluru Rural",
        destination_market_id=market.id,
        distance_km=Decimal("42.00"),
        weight_quintals=Decimal("25.00"),
        vehicle_type="Small Commercial (Bolero Maxi)",
        calculation_method="VERIFIED_QUOTATION",  # Priority rule applied
        transporter_quotation_id=quotation.id,
        rate_card_id=None,
        base_charge=Decimal("1650.00"),
        distance_charge=Decimal("0.00"),
        handling_charge=Decimal("0.00"),
        total_transport_cost=Decimal("1650.00"),
        charge_breakdown={
            "method": "VERIFIED_QUOTATION",
            "quotation_id": quotation.id,
            "transporter_name": "Gowda Rural Logistics",
            "quoted_total": 1650.00,
            "priority_rule": "Verified transporter quotation takes precedence over distance benchmark",
        },
        source="Verified Transporter Quote #GOW-2026-09",
    )
    db_session.add(calc_quote)
    db_session.commit()

    # Case B: Hybrid Fallback using Rate Card & Road Distance (No quote available)
    # distance = 42 km, base = 600, distance_charge = 42 * 22.50 = 945, handling = 350. Total = 1895.00
    base_fee = rate_card.base_charge
    dist_fee = Decimal("42.00") * rate_card.per_km_rate  # 945.00
    handling_fee = rate_card.loading_unloading_charge  # 350.00
    total_fee = base_fee + dist_fee + handling_fee  # 1895.00

    calc_benchmark = TransportCostCalculation(
        origin_location="Nelamangala Village",
        origin_district="Bengaluru Rural",
        destination_market_id=market.id,
        distance_km=Decimal("42.00"),
        weight_quintals=Decimal("25.00"),
        vehicle_type="Small Commercial (Bolero Maxi)",
        calculation_method="BENCHMARK_VEHICLE_RATE",  # Fallback rule applied
        transporter_quotation_id=None,
        rate_card_id=rate_card.id,
        base_charge=base_fee,
        distance_charge=dist_fee,
        handling_charge=handling_fee,
        total_transport_cost=total_fee,
        charge_breakdown={
            "method": "BENCHMARK_VEHICLE_RATE",
            "rate_card_id": rate_card.id,
            "base_mobilization": float(base_fee),
            "distance_transit": float(dist_fee),
            "loading_unloading": float(handling_fee),
            "total": float(total_fee),
            "double_counting_prevented": True,
        },
        source="Karnataka State Goods Transport Association Benchmark Schedule",
    )
    db_session.add(calc_benchmark)
    db_session.commit()

    # Assertions for Case A
    assert calc_quote.calculation_method == "VERIFIED_QUOTATION"
    assert calc_quote.total_transport_cost == Decimal("1650.00")
    assert calc_quote.transporter_quotation_id == quotation.id

    # Assertions for Case B (Ensuring zero double counting)
    assert calc_benchmark.calculation_method == "BENCHMARK_VEHICLE_RATE"
    assert calc_benchmark.total_transport_cost == Decimal("1895.00")
    assert calc_benchmark.base_charge + calc_benchmark.distance_charge + calc_benchmark.handling_charge == calc_benchmark.total_transport_cost


def test_area5_produce_quantity_and_timing_validation(db_session: Session):
    """
    Area 5: Produce Quantity and Timing
    Store farmer-entered crop, quantity, unit, expected harvest date and intended selling date.
    Validates positive quantity and selling date >= harvest date.
    """
    crop = Crop(code="groundnut", name="Groundnut", kannada_name="ಕಡಲೆಕಾಯಿ", category="Oilseeds")
    db_session.add(crop)
    db_session.commit()

    # 1. Valid Produce Entry
    produce = FarmerProduceLot(
        farmer_identifier="farmer-session-session-1234",
        crop_id=crop.id,
        variety="TMV-2",
        quantity=Decimal("35.50"),
        unit="Quintals",
        district="Dharwad",
        taluk="Hubballi",
        village="Shirguppi",
        expected_harvest_date=datetime.date(2026, 11, 15),
        intended_selling_date=datetime.date(2026, 11, 20),
        storage_condition="on_farm_covered",
    )
    db_session.add(produce)
    db_session.commit()

    fetched = db_session.scalar(select(FarmerProduceLot).where(FarmerProduceLot.id == produce.id))
    assert fetched is not None
    assert fetched.quantity == Decimal("35.50")
    assert fetched.unit == "Quintals"
    assert fetched.expected_harvest_date == datetime.date(2026, 11, 15)
    assert fetched.intended_selling_date == datetime.date(2026, 11, 20)
    assert fetched.intended_selling_date >= fetched.expected_harvest_date


def test_produce_quantity_validation_negative_fails(db_session: Session):
    """
    Area 5 Validation: Quantity must be strictly positive (> 0).
    """
    crop = Crop(code="maize", name="Maize", kannada_name="ಮೆಕ್ಕೆಜೋಳ", category="Grains")
    db_session.add(crop)
    db_session.commit()

    invalid_produce = FarmerProduceLot(
        farmer_identifier="farmer-inv-1",
        crop_id=crop.id,
        quantity=Decimal("-10.00"),  # Invalid negative quantity
        unit="Quintals",
        district="Belagavi",
        expected_harvest_date=datetime.date(2026, 11, 1),
        intended_selling_date=datetime.date(2026, 11, 5),
    )
    db_session.add(invalid_produce)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_produce_timing_validation_selling_before_harvest_fails(db_session: Session):
    """
    Area 5 Validation: Intended selling date must be on or after expected harvest date.
    """
    crop = Crop(code="chilli", name="Green Chilli", kannada_name="ಹಸಿಮೆಣಸಿನಕಾಯಿ", category="Vegetables")
    db_session.add(crop)
    db_session.commit()

    invalid_timing = FarmerProduceLot(
        farmer_identifier="farmer-inv-2",
        crop_id=crop.id,
        quantity=Decimal("15.00"),
        unit="Quintals",
        district="Belagavi",
        expected_harvest_date=datetime.date(2026, 11, 25),
        intended_selling_date=datetime.date(2026, 11, 10),  # Invalid: selling before harvesting!
    )
    db_session.add(invalid_timing)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_db_health_endpoint():
    """
    Test GET /api/v1/db-health returns diagnostics without raising 500.
    """
    response = client.get("/api/v1/db-health")
    assert response.status_code == 200
    data = response.json()
    assert "database_configured" in data
    assert "database_connected" in data
    assert data["phase"] == "Phase 3: PostgreSQL Database Foundation"

