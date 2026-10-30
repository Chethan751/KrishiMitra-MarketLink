import datetime
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.main import app
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.buyer import Buyer, BuyerCrop, BuyerVerificationDocument, BuyerMarketCoverage, BuyerAuditLog
from backend.app.models.enquiry import FarmerEnquiry, BuyerEnquiryResponse


@pytest.fixture(scope="function")
def test_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()

    # Seed canonical crop and APMC market
    ragi = Crop(id=1, code="ragi", name="Ragi", kannada_name="ರಾಗಿ", category="Cereals", is_active=True)
    tomato = Crop(id=2, code="tomato", name="Tomato", kannada_name="ಟೊಮ್ಯಾಟೊ", category="Vegetables", is_active=True)
    market = Market(
        id=1,
        code="mandya-apmc",
        name="Mandya APMC",
        kannada_name="ಮಂಡ್ಯ ಎಪಿಎಂಸಿ",
        district="Mandya",
        taluk="Mandya",
        state="Karnataka",
        latitude=Decimal("12.5230"),
        longitude=Decimal("76.8970"),
        is_active=True,
    )
    session.add_all([ragi, tomato, market])
    session.commit()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_db: Session):
    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# ==============================================================================
# SUBPHASE 8.3: BUYER REGISTRATION TESTS
# ==============================================================================

