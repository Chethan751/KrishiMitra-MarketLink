import datetime
from decimal import Decimal
from typing import List, Optional, Tuple
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from backend.app.models.buyer import (
    Buyer,
    BuyerCrop,
    BuyerVerificationDocument,
    BuyerMarketCoverage,
    BuyerAuditLog,
)
from backend.app.models.crop import Crop
from backend.app.models.market import Market


class BuyerRepository:
    """
    Data access repository for agricultural buyers, crops, verification documents, and audit logs.
    Strictly parameterized, preventing SQL injection and maintaining audit integrity.
    """

    @staticmethod
    def get_by_id(db: Session, buyer_id: int) -> Optional[Buyer]:
        """Retrieve a buyer by integer ID with related crops, market coverages, and documents loaded."""
        stmt = (
            select(Buyer)
            .options(
                selectinload(Buyer.buyer_crops).joinedload(BuyerCrop.crop),
                selectinload(Buyer.market_coverages).joinedload(BuyerMarketCoverage.market),
                selectinload(Buyer.verification_documents),
                selectinload(Buyer.audit_logs),
            )
            .where(Buyer.id == buyer_id)
        )
        return db.scalar(stmt)

    @staticmethod
    def get_by_code(db: Session, buyer_code: str) -> Optional[Buyer]:
        """Retrieve a buyer by unique buyer code."""
        clean_code = buyer_code.strip().upper()
        stmt = (
            select(Buyer)
            .options(
                selectinload(Buyer.buyer_crops).joinedload(BuyerCrop.crop),
                selectinload(Buyer.market_coverages).joinedload(BuyerMarketCoverage.market),
            )
            .where(Buyer.buyer_code == clean_code)
        )
        return db.scalar(stmt)

    @staticmethod
    def get_by_registration_number(db: Session, registration_number: str) -> Optional[Buyer]:
        """Look up active buyer by statutory registration number (GSTIN, APMC license, FSSAI, CIN)."""
        clean_reg = registration_number.strip().upper()
        stmt = select(Buyer).where(
            func.upper(Buyer.registration_number) == clean_reg,
            Buyer.is_active.is_(True),
        )
        return db.scalar(stmt)

    @staticmethod
    def find_duplicate(
        db: Session,
        business_name: str,
        district: str,
        exclude_id: Optional[int] = None,
    ) -> Optional[Buyer]:
        """Checks for existing business with matching normalized name and district."""
        clean_name = business_name.strip().lower()
        clean_district = district.strip().lower()
        stmt = select(Buyer).where(
            func.lower(Buyer.business_name) == clean_name,
            func.lower(Buyer.district) == clean_district,
            Buyer.is_active.is_(True),
        )
        if exclude_id is not None:
            stmt = stmt.where(Buyer.id != exclude_id)
        return db.scalar(stmt)

    @staticmethod
    def create(db: Session, buyer: Buyer) -> Buyer:
        """Persist a new buyer record."""
        db.add(buyer)
        db.flush()
        return buyer

    @staticmethod
    def add_audit_log(db: Session, audit_log: BuyerAuditLog) -> BuyerAuditLog:
        """Append an immutable audit entry."""
        db.add(audit_log)
        db.flush()
        return audit_log

    @staticmethod
    def list_public(
        db: Session,
        crop_id: Optional[int] = None,
        variety: Optional[str] = None,
        district: Optional[str] = None,
        taluk: Optional[str] = None,
        buyer_type: Optional[str] = None,
        min_quantity: Optional[Decimal] = None,
        search_query: Optional[str] = None,
        verified_only: bool = True,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[Buyer], int]:
        """
        Public discovery query:
        By default, exposes strictly verified buyers (verification_status = 'verified').
        Supports multi-criteria filtering across crops, location, and quantities.
        """
        query = select(Buyer).where(Buyer.is_active.is_(True))

        if verified_only:
            query = query.where(Buyer.verification_status == "verified")

        if district and district.strip() and district != "All Districts":
            clean_district = district.strip().lower()
            query = query.where(func.lower(Buyer.district) == clean_district)

        if taluk and taluk.strip() and taluk != "All Taluks":
            clean_taluk = taluk.strip().lower()
            query = query.where(func.lower(Buyer.taluk) == clean_taluk)

        if buyer_type and buyer_type.strip() and buyer_type != "All Types":
            clean_type = buyer_type.strip().lower()
            query = query.where(
                or_(
                    func.lower(Buyer.buyer_type) == clean_type,
                    func.lower(Buyer.business_type) == clean_type,
                )
            )

        if search_query and search_query.strip():
            clean_q = search_query.strip()
            pattern = f"%{clean_q}%"
            query = query.where(
                or_(
                    Buyer.business_name.ilike(pattern),
                    Buyer.district.ilike(pattern),
                    Buyer.taluk.ilike(pattern),
                    Buyer.village.ilike(pattern),
                )
            )

        # Filter by crop and variety if specified
        if crop_id is not None or variety is not None or min_quantity is not None:
            crop_subq = select(BuyerCrop.buyer_id).where(BuyerCrop.is_active.is_(True))
            if crop_id is not None:
                crop_subq = crop_subq.where(BuyerCrop.crop_id == crop_id)
            if variety and variety.strip() and variety != "All Varieties":
                crop_subq = crop_subq.where(func.lower(BuyerCrop.variety) == variety.strip().lower())
            if min_quantity is not None:
                crop_subq = crop_subq.where(
                    or_(
                        BuyerCrop.maximum_quantity.is_(None),
                        BuyerCrop.maximum_quantity >= min_quantity,
                    )
                )
            query = query.where(Buyer.id.in_(crop_subq))

        # Count total matching
        total_stmt = select(func.count()).select_from(query.subquery())
        total = db.scalar(total_stmt) or 0

        # Execute paginated fetch with eager loading
        stmt = (
            query.options(
                selectinload(Buyer.buyer_crops).joinedload(BuyerCrop.crop),
                selectinload(Buyer.market_coverages).joinedload(BuyerMarketCoverage.market),
            )
            .order_by(Buyer.is_verified.desc(), Buyer.business_name.asc())
            .offset(skip)
            .limit(limit)
        )
        items = list(db.scalars(stmt).all())
        return items, total

    @staticmethod
    def list_review_queue(
        db: Session,
        status_filter: Optional[str] = None,
        district: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[List[Buyer], int]:
        """
        Administrative review queue returning applicants awaiting verification or under review.
        """
        query = select(Buyer)

        if status_filter and status_filter.strip():
            clean_status = status_filter.strip().lower()
            query = query.where(func.lower(Buyer.verification_status) == clean_status)
        else:
            # Default queue: pending, under_review, rejected, suspended
            query = query.where(
                Buyer.verification_status.in_(["pending_verification", "under_review", "rejected", "suspended"])
            )

        if district and district.strip() and district != "All Districts":
            clean_district = district.strip().lower()
            query = query.where(func.lower(Buyer.district) == clean_district)

        total_stmt = select(func.count()).select_from(query.subquery())
        total = db.scalar(total_stmt) or 0

        stmt = (
            query.options(
                selectinload(Buyer.buyer_crops).joinedload(BuyerCrop.crop),
                selectinload(Buyer.market_coverages).joinedload(BuyerMarketCoverage.market),
                selectinload(Buyer.verification_documents),
                selectinload(Buyer.audit_logs),
            )
            .order_by(Buyer.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        items = list(db.scalars(stmt).all())
        return items, total

    @staticmethod
    def get_status_counts(db: Session) -> Tuple[int, int]:
        """Returns (verified_count, pending_count)."""
        verified = db.scalar(
            select(func.count(Buyer.id)).where(Buyer.verification_status == "verified", Buyer.is_active.is_(True))
        ) or 0
        pending = db.scalar(
            select(func.count(Buyer.id)).where(Buyer.verification_status == "pending_verification", Buyer.is_active.is_(True))
        ) or 0
        return verified, pending
