"""
KrishiMitra MarketLink — Demand Trends Intelligence Schemas (Phase 7.6)

Pydantic schemas for validated demand and arrival API responses:
  - Demand overview
  - Crop-wise demand intelligence
  - Market-wise demand intelligence
  - Market comparison
  - District coverage audit
"""

import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class DemandOverviewResponse(BaseModel):
    """Macro-level overview of Karnataka agricultural market demand and data availability."""
    total_canonical_crops: int = Field(36, description="Total crops in canonical master")
    reporting_crops_count: int = Field(..., description="Crops with verified observations in latest bulletin")
    total_canonical_markets: int = Field(43, description="Total APMCs in canonical master")
    reporting_markets_count: int = Field(..., description="APMCs with verified observations in latest bulletin")
    reporting_districts_count: int = Field(..., description="Districts with verified market activity")
    total_reported_arrival_tonnes: Optional[Decimal] = Field(None, description="Total physical arrival tonnage (NULL if unpublished)")
    average_modal_price: Optional[Decimal] = Field(None, description="Unweighted average modal price across reporting crops")
    latest_reporting_date: Optional[datetime.date] = Field(None, description="Most recent statutory trade session date")
    data_sufficiency_breakdown: Dict[str, int] = Field(..., description="Counts of crops by data sufficiency state")
    data_reality_note: str = Field(..., description="Transparent explanation of source data reality")
    source_agency: str = Field("data.gov.in (AGMARKNET)", description="Statutory data source agency")


class DemandCropItem(BaseModel):
    """Crop-level demand signal intelligence item."""
    crop_code: str
    crop_name: str
    crop_kannada_name: str
    category: str
    reporting_markets_count: int
    reporting_market_names: List[str] = Field(default_factory=list)
    latest_modal_price: Optional[Decimal] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    price_unit: str = "₹/Quintal"
    price_change_percentage: Optional[Decimal] = None
    latest_arrival_quantity: Optional[Decimal] = None
    arrival_unit: Optional[str] = None
    arrival_change_percentage: Optional[Decimal] = None
    demand_signal: str
    demand_signal_label: str
    demand_signal_kannada: str
    data_sufficiency_status: str
    confidence_level: str
    latest_reporting_date: Optional[datetime.date] = None
    freshness_badge: str
    rationale: str

    model_config = ConfigDict(from_attributes=True)


class DemandCropListResponse(BaseModel):
    """Paginated list of crop-wise demand signals."""
    items: List[DemandCropItem]
    total: int
    active_filters: Dict[str, Any] = Field(default_factory=dict)


class DemandMarketItem(BaseModel):
    """Market-level arrival and trade activity summary."""
    market_code: str
    market_name: str
    market_kannada_name: Optional[str] = None
    district: str
    taluk: Optional[str] = None
    is_apmc: bool
    reporting_crops_count: int
    reporting_crop_names: List[str] = Field(default_factory=list)
    total_arrival_tonnes: Optional[Decimal] = None
    latest_reporting_date: Optional[datetime.date] = None
    data_sufficiency_status: str
    has_active_observations: bool
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class DemandMarketListResponse(BaseModel):
    """List of market-level demand summaries."""
    items: List[DemandMarketItem]
    total: int
    active_filters: Dict[str, Any] = Field(default_factory=dict)


class DemandCompareItem(BaseModel):
    """Individual market trade observation within a comparative crop study."""
    market_code: str
    market_name: str
    district: str
    taluk: Optional[str] = None
    modal_price: Optional[Decimal] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    price_unit: str = "₹/Quintal"
    arrival_quantity: Optional[Decimal] = None
    arrival_unit: Optional[str] = None
    reported_date: Optional[datetime.date] = None
    price_difference_from_mean: Optional[Decimal] = None
    demand_signal: str
    data_sufficiency_status: str


class DemandCompareResponse(BaseModel):
    """Cross-market comparative demand report for a single commodity."""
    crop_code: str
    crop_name: str
    crop_kannada_name: str
    markets_compared_count: int
    mean_modal_price: Optional[Decimal] = None
    price_unit: str = "₹/Quintal"
    items: List[DemandCompareItem]
    methodology: str
    notes: Optional[str] = None


class DemandCoverageDistrict(BaseModel):
    """District-level trade bulletin coverage status."""
    district: str
    total_markets: int
    reporting_markets: int
    verified_observations_count: int
    latest_reporting_date: Optional[datetime.date] = None
    status: str = Field(..., description="'active', 'no_recent_trades'")


class DemandCoverageResponse(BaseModel):
    """Comprehensive data availability and coverage report across Karnataka."""
    total_districts: int = 31
    districts_with_reports: int
    districts_without_reports: int
    district_coverage: List[DemandCoverageDistrict]
    tumakuru_diagnostic_note: str
    as_of_date: Optional[datetime.date] = None

