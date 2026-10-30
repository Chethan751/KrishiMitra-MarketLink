import datetime
from decimal import Decimal
from typing import Optional, TYPE_CHECKING
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base

if TYPE_CHECKING:
    from backend.app.models.crop import Crop
    from backend.app.models.market import Market


class MarketPrice(Base):
    """
    Area 1: Market Prices entity storing official daily crop prices across Karnataka APMC mandis.
    Preserves variety where available, market, district, reported price, unit, official source,
    reporting date, ingestion timestamp, and field-level provenance/correction lineage.
    """
    __tablename__ = "market_prices"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)
    crop_name: Mapped[str] = mapped_column(String(100), nullable=False, doc="Verbatim reported crop name")
    variety: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        default=None,
        doc="Crop variety where explicitly available (e.g., 'Hybrid', 'Local'). Strictly NULL if unstated; never defaulted."
    )
    grade: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, doc="Commercial grade (e.g. 'FAQ', 'Medium')")

    market_id: Mapped[int] = mapped_column(Integer, ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False, index=True)
    market_name: Mapped[str] = mapped_column(String(150), nullable=False, doc="Verbatim reported APMC market name")
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True, doc="District location")

    min_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True, doc="Minimum recorded price in ₹")
    max_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True, doc="Maximum recorded price in ₹")
    modal_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, doc="Representative modal price in ₹")
    unit: Mapped[str] = mapped_column(String(50), default="₹/Quintal", server_default="₹/Quintal", nullable=False, doc="Price unit (e.g., '₹/Quintal')")
    currency: Mapped[str] = mapped_column(String(10), default="INR", server_default="INR", nullable=False, doc="ISO 4217 currency code")

    arrival_volume: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True, doc="Commodity arrival quantity during session")
    arrival_unit: Mapped[str] = mapped_column(String(30), default="Tonnes", server_default="Tonnes", nullable=False, doc="Physical measurement unit for arrivals")

    source: Mapped[str] = mapped_column(String(100), nullable=False, index=True, doc="Official regulatory source (e.g., 'Karnataka ReMS', 'AGMARKNET')")
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Direct URL or API resource identifier of source bulletin")
    raw_reference_id: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, doc="Upstream source batch or line identifier")
    source_retrieved_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp when external record was retrieved")

    reported_date: Mapped[datetime.date] = mapped_column(Date, nullable=False, index=True, doc="Date of official market trade session")
    ingestion_timestamp: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="System ingestion timestamp"
    )

    # Verification Lifecycle & Anomaly Screening
    verification_status: Mapped[str] = mapped_column(
        String(50),
        default="pending_verification",
        server_default="pending_verification",
        nullable=False,
        index=True,
        doc="Validation status: 'pending_verification', 'verified', 'flagged_anomaly', 'rejected', 'superseded'"
    )
    anomaly_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Screening rationale if flagged as anomaly")

    # Correction Lineage (Bidirectional Consistency & Canonical Backward Pointer)
    is_correction: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"), nullable=False, doc="True if this observation is an official errata/correction")
    replaces_record_id: Mapped[Optional[int]] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("market_prices.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Canonical backward pointer to replaced historical record"
    )
    superseded_by_id: Mapped[Optional[int]] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        ForeignKey("market_prices.id", ondelete="SET NULL"),
        nullable=True,
        doc="Forward pointer to newer corrective record"
    )

    # Relationships
    crop: Mapped["Crop"] = relationship("Crop", back_populates="market_prices")
    market: Mapped["Market"] = relationship("Market", back_populates="market_prices")
    replaces_record: Mapped[Optional["MarketPrice"]] = relationship(
        "MarketPrice",
        foreign_keys=[replaces_record_id],
        remote_side=[id],
        post_update=True,
    )
    superseded_by: Mapped[Optional["MarketPrice"]] = relationship(
        "MarketPrice",
        foreign_keys=[superseded_by_id],
        remote_side=[id],
        post_update=True,
    )

    __table_args__ = (
        # Existing Uniqueness Invariant
        UniqueConstraint(
            "crop_id", "market_id", "variety", "reported_date", "source",
            name="uq_market_price_daily_source"
        ),
        # Partial Unique Index for NULL Variety (enforces uniqueness when variety is unstated)
        Index(
            "uq_market_price_null_variety",
            "crop_id", "market_id", "reported_date", "source",
            unique=True,
            postgresql_where=text("variety IS NULL"),
            sqlite_where=text("variety IS NULL"),
        ),
        # Existing Query Indexes
        Index("ix_market_prices_lookup", "crop_id", "district", "reported_date"),
        Index("ix_market_prices_date_crop", "reported_date", "crop_id"),
        # Query Acceleration Index for Farmer-Facing Verified Current Prices
        Index(
            "ix_market_prices_current_verified",
            "crop_id", "market_id", text("reported_date DESC"),
            postgresql_where=text("superseded_by_id IS NULL AND verification_status = 'verified'"),
            sqlite_where=text("superseded_by_id IS NULL AND verification_status = 'verified'"),
        ),
        # 6 Independent Mathematical Price Check Constraints
        CheckConstraint("modal_price > 0", name="ck_market_price_modal_positive"),
        CheckConstraint("min_price IS NULL OR min_price >= 0", name="ck_market_price_min_non_negative"),
        CheckConstraint("max_price IS NULL OR max_price >= 0", name="ck_market_price_max_non_negative"),
        CheckConstraint("min_price IS NULL OR min_price <= modal_price", name="ck_market_price_min_lte_modal"),
        CheckConstraint("max_price IS NULL OR modal_price <= max_price", name="ck_market_price_modal_lte_max"),
        CheckConstraint("(min_price IS NULL OR max_price IS NULL) OR min_price <= max_price", name="ck_market_price_min_lte_max"),
        # Self-Referential Correction Constraints
        CheckConstraint("superseded_by_id IS NULL OR superseded_by_id != id", name="ck_market_price_no_self_supersede"),
        CheckConstraint("replaces_record_id IS NULL OR replaces_record_id != id", name="ck_market_price_no_self_replace"),
    )

    def __repr__(self) -> str:
        return f"<MarketPrice(id={self.id}, crop='{self.crop_name}', market='{self.market_name}', modal={self.modal_price}, date={self.reported_date}, status='{self.verification_status}')>"
