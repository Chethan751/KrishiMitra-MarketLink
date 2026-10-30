import datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class PriceFreshnessResponse(BaseModel):
    """Dynamic freshness status computed from official source reporting date."""
    status: str = Field(..., description="Freshness status: 'fresh', 'delayed', 'stale'")
    badge: str = Field(..., description="UI badge (e.g. '🟢 Fresh', '🟡 Delayed', '🔴 Stale')")
    kannada_label: str = Field(..., description="Kannada localized freshness label")
    days_elapsed: int = Field(..., ge=0, description="Calendar days elapsed since official reported trade date")
    calculation_method: str = Field(default="calendar_days", description="Method used: 'calendar_days' or 'verified_market_calendar'")
    as_of_date: datetime.date = Field(..., description="Trade session date on which freshness was evaluated")


class PriceCropBrief(BaseModel):
    """Lightweight crop summary embedded in price responses."""
    id: int
    code: str
    name: str
    kannada_name: Optional[str] = None
    category: str

    model_config = ConfigDict(from_attributes=True)


class PriceMarketBrief(BaseModel):
    """Lightweight market summary embedded in price responses."""
    id: int
    code: str
    name: str
    kannada_name: Optional[str] = None
    district: str
    taluk: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class MarketPriceBase(BaseModel):
    """Core trade session price observations and provenance attributes."""
    crop_name: str = Field(..., description="Verbatim reported crop title")
    variety: Optional[str] = Field(None, description="Cultivar or variety (strictly NULL if unstated; never defaulted)")
    grade: Optional[str] = Field(None, description="Quality grade (e.g. 'FAQ', 'Medium')")
    market_name: str = Field(..., description="Verbatim reported APMC market name")
    district: str = Field(..., description="District location")
    min_price: Optional[Decimal] = Field(None, description="Minimum trade price in ₹ (NULL if unpublished; never zero)")
    max_price: Optional[Decimal] = Field(None, description="Maximum trade price in ₹ (NULL if unpublished; never zero)")
    modal_price: Decimal = Field(..., gt=0, description="Modal representative trade price in ₹")
    unit: str = Field(default="₹/Quintal", description="Standard pricing unit")
    currency: str = Field(default="INR", description="ISO 4217 currency code")
    arrival_volume: Optional[Decimal] = Field(None, ge=0, description="Reported commodity arrival volume")
    arrival_unit: Optional[str] = Field(None, description="Arrival volume measurement unit")
    source: str = Field(..., description="Statutory reporting agency (e.g. 'AGMARKNET', 'Karnataka ReMS')")
    source_url: Optional[str] = Field(None, description="Public verification reference URL")
    source_retrieved_at: Optional[datetime.datetime] = Field(None, description="Timestamp when record was retrieved")
    reported_date: datetime.date = Field(..., description="Official date of market trade session")
    verification_status: str = Field(..., description="Verification status ('verified', 'pending_verification', etc.)")


class MarketPriceResponse(MarketPriceBase):
    """Complete price observation response with identifiers, relationships, and freshness."""
    id: int = Field(..., description="Unique integer primary key")
    crop_id: int = Field(..., description="Referenced crop ID")
    market_id: int = Field(..., description="Referenced market ID")
    crop_code: Optional[str] = Field(None, description="Crop slug identifier")
    market_code: Optional[str] = Field(None, description="Market slug identifier")
    raw_reference_id: Optional[str] = Field(None, description="Upstream batch or line identifier")
    anomaly_reason: Optional[str] = Field(None, description="Screening rationale if flagged as anomaly")
    is_correction: bool = Field(default=False, description="True if this observation is an official errata/correction")
    replaces_record_id: Optional[int] = Field(None, description="Canonical backward pointer to replaced record")
    superseded_by_id: Optional[int] = Field(None, description="Forward pointer to newer corrective record")
    ingestion_timestamp: datetime.datetime = Field(..., description="System ingestion timestamp")
    freshness: PriceFreshnessResponse = Field(..., description="Calculated freshness metadata")
    crop: Optional[PriceCropBrief] = Field(None, description="Embedded crop master details")
    market: Optional[PriceMarketBrief] = Field(None, description="Embedded market master details")

    model_config = ConfigDict(from_attributes=True)


class PricePaginationMetadata(BaseModel):
    """Pagination controls for price listings."""
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., ge=1, description="Current page number")
    page_size: int = Field(..., ge=1, le=100, description="Items per page")
    total_pages: int = Field(..., description="Total pages available")
    has_next: bool = Field(..., description="Whether a next page exists")
    has_previous: bool = Field(..., description="Whether a previous page exists")


class PriceListResponse(BaseModel):
    """Paginated list of market prices with metadata."""
    items: List[MarketPriceResponse] = Field(..., description="List of price observations")
    pagination: PricePaginationMetadata = Field(..., description="Pagination metadata")


class PriceComparisonItem(BaseModel):
    """Single market entry in cross-market price comparison."""
    market_id: int
    market_code: str
    market_name: str
    district: str
    variety: Optional[str] = None
    grade: Optional[str] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    modal_price: Decimal
    unit: str
    currency: str
    reported_date: datetime.date
    source: str
    freshness: PriceFreshnessResponse
    verification_status: str
    is_best_price: bool = Field(default=False, description="True if this market offers highest modal price in comparison")


class PriceComparisonResponse(BaseModel):
    """Structured response comparing a crop's price across candidate markets."""
    crop_code: str
    crop_name: str
    kannada_name: Optional[str] = None
    variety: Optional[str] = None
    grade: Optional[str] = None
    unit: str
    currency: str
    total_compared: int
    markets: List[PriceComparisonItem]


class PriceHistoricalItem(BaseModel):
    """Single date point in historical price time-series."""
    id: int
    reported_date: datetime.date
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    modal_price: Decimal
    arrival_volume: Optional[Decimal] = None
    arrival_unit: Optional[str] = None
    source: str
    freshness: PriceFreshnessResponse
    verification_status: str
    is_correction: bool = False
    superseded_by_id: Optional[int] = None


class PriceHistoricalResponse(BaseModel):
    """Time-series price history for a crop and market over a specified date range."""
    crop_code: str
    crop_name: str
    market_code: str
    market_name: str
    district: str
    variety: Optional[str] = None
    grade: Optional[str] = None
    unit: str
    currency: str
    date_from: datetime.date
    date_to: datetime.date
    total_observations: int
    min_recorded_modal: Optional[Decimal] = None
    max_recorded_modal: Optional[Decimal] = None
    avg_recorded_modal: Optional[Decimal] = None
    items: List[PriceHistoricalItem]


class PriceReviewRejectRequest(BaseModel):
    """Payload for rejecting an unverified observation in administrative review."""
    rejection_reason: str = Field(..., min_length=3, max_length=500, description="Mandatory audit explanation for rejection")


