import datetime
from decimal import Decimal
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from backend.app.models.buyer import Buyer
    from backend.app.models.crop import Crop


class FarmerEnquiry(Base, TimestampMixin):
    """
    Farmer-to-buyer structured trade enquiry.
    Maintains farmer contact privacy: phone numbers are never exposed publicly,
    and are provided to the designated buyer only when consent_status is True.
    """
    __tablename__ = "farmer_enquiries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    farmer_reference: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="Pseudonymous farmer or session reference"
    )
    farmer_name: Mapped[str] = mapped_column(String(150), nullable=False)
    farmer_phone: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        doc="Private telephone number; shared only upon explicit consent"
    )
    farmer_location: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
        doc="Village / Taluk / District"
    )

    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)
    variety: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    quantity_unit: Mapped[str] = mapped_column(String(50), default="Quintals", server_default="Quintals", nullable=False)
    expected_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    harvest_date: Mapped[Optional[datetime.date]] = mapped_column(Date, nullable=True)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    consent_status: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="false",
        nullable=False,
        doc="Explicit consent to share contact number with buyer"
    )
    enquiry_status: Mapped[str] = mapped_column(
        String(50),
        default="submitted",
        server_default="submitted",
        nullable=False,
        index=True,
        doc="'submitted', 'received', 'viewed', 'responded', 'accepted', 'declined', 'closed', 'withdrawn'"
    )

    # Relationships
    buyer: Mapped["Buyer"] = relationship("Buyer", back_populates="enquiries")
    crop: Mapped["Crop"] = relationship("Crop", back_populates="farmer_enquiries")
    responses: Mapped[List["BuyerEnquiryResponse"]] = relationship(
        "BuyerEnquiryResponse", back_populates="enquiry", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_farmer_enquiry_quantity_positive"),
    )

    def __repr__(self) -> str:
        return f"<FarmerEnquiry(id={self.id}, farmer='{self.farmer_name}', buyer_id={self.buyer_id}, status='{self.enquiry_status}')>"


class BuyerEnquiryResponse(Base):
    """
    Buyer response and indicative purchase offer for a farmer enquiry.
    Labeled as an indicative offer unless formal contract execution is performed.
    """
    __tablename__ = "buyer_enquiry_responses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    enquiry_id: Mapped[int] = mapped_column(Integer, ForeignKey("farmer_enquiries.id", ondelete="CASCADE"), nullable=False, index=True)
    buyer_id: Mapped[int] = mapped_column(Integer, ForeignKey("buyers.id", ondelete="CASCADE"), nullable=False, index=True)

    response_message: Mapped[str] = mapped_column(Text, nullable=False)
    offered_price: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2),
        nullable=True,
        doc="Indicative purchase price offer"
    )
    price_unit: Mapped[str] = mapped_column(String(50), default="₹/Quintal", server_default="₹/Quintal", nullable=False)
    quantity_available: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(10, 2),
        nullable=True,
        doc="Capacity lot buyer is able to procure"
    )
    response_status: Mapped[str] = mapped_column(
        String(50),
        default="responded",
        server_default="responded",
        nullable=False,
        doc="'responded', 'accepted', 'declined', 'closed'"
    )

    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    enquiry: Mapped["FarmerEnquiry"] = relationship("FarmerEnquiry", back_populates="responses")
    buyer: Mapped["Buyer"] = relationship("Buyer")

    def __repr__(self) -> str:
        return f"<BuyerEnquiryResponse(id={self.id}, enquiry_id={self.enquiry_id}, buyer_id={self.buyer_id}, status='{self.response_status}')>"
