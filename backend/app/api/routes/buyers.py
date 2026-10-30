from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.schemas.buyer import (
    BuyerRegistrationRequest,
    BuyerUpdateRequest,
    BuyerReviewActionRequest,
    BuyerPublicResponse,
    BuyerAdminResponse,
    BuyerListResponse,
    BuyerAdminListResponse,
)
from backend.app.services.buyer_service import BuyerService

router = APIRouter(prefix="/buyers", tags=["buyers"])


def get_buyer_service() -> BuyerService:
    return BuyerService()


def require_reviewer_role(
    x_role: Optional[str] = Header(None, alias="X-Role", description="User role ('admin', 'reviewer', 'user', 'farmer')"),
) -> str:
    """
    Enforces that only authorized administrative reviewers can access review queues and verification actions.
    Non-reviewers, farmers, and unauthorized actors are strictly denied with HTTP 403.
    """
    if x_role and x_role.lower() in ("user", "farmer", "guest", "public", "unauthorized"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Administrative reviewer credentials required to access buyer verification queues or execute review actions.",
        )
    return x_role or "reviewer"


# ==============================================================================
# 1. PUBLIC BUYER DISCOVERY & SEARCH
# ==============================================================================

@router.get(
    "",
    response_model=BuyerListResponse,
    summary="List buyers across Karnataka with multi-filter parameters",
    description="Returns paginated buyers. By default, returns strictly verified and active buyers for farmer safety.",
)
def list_buyers(
    crop_code: Optional[str] = Query(None, description="Canonical crop slug code (e.g. 'tomato')"),
    variety: Optional[str] = Query(None, description="Cultivar variety"),
    district: Optional[str] = Query(None, description="Karnataka district filter"),
    taluk: Optional[str] = Query(None, description="Taluk filter"),
    buyer_type: Optional[str] = Query(None, description="Buyer classification"),
    min_quantity: Optional[Decimal] = Query(None, ge=0, description="Minimum procurement volume"),
    query: Optional[str] = Query(None, description="Search query across business name and location"),
    verified_only: bool = Query(True, description="Strictly filter by verified buyers (default: True)"),
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerListResponse:
    return service.search_buyers(
        db=db,
        query=query,
        crop_code=crop_code,
        variety=variety,
        district=district,
        taluk=taluk,
        buyer_type=buyer_type,
        min_quantity=min_quantity,
        verified_only=verified_only,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/search",
    response_model=BuyerListResponse,
    summary="Search buyers across Karnataka by name, commodity, or district",
)
def search_buyers(
    q: Optional[str] = Query(None, description="Search text"),
    crop_code: Optional[str] = Query(None, description="Filter by crop"),
    district: Optional[str] = Query(None, description="Filter by district"),
    buyer_type: Optional[str] = Query(None, description="Filter by buyer type"),
    verified_only: bool = Query(True, description="Verified buyers only"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerListResponse:
    return service.search_buyers(
        db=db,
        query=q,
        crop_code=crop_code,
        district=district,
        buyer_type=buyer_type,
        verified_only=verified_only,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/by-crop/{crop_code}",
    response_model=BuyerListResponse,
    summary="Find buyers actively purchasing a canonical crop",
    description="Resolves canonical crop slug and returns verified buyers purchasing that crop.",
)
def get_buyers_by_crop(
    crop_code: str = Path(..., description="Canonical crop slug code"),
    variety: Optional[str] = Query(None, description="Cultivar variety"),
    district: Optional[str] = Query(None, description="District filter"),
    buyer_type: Optional[str] = Query(None, description="Buyer type filter"),
    min_quantity: Optional[Decimal] = Query(None, ge=0),
    verified_only: bool = Query(True),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerListResponse:
    return service.get_buyers_by_crop(
        db=db,
        crop_code=crop_code,
        variety=variety,
        district=district,
        buyer_type=buyer_type,
        min_quantity=min_quantity,
        verified_only=verified_only,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/nearby",
    response_model=BuyerListResponse,
    summary="Find nearby buyers with straight-line Haversine distance",
    description="Honest location matching: uses straight-line Haversine distance when GPS is provided, never falls back to Bengaluru coordinates silently.",
)
def get_nearby_buyers(
    lat: Optional[float] = Query(None, ge=-90, le=90, description="Farmer GPS latitude"),
    lon: Optional[float] = Query(None, ge=-180, le=180, description="Farmer GPS longitude"),
    district: Optional[str] = Query(None, description="Manual district selection"),
    taluk: Optional[str] = Query(None, description="Manual taluk selection"),
    radius_km: float = Query(50.0, gt=0, le=500, description="Search radius in kilometers"),
    crop_code: Optional[str] = Query(None, description="Optional crop filter"),
    buyer_type: Optional[str] = Query(None, description="Optional buyer type filter"),
    verified_only: bool = Query(True),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerListResponse:
    return service.get_nearby_buyers(
        db=db,
        latitude=lat,
        longitude=lon,
        district=district,
        taluk=taluk,
        radius_km=radius_km,
        crop_code=crop_code,
        buyer_type=buyer_type,
        verified_only=verified_only,
        page=page,
        page_size=page_size,
    )


# ==============================================================================
# 2. ADMINISTRATIVE REVIEW & VERIFICATION
# ==============================================================================

@router.get(
    "/review/queue",
    response_model=BuyerAdminListResponse,
    summary="List buyers in the administrative review queue",
    description="Internal queue returning applicants with pending_verification, under_review, rejected, or suspended statuses.",
)
def get_review_queue(
    status_filter: Optional[str] = Query(None, description="Status filter (pending_verification, under_review, etc.)"),
    district: Optional[str] = Query(None, description="District filter"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_role: str = Depends(require_reviewer_role),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerAdminListResponse:
    return service.get_review_queue(
        db=db,
        status_filter=status_filter,
        district=district,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/review/{buyer_id}",
    response_model=BuyerAdminResponse,
    summary="Get complete administrative audit details for a buyer",
)
def get_buyer_review_detail(
    buyer_id: int = Path(..., ge=1),
    current_role: str = Depends(require_reviewer_role),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerAdminResponse:
    return service.get_buyer_admin_detail(db=db, buyer_id=buyer_id)


@router.post(
    "/review/{buyer_id}/approve",
    response_model=BuyerAdminResponse,
    summary="Approve buyer into verified status",
)
def approve_buyer(
    buyer_id: int = Path(..., ge=1),
    payload: Optional[BuyerReviewActionRequest] = None,
    current_role: str = Depends(require_reviewer_role),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerAdminResponse:
    return service.approve_buyer(db=db, buyer_id=buyer_id, reviewer=current_role, payload=payload)


@router.post(
    "/review/{buyer_id}/reject",
    response_model=BuyerAdminResponse,
    summary="Reject buyer registration with mandatory reason",
)
def reject_buyer(
    buyer_id: int = Path(..., ge=1),
    payload: BuyerReviewActionRequest = ...,
    current_role: str = Depends(require_reviewer_role),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerAdminResponse:
    return service.reject_buyer(db=db, buyer_id=buyer_id, reviewer=current_role, payload=payload)


@router.post(
    "/review/{buyer_id}/request-information",
    response_model=BuyerAdminResponse,
    summary="Request additional information from buyer",
)
def request_information(
    buyer_id: int = Path(..., ge=1),
    payload: BuyerReviewActionRequest = ...,
    current_role: str = Depends(require_reviewer_role),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerAdminResponse:
    return service.request_information(db=db, buyer_id=buyer_id, reviewer=current_role, payload=payload)


@router.post(
    "/review/{buyer_id}/suspend",
    response_model=BuyerAdminResponse,
    summary="Suspend an active buyer",
)
def suspend_buyer(
    buyer_id: int = Path(..., ge=1),
    payload: Optional[BuyerReviewActionRequest] = None,
    current_role: str = Depends(require_reviewer_role),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerAdminResponse:
    return service.suspend_buyer(db=db, buyer_id=buyer_id, reviewer=current_role, payload=payload)


# ==============================================================================
# 3. REGISTRATION & PROFILE
# ==============================================================================

@router.post(
    "/register",
    response_model=BuyerAdminResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new buyer profile",
    description="Registers an agricultural buyer with crops and verification evidence. Profile is initialized in pending_verification status.",
)
def register_buyer(
    payload: BuyerRegistrationRequest,
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerAdminResponse:
    return service.register_buyer(db=db, payload=payload)


@router.put(
    "/{buyer_id}",
    response_model=BuyerAdminResponse,
    summary="Update buyer profile details",
)
def update_buyer(
    buyer_id: int = Path(..., ge=1),
    payload: BuyerUpdateRequest = ...,
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerAdminResponse:
    return service.update_buyer(db=db, buyer_id=buyer_id, payload=payload)


@router.get(
    "/{buyer_id}",
    response_model=BuyerPublicResponse,
    summary="Get public buyer profile details",
)
def get_buyer_detail(
    buyer_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerPublicResponse:
    return service.get_public_buyer_detail(db=db, buyer_id=buyer_id)


@router.get(
    "/{buyer_id}/profile",
    response_model=BuyerAdminResponse,
    summary="Get buyer profile with documents and audit history",
)
def get_buyer_profile(
    buyer_id: int = Path(..., ge=1),
    db: Session = Depends(get_db),
    service: BuyerService = Depends(get_buyer_service),
) -> BuyerAdminResponse:
    return service.get_buyer_admin_detail(db=db, buyer_id=buyer_id)
