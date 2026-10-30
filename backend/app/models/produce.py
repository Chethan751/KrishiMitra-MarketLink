import datetime
from decimal import Decimal
from typing import Optional, TYPE_CHECKING
from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from backend.app.models.crop import Crop
    from backend.app.models.transport import TransportCostCalculation


class FarmerProduceLot(Base, TimestampMixin):
    """
    Area 5: Produce Quantity and Timing entity storing farmer-entered crop declarations,
    quantities, harvest timing, and selling schedule for market linkage & transport estimation.
    """
    __tablename__ = "farmer_produce_lots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farmer_identifier: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
        doc="Anonymous session token or registered farmer UUID"
    )
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)
    variety: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, doc="Estimated or harvested crop volume")
    unit: Mapped[str] = mapped_column(String(50), default="Quintals", nullable=False, doc="'Quintals', 'Kg', 'Bags'")

    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True, doc="Farmland District")
    taluk: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, doc="Farmland Taluk")
    village: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, doc="Village / Farm location")

    expected_harvest_date: Mapped[datetime.date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        doc="Expected harvest completion date"
    )
    intended_selling_date: Mapped[datetime.date] = mapped_column(
        Date,
        nullable=False,
        index=True,
        doc="Farmer intended selling or dispatch date"
    )

    storage_condition: Mapped[str] = mapped_column(
        String(50),
        default="in_field",
        nullable=False,
        doc="'in_field', 'on_farm_covered', 'village_warehouse'"
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Relationships
    crop: Mapped["Crop"] = relationship("Crop", back_populates="produce_lots")
    transport_calculations: Mapped[list["TransportCostCalculation"]] = relationship(
        "TransportCostCalculation", back_populates="farmer_lot"
    )

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_farmer_produce_quantity_positive"),
        CheckConstraint("intended_selling_date >= expected_harvest_date", name="ck_farmer_produce_selling_after_harvest"),
    )

    def __repr__(self) -> str:
        return f"<FarmerProduceLot(id={self.id}, crop_id={self.crop_id}, qty={self.quantity} {self.unit}, harvest={self.expected_harvest_date}, sell={self.intended_selling_date})>"
