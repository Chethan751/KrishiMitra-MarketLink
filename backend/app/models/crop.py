from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from backend.app.models.price import MarketPrice
    from backend.app.models.trend import DemandTrend
    from backend.app.models.arrival import MarketArrival
    from backend.app.models.buyer import BuyerRequirement, BuyerOffer, BuyerCrop
    from backend.app.models.enquiry import FarmerEnquiry
    from backend.app.models.produce import FarmerProduceLot


class Crop(Base, TimestampMixin):
    """
    Agricultural crop/commodity reference entity representing crops cultivated across Karnataka.
    Includes provenance tracking for authoritative source citation and Kannada naming verification.
    """
    __tablename__ = "crops"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False, doc="Unique slug (e.g., 'tomato', 'ragi')")
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True, doc="Standard English name (e.g., 'Tomato')")
    kannada_name: Mapped[str] = mapped_column(String(100), nullable=False, doc="Kannada script name (e.g., 'ಟೊಮ್ಯಾಟೊ')")
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True, doc="Commodity category (e.g., 'Vegetables', 'Grains')")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Provenance and verification metadata
    source: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
        doc="Dataset or publication source attribution (e.g. 'Karnataka.pdf - ICAR CAFRI 2024')"
    )
    verification_status: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        doc="Verification status (e.g. 'kannada_name_verified' or 'kannada_name_user_approved_pending_source_verification')"
    )
    scientific_name: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
        doc="Botanical or scientific nomenclature where documented"
    )
    source_page: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Specific page or section citation in the source document"
    )
    kannada_source: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Authoritative legal/gazette citation or verification rationale for Kannada naming"
    )

    # Relationships
    market_prices: Mapped[List["MarketPrice"]] = relationship("MarketPrice", back_populates="crop", cascade="all, delete-orphan")
    market_arrivals: Mapped[List["MarketArrival"]] = relationship("MarketArrival", back_populates="crop", cascade="all, delete-orphan")
    demand_trends: Mapped[List["DemandTrend"]] = relationship("DemandTrend", back_populates="crop", cascade="all, delete-orphan")
    buyer_requirements: Mapped[List["BuyerRequirement"]] = relationship("BuyerRequirement", back_populates="crop")
    buyer_offers: Mapped[List["BuyerOffer"]] = relationship("BuyerOffer", back_populates="crop")
    buyer_crops: Mapped[List["BuyerCrop"]] = relationship("BuyerCrop", back_populates="crop")
    farmer_enquiries: Mapped[List["FarmerEnquiry"]] = relationship("FarmerEnquiry", back_populates="crop")
    produce_lots: Mapped[List["FarmerProduceLot"]] = relationship("FarmerProduceLot", back_populates="crop")

    def __repr__(self) -> str:
        return f"<Crop(id={self.id}, code='{self.code}', name='{self.name}', verification_status='{self.verification_status}')>"

