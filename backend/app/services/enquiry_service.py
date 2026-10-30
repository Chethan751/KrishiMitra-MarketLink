import datetime
import math
import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models.enquiry import FarmerEnquiry, BuyerEnquiryResponse
from backend.app.models.buyer import Buyer
from backend.app.models.crop import Crop
from backend.app.repositories.enquiry_repository import EnquiryRepository
from backend.app.repositories.buyer_repository import BuyerRepository
from backend.app.repositories.crop_repository import CropRepository
from backend.app.schemas.enquiry import (
    FarmerEnquiryCreate,
    FarmerEnquiryResponse,
    FarmerEnquiryListResponse,
    BuyerEnquiryResponseCreate,
    BuyerEnquiryResponseView,
)


class EnquiryService:
    """
    Manages farmer-to-buyer enquiry lifecycle and communication.
    Guarantees farmer telephone privacy and authorization boundary checks.
    """

    def __init__(
        self,
        enquiry_repo: EnquiryRepository = EnquiryRepository(),
        buyer_repo: BuyerRepository = BuyerRepository(),
        crop_repo: CropRepository = CropRepository(),
    ):
        self.enquiry_repo = enquiry_repo
        self.buyer_repo = buyer_repo
        self.crop_repo = crop_repo

    def create_enquiry(self, db: Session, payload: FarmerEnquiryCreate) -> FarmerEnquiryResponse:
        """Submit a new farmer enquiry to an agricultural buyer."""
        buyer = self.buyer_repo.get_by_id(db, payload.buyer_id)
        if not buyer or not buyer.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Target buyer with ID {payload.buyer_id} not found or inactive.",
            )

        crop = self.crop_repo.get_by_code(db, payload.crop_code)
        if not crop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Crop with code '{payload.crop_code}' not found in canonical crop master.",
            )

        if payload.quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Produce quantity must be strictly greater than 0.",
            )

        farmer_ref = payload.farmer_reference or f"FMR-{uuid.uuid4().hex[:8].upper()}"

        enquiry = FarmerEnquiry(
            farmer_reference=farmer_ref,
            farmer_name=payload.farmer_name,
            farmer_phone=payload.farmer_phone,
            farmer_location=payload.farmer_location,
            buyer_id=buyer.id,
            crop_id=crop.id,
            variety=payload.variety,
            quantity=payload.quantity,
            quantity_unit=payload.quantity_unit,
            expected_price=payload.expected_price,
            harvest_date=payload.harvest_date,
            message=payload.message,
            consent_status=payload.consent_status,
            enquiry_status="submitted",
        )
        self.enquiry_repo.create(db, enquiry)
        db.commit()
        db.refresh(enquiry)

        return self._to_enquiry_response(enquiry, viewer_is_buyer=False)

    def get_enquiry_by_id(
        self,
        db: Session,
        enquiry_id: int,
        buyer_id: Optional[int] = None,
        farmer_ref: Optional[str] = None,
    ) -> FarmerEnquiryResponse:
        """
        Fetch single enquiry details.
        Enforces access authorization: either the farmer who submitted it or the designated buyer.
        """
        enquiry = self.enquiry_repo.get_by_id(db, enquiry_id)
        if not enquiry:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Enquiry with ID {enquiry_id} not found.",
            )

        viewer_is_buyer = False
        if buyer_id is not None:
            if enquiry.buyer_id != buyer_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Forbidden: You do not own this buyer enquiry.",
                )
            viewer_is_buyer = True
            # Mark enquiry as viewed if first time
            if enquiry.enquiry_status == "submitted":
                enquiry.enquiry_status = "viewed"
                db.commit()
        elif farmer_ref is not None:
            if enquiry.farmer_reference != farmer_ref:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Forbidden: You can only view your own farmer enquiries.",
                )

        return self._to_enquiry_response(enquiry, viewer_is_buyer=viewer_is_buyer)

    def list_farmer_enquiries(
        self,
        db: Session,
        farmer_reference: str,
        page: int = 1,
        page_size: int = 20,
    ) -> FarmerEnquiryListResponse:
        """List all enquiries submitted by a farmer reference."""
        skip = (page - 1) * page_size
        items, total = self.enquiry_repo.list_by_farmer(db, farmer_reference, skip=skip, limit=page_size)
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

        return FarmerEnquiryListResponse(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            items=[self._to_enquiry_response(e, viewer_is_buyer=False) for e in items],
        )

    def list_buyer_enquiries(
        self,
        db: Session,
        buyer_id: int,
        status_filter: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> FarmerEnquiryListResponse:
        """List all enquiries received by a designated buyer."""
        skip = (page - 1) * page_size
        items, total = self.enquiry_repo.list_by_buyer(
            db, buyer_id, status_filter=status_filter, skip=skip, limit=page_size
        )
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

        return FarmerEnquiryListResponse(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            items=[self._to_enquiry_response(e, viewer_is_buyer=True) for e in items],
        )

    def respond_to_enquiry(
        self,
        db: Session,
        enquiry_id: int,
        buyer_id: int,
        payload: BuyerEnquiryResponseCreate,
    ) -> FarmerEnquiryResponse:
        """Buyer submits an indicative offer or message to the farmer."""
        enquiry = self.enquiry_repo.get_by_id(db, enquiry_id)
        if not enquiry:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Enquiry {enquiry_id} not found.")

        # Ownership authorization check
        if enquiry.buyer_id != buyer_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden: Cannot respond to an enquiry sent to another buyer.",
            )

        resp = BuyerEnquiryResponse(
            enquiry_id=enquiry.id,
            buyer_id=buyer_id,
            response_message=payload.response_message,
            offered_price=payload.offered_price,
            price_unit=payload.price_unit,
            quantity_available=payload.quantity_available,
            response_status=payload.response_status,
        )
        self.enquiry_repo.add_response(db, resp)
        enquiry.enquiry_status = "responded"
        enquiry.updated_at = datetime.datetime.now(datetime.timezone.utc)

        db.commit()
        db.refresh(enquiry)
        return self._to_enquiry_response(enquiry, viewer_is_buyer=True)

    def update_enquiry_status(
        self,
        db: Session,
        enquiry_id: int,
        new_status: str,
        farmer_ref: Optional[str] = None,
        buyer_id: Optional[int] = None,
    ) -> FarmerEnquiryResponse:
        """Allows parties to accept, decline, close, or withdraw an enquiry."""
        valid_statuses = {"accepted", "declined", "closed", "withdrawn"}
        if new_status not in valid_statuses:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid status '{new_status}'. Allowed: {valid_statuses}",
            )

        enquiry = self.enquiry_repo.get_by_id(db, enquiry_id)
        if not enquiry:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Enquiry {enquiry_id} not found.")

        viewer_is_buyer = False
        if buyer_id is not None:
            if enquiry.buyer_id != buyer_id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: Not your enquiry.")
            viewer_is_buyer = True
        elif farmer_ref is not None:
            if enquiry.farmer_reference != farmer_ref:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: Not your enquiry.")

        enquiry.enquiry_status = new_status
        enquiry.updated_at = datetime.datetime.now(datetime.timezone.utc)
        db.commit()
        db.refresh(enquiry)

        return self._to_enquiry_response(enquiry, viewer_is_buyer=viewer_is_buyer)

    # ==========================================================================
    # DATA MAPPING UTILITY
    # ==========================================================================

    def _to_enquiry_response(self, enquiry: FarmerEnquiry, viewer_is_buyer: bool) -> FarmerEnquiryResponse:
        # Enforce phone privacy
        visible_phone = enquiry.farmer_phone
        if viewer_is_buyer and not enquiry.consent_status:
            visible_phone = "Contact withheld by farmer (consent not granted)"

        responses = [
            BuyerEnquiryResponseView(
                id=r.id,
                enquiry_id=r.enquiry_id,
                buyer_id=r.buyer_id,
                buyer_name=r.buyer.business_name if r.buyer else None,
                buyer_type=r.buyer.buyer_type if r.buyer else None,
                response_message=r.response_message,
                offered_price=r.offered_price,
                price_unit=r.price_unit,
                quantity_available=r.quantity_available,
                response_status=r.response_status,
                is_indicative_offer=True,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in (enquiry.responses or [])
        ]

        return FarmerEnquiryResponse(
            id=enquiry.id,
            farmer_reference=enquiry.farmer_reference,
            farmer_name=enquiry.farmer_name,
            farmer_phone=visible_phone,
            farmer_location=enquiry.farmer_location,
            buyer_id=enquiry.buyer_id,
            buyer_name=enquiry.buyer.business_name if enquiry.buyer else None,
            buyer_type=enquiry.buyer.buyer_type if enquiry.buyer else None,
            buyer_district=enquiry.buyer.district if enquiry.buyer else None,
            crop_id=enquiry.crop_id,
            crop_code=enquiry.crop.code if enquiry.crop else None,
            crop_name=enquiry.crop.name if enquiry.crop else None,
            variety=enquiry.variety,
            quantity=enquiry.quantity,
            quantity_unit=enquiry.quantity_unit,
            expected_price=enquiry.expected_price,
            harvest_date=enquiry.harvest_date,
            message=enquiry.message,
            consent_status=enquiry.consent_status,
            enquiry_status=enquiry.enquiry_status,
            created_at=enquiry.created_at,
            updated_at=enquiry.updated_at,
            responses=responses,
        )
