import datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


# ==============================================================================
# ENQUIRY RESPONSES (BUYER OFFERS)
# ==============================================================================

class BuyerEnquiryResponseCreate(BaseModel):
    response_message: str = Field(..., min_length=2, description="Response text to the farmer")
    offered_price: Optional[Decimal] = Field(None, ge=0, description="Indicative purchase price offer")
    price_unit: str = Field("₹/Quintal", max_length=50, description="Price unit")
    quantity_available: Optional[Decimal] = Field(None, ge=0, description="Capacity lot available for purchase")
    response_status: str = Field("responded", description="'responded', 'accepted', 'declined', 'closed'")


class BuyerEnquiryResponseView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    enquiry_id: int
    buyer_id: int
    buyer_name: Optional[str] = None
    buyer_type: Optional[str] = None
    response_message: str
    offered_price: Optional[Decimal] = None
    price_unit: str
    quantity_available: Optional[Decimal] = None
    response_status: str
    is_indicative_offer: bool = True
    created_at: datetime.datetime
    updated_at: datetime.datetime


# ==============================================================================
# FARMER ENQUIRY CREATION & VIEWS
# ==============================================================================

class FarmerEnquiryCreate(BaseModel):
    buyer_id: int = Field(..., description="Target buyer ID")
    crop_code: str = Field(..., description="Canonical crop slug code (e.g. 'tomato', 'ragi')")
    variety: Optional[str] = Field(None, max_length=100, description="Cultivar variety")
    quantity: Decimal = Field(..., gt=0, description="Produce quantity offered (must be > 0)")
    quantity_unit: str = Field("Quintals", max_length=50, description="Measurement unit")
    expected_price: Optional[Decimal] = Field(None, ge=0, description="Desired price per unit (optional)")
    harvest_date: Optional[datetime.date] = Field(None, description="Expected availability / harvest date")
    message: Optional[str] = Field(None, description="Note or negotiation terms from farmer")

    farmer_name: str = Field(..., min_length=2, max_length=150, description="Farmer name")
    farmer_phone: Optional[str] = Field(None, max_length=20, description="Farmer phone number")
    farmer_location: Optional[str] = Field(None, max_length=150, description="Village, taluk, or district")
    farmer_reference: Optional[str] = Field(None, max_length=100, description="Pseudonymous reference or session ID")
    consent_status: bool = Field(False, description="Explicit consent to share phone number with the buyer")

    @field_validator("farmer_name")
    @classmethod
    def validate_farmer_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Farmer name cannot be empty.")
        return cleaned


class FarmerEnquiryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    farmer_reference: str
    farmer_name: str
    farmer_phone: Optional[str] = None
    farmer_location: Optional[str] = None
    buyer_id: int
    buyer_name: Optional[str] = None
    buyer_type: Optional[str] = None
    buyer_district: Optional[str] = None
    crop_id: int
    crop_code: Optional[str] = None
    crop_name: Optional[str] = None
    variety: Optional[str] = None
    quantity: Decimal
    quantity_unit: str
    expected_price: Optional[Decimal] = None
    harvest_date: Optional[datetime.date] = None
    message: Optional[str] = None
    consent_status: bool
    enquiry_status: str
    created_at: datetime.datetime
    updated_at: datetime.datetime

    responses: List[BuyerEnquiryResponseView] = Field(default_factory=list)


class FarmerEnquiryListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: List[FarmerEnquiryResponse]
