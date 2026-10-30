import datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


# ==============================================================================
# SUB-SCHEMAS: CROPS, DOCUMENTS, MARKET COVERAGE, AUDIT LOGS
# ==============================================================================

class BuyerCropCreate(BaseModel):
    crop_id: Optional[int] = Field(None, description="Canonical crop ID")
    crop_code: Optional[str] = Field(None, description="Canonical crop slug code (e.g. 'tomato', 'ragi')")
    variety: Optional[str] = Field(None, max_length=100, description="Specific cultivar variety")
    minimum_quantity: Optional[Decimal] = Field(None, ge=0, description="Minimum lot size")
    maximum_quantity: Optional[Decimal] = Field(None, ge=0, description="Maximum procurement capacity")
    quantity_unit: str = Field("Quintals", max_length=50, description="Standardized measurement unit")
    quality_requirements: Optional[str] = Field(None, description="Moisture, foreign matter, or grade specifications")
    purchase_preferences: Optional[str] = Field(None, description="Farm-gate pickup or mandi delivery")


class BuyerCropResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    buyer_id: int
    crop_id: int
    crop_code: Optional[str] = None
    crop_name: Optional[str] = None
    crop_kannada_name: Optional[str] = None
    crop_category: Optional[str] = None
    variety: Optional[str] = None
    minimum_quantity: Optional[Decimal] = None
    maximum_quantity: Optional[Decimal] = None
    quantity_unit: str
    quality_requirements: Optional[str] = None
    purchase_preferences: Optional[str] = None
    is_active: bool


class BuyerDocumentCreate(BaseModel):
    document_type: str = Field(..., max_length=50, description="'APMC_LICENSE', 'GST_CERTIFICATE', 'FSSAI_LICENSE', 'FPO_CIN', 'IDENTITY_PROOF', 'OTHER'")
    document_reference: Optional[str] = Field(None, max_length=150, description="License or certificate identifier")
    storage_reference: Optional[str] = Field(None, description="Storage path or uploaded reference")


class BuyerDocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    buyer_id: int
    document_type: str
    document_reference: Optional[str] = None
    review_status: str
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime.datetime] = None
    rejection_reason: Optional[str] = None
    created_at: datetime.datetime


class BuyerMarketCoverageCreate(BaseModel):
    market_id: int = Field(..., description="APMC Market ID")
    coverage_type: str = Field("primary_yard", description="'primary_yard', 'sub_yard', 'procurement_center', 'sourcing_radius'")


class BuyerMarketCoverageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    buyer_id: int
    market_id: int
    market_code: Optional[str] = None
    market_name: Optional[str] = None
    district: str
    coverage_type: str
    created_at: datetime.datetime


class BuyerAuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    buyer_id: int
    action: str
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    performed_by: str
    reason: Optional[str] = None
    created_at: datetime.datetime


# ==============================================================================
# BUYER REGISTRATION & UPDATE SCHEMAS
# ==============================================================================

