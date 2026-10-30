from typing import List, Optional
from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.schemas.market import (
    DistrictListResponse,
    MarketListResponse,
    MarketNearbyResponse,
    MarketResponse,
    MarketSearchResponse,
)
from backend.app.services.market_service import MarketService

router = APIRouter(prefix="/markets", tags=["markets"])


def get_market_service() -> MarketService:
    """Dependency provider for MarketService."""
    return MarketService()


@router.get(
    "",
    response_model=MarketListResponse,
    summary="List agricultural markets with pagination and filtering",
    description="Returns a paginated list of agricultural wholesale markets and APMC yards across Karnataka with multi-field filtering.",
)
def list_markets(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (1-100)"),
    district: Optional[str] = Query(None, description="Filter by Karnataka district name (e.g. 'Kolar', 'Bengaluru Urban')"),
    taluk: Optional[str] = Query(None, description="Filter by taluk name"),
    market_type: Optional[str] = Query(None, description="Filter by facility classification ('principal_market_yard', 'sub_market_yard', 'other')"),
    verification_status: Optional[str] = Query(None, description="Filter by verification status ('verified', 'partially_verified', 'pending_verification')"),
    is_apmc_registered: Optional[bool] = Query(None, description="Filter by administrative APMC Act registration"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    search: Optional[str] = Query(None, description="Keyword search across market name, code, district, or Kannada title"),
    db: Session = Depends(get_db),
    service: MarketService = Depends(get_market_service),
) -> MarketListResponse:
    return service.list_markets(
        db=db,
        page=page,
        page_size=page_size,
        district=district,
        taluk=taluk,
        market_type=market_type,
        verification_status=verification_status,
        is_apmc_registered=is_apmc_registered,
        is_active=is_active,
        search=search,
    )


@router.get(
    "/districts",
    response_model=DistrictListResponse,
    summary="Get district market coverage and aggregation summaries",
    description="Returns documented Karnataka districts with total markets count, principal yard count, sub-yard count, and explicit research coverage status.",
)
def list_districts(
    db: Session = Depends(get_db),
    service: MarketService = Depends(get_market_service),
) -> DistrictListResponse:
    return service.list_districts(db=db)


@router.get(
    "/nearby",
    response_model=List[MarketNearbyResponse],
    summary="Discover nearby markets by GPS coordinates",
    description="Calculates straight-line geodetic distance (Haversine formula) from origin coordinates, excludes markets with NULL coordinates, and returns nearest markets within radius_km.",
)
def find_nearby_markets(
    latitude: float = Query(..., ge=-90.0, le=90.0, description="Farmer origin latitude (-90 to 90)"),
    longitude: float = Query(..., ge=-180.0, le=180.0, description="Farmer origin longitude (-180 to 180)"),
    radius_km: float = Query(50.0, gt=0.0, le=500.0, description="Search radius in kilometres (0 to 500)"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of nearby markets to return"),
    db: Session = Depends(get_db),
    service: MarketService = Depends(get_market_service),
) -> List[MarketNearbyResponse]:
    return service.find_nearby_markets(
        db=db,
        latitude=latitude,
        longitude=longitude,
        radius_km=radius_km,
        limit=limit,
    )


@router.get(
    "/search",
    response_model=MarketSearchResponse,
    summary="Search markets across English name, Kannada title, district, and code",
    description="Multi-field search matching query keyword 'q' case-insensitively across English names, crop market codes, districts, and Unicode Kannada names.",
)
def search_markets(
    q: str = Query(..., min_length=1, max_length=100, description="Search keyword in English or Kannada (1-100 characters)"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of search results to return"),
    db: Session = Depends(get_db),
    service: MarketService = Depends(get_market_service),
) -> MarketSearchResponse:
    return service.search_markets(db=db, query=q, limit=limit)


@router.get(
    "/code/{code}",
    response_model=MarketResponse,
    summary="Retrieve market by unique code slug",
    description="Fetches full market details, coordinates, contacts, and verification status by unique alphanumeric code slug (e.g. 'yeshwanthpur-apmc', 'byadgi-apmc'). Returns 404 if not found.",
)
def get_market_by_code(
    code: str = Path(..., min_length=1, max_length=50, description="Unique market code slug"),
    db: Session = Depends(get_db),
    service: MarketService = Depends(get_market_service),
) -> MarketResponse:
    return service.get_market_by_code(db=db, code=code)


@router.get(
    "/{market_id}",
    response_model=MarketResponse,
    summary="Retrieve market by integer ID",
    description="Fetches full market profile, classification, coordinates, contact, and provenance metadata by integer primary key ID. Returns 404 if not found.",
)
def get_market_by_id(
    market_id: int = Path(..., ge=1, description="Market integer primary key"),
    db: Session = Depends(get_db),
    service: MarketService = Depends(get_market_service),
) -> MarketResponse:
    return service.get_market_by_id(db=db, market_id=market_id)

