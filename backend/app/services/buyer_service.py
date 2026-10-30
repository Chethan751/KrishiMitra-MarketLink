import datetime
from decimal import Decimal
import math
import uuid
from typing import List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models.buyer import (
    Buyer,
    BuyerCrop,
    BuyerVerificationDocument,
    BuyerMarketCoverage,
    BuyerAuditLog,
)
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.repositories.buyer_repository import BuyerRepository
from backend.app.repositories.crop_repository import CropRepository
from backend.app.repositories.market_repository import MarketRepository
from backend.app.schemas.buyer import (
    BuyerRegistrationRequest,
    BuyerUpdateRequest,
    BuyerReviewActionRequest,
    BuyerPublicResponse,
    BuyerAdminResponse,
    BuyerCropResponse,
    BuyerMarketCoverageResponse,
    BuyerDocumentResponse,
    BuyerAuditLogResponse,
    BuyerListResponse,
    BuyerAdminListResponse,
)


def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes straight-line distance in kilometers between two GPS coordinates using Haversine formula.
    Label explicitly as straight-line distance, not road distance.
    """
    earth_radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(earth_radius_km * c, 2)


class BuyerService:
    """
    Core business logic service for buyer registration, administrative verification,
    crop-wise discovery, and nearby geographic matching.
    """

    def __init__(
        self,
        buyer_repo: BuyerRepository = BuyerRepository(),
        crop_repo: CropRepository = CropRepository(),
        market_repo: MarketRepository = MarketRepository(),
    ):
        self.buyer_repo = buyer_repo
        self.crop_repo = crop_repo
        self.market_repo = market_repo

    def register_buyer(self, db: Session, payload: BuyerRegistrationRequest) -> BuyerAdminResponse:
        """
        Onboards a new agricultural buyer.
        Enforces duplicate detection, canonical crop resolution, and mandatory pending verification status.
        """
        # 1. Duplicate detection: Registration number
        if payload.registration_number and payload.registration_number.strip():
            existing_by_reg = self.buyer_repo.get_by_registration_number(db, payload.registration_number)
            if existing_by_reg:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"A buyer with registration number '{payload.registration_number}' is already registered.",
                )

        # 2. Duplicate detection: Business name + district
        duplicate = self.buyer_repo.find_duplicate(db, payload.business_name, payload.district)
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A buyer named '{payload.business_name}' is already registered in {payload.district}.",
            )

        # 3. Generate canonical buyer code (e.g. BYR-MND-4A1B)
        dist_code = "".join([c for c in payload.district if c.isalnum()])[:3].upper() or "KAR"
        short_suffix = uuid.uuid4().hex[:4].upper()
        buyer_code = f"BYR-{dist_code}-{short_suffix}"

        # 4. Construct base Buyer entity
        buyer = Buyer(
            buyer_code=buyer_code,
            business_name=payload.business_name,
            business_type=payload.buyer_type,
            buyer_type=payload.buyer_type,
            description=payload.description,
            registration_number=payload.registration_number,
            state=payload.state,
            district=payload.district,
            taluk=payload.taluk,
            village=payload.village,
            address=payload.address,
            latitude=payload.latitude,
            longitude=payload.longitude,
            public_phone=payload.public_phone,
            public_email=payload.public_email,
            website=payload.website,
            contact_person=payload.contact_person,
            contact_phone=payload.contact_phone,
            contact_email=payload.contact_email,
            verification_status="pending_verification",
            is_verified=False,
            is_active=True,
        )
        self.buyer_repo.create(db, buyer)

        # 5. Resolve and attach crops
        for item in payload.crops:
            crop = None
            if item.crop_id:
                crop = self.crop_repo.get_by_id(db, item.crop_id)
            elif item.crop_code:
                crop = self.crop_repo.get_by_code(db, item.crop_code)

            if not crop:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Specified crop '{item.crop_code or item.crop_id}' was not found in canonical crop master.",
                )

            buyer_crop = BuyerCrop(
                buyer_id=buyer.id,
                crop_id=crop.id,
                variety=item.variety,
                minimum_quantity=item.minimum_quantity,
                maximum_quantity=item.maximum_quantity,
                quantity_unit=item.quantity_unit,
                quality_requirements=item.quality_requirements,
                purchase_preferences=item.purchase_preferences,
                is_active=True,
            )
            db.add(buyer_crop)

        # 6. Resolve and attach market coverage
        for cov in payload.market_coverages:
            market = self.market_repo.get_by_id(db, cov.market_id)
            if market:
                market_cov = BuyerMarketCoverage(
                    buyer_id=buyer.id,
                    market_id=market.id,
                    district=market.district,
                    coverage_type=cov.coverage_type,
                )
                db.add(market_cov)

        # 7. Attach verification documents
        for doc in payload.verification_documents:
            ver_doc = BuyerVerificationDocument(
                buyer_id=buyer.id,
                document_type=doc.document_type,
                document_reference=doc.document_reference,
                storage_reference=doc.storage_reference,
                review_status="pending_review",
            )
            db.add(ver_doc)

        # 8. Record immutable registration audit log
        audit = BuyerAuditLog(
            buyer_id=buyer.id,
            action="registered",
            previous_status=None,
            new_status="pending_verification",
            performed_by="applicant",
            reason="Initial buyer registration application submitted.",
        )
        self.buyer_repo.add_audit_log(db, audit)

        db.commit()
        db.refresh(buyer)
        return self._to_admin_response(buyer)

    def update_buyer(self, db: Session, buyer_id: int, payload: BuyerUpdateRequest) -> BuyerAdminResponse:
        """Update existing buyer profile and log modifications in audit history."""
        buyer = self.buyer_repo.get_by_id(db, buyer_id)
        if not buyer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Buyer with ID {buyer_id} not found.",
            )

        # Check duplicate name if business_name is changing
        if payload.business_name and payload.business_name != buyer.business_name:
            dup = self.buyer_repo.find_duplicate(db, payload.business_name, buyer.district, exclude_id=buyer.id)
            if dup:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"A buyer named '{payload.business_name}' already exists in {buyer.district}.",
                )
            buyer.business_name = payload.business_name

        if payload.buyer_type:
            buyer.buyer_type = payload.buyer_type
            buyer.business_type = payload.buyer_type
        if payload.description is not None:
            buyer.description = payload.description
        if payload.registration_number is not None:
            buyer.registration_number = payload.registration_number
        if payload.taluk is not None:
            buyer.taluk = payload.taluk
        if payload.village is not None:
            buyer.village = payload.village
        if payload.address is not None:
            buyer.address = payload.address
        if payload.latitude is not None:
            buyer.latitude = payload.latitude
        if payload.longitude is not None:
            buyer.longitude = payload.longitude
        if payload.public_phone is not None:
            buyer.public_phone = payload.public_phone
        if payload.public_email is not None:
            buyer.public_email = payload.public_email
        if payload.website is not None:
            buyer.website = payload.website
        if payload.contact_person is not None:
            buyer.contact_person = payload.contact_person
        if payload.contact_phone is not None:
            buyer.contact_phone = payload.contact_phone
        if payload.contact_email is not None:
            buyer.contact_email = payload.contact_email
        if payload.is_active is not None:
            buyer.is_active = payload.is_active

        # Log profile update audit
        audit = BuyerAuditLog(
            buyer_id=buyer.id,
            action="profile_updated",
            previous_status=buyer.verification_status,
            new_status=buyer.verification_status,
            performed_by="buyer",
            reason="Buyer updated profile information.",
        )
        self.buyer_repo.add_audit_log(db, audit)

        db.commit()
        db.refresh(buyer)
        return self._to_admin_response(buyer)

    # ==========================================================================
    # ADMINISTRATIVE REVIEW & VERIFICATION
    # ==========================================================================

    def approve_buyer(
        self,
        db: Session,
        buyer_id: int,
        reviewer: str,
        payload: Optional[BuyerReviewActionRequest] = None,
    ) -> BuyerAdminResponse:
        """Approves a buyer profile, releasing it to public discovery."""
        buyer = self.buyer_repo.get_by_id(db, buyer_id)
        if not buyer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Buyer {buyer_id} not found.")

        prev_status = buyer.verification_status
        now_ts = datetime.datetime.now(datetime.timezone.utc)

        buyer.verification_status = "verified"
        buyer.is_verified = True
        buyer.verified_at = now_ts
        buyer.last_verified_at = now_ts
        buyer.verification_date = now_ts

        if payload:
            if payload.verification_badge:
                buyer.verification_badge = payload.verification_badge
            else:
                buyer.verification_badge = f"Verified {buyer.buyer_type}"
            if payload.verification_source:
                buyer.verification_source = payload.verification_source
            if payload.notes:
                buyer.verification_notes = payload.notes
        else:
            buyer.verification_badge = f"Verified {buyer.buyer_type}"

        # Update review status on submitted documents
        for doc in buyer.verification_documents:
            if doc.review_status == "pending_review":
                doc.review_status = "verified"
                doc.reviewed_by = reviewer
                doc.reviewed_at = now_ts

        audit = BuyerAuditLog(
            buyer_id=buyer.id,
            action="verified",
            previous_status=prev_status,
            new_status="verified",
            performed_by=reviewer,
            reason=payload.reason if payload and payload.reason else "Administrative verification confirmed against official records.",
        )
        self.buyer_repo.add_audit_log(db, audit)

        db.commit()
        db.refresh(buyer)
        return self._to_admin_response(buyer)

    def reject_buyer(
        self,
        db: Session,
        buyer_id: int,
        reviewer: str,
        payload: BuyerReviewActionRequest,
    ) -> BuyerAdminResponse:
        """Rejects a buyer application with mandatory justification."""
        if not payload or not payload.reason or not payload.reason.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A clear rejection reason must be provided when rejecting a buyer.",
            )

        buyer = self.buyer_repo.get_by_id(db, buyer_id)
        if not buyer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Buyer {buyer_id} not found.")

        prev_status = buyer.verification_status
        now_ts = datetime.datetime.now(datetime.timezone.utc)

        buyer.verification_status = "rejected"
        buyer.is_verified = False
        buyer.verification_notes = payload.notes or payload.reason

        for doc in buyer.verification_documents:
            if doc.review_status == "pending_review":
                doc.review_status = "rejected"
                doc.reviewed_by = reviewer
                doc.reviewed_at = now_ts
                doc.rejection_reason = payload.reason

        audit = BuyerAuditLog(
            buyer_id=buyer.id,
            action="rejected",
            previous_status=prev_status,
            new_status="rejected",
            performed_by=reviewer,
            reason=payload.reason,
        )
        self.buyer_repo.add_audit_log(db, audit)

        db.commit()
        db.refresh(buyer)
        return self._to_admin_response(buyer)

    def request_information(
        self,
        db: Session,
        buyer_id: int,
        reviewer: str,
        payload: BuyerReviewActionRequest,
    ) -> BuyerAdminResponse:
        """Transitions buyer to under_review and requests additional information."""
        buyer = self.buyer_repo.get_by_id(db, buyer_id)
        if not buyer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Buyer {buyer_id} not found.")

        prev_status = buyer.verification_status
        buyer.verification_status = "under_review"
        if payload.notes:
            buyer.verification_notes = payload.notes

        audit = BuyerAuditLog(
            buyer_id=buyer.id,
            action="status_changed",
            previous_status=prev_status,
            new_status="under_review",
            performed_by=reviewer,
            reason=payload.reason or payload.notes or "Additional documentation requested from buyer.",
        )
        self.buyer_repo.add_audit_log(db, audit)

        db.commit()
        db.refresh(buyer)
        return self._to_admin_response(buyer)

    def suspend_buyer(
        self,
        db: Session,
        buyer_id: int,
        reviewer: str,
        payload: BuyerReviewActionRequest,
    ) -> BuyerAdminResponse:
        """Suspends an active buyer (removes from public discovery)."""
        buyer = self.buyer_repo.get_by_id(db, buyer_id)
        if not buyer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Buyer {buyer_id} not found.")

        prev_status = buyer.verification_status
        buyer.verification_status = "suspended"
        buyer.is_verified = False

        audit = BuyerAuditLog(
            buyer_id=buyer.id,
            action="suspended",
            previous_status=prev_status,
            new_status="suspended",
            performed_by=reviewer,
            reason=payload.reason if payload else "Buyer suspended by administrator.",
        )
        self.buyer_repo.add_audit_log(db, audit)

        db.commit()
        db.refresh(buyer)
        return self._to_admin_response(buyer)

    def get_review_queue(
        self,
        db: Session,
        status_filter: Optional[str] = None,
        district: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> BuyerAdminListResponse:
        """Retrieve paginated list of applicants in the administrative review queue."""
        skip = (page - 1) * page_size
        items, total = self.buyer_repo.list_review_queue(
            db, status_filter=status_filter, district=district, skip=skip, limit=page_size
        )
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
        return BuyerAdminListResponse(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            items=[self._to_admin_response(b) for b in items],
        )

    def get_buyer_admin_detail(self, db: Session, buyer_id: int) -> BuyerAdminResponse:
        """Retrieve full administrative details for a single buyer."""
        buyer = self.buyer_repo.get_by_id(db, buyer_id)
        if not buyer:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Buyer {buyer_id} not found.")
        return self._to_admin_response(buyer)

    # ==========================================================================
    # PUBLIC DISCOVERY & SEARCH
    # ==========================================================================

    def get_public_buyer_detail(self, db: Session, buyer_id: int) -> BuyerPublicResponse:
        """Retrieve public-safe view of a buyer."""
        buyer = self.buyer_repo.get_by_id(db, buyer_id)
        if not buyer or not buyer.is_active:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Buyer {buyer_id} not found.")
        return self._to_public_response(buyer)

    def search_buyers(
        self,
        db: Session,
        query: Optional[str] = None,
        crop_code: Optional[str] = None,
        variety: Optional[str] = None,
        district: Optional[str] = None,
        taluk: Optional[str] = None,
        buyer_type: Optional[str] = None,
        min_quantity: Optional[Decimal] = None,
        verified_only: bool = True,
        page: int = 1,
        page_size: int = 20,
    ) -> BuyerListResponse:
        """Public multi-filter buyer discovery."""
        crop_id = None
        if crop_code and crop_code.strip():
            crop = self.crop_repo.get_by_code(db, crop_code)
            if crop:
                crop_id = crop.id

        skip = (page - 1) * page_size
        items, total = self.buyer_repo.list_public(
            db=db,
            crop_id=crop_id,
            variety=variety,
            district=district,
            taluk=taluk,
            buyer_type=buyer_type,
            min_quantity=min_quantity,
            search_query=query,
            verified_only=verified_only,
            skip=skip,
            limit=page_size,
        )

        verified_cnt, pending_cnt = self.buyer_repo.get_status_counts(db)
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

        return BuyerListResponse(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            items=[self._to_public_response(b) for b in items],
            verified_count=verified_cnt,
            pending_count=pending_cnt,
        )

    def get_buyers_by_crop(
        self,
        db: Session,
        crop_code: str,
        variety: Optional[str] = None,
        district: Optional[str] = None,
        buyer_type: Optional[str] = None,
        min_quantity: Optional[Decimal] = None,
        verified_only: bool = True,
        page: int = 1,
        page_size: int = 20,
    ) -> BuyerListResponse:
        """Find buyers purchasing a specific canonical crop."""
        crop = self.crop_repo.get_by_code(db, crop_code)
        if not crop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Crop with code '{crop_code}' not found in canonical crop master.",
            )

        return self.search_buyers(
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

    def get_nearby_buyers(
        self,
        db: Session,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        district: Optional[str] = None,
        taluk: Optional[str] = None,
        radius_km: float = 50.0,
        crop_code: Optional[str] = None,
        buyer_type: Optional[str] = None,
        verified_only: bool = True,
        page: int = 1,
        page_size: int = 20,
    ) -> BuyerListResponse:
        """
        Nearby buyer discovery with honest location handling:
        - When coordinates are provided, uses Haversine formula to compute straight-line distance.
        - NEVER falls back to Bengaluru coordinates automatically when GPS is unavailable.
        - Clearly labels distance calculation methodology as 'Straight-line distance (Haversine)' or 'District / Taluk match'.
        """
        crop_id = None
        if crop_code and crop_code.strip():
            crop = self.crop_repo.get_by_code(db, crop_code)
            if crop:
                crop_id = crop.id

        # Fetch buyers matching basic attributes
        # Fetch larger batch to allow accurate distance sorting in-memory
        raw_buyers, _ = self.buyer_repo.list_public(
            db=db,
            crop_id=crop_id,
            district=district if (latitude is None or longitude is None) else None,
            taluk=taluk if (latitude is None or longitude is None) else None,
            buyer_type=buyer_type,
            verified_only=verified_only,
            skip=0,
            limit=200,
        )

        has_coordinates = latitude is not None and longitude is not None
        evaluated_buyers: List[Tuple[Buyer, Optional[float], str]] = []

        for b in raw_buyers:
            dist: Optional[float] = None
            method: str = "District / Taluk match (no GPS coordinates provided)"

            if has_coordinates and b.latitude is not None and b.longitude is not None:
                dist = calculate_haversine_distance(
                    float(latitude), float(longitude), float(b.latitude), float(b.longitude)
                )
                method = "Straight-line distance (Haversine)"
                if dist > radius_km:
                    continue  # Exceeds requested radius
            elif has_coordinates and (b.latitude is None or b.longitude is None):
                # Buyer has no GPS coordinates; fall back to district match
                if district and b.district.lower() == district.lower():
                    method = "District match (buyer coordinates unverified)"
                else:
                    method = "Unverified coordinates"

            evaluated_buyers.append((b, dist, method))

        # Sort: if distance available, sort by distance ascending; otherwise business name
        if has_coordinates:
            evaluated_buyers.sort(key=lambda x: (x[1] is None, x[1] if x[1] is not None else 999999))
        else:
            evaluated_buyers.sort(key=lambda x: x[0].business_name)

        total = len(evaluated_buyers)
        skip = (page - 1) * page_size
        paged = evaluated_buyers[skip : skip + page_size]
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

        items: List[BuyerPublicResponse] = []
        for buyer, dist, method in paged:
            resp = self._to_public_response(buyer)
            resp.distance_km = dist
            resp.distance_calculation_method = method
            items.append(resp)

        verified_cnt, pending_cnt = self.buyer_repo.get_status_counts(db)

        return BuyerListResponse(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            items=items,
            verified_count=verified_cnt,
            pending_count=pending_cnt,
        )

    # ==========================================================================
    # DATA MAPPING UTILITIES
    # ==========================================================================

    def _to_public_response(self, buyer: Buyer) -> BuyerPublicResponse:
        crop_responses = [
            BuyerCropResponse(
                id=bc.id,
                buyer_id=bc.buyer_id,
                crop_id=bc.crop_id,
                crop_code=bc.crop.code if bc.crop else None,
                crop_name=bc.crop.name if bc.crop else None,
                crop_kannada_name=bc.crop.kannada_name if bc.crop else None,
                crop_category=bc.crop.category if bc.crop else None,
                variety=bc.variety,
                minimum_quantity=bc.minimum_quantity,
                maximum_quantity=bc.maximum_quantity,
                quantity_unit=bc.quantity_unit,
                quality_requirements=bc.quality_requirements,
                purchase_preferences=bc.purchase_preferences,
                is_active=bc.is_active,
            )
            for bc in (buyer.buyer_crops or [])
            if bc.is_active
        ]

        cov_responses = [
            BuyerMarketCoverageResponse(
                id=mc.id,
                buyer_id=mc.buyer_id,
                market_id=mc.market_id,
                market_code=mc.market.code if mc.market else None,
                market_name=mc.market.name if mc.market else None,
                district=mc.district,
                coverage_type=mc.coverage_type,
                created_at=mc.created_at,
            )
            for mc in (buyer.market_coverages or [])
        ]

        return BuyerPublicResponse(
            id=buyer.id,
            buyer_code=buyer.buyer_code,
            business_name=buyer.business_name,
            buyer_type=buyer.buyer_type or buyer.business_type,
            description=buyer.description,
            state=buyer.state,
            district=buyer.district,
            taluk=buyer.taluk,
            village=buyer.village,
            address=buyer.address,
            latitude=buyer.latitude,
            longitude=buyer.longitude,
            public_phone=buyer.public_phone,
            public_email=buyer.public_email,
            website=buyer.website,
            verification_status=buyer.verification_status,
            is_verified=buyer.is_verified,
            verification_badge=buyer.verification_badge,
            verification_source=buyer.verification_source,
            verified_at=buyer.verified_at,
            last_verified_at=buyer.last_verified_at,
            is_active=buyer.is_active,
            crops=crop_responses,
            market_coverages=cov_responses,
            is_self_reported=not buyer.is_verified,
        )

    def _to_admin_response(self, buyer: Buyer) -> BuyerAdminResponse:
        public = self._to_public_response(buyer)

        doc_responses = [
            BuyerDocumentResponse(
                id=d.id,
                buyer_id=d.buyer_id,
                document_type=d.document_type,
                document_reference=d.document_reference,
                review_status=d.review_status,
                reviewed_by=d.reviewed_by,
                reviewed_at=d.reviewed_at,
                rejection_reason=d.rejection_reason,
                created_at=d.created_at,
            )
            for d in (buyer.verification_documents or [])
        ]

        audit_responses = [
            BuyerAuditLogResponse(
                id=a.id,
                buyer_id=a.buyer_id,
                action=a.action,
                previous_status=a.previous_status,
                new_status=a.new_status,
                performed_by=a.performed_by,
                reason=a.reason,
                created_at=a.created_at,
            )
            for a in (buyer.audit_logs or [])
        ]

        return BuyerAdminResponse(
            **public.model_dump(),
            registration_number=buyer.registration_number,
            contact_person=buyer.contact_person,
            contact_phone=buyer.contact_phone,
            contact_email=buyer.contact_email,
            verification_notes=buyer.verification_notes,
            created_at=buyer.created_at,
            updated_at=buyer.updated_at,
            verification_documents=doc_responses,
            audit_logs=audit_responses,
        )
