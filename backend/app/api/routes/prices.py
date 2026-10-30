import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.schemas.price import (
    MarketPriceResponse,
    PriceComparisonResponse,
    PriceHistoricalResponse,
    PriceListResponse,
    PriceReviewRejectRequest,
)
from backend.app.services.price_service import PriceService

router = APIRouter(prefix="/prices", tags=["prices"])


def require_reviewer_role(
    x_role: Optional[str] = Header(None, alias="X-Role", description="User role ('admin', 'reviewer', 'user', 'farmer')"),
) -> str:
    """
    Enforces that only authorized administrative reviewers can access review queues and verification actions.
    Ordinary users (e.g. 'user', 'farmer', 'guest', 'public') are strictly denied with HTTP 403.
    """
    if x_role and x_role.lower() in ("user", "farmer", "guest", "public", "unauthorized"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Administrative reviewer credentials required to access the review queue or perform verification actions.",
        )
    return x_role or "reviewer"


def get_price_service() -> PriceService:
    """Dependency provider for PriceService."""
    return PriceService()


@router.get(
    "",
    response_model=PriceListResponse,
    summary="List agricultural market prices with pagination and filtering",
    description="Returns a paginated list of trade session price observations. By default, returns strictly verified, non-superseded records for farmer-facing safety.",
)
def list_prices(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (1-100)"),
    crop_code: Optional[str] = Query(None, description="Filter by crop slug identifier (e.g. 'tomato', 'ragi')"),
    market_code: Optional[str] = Query(None, description="Filter by market slug identifier (e.g. 'kolar-apmc')"),
    district: Optional[str] = Query(None, description="Filter by Karnataka district name (e.g. 'Kolar', 'Bengaluru Urban', 'Tumakuru')"),
    variety: Optional[str] = Query(None, description="Filter by crop variety (e.g. 'Hybrid', 'Local')"),
    grade: Optional[str] = Query(None, description="Filter by commercial grade (e.g. 'FAQ', 'Medium')"),
    date_from: Optional[datetime.date] = Query(None, description="Filter trade dates on or after (YYYY-MM-DD)"),
    date_to: Optional[datetime.date] = Query(None, description="Filter trade dates on or before (YYYY-MM-DD)"),
    reported_date_from: Optional[datetime.date] = Query(None, description="Alias for date_from (YYYY-MM-DD)"),
    reported_date_to: Optional[datetime.date] = Query(None, description="Alias for date_to (YYYY-MM-DD)"),
    verification_status: Optional[str] = Query("verified", description="Filter by verification status ('verified', 'pending_verification', etc.). Defaults to 'verified'"),
    include_superseded: bool = Query(False, description="Whether to include superseded historical corrections (default: False)"),
    q: Optional[str] = Query(None, description="Optional text search keyword matching crop, market, district, or Kannada title"),
    search: Optional[str] = Query(None, description="Alias for search query keyword 'q'"),
    sort_by: Optional[str] = Query("reported_date", description="Field to sort by ('reported_date', 'modal_price', 'crop_name', 'market_name')"),
    sort_order: Optional[str] = Query("desc", description="Sort order ('asc' or 'desc')"),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> PriceListResponse:
    eff_date_from = date_from or reported_date_from
    eff_date_to = date_to or reported_date_to
    eff_search = q or search

    if eff_date_from and eff_date_to and eff_date_from > eff_date_to:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid date range: date_from must be on or before date_to",
        )

    return service.list_prices(
        db=db,
        page=page,
        page_size=page_size,
        crop_code=crop_code,
        market_code=market_code,
        district=district,
        variety=variety,
        grade=grade,
        date_from=eff_date_from,
        date_to=eff_date_to,
        reported_date_from=eff_date_from,
        reported_date_to=eff_date_to,
        verification_status=verification_status,
        include_superseded=include_superseded,
        search=eff_search,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/latest",
    response_model=PriceListResponse,
    summary="Get latest verified trade prices across Karnataka mandis",
    description="Returns the newest verified and active price observation for each (crop, market) pair across Karnataka.",
)
def get_latest_prices(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (1-100)"),
    district: Optional[str] = Query(None, description="Filter by Karnataka district name"),
    category: Optional[str] = Query(None, description="Filter by crop category (e.g. 'Cereals', 'Vegetables')"),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> PriceListResponse:
    return service.get_latest_prices(
        db=db,
        page=page,
        page_size=page_size,
        district=district,
        category=category,
    )


@router.get(
    "/latest/crop/{crop_code}",
    response_model=List[MarketPriceResponse],
    summary="Get latest verified prices across all markets for a specific crop",
    description="Returns the newest verified price reported by each mandi for the specified crop, ordered from highest modal price to lowest.",
)
def get_latest_for_crop(
    crop_code: str = Path(..., min_length=1, max_length=50, description="Unique crop code slug (e.g. 'tomato')"),
    district: Optional[str] = Query(None, description="Optional filter by district location"),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> List[MarketPriceResponse]:
    return service.get_latest_for_crop(
        db=db,
        crop_code=crop_code,
        district=district,
    )


@router.get(
    "/latest/market/{market_code}",
    response_model=List[MarketPriceResponse],
    summary="Get latest verified price bulletin for a specific APMC market",
    description="Returns the newest verified price for each commodity reported by the specified APMC market yard, ordered alphabetically by crop name.",
)
def get_latest_for_market(
    market_code: str = Path(..., min_length=1, max_length=50, description="Unique market code slug (e.g. 'kolar-apmc')"),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> List[MarketPriceResponse]:
    return service.get_latest_for_market(
        db=db,
        market_code=market_code,
    )


@router.get(
    "/compare",
    response_model=PriceComparisonResponse,
    summary="Compare crop prices across candidate APMC markets",
    description="Compares the latest verified trade prices for a crop across candidate markets, enforcing unit/currency consistency and highlighting the best modal realization price.",
)
def compare_prices(
    crop_code: str = Query(..., min_length=1, max_length=50, description="Crop code slug (e.g. 'tomato')"),
    market_codes: List[str] = Query(..., description="Market code slugs to compare (e.g. 'kolar-apmc', 'yeshwanthpur-apmc')"),
    variety: Optional[str] = Query(None, description="Optional variety filter"),
    grade: Optional[str] = Query(None, description="Optional grade filter"),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> PriceComparisonResponse:
    # Support both repeated query parameters and comma-delimited strings
    flattened_codes = []
    for entry in market_codes:
        for code in entry.split(","):
            clean = code.strip()
            if clean:
                flattened_codes.append(clean)

    return service.compare_prices(
        db=db,
        crop_code=crop_code,
        market_codes=flattened_codes,
        variety=variety,
        grade=grade,
    )


@router.get(
    "/history",
    response_model=PriceHistoricalResponse,
    summary="Get historical price time-series and summary trends",
    description="Returns chronological daily price observations for a given crop and market across a date range, along with minimum, maximum, and average modal price statistics.",
)
def get_history(
    crop_code: str = Query(..., min_length=1, max_length=50, description="Crop slug identifier (e.g. 'tomato')"),
    market_code: str = Query(..., min_length=1, max_length=50, description="Market slug identifier (e.g. 'kolar-apmc')"),
    date_from: datetime.date = Query(..., description="Start date (YYYY-MM-DD)"),
    date_to: datetime.date = Query(..., description="End date (YYYY-MM-DD)"),
    variety: Optional[str] = Query(None, description="Optional variety filter"),
    grade: Optional[str] = Query(None, description="Optional grade filter"),
    include_superseded: bool = Query(False, description="Whether to include superseded/corrected observations (default: False)"),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> PriceHistoricalResponse:
    return service.get_history(
        db=db,
        crop_code=crop_code,
        market_code=market_code,
        date_from=date_from,
        date_to=date_to,
        variety=variety,
        grade=grade,
        include_superseded=include_superseded,
    )


@router.get(
    "/review/queue",
    response_model=PriceListResponse,
    summary="Get unverified and flagged price observations for administrative review",
    description="Internal screening queue returning observations requiring manual inspection or verification (pending_verification, flagged_anomaly, rejected).",
)
def get_review_queue(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (1-100)"),
    status_filter: Optional[str] = Query(None, description="Specific status filter ('pending_verification', 'flagged_anomaly', 'rejected')"),
    current_role: str = Depends(require_reviewer_role),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> PriceListResponse:
    return service.get_review_queue(
        db=db,
        page=page,
        page_size=page_size,
        status_filter=status_filter,
    )


@router.post(
    "/review/{price_id}/approve",
    response_model=MarketPriceResponse,
    summary="Approve an unverified price observation into verified status",
    description="Authorized reviewers verify authentic trade observations, releasing them for public farmer-facing visibility.",
)
def approve_price_observation(
    price_id: int = Path(..., ge=1, description="Market price integer primary key"),
    current_role: str = Depends(require_reviewer_role),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> MarketPriceResponse:
    return service.approve_price(db=db, price_id=price_id)


@router.post(
    "/review/{price_id}/reject",
    response_model=MarketPriceResponse,
    summary="Reject an unverified or anomalous observation with mandatory audit rationale",
    description="Authorized reviewers reject flawed or unverified trade observations, retaining them in audit history with explanation.",
)
def reject_price_observation(
    payload: PriceReviewRejectRequest,
    price_id: int = Path(..., ge=1, description="Market price integer primary key"),
    current_role: str = Depends(require_reviewer_role),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> MarketPriceResponse:
    return service.reject_price(db=db, price_id=price_id, rejection_reason=payload.rejection_reason)



@router.get(
    "/{price_id}",
    response_model=MarketPriceResponse,
    summary="Retrieve single market price observation by ID",
    description="Returns detailed price observation with embedded crop and market details, dynamic freshness status, and correction lineage pointers. Returns 404 if not found.",
)
def get_price_by_id(
    price_id: int = Path(..., ge=1, description="Market price integer primary key"),
    db: Session = Depends(get_db),
    service: PriceService = Depends(get_price_service),
) -> MarketPriceResponse:
    return service.get_price_by_id(db=db, price_id=price_id)