def test_buyer_registration_initializes_pending_verification(client: TestClient):
    payload = {
        "business_name": "Cauvery Agri Traders",
        "buyer_type": "Wholesale Trader",
        "district": "Mandya",
        "taluk": "Mandya",
        "registration_number": "APMC-MND-2024-001",
        "public_phone": "08232-224411",
        "crops": [
            {
                "crop_code": "ragi",
                "variety": "Local",
                "minimum_quantity": 25.0,
                "maximum_quantity": 500.0,
                "quantity_unit": "Quintals",
            }
        ],
        "verification_documents": [
            {
                "document_type": "APMC_LICENSE",
                "document_reference": "APMC-MND-2024-001",
            }
        ],
    }
    response = client.post("/api/v1/buyers/register", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert data["business_name"] == "Cauvery Agri Traders"
    assert data["district"] == "Mandya"
    assert data["verification_status"] == "pending_verification"
    assert data["is_verified"] is False
    assert data["buyer_code"].startswith("BYR-MAN-")
    assert len(data["crops"]) == 1
    assert data["crops"][0]["crop_code"] == "ragi"
    assert len(data["audit_logs"]) == 1
    assert data["audit_logs"][0]["action"] == "registered"


def test_buyer_registration_duplicate_rejection(client: TestClient):
    payload = {
        "business_name": "Mysuru Grain Merchants",
        "buyer_type": "Wholesale Trader",
        "district": "Mysuru",
        "registration_number": "GST-29AAAAA0000A1Z5",
    }
    resp1 = client.post("/api/v1/buyers/register", json=payload)
    assert resp1.status_code == 201

    # Attempt duplicate registration with same registration number
    resp2 = client.post("/api/v1/buyers/register", json=payload)
    assert resp2.status_code == 409
    assert "already registered" in resp2.json()["detail"]


def test_buyer_registration_invalid_crop_code_rejected(client: TestClient):
    payload = {
        "business_name": "Invalid Crop Buyer",
        "buyer_type": "Food Processor",
        "district": "Bengaluru Rural",
        "crops": [{"crop_code": "non_existent_crop"}],
    }
    response = client.post("/api/v1/buyers/register", json=payload)
    assert response.status_code == 404
    assert "not found in canonical crop master" in response.json()["detail"]


# ==============================================================================
# SUBPHASE 8.4: BUYER VERIFICATION TESTS
# ==============================================================================

def test_buyer_verification_authorization_enforcement(client: TestClient):
    # Register applicant
    reg_payload = {
        "business_name": "Kolar Tomato Exports",
        "buyer_type": "Food Processor",
        "district": "Kolar",
    }
    buyer_id = client.post("/api/v1/buyers/register", json=reg_payload).json()["id"]

    # Unauthorized role (farmer/user) attempts review actions
    forbidden_headers = {"X-Role": "farmer"}
    queue_resp = client.get("/api/v1/buyers/review/queue", headers=forbidden_headers)
    assert queue_resp.status_code == 403

    approve_resp = client.post(f"/api/v1/buyers/review/{buyer_id}/approve", headers=forbidden_headers)
    assert approve_resp.status_code == 403


def test_buyer_verification_approve_and_reject_lifecycle(client: TestClient):
    reg_payload = {
        "business_name": "Shimoga Areca Traders",
        "buyer_type": "Wholesale Trader",
        "district": "Shivamogga",
    }
    buyer_id = client.post("/api/v1/buyers/register", json=reg_payload).json()["id"]

    reviewer_headers = {"X-Role": "admin"}

    # Reviewer examines queue
    queue = client.get("/api/v1/buyers/review/queue", headers=reviewer_headers).json()
    assert queue["total"] >= 1

    # Reviewer approves buyer
    approve_payload = {
        "verification_badge": "APMC Licensed Trader",
        "verification_source": "KSAMB License #SHM-4412",
        "reason": "Statutory license verified with Shivamogga APMC secretary.",
    }
    appr_resp = client.post(
        f"/api/v1/buyers/review/{buyer_id}/approve",
        json=approve_payload,
        headers=reviewer_headers,
    )
    assert appr_resp.status_code == 200
    appr_data = appr_resp.json()
    assert appr_data["verification_status"] == "verified"
    assert appr_data["is_verified"] is True
    assert appr_data["verification_badge"] == "APMC Licensed Trader"
    assert appr_data["verified_at"] is not None

    # Verify audit log reflects approval
    detail = client.get(f"/api/v1/buyers/review/{buyer_id}", headers=reviewer_headers).json()
    actions = [a["action"] for a in detail["audit_logs"]]
    assert "verified" in actions


def test_buyer_rejection_requires_reason(client: TestClient):
    reg_payload = {"business_name": "Bogus Trading Corp", "buyer_type": "Wholesale Trader", "district": "Ballari"}
    buyer_id = client.post("/api/v1/buyers/register", json=reg_payload).json()["id"]

    reviewer_headers = {"X-Role": "reviewer"}

    # Empty rejection reason rejected
    rej_fail = client.post(
        f"/api/v1/buyers/review/{buyer_id}/reject",
        json={"reason": "   "},
        headers=reviewer_headers,
    )
    assert rej_fail.status_code == 422

    # Valid rejection
    rej_pass = client.post(
        f"/api/v1/buyers/review/{buyer_id}/reject",
        json={"reason": "Fake APMC trader certificate submitted."},
        headers=reviewer_headers,
    )
    assert rej_pass.status_code == 200
    assert rej_pass.json()["verification_status"] == "rejected"
    assert rej_pass.json()["is_verified"] is False


# ==============================================================================
# SUBPHASE 8.5 & 8.6: DISCOVERY, SEARCH & NEARBY TESTS
# ==============================================================================

def test_verified_only_public_discovery_isolation(client: TestClient):
    # Register 1 buyer (starts pending)
    payload = {
        "business_name": "Hassan Potato Syndicate",
        "buyer_type": "Wholesale Trader",
        "district": "Hassan",
        "crops": [{"crop_code": "tomato"}],
    }
    b_id = client.post("/api/v1/buyers/register", json=payload).json()["id"]

    # Public discovery (verified_only=True by default) should return 0 buyers
    pub_list = client.get("/api/v1/buyers").json()
    assert pub_list["total"] == 0

    pub_crop = client.get("/api/v1/buyers/by-crop/tomato").json()
    assert pub_crop["total"] == 0

    # Approve buyer
    client.post(
        f"/api/v1/buyers/review/{b_id}/approve",
        headers={"X-Role": "reviewer"},
    )

    # Now appears in public discovery
    pub_list_after = client.get("/api/v1/buyers").json()
    assert pub_list_after["total"] == 1
    assert pub_list_after["items"][0]["business_name"] == "Hassan Potato Syndicate"


def test_nearby_buyer_haversine_calculation(client: TestClient):
    # Mandya coordinates: lat=12.5230, lon=76.8970
    reg_payload = {
        "business_name": "Mandya Jaggery & Ragi Aggregators",
        "buyer_type": "FPO Aggregator",
        "district": "Mandya",
        "latitude": 12.5250,
        "longitude": 76.8950,
        "crops": [{"crop_code": "ragi"}],
    }
    b_id = client.post("/api/v1/buyers/register", json=reg_payload).json()["id"]
    client.post(f"/api/v1/buyers/review/{b_id}/approve", headers={"X-Role": "admin"})

    # Search nearby from Mandya town (approx 0.3 km away)
    resp = client.get("/api/v1/buyers/nearby?lat=12.5230&lon=76.8970&radius_km=10")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["distance_km"] is not None
    assert data["items"][0]["distance_km"] < 1.0  # Under 1 km
    assert data["items"][0]["distance_calculation_method"] == "Straight-line distance (Haversine)"


def test_nearby_buyer_no_gps_fallback_honesty(client: TestClient):
    reg_payload = {
        "business_name": "Belagavi Sugar Processors",
        "buyer_type": "Food Processor",
        "district": "Belagavi",
    }
    b_id = client.post("/api/v1/buyers/register", json=reg_payload).json()["id"]
    client.post(f"/api/v1/buyers/review/{b_id}/approve", headers={"X-Role": "admin"})

    # Farmer queries without GPS coordinates, selecting district Belagavi
    resp = client.get("/api/v1/buyers/nearby?district=Belagavi")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    # NEVER fabricates distance or defaults to Bengaluru
    assert data["items"][0]["distance_km"] is None
    assert "no GPS coordinates provided" in data["items"][0]["distance_calculation_method"]


# ==============================================================================
# SUBPHASE 8.7: FARMER ENQUIRY & BUYER RESPONSE TESTS
# ==============================================================================

def test_farmer_enquiry_contact_privacy_consent_enforcement(client: TestClient):
    reg_payload = {
        "business_name": "Kolar Fresh Hub",
        "buyer_type": "Wholesale Trader",
        "district": "Kolar",
        "crops": [{"crop_code": "tomato"}],
    }
    buyer_id = client.post("/api/v1/buyers/register", json=reg_payload).json()["id"]
    client.post(f"/api/v1/buyers/review/{buyer_id}/approve", headers={"X-Role": "admin"})

    # 1. Enquiry WITH consent_status=False
    enquiry_payload_no_consent = {
        "buyer_id": buyer_id,
        "crop_code": "tomato",
        "quantity": 100.0,
        "farmer_name": "Basavaraju",
        "farmer_phone": "9845012345",
        "farmer_location": "Bangarpet, Kolar",
        "consent_status": False,
        "message": "Grade A ripe tomatoes available for harvest tomorrow.",
    }
    res1 = client.post("/api/v1/enquiries", json=enquiry_payload_no_consent)
    assert res1.status_code == 201
    enquiry1_id = res1.json()["id"]

    # Designated buyer inspects inbox: Farmer phone MUST be masked
    buyer_inbox = client.get(f"/api/v1/enquiries/buyer?buyer_id={buyer_id}").json()
    assert buyer_inbox["total"] >= 1
    matching_enquiry = [e for e in buyer_inbox["items"] if e["id"] == enquiry1_id][0]
    assert matching_enquiry["farmer_phone"] == "Contact withheld by farmer (consent not granted)"

    # 2. Enquiry WITH consent_status=True
    enquiry_payload_consent = {
        "buyer_id": buyer_id,
        "crop_code": "tomato",
        "quantity": 50.0,
        "farmer_name": "Manjunath",
        "farmer_phone": "9845099999",
        "consent_status": True,
    }
    res2 = client.post("/api/v1/enquiries", json=enquiry_payload_consent)
    assert res2.status_code == 201
    enquiry2_id = res2.json()["id"]

    buyer_inbox2 = client.get(f"/api/v1/enquiries/buyer?buyer_id={buyer_id}").json()
    matching_enquiry2 = [e for e in buyer_inbox2["items"] if e["id"] == enquiry2_id][0]
    assert matching_enquiry2["farmer_phone"] == "9845099999"


def test_buyer_enquiry_response_and_ownership_check(client: TestClient):
    b1_id = client.post("/api/v1/buyers/register", json={"business_name": "Buyer 1", "buyer_type": "Trader", "district": "Mandya"}).json()["id"]
    b2_id = client.post("/api/v1/buyers/register", json={"business_name": "Buyer 2", "buyer_type": "Trader", "district": "Mysuru"}).json()["id"]
    client.post(f"/api/v1/buyers/review/{b1_id}/approve", headers={"X-Role": "admin"})
    client.post(f"/api/v1/buyers/review/{b2_id}/approve", headers={"X-Role": "admin"})

    # Farmer sends enquiry to Buyer 1
    enq_payload = {
        "buyer_id": b1_id,
        "crop_code": "ragi",
        "quantity": 200.0,
        "farmer_name": "Channappa",
    }
    enq_id = client.post("/api/v1/enquiries", json=enq_payload).json()["id"]

    # Buyer 2 tries to respond to Buyer 1's enquiry -> HTTP 403 Forbidden
    unauthorized_resp = client.post(
        f"/api/v1/enquiries/{enq_id}/respond?buyer_id={b2_id}",
        json={"response_message": "Unauthorized offer", "offered_price": 2800.0},
    )
    assert unauthorized_resp.status_code == 403

    # Buyer 1 responds with an indicative offer
    authorized_resp = client.post(
        f"/api/v1/enquiries/{enq_id}/respond?buyer_id={b1_id}",
        json={
            "response_message": "We can procure 200 Quintals at ₹2,850/Quintal upon quality inspection.",
            "offered_price": 2850.0,
            "quantity_available": 200.0,
            "response_status": "responded",
        },
    )
    assert authorized_resp.status_code == 200
    data = authorized_resp.json()
    assert data["enquiry_status"] == "responded"
    assert len(data["responses"]) == 1
    assert float(data["responses"][0]["offered_price"]) == 2850.0
    assert data["responses"][0]["is_indicative_offer"] is True


def test_enquiry_quantity_check_constraint(client: TestClient):
    # Quantity <= 0 must be rejected
    b_id = client.post("/api/v1/buyers/register", json={"business_name": "Test Qty Buyer", "buyer_type": "Trader", "district": "Mandya"}).json()["id"]
    client.post(f"/api/v1/buyers/review/{b_id}/approve", headers={"X-Role": "admin"})

    res = client.post(
        "/api/v1/enquiries",
        json={
            "buyer_id": b_id,
            "crop_code": "ragi",
            "quantity": 0.0,
            "farmer_name": "Test Farmer",
        },
    )
    assert res.status_code == 422
