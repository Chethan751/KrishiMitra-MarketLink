"""
KrishiMitra MarketLink — Demand Trends Intelligence API Routes (Phase 7.6)

Exposes authentic demand, arrival, and market comparison endpoints:
  - GET /api/v1/demand/overview
  - GET /api/v1/demand/crops
  - GET /api/v1/demand/crops/{crop_code}
  - GET /api/v1/demand/markets
  - GET /api/v1/demand/markets/{market_code}
  - GET /api/v1/demand/compare
  - GET /api/v1/demand/coverage
"""

import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.schemas.demand import (
    DemandCompareResponse,
    DemandCoverageResponse,
    DemandCropListResponse,
    DemandMarketListResponse,
    DemandOverviewResponse,
)
from backend.app.services.demand_engine import DemandSignalReport
from backend.app.services.demand_service import DemandService

router = APIRouter(prefix="/demand", tags=["Demand Trends Intelligence"])
demand_service = DemandService()


@router.get(
    "/overview",
    response_model=DemandOverviewResponse,
    summary="Get statewide demand overview",
    description="Returns high-level statistics on reporting crops, active APMCs, arrival volume, and data sufficiency breakdown across Karnataka.",
)
def get_demand_overview(db: Session = Depends(get_db)) -> DemandOverviewResponse:
    if db is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service unavailable",
        )
    return demand_service.get_overview(db)


@router.get(
    "/crops",
    response_model=DemandCropListResponse,
    summary="List crop-wise demand intelligence",
    description="Returns demand signals, reporting APMCs, modal prices, and arrival metrics for canonical Karnataka crops.",
)
def get_crop_demand_list(
    category: Optional[str] = Query(None, description="Filter by crop category (e.g. 'Grains', 'Vegetables')"),
    district: Optional[str] = Query(None, description="Filter by Karnataka district"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by data sufficiency status ('sufficient', 'single_observation_only', 'no_data')"),
    crop_code: Optional[str] = Query(None, description="Filter for specific canonical crop code"),
    db: Session = Depends(get_db),
) -> DemandCropListResponse:
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database service unavailable")
    return demand_service.get_crops_demand_list(
        db=db,
        category=category,
        district=district,
        status=status_filter,
        crop_code=crop_code,
    )


@router.get(
    "/crops/{crop_code}",
    response_model=DemandSignalReport,
    summary="Get detailed demand report for a single crop",
    description="Returns comprehensive demand signal evaluation, observed facts, derived deltas, and plain-language reasoning for a specific crop.",
)
def get_single_crop_demand(
    crop_code: str,
    district: Optional[str] = Query(None, description="Optional district filter"),
    market_code: Optional[str] = Query(None, description="Optional APMC market code filter"),
    db: Session = Depends(get_db),
) -> DemandSignalReport:
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database service unavailable")
    try:
        return demand_service.get_single_crop_demand(
            db=db,
            crop_code=crop_code,
            district=district,
            market_code=market_code,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get(
    "/markets",
    response_model=DemandMarketListResponse,
    summary="List market-wise trade activity",
    description="Returns trade footprint, reporting crops count, and total arrivals for all 43 canonical APMC markets. Preserves distinction between Tumakuru APMC and Tiptur APMC.",
)
def get_market_demand_list(
    district: Optional[str] = Query(None, description="Filter by Karnataka district"),
    is_apmc: Optional[bool] = Query(None, description="Filter by APMC registration status"),
    db: Session = Depends(get_db),
) -> DemandMarketListResponse:
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database service unavailable")
    return demand_service.get_markets_demand_list(
        db=db,
        district=district,
        is_apmc=is_apmc,
    )


@router.get(
    "/markets/{market_code}",
    summary="Get single market trade and arrival activity",
    description="Returns detailed commodities traded and arrivals reported by a specific APMC mandi.",
)
def get_single_market_demand(
    market_code: str,
    db: Session = Depends(get_db),
):
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database service unavailable")
    res = demand_service.get_markets_demand_list(db=db)
    for m in res.items:
        if m.market_code.lower() == market_code.strip().lower():
            return m
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Market with code '{market_code}' not found in canonical master",
    )


@router.get(
    "/compare",
    response_model=DemandCompareResponse,
    summary="Compare market demand and prices for a commodity",
    description="Returns side-by-side modal price and arrival comparisons across APMCs for a selected crop. Compares compatible units only.",
)
def compare_market_demand(
    crop_code: str = Query(..., description="Canonical crop code to compare"),
    market_codes: Optional[List[str]] = Query(None, description="Optional subset of market codes to compare"),
    district: Optional[str] = Query(None, description="Optional district filter"),
    db: Session = Depends(get_db),
) -> DemandCompareResponse:
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database service unavailable")
    try:
        return demand_service.compare_markets(
            db=db,
            crop_code=crop_code,
            market_codes=market_codes,
            district=district,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get(
    "/coverage",
    response_model=DemandCoverageResponse,
    summary="Get statewide 31-District data coverage audit",
    description="Provides audit report of reporting vs non-reporting districts and APMCs across Karnataka, including Tumakuru diagnostic notes.",
)
def get_coverage_audit(db: Session = Depends(get_db)) -> DemandCoverageResponse:
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database service unavailable")
    return demand_service.get_coverage(db)

