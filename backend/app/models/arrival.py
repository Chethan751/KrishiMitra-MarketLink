import datetime
from decimal import Decimal
from typing import Optional, TYPE_CHECKING
from sqlalchemy import (
    BigInteger,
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


class MarketArrival(Base):
    """
    Area 2: Market Arrivals entity storing verified daily commodity arrivals across Karnataka APMC mandis.
    Preserves verbatim crop and market titles, variety, district, reported arrival quantity, unit,
    statutory source agency, reporting date, retrieval timestamp, and verification lifecycle.
    """
    __tablename__ = "market_arrivals"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)
    crop_name: Mapped[str] = mapped_column(String(100), nullable=False, doc="Verbatim reported crop title")
    variety: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        default=None,
        doc="Crop variety where explicitly available (e.g., 'Hybrid', 'Local'). Strictly NULL if unstated; never defaulted."
    )

    market_id: Mapped[int] = mapped_column(Integer, ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False, index=True)
    market_name: Mapped[str] = mapped_column(String(150), nullable=False, doc="Verbatim reported APMC market name")
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True, doc="Karnataka District location")

    reported_date: Mapped[datetime.date] = mapped_column(Date, nullable=False, index=True, doc="Date of official market trade session / arrival bulletin")
    arrival_quantity: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, doc="Recorded arrival volume")
    arrival_unit: Mapped[str] = mapped_column(String(30), default="Tonnes", server_default="Tonnes", nullable=False, doc="Physical measurement unit (e.g. 'Tonnes', 'Quintals')")

    source: Mapped[str] = mapped_column(String(100), nullable=False, index=True, doc="Statutory reporting agency (e.g. 'Karnataka ReMS', 'AGMARKNET')")
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Direct URL or API resource identifier of source bulletin")
    raw_reference_id: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, doc="Upstream source line or batch identifier")
    source_retrieved_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True, doc="Timestamp when external record was retrieved")

    verification_status: Mapped[str] = mapped_column(
        String(50),
        default="pending_verification",
        server_default="pending_verification",
        nullable=False,
        index=True,
        doc="Validation status: 'pending_verification', 'verified', 'flagged_anomaly', 'rejected', 'superseded'"
    )
    data_quality_status: Mapped[str] = mapped_column(
        String(50),
        default="clean",
        server_default="clean",
        nullable=False,
        index=True,
        doc="Quality classification: 'clean', 'estimated', 'flagged_anomaly', 'incomplete'"
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Caveats, data notes, or screening findings")

    ingestion_timestamp: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="System ingestion timestamp"
    )

    # Relationships
    crop: Mapped["Crop"] = relationship("Crop", back_populates="market_arrivals")
    market: Mapped["Market"] = relationship("Market", back_populates="market_arrivals")

    __table_args__ = (
        # Mathematical Invariant
        CheckConstraint("arrival_quantity >= 0", name="ck_market_arrival_non_negative"),
        # Unique Invariant for standard varieties
        UniqueConstraint(
            "crop_id", "market_id", "variety", "reported_date", "source",
            name="uq_market_arrival_daily_source"
        ),
        # Partial Unique Index for NULL Variety
        Index(
            "uq_market_arrival_null_variety",
            "crop_id", "market_id", "reported_date", "source",
            unique=True,
            postgresql_where=text("variety IS NULL"),
            sqlite_where=text("variety IS NULL"),
        ),
        # Query Acceleration Indexes
        Index("ix_market_arrivals_lookup", "crop_id", "district", "reported_date"),
        Index("ix_market_arrivals_date_crop", "reported_date", "crop_id"),
        Index(
            "ix_market_arrivals_verified",
            "crop_id", "market_id", "reported_date",
            postgresql_where=text("verification_status = 'verified'"),
            sqlite_where=text("verification_status = 'verified'"),
        ),
    )

    def __repr__(self) -> str:
        return f"<MarketArrival(id={self.id}, crop='{self.crop_name}', market='{self.market_name}', qty={self.arrival_quantity} {self.arrival_unit}, date={self.reported_date}, status='{self.verification_status}')>"

