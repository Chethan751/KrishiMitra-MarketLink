import datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class MarketBase(BaseModel):
    """Core market properties and provenance attributes."""
    code: str = Field(..., description="Unique alphanumeric market code slug")
    name: str = Field(..., description="Official standard English market name")
    kannada_name: Optional[str] = Field(None, description="Official Kannada market title")
    district: str = Field(..., description="Karnataka revenue district")
    taluk: Optional[str] = Field(None, description="Taluk or administrative sub-district")
    state: str = Field(default="Karnataka", description="State name")
    latitude: Optional[Decimal] = Field(None, description="Verified GPS latitude (-90 to 90). NULL if unverified.")
    longitude: Optional[Decimal] = Field(None, description="Verified GPS longitude (-180 to 180). NULL if unverified.")
    is_apmc_registered: bool = Field(..., description="Administrative APMC Act registration status")
    market_type: Optional[str] = Field(None, description="Physical yard classification ('principal_market_yard', 'sub_market_yard', 'other')")
    is_active: bool = Field(default=True, description="Active trading status")
    address: Optional[str] = Field(None, description="Verified physical street address")
    phone: Optional[str] = Field(None, description="Verified official contact telephone number")
    source: Optional[str] = Field(None, description="Authoritative regulatory source")
    source_url: Optional[str] = Field(None, description="Public verification reference URL")
    source_market_id: Optional[str] = Field(None, description="Upstream identifier (ReMS/eNAM code)")
    source_retrieved_at: Optional[datetime.datetime] = Field(None, description="Timestamp when source record was retrieved")
    verification_status: str = Field(..., description="Overall verification status ('verified', 'partially_verified', 'pending_verification')")
    last_verified_at: Optional[datetime.datetime] = Field(None, description="Timestamp of authoritative verification")
    location_verification_status: Optional[str] = Field(None, description="Coordinate verification status ('verified', 'approximate', 'unverified')")
    contact_verification_status: Optional[str] = Field(None, description="Contact verification status ('verified', 'unverified')")


class MarketResponse(MarketBase):
    """Complete market record response with integer primary key and audit timestamps."""
    id: int = Field(..., description="Unique integer primary key")
    created_at: datetime.datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime.datetime = Field(..., description="Record last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class MarketNearbyResponse(MarketResponse):
    """Market representation with calculated straight-line distance."""
    distance_km: float = Field(..., description="Straight-line distance in kilometres")
    distance_type: str = Field(default="straight_line", description="Distance metric (strictly 'straight_line', not road distance)")
    distance_note: str = Field(
        default="Straight-line geodetic distance, not road travel distance.",
        description="Factual clarification on spatial distance measurement"
    )


class MarketPaginationMetadata(BaseModel):
    """Pagination metadata for market listings."""
    total: int = Field(..., description="Total matching records")
    page: int = Field(..., ge=1, description="Current page number")
    page_size: int = Field(..., ge=1, le=100, description="Items per page")
    total_pages: int = Field(..., description="Total pages available")
    has_next: bool = Field(..., description="Whether a next page exists")
    has_previous: bool = Field(..., description="Whether a previous page exists")


class MarketListResponse(BaseModel):
    """Paginated list of market records with metadata."""
    items: List[MarketResponse] = Field(..., description="List of markets")
    pagination: MarketPaginationMetadata = Field(..., description="Pagination metadata")


class MarketSearchResponse(BaseModel):
    """Search results response for market queries."""
    query: str = Field(..., description="Search keyword query")
    total: int = Field(..., description="Total matches found")
    items: List[MarketResponse] = Field(..., description="Matching market records")


class DistrictSummaryItem(BaseModel):
    """Factual district coverage and market aggregation item."""
    district: str = Field(..., description="District title")
    total_markets: int = Field(..., description="Number of documented markets in district")
    principal_yards_count: int = Field(..., description="Count of principal market yards")
    sub_yards_count: int = Field(..., description="Count of sub-market yards")
    apmc_registered_count: int = Field(..., description="Count of APMC registered facilities")
    research_status: str = Field(..., description="Research status: 'verified', 'pending_verification', 'researched_without_confirmed_records', 'not_yet_researched'")
    coverage_notes: str = Field(..., description="Factual explanatory notes regarding research coverage")


class DistrictListResponse(BaseModel):
    """Response returning distinct documented districts with research status."""
    total_districts: int = Field(..., description="Total distinct districts documented")
    items: List[DistrictSummaryItem] = Field(..., description="District breakdown list")