class BuyerRegistrationRequest(BaseModel):
    business_name: str = Field(..., min_length=2, max_length=200, description="Registered or trade business name")
    buyer_type: str = Field(..., max_length=100, description="'Wholesale Trader', 'FPO Aggregator', 'Food Processor', 'Institutional Buyer', 'Commission Agent'")
    description: Optional[str] = Field(None, description="Business background, facilities, or procurement description")
    registration_number: Optional[str] = Field(None, max_length=100, description="APMC license, GSTIN, FSSAI, or CIN")

    state: str = Field("Karnataka", max_length=100)
    district: str = Field(..., min_length=2, max_length=100, description="Karnataka district")
    taluk: Optional[str] = Field(None, max_length=100)
    village: Optional[str] = Field(None, max_length=100)
    address: Optional[str] = Field(None, description="Physical address or yard shop location")

    latitude: Optional[Decimal] = Field(None, ge=-90, le=90)
    longitude: Optional[Decimal] = Field(None, ge=-180, le=180)

    public_phone: Optional[str] = Field(None, max_length=20, description="Authorized public telephone for farmers")
    public_email: Optional[str] = Field(None, max_length=150, description="Authorized public email")
    website: Optional[str] = Field(None, max_length=255)

    contact_person: Optional[str] = Field(None, max_length=150, description="Authorized contact representative")
    contact_phone: Optional[str] = Field(None, max_length=20, description="Private verification contact number")
    contact_email: Optional[str] = Field(None, max_length=150, description="Private verification email")

    crops: List[BuyerCropCreate] = Field(default_factory=list, description="Crops buyer actively purchases")
    market_coverages: List[BuyerMarketCoverageCreate] = Field(default_factory=list, description="Supported APMC yards")
    verification_documents: List[BuyerDocumentCreate] = Field(default_factory=list, description="Evidence documents")

    @field_validator("business_name")
    @classmethod
    def validate_business_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Business name cannot be empty or whitespace.")
        return cleaned

    @field_validator("district")
    @classmethod
    def validate_district(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("District cannot be empty or whitespace.")
        return cleaned


class BuyerUpdateRequest(BaseModel):
    business_name: Optional[str] = Field(None, min_length=2, max_length=200)
    buyer_type: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None
    registration_number: Optional[str] = Field(None, max_length=100)
    taluk: Optional[str] = Field(None, max_length=100)
    village: Optional[str] = Field(None, max_length=100)
    address: Optional[str] = None
    latitude: Optional[Decimal] = Field(None, ge=-90, le=90)
    longitude: Optional[Decimal] = Field(None, ge=-180, le=180)
    public_phone: Optional[str] = Field(None, max_length=20)
    public_email: Optional[str] = Field(None, max_length=150)
    website: Optional[str] = Field(None, max_length=255)
    contact_person: Optional[str] = Field(None, max_length=150)
    contact_phone: Optional[str] = Field(None, max_length=20)
    contact_email: Optional[str] = Field(None, max_length=150)
    crops: Optional[List[BuyerCropCreate]] = None
    is_active: Optional[bool] = None


# ==============================================================================
# REVIEW & VERIFICATION SCHEMAS
# ==============================================================================

class BuyerReviewActionRequest(BaseModel):
    reason: Optional[str] = Field(None, description="Mandatory for rejection/suspension, optional for approval")
    verification_badge: Optional[str] = Field(None, description="Badge text (e.g. 'APMC Licensed Trader', 'Verified FPO')")
    verification_source: Optional[str] = Field(None, description="Statutory verification reference")
    notes: Optional[str] = Field(None, description="Internal reviewer audit notes")


# ==============================================================================
# RESPONSE MODELS: PUBLIC & ADMINISTRATIVE
# ==============================================================================

class BuyerPublicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    buyer_code: Optional[str] = None
    business_name: str
    buyer_type: str
    description: Optional[str] = None
    state: str
    district: str
    taluk: Optional[str] = None
    village: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[Decimal] = None
    longitude: Optional[Decimal] = None
    public_phone: Optional[str] = None
    public_email: Optional[str] = None
    website: Optional[str] = None

    verification_status: str
    is_verified: bool
    verification_badge: Optional[str] = None
    verification_source: Optional[str] = None
    verified_at: Optional[datetime.datetime] = None
    last_verified_at: Optional[datetime.datetime] = None
    is_active: bool

    crops: List[BuyerCropResponse] = Field(default_factory=list)
    market_coverages: List[BuyerMarketCoverageResponse] = Field(default_factory=list)

    # Contextual metadata
    distance_km: Optional[float] = None
    distance_calculation_method: Optional[str] = None
    is_self_reported: bool = True


class BuyerAdminResponse(BuyerPublicResponse):
    """Administrative detailed view including private contact info, documents, and audit logs."""
    registration_number: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    verification_notes: Optional[str] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    verification_documents: List[BuyerDocumentResponse] = Field(default_factory=list)
    audit_logs: List[BuyerAuditLogResponse] = Field(default_factory=list)


class BuyerListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: List[BuyerPublicResponse]
    verified_count: int = 0
    pending_count: int = 0


class BuyerAdminListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: List[BuyerAdminResponse]
