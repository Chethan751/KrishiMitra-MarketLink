import datetime
from decimal import Decimal
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from backend.app.models.crop import Crop
    from backend.app.models.market import Market
    from backend.app.models.enquiry import FarmerEnquiry, BuyerEnquiryResponse


class Buyer(Base, TimestampMixin):
    """
    Phase 8: Primary Buyer entity storing profiles of agricultural buyers, aggregators,
    APMC licensed traders, FPOs, and food processors operating across Karnataka.
    Distinguishes self-reported vs. verified statutory credentials.
    """
    __tablename__ = "buyers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_code: Mapped[Optional[str]] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=True,
        doc="Canonical unique buyer identifier (e.g. 'BYR-KA-MND-001')"
    )
    business_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)

    # Preserves Phase 1 business_type and Phase 8 buyer_type in complete parity
    business_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="'Wholesale Trader', 'FPO Aggregator', 'Food Processor', 'Institutional Buyer', or 'Commission Agent'"
    )
    buyer_type: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        doc="Canonical buyer category"
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    registration_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        doc="Statutory registration (APMC License, GSTIN, FSSAI, CIN, Society Reg)"
    )

    state: Mapped[str] = mapped_column(String(100), default="Karnataka", server_default="Karnataka", nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    taluk: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    village: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)

    # Public business contact (consented/authorized for publication)
    public_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    public_email: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Internal contact details
    contact_person: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)

    # Verification Metadata & Administrative Lifecycle
    verification_status: Mapped[str] = mapped_column(
        String(50),
        default="pending_verification",
        server_default="pending_verification",
        nullable=False,
        index=True,
        doc="'pending_verification', 'under_review', 'verified', 'rejected', 'suspended', 'inactive'"
    )
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False,
        index=True,
        doc="True only when verified by administrative review against statutory registers"
    )
    verification_badge: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    verification_source: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verification_date: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_verified_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)

    # Relationships
    buyer_crops: Mapped[List["BuyerCrop"]] = relationship("BuyerCrop", back_populates="buyer", cascade="all, delete-orphan")
    verification_documents: Mapped[List["BuyerVerificationDocument"]] = relationship(
        "BuyerVerificationDocument", back_populates="buyer", cascade="all, delete-orphan"
    )
    market_coverages: Mapped[List["BuyerMarketCoverage"]] = relationship(
        "BuyerMarketCoverage", back_populates="buyer", cascade="all, delete-orphan"
    )
    enquiries: Mapped[List["FarmerEnquiry"]] = relationship("FarmerEnquiry", back_populates="buyer", cascade="all, delete-orphan")
    audit_logs: Mapped[List["BuyerAuditLog"]] = relationship("BuyerAuditLog", back_populates="buyer", cascade="all, delete-orphan")

    # Legacy relationships from Phase 1
    requirements: Mapped[List["BuyerRequirement"]] = relationship("BuyerRequirement", back_populates="buyer", cascade="all, delete-orphan")
    offers: Mapped[List["BuyerOffer"]] = relationship("BuyerOffer", back_populates="buyer", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_buyers_discovery_lookup", "verification_status", "district", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Buyer(id={self.id}, code='{self.buyer_code}', name='{self.business_name}', district='{self.district}', status='{self.verification_status}')>"


class BuyerCrop(Base, TimestampMixin):
    """
    Produce requirement specifications and capacity published by buyers.
    References canonical crops and optionally specific cultivar varieties.
    """
    __tablename__ = "buyer_crops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)

    variety: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    minimum_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    maximum_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    quantity_unit: Mapped[str] = mapped_column(String(50), default="Quintals", server_default="Quintals", nullable=False)
    quality_requirements: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    purchase_preferences: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)

    # Relationships
    buyer: Mapped["Buyer"] = relationship("Buyer", back_populates="buyer_crops")
    crop: Mapped["Crop"] = relationship("Crop", back_populates="buyer_crops")

    __table_args__ = (
        CheckConstraint("minimum_quantity >= 0", name="ck_buyer_crops_min_qty_non_negative"),
        CheckConstraint("maximum_quantity >= 0", name="ck_buyer_crops_max_qty_non_negative"),
        UniqueConstraint("buyer_id", "crop_id", "variety", name="uq_buyer_crop_variety"),
        Index("ix_buyer_crops_lookup", "crop_id", "buyer_id", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<BuyerCrop(id={self.id}, buyer_id={self.buyer_id}, crop_id={self.crop_id}, variety='{self.variety}')>"


class BuyerVerificationDocument(Base):
    """
    Statutory documents and KYC proofs submitted by buyers for administrative verification.
    Kept strictly private and accessible only by administrative reviewers.
    """
    __tablename__ = "buyer_verification_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    document_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="'APMC_LICENSE', 'GST_CERTIFICATE', 'FSSAI_LICENSE', 'FPO_CIN', 'IDENTITY_PROOF', 'OTHER'"
    )
    document_reference: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    storage_reference: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    review_status: Mapped[str] = mapped_column(
        String(50),
        default="pending_review",
        server_default="pending_review",
        nullable=False,
        index=True,
        doc="'pending_review', 'verified', 'rejected'"
    )
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    reviewed_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    buyer: Mapped["Buyer"] = relationship("Buyer", back_populates="verification_documents")

    def __repr__(self) -> str:
        return f"<BuyerVerificationDocument(id={self.id}, buyer_id={self.buyer_id}, type='{self.document_type}', status='{self.review_status}')>"


class BuyerMarketCoverage(Base):
    """
    APMC market yards and procurement locations actively serviced by the buyer.
    """
    __tablename__ = "buyer_market_coverage"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    market_id: Mapped[int] = mapped_column(Integer, ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    coverage_type: Mapped[str] = mapped_column(
        String(50),
        default="primary_yard",
        server_default="primary_yard",
        nullable=False,
        doc="'primary_yard', 'sub_yard', 'procurement_center', 'sourcing_radius'"
    )
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    buyer: Mapped["Buyer"] = relationship("Buyer", back_populates="market_coverages")
    market: Mapped["Market"] = relationship("Market", back_populates="buyer_coverages")

    __table_args__ = (
        UniqueConstraint("buyer_id", "market_id", name="uq_buyer_market_coverage"),
    )

    def __repr__(self) -> str:
        return f"<BuyerMarketCoverage(buyer_id={self.buyer_id}, market_id={self.market_id}, type='{self.coverage_type}')>"


class BuyerAuditLog(Base):
    """
    Immutable audit log recording every buyer lifecycle action, registration, and status change.
    """
    __tablename__ = "buyer_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="'registered', 'profile_updated', 'document_uploaded', 'status_changed', 'verified', 'rejected', 'suspended'"
    )
    previous_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    new_status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    performed_by: Mapped[str] = mapped_column(String(150), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    buyer: Mapped["Buyer"] = relationship("Buyer", back_populates="audit_logs")

    def __repr__(self) -> str:
        return f"<BuyerAuditLog(buyer_id={self.buyer_id}, action='{self.action}', by='{self.performed_by}')>"


# Retain Phase 1 classes for complete backward compatibility
class BuyerRequirement(Base, TimestampMixin):
    __tablename__ = "buyer_requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)

    variety: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    quality_grade: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    minimum_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    maximum_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    unit: Mapped[str] = mapped_column(String(50), default="Quintals", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    buyer: Mapped["Buyer"] = relationship("Buyer", back_populates="requirements")
    crop: Mapped["Crop"] = relationship("Crop", back_populates="buyer_requirements")


class BuyerOffer(Base):
    __tablename__ = "buyer_offers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)

    variety: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    offered_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), default="â‚¹/Quintal", nullable=False)
    minimum_lot_size: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    payment_terms: Mapped[str] = mapped_column(String(150), nullable=False)
    is_verified_offer: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    valid_from: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    valid_until: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    offer_status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    buyer: Mapped["Buyer"] = relationship("Buyer", back_populates="offers")
    crop: Mapped["Crop"] = relationship("Crop", back_populates="buyer_offers")
