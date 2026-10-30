import datetime
from decimal import Decimal
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from backend.app.models.crop import Crop


class Buyer(Base, TimestampMixin):
    """
    Area 3: Buyer entity storing profiles of agricultural buyers, aggregators, and processors.
    Includes explicit flags and metadata distinguishing verified and unverified records.
    Contact details are stored only where verified/consented.
    """
    __tablename__ = "buyers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    business_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="'Wholesale Trader', 'FPO Aggregator', 'Food Processor', or 'Institutional Buyer'"
    )
    
    state: Mapped[str] = mapped_column(String(100), default="Karnataka", nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    taluk: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True)

    # Verification Metadata - Distinguishes verified vs unverified records
    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        doc="True for KYC/APMC licensed buyers; False for unverified entries"
    )
    verification_badge: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="e.g., 'APMC Licensed Trader', 'Verified FPO Aggregator', 'Pending Verification'"
    )
    verification_source: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
        doc="Reference to official verification audit (e.g., 'APMC License #KA-MND-441')"
    )
    verification_date: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Contact Information - strictly governed
    contact_person: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, doc="Authorized contact person")
    contact_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, doc="Verified phone number")
    contact_email: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    requirements: Mapped[List["BuyerRequirement"]] = relationship("BuyerRequirement", back_populates="buyer", cascade="all, delete-orphan")
    offers: Mapped[List["BuyerOffer"]] = relationship("BuyerOffer", back_populates="buyer", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Buyer(id={self.id}, name='{self.business_name}', district='{self.district}', verified={self.is_verified})>"


class BuyerRequirement(Base, TimestampMixin):
    """
    Produce requirement specifications published by registered buyers.
    """
    __tablename__ = "buyer_requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)

    variety: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    quality_grade: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="'Grade A', 'Grade B', 'FAQ'")
    minimum_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True, doc="Minimum acceptable lot")
    maximum_quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True, doc="Maximum capacity")
    unit: Mapped[str] = mapped_column(String(50), default="Quintals", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    buyer: Mapped["Buyer"] = relationship("Buyer", back_populates="requirements")
    crop: Mapped["Crop"] = relationship("Crop", back_populates="buyer_requirements")

    def __repr__(self) -> str:
        return f"<BuyerRequirement(id={self.id}, buyer_id={self.buyer_id}, crop_id={self.crop_id})>"


class BuyerOffer(Base):
    """
    Specific purchase offer from a buyer with defined price, terms, and verification status.
    """
    __tablename__ = "buyer_offers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)

    variety: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    offered_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, doc="Offered purchase price in ₹")
    unit: Mapped[str] = mapped_column(String(50), default="₹/Quintal", nullable=False)
    minimum_lot_size: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    payment_terms: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        doc="e.g., 'Immediate Bank Transfer (NEFT/RTGS)', 'Same-Day Mandi Clearing'"
    )

    is_verified_offer: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        doc="True if offer has been verified against licensed trader commitments"
    )
    valid_from: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    valid_until: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    offer_status: Mapped[str] = mapped_column(String(50), default="active", nullable=False, doc="'active', 'expired', 'fulfilled'")
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    buyer: Mapped["Buyer"] = relationship("Buyer", back_populates="offers")
    crop: Mapped["Crop"] = relationship("Crop", back_populates="buyer_offers")

    def __repr__(self) -> str:
        return f"<BuyerOffer(id={self.id}, buyer_id={self.buyer_id}, price={self.offered_price}, verified={self.is_verified_offer})>"

