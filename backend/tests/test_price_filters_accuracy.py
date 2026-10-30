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


@pytest.fixture(scope="module")
def filter_test_db():
    """Isolated SQLite test DB with explicit Tumakuru, Tiptur, Ballari, and Davanagere markets and crops."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSession()

    # 1. Seed Crops
    crop_ragi = Crop(
        code="ragi",
        name="Ragi",
        kannada_name="ರಾಗಿ",
        category="Cereals",
        is_active=True,
    )
    crop_rice = Crop(
        code="rice",
        name="Rice",
        kannada_name="ಅಕ್ಕಿ",
        category="Cereals",
        is_active=True,
    )
    crop_coconut = Crop(
        code="coconut",
        name="Coconut",
        kannada_name="ತೆಂಗಿನಕಾಯಿ",
        category="Plantation",
        is_active=True,
    )
    db.add_all([crop_ragi, crop_rice, crop_coconut])
    db.commit()

    # 2. Seed Markets (Crucial: Separate Tumakuru APMC and Tiptur APMC in Tumakuru district)
    m_tumakuru = Market(
        code="tumakuru-apmc",
        name="Tumakuru APMC Market Yard",
        kannada_name="ತುಮಕೂರು ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಆವರಣ",
        district="Tumakuru",
        taluk="Tumakuru",
        state="Karnataka",
        is_apmc_registered=True,
        market_type="principal_market_yard",
        verification_status="verified",
    )
    m_tiptur = Market(
        code="tiptur-apmc",
        name="Tiptur APMC Copra Yard",
        kannada_name="ತಿಪಟೂರು ಎಪಿಎಂಸಿ ಕೊಬ್ಬರಿ ಮಾರುಕಟ್ಟೆ",
        district="Tumakuru",
        taluk="Tiptur",
        state="Karnataka",
        is_apmc_registered=True,
        market_type="sub_market_yard",
        verification_status="verified",
    )
    m_ballari = Market(
        code="ballari-apmc",
        name="Ballari APMC Market Yard",
        kannada_name="ಬಳ್ಳಾರಿ ಎಪಿಎಂಸಿ",
        district="Ballari",
        taluk="Ballari",
        state="Karnataka",
        is_apmc_registered=True,
        market_type="principal_market_yard",
        verification_status="verified",
    )
    m_davangere = Market(
        code="davangere-apmc",
        name="Davanagere APMC Market Yard",
        kannada_name="ದಾವಣಗೆರೆ ಎಪಿಎಂಸಿ",
        district="Davanagere",
        taluk="Davanagere",
        state="Karnataka",
        is_apmc_registered=True,
        market_type="principal_market_yard",
        verification_status="verified",
    )
    db.add_all([m_tumakuru, m_tiptur, m_ballari, m_davangere])
    db.commit()

    # 3. Seed Observations
    # P1: Ragi at Tumakuru APMC (Tumakuru district), verified, 2026-10-15
    p1 = MarketPrice(
        crop_id=crop_ragi.id,
        market_id=m_tumakuru.id,
        crop_name="Ragi",
        market_name="Tumakuru APMC",
        district="Tumakuru",
        min_price=Decimal("3100.00"),
        max_price=Decimal("3500.00"),
        modal_price=Decimal("3350.00"),
        reported_date=datetime.date(2026, 10, 15),
        source="data.gov.in (AGMARKNET)",
        verification_status="verified",
    )
    # P2: Coconut at Tiptur APMC (Tumakuru district), verified, 2026-10-20
    p2 = MarketPrice(
        crop_id=crop_coconut.id,
        market_id=m_tiptur.id,
        crop_name="Coconut",
        market_name="Tiptur APMC",
        district="Tumakuru",
        min_price=Decimal("9500.00"),
        max_price=Decimal("11000.00"),
        modal_price=Decimal("10500.00"),
        reported_date=datetime.date(2026, 10, 20),
        source="data.gov.in (AGMARKNET)",
        verification_status="verified",
    )
    # P3: Rice at Ballari APMC (Ballari district), verified, 2026-10-25
    p3 = MarketPrice(
        crop_id=crop_rice.id,
        market_id=m_ballari.id,
        crop_name="Rice",
        market_name="Ballari APMC",
        district="Ballari",
        min_price=Decimal("4000.00"),
        max_price=Decimal("4500.00"),
        modal_price=Decimal("4200.00"),
        reported_date=datetime.date(2026, 10, 25),
        source="data.gov.in (AGMARKNET)",
        verification_status="verified",
    )
    # P4: Ragi at Davanagere APMC (Davanagere district), verified, 2026-10-30
    p4 = MarketPrice(
        crop_id=crop_ragi.id,
        market_id=m_davangere.id,
        crop_name="Ragi",
        market_name="Davanagere APMC",
        district="Davanagere",
        min_price=Decimal("3200.00"),
        max_price=Decimal("3600.00"),
        modal_price=Decimal("3450.00"),
        reported_date=datetime.date(2026, 10, 30),
        source="data.gov.in (AGMARKNET)",
        verification_status="verified",
    )
    # P5: Ragi at Tumakuru APMC, UNVERIFIED (pending), 2026-10-30 -> Should NEVER show in public filter
    p5_unverified = MarketPrice(
        crop_id=crop_ragi.id,
        market_id=m_tumakuru.id,
        crop_name="Ragi",
        market_name="Tumakuru APMC",
        district="Tumakuru",
        modal_price=Decimal("9999.00"),
        reported_date=datetime.date(2026, 10, 30),
        source="data.gov.in (AGMARKNET)",
        verification_status="pending_verification",
    )
    db.add_all([p1, p2, p3, p4, p5_unverified])
    db.flush()

    # P6: Ragi at Tumakuru APMC, SUPERSEDED -> Should NEVER show in public filter
    p6_superseded = MarketPrice(
        crop_id=crop_ragi.id,
        market_id=m_tumakuru.id,
        crop_name="Ragi",
        market_name="Tumakuru APMC",
        district="Tumakuru",
        modal_price=Decimal("3000.00"),
        reported_date=datetime.date(2026, 10, 14),
        source="data.gov.in (AGMARKNET)",
        verification_status="verified",
        superseded_by_id=p1.id,
    )
    db.add(p6_superseded)
    db.commit()

    yield db
    db.close()


@pytest.fixture(scope="module")
def filter_client(filter_test_db):
    def override_get_db():
        try:
            yield filter_test_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


class TestMarketPriceFilterAccuracy:
    """Rigorous verification of Phase 8 backend filtering matrix and accuracy."""

    def test_filter_crop_only(self, filter_client):
        """Only observations matching the specified crop code are returned."""
        res = filter_client.get("/api/v1/prices?crop_code=ragi")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 2  # P1 (Tumakuru) and P4 (Davanagere)
        assert all(item["crop_code"] == "ragi" for item in data["items"])

    def test_filter_district_only_canonical(self, filter_client):
        """District filter with canonical spelling 'Tumakuru' returns both Tumakuru and Tiptur markets."""
        res = filter_client.get("/api/v1/prices?district=Tumakuru")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 2  # P1 (Tumakuru APMC) and P2 (Tiptur APMC)
        market_codes = {item["market_code"] for item in data["items"]}
        assert market_codes == {"tumakuru-apmc", "tiptur-apmc"}

    def test_filter_district_alias_tumkur(self, filter_client):
        """District filter with regional alias 'Tumkur' normalizes to Tumakuru and matches both yards."""
        res = filter_client.get("/api/v1/prices?district=Tumkur")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 2
        market_codes = {item["market_code"] for item in data["items"]}
        assert market_codes == {"tumakuru-apmc", "tiptur-apmc"}

    def test_filter_district_with_no_verified_prices(self, filter_client):
        """Querying a district with 0 verified prices returns an empty listing with total 0 (not an error)."""
        res = filter_client.get("/api/v1/prices?district=Kodagu")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 0
        assert data["items"] == []

    def test_filter_tumakuru_no_prices_in_selected_date_range(self, filter_client):
        """Querying Tumakuru for a date range with no trade sessions returns total 0 cleanly."""
        res = filter_client.get("/api/v1/prices?district=Tumakuru&date_from=2026-11-01&date_to=2026-11-30")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 0
        assert data["items"] == []

    def test_filter_district_alias_bellary(self, filter_client):
        """District filter with regional alias 'Bellary' normalizes to Ballari."""
        res = filter_client.get("/api/v1/prices?district=Bellary")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 1
        assert data["items"][0]["market_code"] == "ballari-apmc"

    def test_tiptur_and_tumakuru_market_separation(self, filter_client):
        """Tumakuru APMC and Tiptur APMC are separate locations and can be queried independently."""
        # Query Tumakuru APMC specifically
        res_tum = filter_client.get("/api/v1/prices?market_code=tumakuru-apmc")
        assert res_tum.status_code == 200
        data_tum = res_tum.json()
        assert data_tum["pagination"]["total"] == 1
        assert data_tum["items"][0]["market_name"] == "Tumakuru APMC"
        assert data_tum["items"][0]["crop_name"] == "Ragi"

        # Query Tiptur APMC specifically
        res_tip = filter_client.get("/api/v1/prices?market_code=tiptur-apmc")
        assert res_tip.status_code == 200
        data_tip = res_tip.json()
        assert data_tip["pagination"]["total"] == 1
        assert data_tip["items"][0]["market_name"] == "Tiptur APMC"
        assert data_tip["items"][0]["crop_name"] == "Coconut"

    def test_filter_date_only_range(self, filter_client):
        """Date-only filter with inclusive boundaries reported_date >= date_from and <= date_to."""
        # Range: Oct 18 to Oct 26 -> Matches P2 (Oct 20) and P3 (Oct 25)
        res = filter_client.get("/api/v1/prices?date_from=2026-10-18&date_to=2026-10-26")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 2
        dates = {item["reported_date"] for item in data["items"]}
        assert dates == {"2026-10-20", "2026-10-25"}

    def test_filter_market_only(self, filter_client):
        """Market-only filter returns all verified prices for that market yard."""
        res = filter_client.get("/api/v1/prices?market_code=davangere-apmc")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 1
        assert data["items"][0]["market_code"] == "davangere-apmc"

    def test_filter_crop_and_district(self, filter_client):
        """Crop + District combined using logical AND."""
        # Ragi in Tumakuru -> P1 only (not Coconut in Tumakuru, not Ragi in Davanagere)
        res = filter_client.get("/api/v1/prices?crop_code=ragi&district=Tumakuru")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 1
        assert data["items"][0]["crop_code"] == "ragi"
        assert data["items"][0]["district"] == "Tumakuru"

    def test_filter_crop_and_date(self, filter_client):
        """Crop + Date combined using logical AND."""
        # Ragi on or after Oct 25 -> P4 only (Oct 30), not P1 (Oct 15)
        res = filter_client.get("/api/v1/prices?crop_code=ragi&date_from=2026-10-25")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 1
        assert data["items"][0]["reported_date"] == "2026-10-30"

    def test_filter_district_and_date(self, filter_client):
        """District + Date combined using logical AND."""
        # Tumakuru on or before Oct 18 -> P1 only (Oct 15), not P2 (Oct 20)
        res = filter_client.get("/api/v1/prices?district=Tumakuru&date_to=2026-10-18")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 1
        assert data["items"][0]["reported_date"] == "2026-10-15"

    def test_filter_crop_district_and_date(self, filter_client):
        """Crop + District + Date combined using logical AND."""
        # Ragi + Tumakuru + Oct 10 to Oct 20 -> P1 only
        res = filter_client.get("/api/v1/prices?crop_code=ragi&district=Tumakuru&date_from=2026-10-10&date_to=2026-10-20")
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 1
        assert data["items"][0]["crop_code"] == "ragi"
        assert data["items"][0]["market_code"] == "tumakuru-apmc"

    def test_filter_all_filters_together(self, filter_client):
        """Composable AND across crop_code, market_code, district, date_from, and date_to."""
        res = filter_client.get(
            "/api/v1/prices?crop_code=ragi&market_code=tumakuru-apmc&district=Tumakuru&date_from=2026-10-01&date_to=2026-10-31"
        )
        assert res.status_code == 200
        data = res.json()
        assert data["pagination"]["total"] == 1

    def test_invalid_date_range_422(self, filter_client):
        """date_from > date_to returns HTTP 422 Unprocessable Content."""
        res = filter_client.get("/api/v1/prices?date_from=2026-10-31&date_to=2026-10-01")
        assert res.status_code == 422
        assert "Invalid date range: date_from must be on or before date_to" in res.json()["detail"]

    def test_verified_only_visibility(self, filter_client):
        """Pending verification records (P5) are excluded from public price listing."""
        res = filter_client.get("/api/v1/prices")
        assert res.status_code == 200
        data = res.json()
        modal_prices = [item["modal_price"] for item in data["items"]]
        assert "9999.00" not in modal_prices  # P5 is pending_verification
        assert all(item["verification_status"] == "verified" for item in data["items"])

    def test_superseded_record_exclusion(self, filter_client):
        """Superseded corrections (P6) are excluded by default."""
        res = filter_client.get("/api/v1/prices")
        assert res.status_code == 200
        data = res.json()
        modal_prices = [item["modal_price"] for item in data["items"]]
        assert "3000.00" not in modal_prices  # P6 is superseded
