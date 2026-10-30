import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, TYPE_CHECKING
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from backend.app.models.market import Market
    from backend.app.models.produce import FarmerProduceLot


class Transporter(Base, TimestampMixin):
    """
    Area 4: Transporter entity representing commercial fleet operators and rural logistics providers.
    """
    __tablename__ = "transporters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    operating_district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
        doc="True if commercial permit and goods carriage credentials have been verified"
    )
    verification_details: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    vehicles: Mapped[List["Vehicle"]] = relationship("Vehicle", back_populates="transporter", cascade="all, delete-orphan")
    quotations: Mapped[List["TransporterQuotation"]] = relationship("TransporterQuotation", back_populates="transporter", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Transporter(id={self.id}, name='{self.name}', district='{self.operating_district}', verified={self.is_verified})>"


class Vehicle(Base, TimestampMixin):
    """
    Specific transport vehicle registered by a transporter with defined cargo capacity.
    """
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transporter_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("transporters.id", ondelete="CASCADE"), nullable=True, index=True)
    vehicle_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="e.g. 'Mini Truck (Tata Ace)', 'Small Commercial (Bolero Maxi)', 'Medium Truck (6-Wheeler)'"
    )
    capacity_quintals: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
        doc="Maximum safe payload capacity in Quintals (e.g., 15.00 for Tata Ace, 30.00 for Bolero)"
    )
    registration_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    transporter: Mapped[Optional["Transporter"]] = relationship("Transporter", back_populates="vehicles")
    quotations: Mapped[List["TransporterQuotation"]] = relationship("TransporterQuotation", back_populates="vehicle")

    def __repr__(self) -> str:
        return f"<Vehicle(id={self.id}, type='{self.vehicle_type}', capacity={self.capacity_quintals} Qtl)>"


class TransportRateCard(Base, TimestampMixin):
    """
    Configured vehicle benchmark rates for road distance calculation used when no verified quotation exists.
    """
    __tablename__ = "transport_rate_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    base_charge: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, doc="Fixed mobilization base fee in ₹")
    per_km_rate: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, doc="Per-kilometer transit fee in ₹/km")
    loading_unloading_charge: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, doc="Handling / loading labor charge in ₹")

    effective_from: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[datetime.date]] = mapped_column(Date, nullable=True)

    source: Mapped[str] = mapped_column(String(200), nullable=False, doc="Benchmark authority or association schedule")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    calculations: Mapped[List["TransportCostCalculation"]] = relationship("TransportCostCalculation", back_populates="rate_card")

    def __repr__(self) -> str:
        return f"<TransportRateCard(id={self.id}, vehicle='{self.vehicle_type}', base={self.base_charge}, per_km={self.per_km_rate})>"


class TransporterQuotation(Base):
    """
    Verified direct quotation from a commercial transporter. Under the hybrid resolution rule,
    valid verified quotations take priority over benchmark distance rate calculations.
    """
    __tablename__ = "transporter_quotations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transporter_id: Mapped[int] = mapped_column(Integer, ForeignKey("transporters.id", ondelete="CASCADE"), nullable=False, index=True)
    vehicle_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)

    origin_district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    origin_taluk: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    destination_market_id: Mapped[int] = mapped_column(Integer, ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False, index=True)

    quoted_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, doc="Total quoted trip cost in ₹")
    max_weight_quintals: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, doc="Maximum payload covered by this quote")

    is_verified_quotation: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
        doc="Priority flag: verified quotations take precedence over benchmark calculations"
    )
    valid_from: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_until: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    transporter: Mapped["Transporter"] = relationship("Transporter", back_populates="quotations")
    vehicle: Mapped[Optional["Vehicle"]] = relationship("Vehicle", back_populates="quotations")
    destination_market: Mapped["Market"] = relationship("Market", back_populates="quotations")
    calculations: Mapped[List["TransportCostCalculation"]] = relationship("TransportCostCalculation", back_populates="transporter_quotation")

    def __repr__(self) -> str:
        return f"<TransporterQuotation(id={self.id}, transporter_id={self.transporter_id}, price={self.quoted_price}, verified={self.is_verified_quotation})>"


class TransportCostCalculation(Base):
    """
    Resolved transport cost calculation entity implementing the approved hybrid approach:
    1. Valid verified transporter quotations have priority.
    2. If no suitable quotation exists, uses configured vehicle benchmark rates and road distance.
    Stores calculation method, source, timestamp, and charge breakdown while preventing double-counting.
    """
    __tablename__ = "transport_cost_calculations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farmer_lot_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("farmer_produce_lots.id", ondelete="SET NULL"), nullable=True, index=True)

    origin_location: Mapped[str] = mapped_column(String(200), nullable=False)
    origin_district: Mapped[str] = mapped_column(String(100), nullable=False)
    destination_market_id: Mapped[int] = mapped_column(Integer, ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False, index=True)

    distance_km: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, doc="One-way road distance in km")
    weight_quintals: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False, doc="Shipment weight in quintals")
    vehicle_type: Mapped[str] = mapped_column(String(100), nullable=False)

    calculation_method: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="'VERIFIED_QUOTATION' (Priority 1) or 'BENCHMARK_VEHICLE_RATE' (Fallback 2)"
    )

    transporter_quotation_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("transporter_quotations.id", ondelete="SET NULL"),
        nullable=True,
        doc="Referenced quotation if calculation_method == 'VERIFIED_QUOTATION'"
    )
    rate_card_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("transport_rate_cards.id", ondelete="SET NULL"),
        nullable=True,
        doc="Referenced rate card if calculation_method == 'BENCHMARK_VEHICLE_RATE'"
    )

    # Distinct charge breakdown components (preventing double counting)
    base_charge: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, doc="Base mobilization fee in ₹")
    distance_charge: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, doc="Distance-based transit fee in ₹")
    handling_charge: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, doc="Loading and unloading fee in ₹")
    total_transport_cost: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        doc="Total sum of line items without double-counting (base_charge + distance_charge + handling_charge)"
    )

    charge_breakdown: Mapped[Dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        doc="Explicit JSON serialization of line-item cost components and methodology explanation"
    )

    source: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        doc="Authority source documentation of rate schedule or verified quotation ID"
    )
    calculated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # Relationships
    farmer_lot: Mapped[Optional["FarmerProduceLot"]] = relationship("FarmerProduceLot", back_populates="transport_calculations")
    destination_market: Mapped["Market"] = relationship("Market", back_populates="transport_calculations")
    transporter_quotation: Mapped[Optional["TransporterQuotation"]] = relationship("TransporterQuotation", back_populates="calculations")
    rate_card: Mapped[Optional["TransportRateCard"]] = relationship("TransportRateCard", back_populates="calculations")

    def __repr__(self) -> str:
        return f"<TransportCostCalculation(id={self.id}, method='{self.calculation_method}', total={self.total_transport_cost}, distance={self.distance_km}km)>"

