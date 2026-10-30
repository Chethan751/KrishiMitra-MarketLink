import datetime
from decimal import Decimal
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import Boolean, DateTime, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from backend.app.models.price import MarketPrice
    from backend.app.models.arrival import MarketArrival
    from backend.app.models.trend import DemandTrend
    from backend.app.models.buyer import BuyerMarketCoverage
    from backend.app.models.transport import TransporterQuotation, TransportCostCalculation


class Market(Base, TimestampMixin):
    """
    Physical agricultural wholesale market or APMC yard in Karnataka.
    Includes field-level provenance, administrative registration, and physical yard classification.
    """
    __tablename__ = "markets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False, doc="Unique slug (e.g. 'yeshwanthpur-apmc')")
    name: Mapped[str] = mapped_column(String(150), nullable=False, index=True, doc="Standard English market name")
    kannada_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, doc="Kannada market title (e.g. 'ಯಶವಂತಪುರ ಎಪಿಎಂಸಿ')")
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True, doc="Karnataka District")
    taluk: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[str] = mapped_column(String(100), default="Karnataka", nullable=False)

    # Coordinates (Strictly NULL if unverified or unknown; never fabricated)
    latitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True, doc="Verified GPS latitude")
    longitude: Mapped[Optional[Decimal]] = mapped_column(Numeric(9, 6), nullable=True, doc="Verified GPS longitude")

    # Administrative Registration vs Physical Yard Classification (Strictly Decoupled)
    is_apmc_registered: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        doc="Administrative APMC Act registration. Importer rejects records without explicit evidence."
    )
    market_type: Mapped[Optional[str]] = mapped_column(
        String(50),
        default=None,  # Strictly None; never assumes an unknown market is a principal yard
        nullable=True,
        index=True,
        doc="Physical facility classification: 'principal_market_yard', 'sub_market_yard', 'other', or NULL"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Contact & Physical Address (Strictly NULL if unverified)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Verified physical market address")
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Verified official office phone number")

    # Provenance and Source Tracking
    source: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, doc="Source name (e.g. 'Karnataka Directorate of Agricultural Marketing')")
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Official regulatory URL")
    source_market_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True, doc="Official source identifier (e.g. ReMS/AGMARKNET code)")
    source_retrieved_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp when source record was retrieved")

    # Multi-Level Independent Verification Statuses
    verification_status: Mapped[str] = mapped_column(
        String(50),
        default="pending_verification",
        nullable=False,
        index=True,
        doc="Overall record verification: 'verified', 'partially_verified', 'pending_verification'"
    )
    last_verified_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp of authoritative verification")
    location_verification_status: Mapped[Optional[str]] = mapped_column(
        String(50),
        default="unverified",
        nullable=True,
        doc="Coordinate verification: 'verified', 'approximate', 'unverified'"
    )
    contact_verification_status: Mapped[Optional[str]] = mapped_column(
        String(50),
        default="unverified",
        nullable=True,
        doc="Phone verification: 'verified', 'unverified'"
    )

    # Relationships (Existing from Phase 3 - Preserved intact)
    market_prices: Mapped[List["MarketPrice"]] = relationship("MarketPrice", back_populates="market", cascade="all, delete-orphan")
    market_arrivals: Mapped[List["MarketArrival"]] = relationship("MarketArrival", back_populates="market", cascade="all, delete-orphan")
    demand_trends: Mapped[List["DemandTrend"]] = relationship("DemandTrend", back_populates="market")
    buyer_coverages: Mapped[List["BuyerMarketCoverage"]] = relationship("BuyerMarketCoverage", back_populates="market")
    quotations: Mapped[List["TransporterQuotation"]] = relationship("TransporterQuotation", back_populates="destination_market")
    transport_calculations: Mapped[List["TransportCostCalculation"]] = relationship("TransportCostCalculation", back_populates="destination_market")

    def __repr__(self) -> str:
        return f"<Market(id={self.id}, code='{self.code}', name='{self.name}', district='{self.district}')>"


class DistrictMarketCoverage(Base, TimestampMixin):
    """
    District research coverage entity tracking research status independently of market records.
    Contains at most one record per Karnataka district to ensure research visibility,
    so that empty market query results are never misinterpreted as the absence of markets.
    """
    __tablename__ = "district_market_coverage"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district: Mapped[str] = mapped_column(
        String(100),
        nullable=False,  # Single uniqueness mechanism enforced strictly via __table_args__ UniqueConstraint
        doc="Official English district title (e.g. 'Bengaluru Urban', 'Tumakuru', 'Kolar')"
    )
    kannada_name: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        doc="Official Kannada district title (e.g. 'ಬೆಂಗಳೂರು ನಗರ', 'ತುಮಕೂರು', 'ಕೋಲಾರ')"
    )
    research_status: Mapped[str] = mapped_column(
        String(50),
        default="not_yet_researched",
        nullable=False,
        index=True,
        doc="Research status: 'verified', 'pending_verification', 'researched_without_confirmed_records', 'not_yet_researched'"
    )
    coverage_notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Factual notes documenting research findings, surveyed directories, or current research status"
    )
    last_researched_at: Mapped[Optional[datetime.datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        doc="Timestamp of the most recent research review"
    )
    source_reference: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Citations of official gazettes, department portals, or directories surveyed for this district"
    )

    __table_args__ = (
        UniqueConstraint("district", name="uq_district_market_coverage_district"),
    )

    def __repr__(self) -> str:
        return f"<DistrictMarketCoverage(district='{self.district}', status='{self.research_status}')>"
