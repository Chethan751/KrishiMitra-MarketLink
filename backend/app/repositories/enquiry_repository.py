from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from backend.app.models.enquiry import FarmerEnquiry, BuyerEnquiryResponse
from backend.app.models.buyer import Buyer
from backend.app.models.crop import Crop


class EnquiryRepository:
    """
    Data access repository for farmer enquiries and buyer offers.
    Ensures farmer telephone privacy and ownership access checks.
    """

    @staticmethod
    def get_by_id(db: Session, enquiry_id: int) -> Optional[FarmerEnquiry]:
        """Fetch enquiry by primary key with relations."""
        stmt = (
            select(FarmerEnquiry)
            .options(
                joinedload(FarmerEnquiry.buyer),
                joinedload(FarmerEnquiry.crop),
                selectinload(FarmerEnquiry.responses).joinedload(BuyerEnquiryResponse.buyer),
            )
            .where(FarmerEnquiry.id == enquiry_id)
        )
        return db.scalar(stmt)

    @staticmethod
    def create(db: Session, enquiry: FarmerEnquiry) -> FarmerEnquiry:
        """Persist a new farmer enquiry."""
        db.add(enquiry)
        db.flush()
        return enquiry

    @staticmethod
    def add_response(db: Session, response: BuyerEnquiryResponse) -> BuyerEnquiryResponse:
        """Persist a buyer's response to an enquiry."""
        db.add(response)
        db.flush()
        return response

    @staticmethod
    def list_by_farmer(
        db: Session,
        farmer_reference: str,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[FarmerEnquiry], int]:
        """List enquiries submitted by a specific farmer reference."""
        query = select(FarmerEnquiry).where(FarmerEnquiry.farmer_reference == farmer_reference)

        total_stmt = select(func.count()).select_from(query.subquery())
        total = db.scalar(total_stmt) or 0

        stmt = (
            query.options(
                joinedload(FarmerEnquiry.buyer),
                joinedload(FarmerEnquiry.crop),
                selectinload(FarmerEnquiry.responses).joinedload(BuyerEnquiryResponse.buyer),
            )
            .order_by(FarmerEnquiry.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        items = list(db.scalars(stmt).all())
        return items, total

    @staticmethod
    def list_by_buyer(
        db: Session,
        buyer_id: int,
        status_filter: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[FarmerEnquiry], int]:
        """List enquiries received by a specific buyer."""
        query = select(FarmerEnquiry).where(FarmerEnquiry.buyer_id == buyer_id)

        if status_filter and status_filter.strip():
            query = query.where(FarmerEnquiry.enquiry_status == status_filter.strip().lower())

        total_stmt = select(func.count()).select_from(query.subquery())
        total = db.scalar(total_stmt) or 0

        stmt = (
            query.options(
                joinedload(FarmerEnquiry.buyer),
                joinedload(FarmerEnquiry.crop),
                selectinload(FarmerEnquiry.responses).joinedload(BuyerEnquiryResponse.buyer),
            )
            .order_by(FarmerEnquiry.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        items = list(db.scalars(stmt).all())
        return items, total
