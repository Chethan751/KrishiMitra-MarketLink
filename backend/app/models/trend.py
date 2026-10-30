import datetime
from decimal import Decimal
from typing import Optional, TYPE_CHECKING
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base

if TYPE_CHECKING:
    from backend.app.models.crop import Crop
    from backend.app.models.market import Market


class DemandTrend(Base):
    """
    Area 2: Demand Trends entity storing historical indicators and arrival metrics derived
    strictly from verified historical market records.
    Strictly documents calculation methodology and source references without fabricated forecasts.
    """
    __tablename__ = "demand_trends"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="CASCADE"), nullable=False, index=True)
    market_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("markets.id", ondelete="SET NULL"), nullable=True, index=True)
    district: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True, doc="District aggregation scope")

    period_start: Mapped[datetime.date] = mapped_column(Date, nullable=False, doc="Start date of historical window")
    period_end: Mapped[datetime.date] = mapped_column(Date, nullable=False, index=True, doc="End date of historical window")
    period_type: Mapped[str] = mapped_column(String(30), nullable=False, doc="Aggregation type ('daily', 'weekly_rolling', 'monthly')")

    average_modal_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True, doc="Weighted average modal price in ₹")
    total_arrival_volume: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True, doc="Total verified commodity arrival volume")
    volume_unit: Mapped[str] = mapped_column(String(50), default="Quintals", nullable=False)

    price_change_percentage: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True, doc="Price delta percentage over comparative period")
    arrival_change_percentage: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 2), nullable=True, doc="Arrival volume delta percentage over comparative period")
    trend_direction: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, doc="'up', 'down', or 'stable'")
    demand_signal: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        doc="Rule-based transparent demand signal ('strong_demand', 'moderate_demand', 'weak_demand', 'supply_surge', 'insufficient_data', 'indeterminate')"
    )

    data_sufficiency_status: Mapped[str] = mapped_column(
        String(50),
        default="insufficient_data",
        server_default="insufficient_data",
        nullable=False,
        doc="Sufficiency status: 'sufficient', 'insufficient_data', 'single_observation_only', 'no_data'"
    )
    confidence_level: Mapped[str] = mapped_column(
        String(20),
        default="low",
        server_default="low",
        nullable=False,
        doc="Statistical confidence rating: 'high', 'medium', 'low'"
    )
    sample_size: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
        doc="Count of verified observations analyzed in this period"
    )

    calculation_methodology: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Explicit mathematical/analytical calculation formula used (e.g., '7-day moving average of reported modal prices')"
    )
    source_reference: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Full citation of the official datasets used to compute this indicator"
    )
    source_record_ids: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="JSON list or comma-separated list of contributing source record IDs for audit lineage"
    )
    inferred_signal_rationale: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        doc="Explicit reasoning separating observed factual metrics from derived market interpretations"
    )

    is_forecast: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        doc="Strictly False. Forecasts are not fabricated without dedicated econometric modeling and disclaimers."
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True, doc="Honest documentation of missing data days or statistical caveats")

    calculated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    crop: Mapped["Crop"] = relationship("Crop", back_populates="demand_trends")
    market: Mapped[Optional["Market"]] = relationship("Market", back_populates="demand_trends")

    __table_args__ = (
        Index("ix_demand_trends_lookup", "crop_id", "district", "period_end"),
        Index("ix_demand_trends_period", "period_start", "period_end"),
    )

    def __repr__(self) -> str:
        return f"<DemandTrend(crop_id={self.crop_id}, period_type='{self.period_type}', end={self.period_end}, signal='{self.demand_signal}', sufficiency='{self.data_sufficiency_status}')>"
