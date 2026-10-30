from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.schemas.enquiry import (
    FarmerEnquiryCreate,
    FarmerEnquiryResponse,
    FarmerEnquiryListResponse,
    BuyerEnquiryResponseCreate,
)
from backend.app.services.enquiry_service import EnquiryService

router = APIRouter(prefix="/enquiries", tags=["enquiries"])


def get_enquiry_service() -> EnquiryService:
    return EnquiryService()


@router.post(
    "",
    response_model=FarmerEnquiryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new farmer enquiry to a buyer",
    description="Farmer submits produce quantity, crop, and negotiation note. Phone privacy is strictly preserved unless consent_status=True.",
)
def create_enquiry(
    payload: FarmerEnquiryCreate,
    db: Session = Depends(get_db),
    service: EnquiryService = Depends(get_enquiry_service),
) -> FarmerEnquiryResponse:
    return service.create_enquiry(db=db, payload=payload)


@router.get(
    "/farmer",
    response_model=FarmerEnquiryListResponse,
    summary="List enquiries submitted by a farmer",
)
def list_farmer_enquiries(
    farmer_reference: str = Query(..., description="Farmer pseudonym or reference code"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    service: EnquiryService = Depends(get_enquiry_service),
) -> FarmerEnquiryListResponse:
    return service.list_farmer_enquiries(
        db=db, farmer_reference=farmer_reference, page=page, page_size=page_size
    )


@router.get(
    "/buyer",
    response_model=FarmerEnquiryListResponse,
    summary="List enquiries received by a designated buyer",
    description="Returns enquiries sent to this buyer. Farmer phone numbers are masked unless explicit consent was granted.",
)
def list_buyer_enquiries(
    buyer_id: int = Query(..., ge=1, description="Buyer ID"),
    status_filter: Optional[str] = Query(None, description="Status filter"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    service: EnquiryService = Depends(get_enquiry_service),
) -> FarmerEnquiryListResponse:
    return service.list_buyer_enquiries(
        db=db, buyer_id=buyer_id, status_filter=status_filter, page=page, page_size=page_size
    )


@router.get(
    "/{enquiry_id}",
    response_model=FarmerEnquiryResponse,
    summary="Get single enquiry details",
)
def get_enquiry_detail(
    enquiry_id: int = Path(..., ge=1),
    buyer_id: Optional[int] = Query(None, description="Buyer ID if viewed by buyer"),
    farmer_reference: Optional[str] = Query(None, description="Farmer reference if viewed by farmer"),
    db: Session = Depends(get_db),
    service: EnquiryService = Depends(get_enquiry_service),
) -> FarmerEnquiryResponse:
    return service.get_enquiry_by_id(
        db=db, enquiry_id=enquiry_id, buyer_id=buyer_id, farmer_ref=farmer_reference
    )


@router.post(
    "/{enquiry_id}/respond",
    response_model=FarmerEnquiryResponse,
    summary="Buyer submits an indicative offer or message",
)
def respond_to_enquiry(
    enquiry_id: int = Path(..., ge=1),
    buyer_id: int = Query(..., ge=1, description="Responding buyer ID (must own this enquiry)"),
    payload: BuyerEnquiryResponseCreate = ...,
    db: Session = Depends(get_db),
    service: EnquiryService = Depends(get_enquiry_service),
) -> FarmerEnquiryResponse:
    return service.respond_to_enquiry(
        db=db, enquiry_id=enquiry_id, buyer_id=buyer_id, payload=payload
    )


@router.post(
    "/{enquiry_id}/accept",
    response_model=FarmerEnquiryResponse,
    summary="Accept an enquiry",
)
def accept_enquiry(
    enquiry_id: int = Path(..., ge=1),
    buyer_id: Optional[int] = Query(None),
    farmer_reference: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    service: EnquiryService = Depends(get_enquiry_service),
) -> FarmerEnquiryResponse:
    return service.update_enquiry_status(
        db=db,
        enquiry_id=enquiry_id,
        new_status="accepted",
        buyer_id=buyer_id,
        farmer_ref=farmer_reference,
    )


@router.post(
    "/{enquiry_id}/decline",
    response_model=FarmerEnquiryResponse,
    summary="Decline an enquiry",
)
def decline_enquiry(
    enquiry_id: int = Path(..., ge=1),
    buyer_id: Optional[int] = Query(None),
    farmer_reference: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    service: EnquiryService = Depends(get_enquiry_service),
) -> FarmerEnquiryResponse:
    return service.update_enquiry_status(
        db=db,
        enquiry_id=enquiry_id,
        new_status="declined",
        buyer_id=buyer_id,
        farmer_ref=farmer_reference,
    )


@router.post(
    "/{enquiry_id}/close",
    response_model=FarmerEnquiryResponse,
    summary="Close an enquiry",
)
def close_enquiry(
    enquiry_id: int = Path(..., ge=1),
    buyer_id: Optional[int] = Query(None),
    farmer_reference: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    service: EnquiryService = Depends(get_enquiry_service),
) -> FarmerEnquiryResponse:
    return service.update_enquiry_status(
        db=db,
        enquiry_id=enquiry_id,
        new_status="closed",
        buyer_id=buyer_id,
        farmer_ref=farmer_reference,
    )
