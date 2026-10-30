"""Add Buyer Discovery, Verification, Market Coverage, Enquiries and Audit Logs

Revision ID: 0006_buyer_discovery_enquiries
Revises: 0005_demand_trends_and_arrivals
Create Date: 2026-10-31 03:45:00.000000

1. Enhances the buyers table:
   - buyer_code (VARCHAR(50), unique identifier)
   - buyer_type (VARCHAR(100), canonical classification)
   - description (TEXT, business background/facilities)
   - registration_number (VARCHAR(100), statutory GSTIN/APMC/FSSAI/CIN)
   - village (VARCHAR(100), locality)
   - public_phone (VARCHAR(20), authorized public telephone)
   - public_email (VARCHAR(150), authorized public email)
   - website (VARCHAR(255), public web address)
   - verification_status (VARCHAR(50), default 'pending_verification')
   - verification_notes (TEXT, review audit notes)
   - verified_at (TIMESTAMPTZ, verification timestamp)
   - last_verified_at (TIMESTAMPTZ, license re-verification timestamp)

2. Creates buyer_crops table (crop specifications, capacity, quality grades):
   - Check constraints: minimum_quantity >= 0, maximum_quantity >= 0
   - Unique constraint: (buyer_id, crop_id, variety)

3. Creates buyer_verification_documents table (KYC/Statutory evidence):
   - Storage of statutory evidence with reviewer tracking and rejection reasons

4. Creates buyer_market_coverage table:
   - Maps buyers to supported APMC mandis and procurement districts
   - Unique constraint: (buyer_id, market_id)

5. Creates farmer_enquiries table:
   - Structured farmer-to-buyer negotiation with explicit contact privacy consent
   - Check constraint: quantity > 0

6. Creates buyer_enquiry_responses table:
   - Buyer responses, indicative pricing, and capacity validation

7. Creates buyer_audit_logs table:
   - Immutable audit trail of registration, status transitions, and administrative reviews
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0006_buyer_discovery_enquiries"
down_revision: Union[str, None] = "0005_demand_trends_and_arrivals"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Enhance buyers table with Phase 8 discovery and verification columns
    op.add_column("buyers", sa.Column("buyer_code", sa.String(length=50), nullable=True))
    op.add_column("buyers", sa.Column("buyer_type", sa.String(length=100), nullable=True))
    op.add_column("buyers", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("buyers", sa.Column("registration_number", sa.String(length=100), nullable=True))
    op.add_column("buyers", sa.Column("village", sa.String(length=100), nullable=True))
    op.add_column("buyers", sa.Column("public_phone", sa.String(length=20), nullable=True))
    op.add_column("buyers", sa.Column("public_email", sa.String(length=150), nullable=True))
    op.add_column("buyers", sa.Column("website", sa.String(length=255), nullable=True))
    op.add_column("buyers", sa.Column("verification_status", sa.String(length=50), server_default="pending_verification", nullable=False))
    op.add_column("buyers", sa.Column("verification_notes", sa.Text(), nullable=True))
    op.add_column("buyers", sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("buyers", sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True))

    op.create_index("ix_buyers_buyer_code", "buyers", ["buyer_code"], unique=True)
    op.create_index("ix_buyers_buyer_type", "buyers", ["buyer_type"])
    op.create_index("ix_buyers_registration_number", "buyers", ["registration_number"])
    op.create_index("ix_buyers_verification_status", "buyers", ["verification_status"])
    op.create_index("ix_buyers_discovery_lookup", "buyers", ["verification_status", "district", "is_active"])

    # 2. Create buyer_crops table
    op.create_table(
        "buyer_crops",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column("crop_id", sa.Integer(), nullable=False),
        sa.Column("variety", sa.String(length=100), nullable=True),
        sa.Column("minimum_quantity", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("maximum_quantity", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("quantity_unit", sa.String(length=50), server_default="Quintals", nullable=False),
        sa.Column("quality_requirements", sa.Text(), nullable=True),
        sa.Column("purchase_preferences", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("minimum_quantity >= 0", name="ck_buyer_crops_min_qty_non_negative"),
        sa.CheckConstraint("maximum_quantity >= 0", name="ck_buyer_crops_max_qty_non_negative"),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["crop_id"], ["crops.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("buyer_id", "crop_id", "variety", name="uq_buyer_crop_variety"),
    )
    op.create_index("ix_buyer_crops_buyer_id", "buyer_crops", ["buyer_id"])
    op.create_index("ix_buyer_crops_crop_id", "buyer_crops", ["crop_id"])
    op.create_index("ix_buyer_crops_lookup", "buyer_crops", ["crop_id", "buyer_id", "is_active"])

    # 3. Create buyer_verification_documents table
    op.create_table(
        "buyer_verification_documents",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column("document_type", sa.String(length=50), nullable=False),
        sa.Column("document_reference", sa.String(length=150), nullable=True),
        sa.Column("storage_reference", sa.Text(), nullable=True),
        sa.Column("review_status", sa.String(length=50), server_default="pending_review", nullable=False),
        sa.Column("reviewed_by", sa.String(length=150), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejection_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_buyer_verification_docs_buyer_id", "buyer_verification_documents", ["buyer_id"])
    op.create_index("ix_buyer_verification_docs_status", "buyer_verification_documents", ["review_status"])

    # 4. Create buyer_market_coverage table
    op.create_table(
        "buyer_market_coverage",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column("market_id", sa.Integer(), nullable=False),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("coverage_type", sa.String(length=50), server_default="primary_yard", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["market_id"], ["markets.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("buyer_id", "market_id", name="uq_buyer_market_coverage"),
    )
    op.create_index("ix_buyer_market_coverage_buyer_id", "buyer_market_coverage", ["buyer_id"])
    op.create_index("ix_buyer_market_coverage_market_id", "buyer_market_coverage", ["market_id"])
    op.create_index("ix_buyer_market_coverage_district", "buyer_market_coverage", ["district"])

    # 5. Create farmer_enquiries table
    op.create_table(
        "farmer_enquiries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("farmer_reference", sa.String(length=100), nullable=False),
        sa.Column("farmer_name", sa.String(length=150), nullable=False),
        sa.Column("farmer_phone", sa.String(length=20), nullable=True),
        sa.Column("farmer_location", sa.String(length=150), nullable=True),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column("crop_id", sa.Integer(), nullable=False),
        sa.Column("variety", sa.String(length=100), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("quantity_unit", sa.String(length=50), server_default="Quintals", nullable=False),
        sa.Column("expected_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("harvest_date", sa.Date(), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("consent_status", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("enquiry_status", sa.String(length=50), server_default="submitted", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_farmer_enquiry_quantity_positive"),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["crop_id"], ["crops.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_farmer_enquiries_buyer_id", "farmer_enquiries", ["buyer_id"])
    op.create_index("ix_farmer_enquiries_crop_id", "farmer_enquiries", ["crop_id"])
    op.create_index("ix_farmer_enquiries_farmer_ref", "farmer_enquiries", ["farmer_reference"])
    op.create_index("ix_farmer_enquiries_status", "farmer_enquiries", ["enquiry_status"])

    # 6. Create buyer_enquiry_responses table
    op.create_table(
        "buyer_enquiry_responses",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("enquiry_id", sa.Integer(), nullable=False),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column("response_message", sa.Text(), nullable=False),
        sa.Column("offered_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("price_unit", sa.String(length=50), server_default="₹/Quintal", nullable=False),
        sa.Column("quantity_available", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("response_status", sa.String(length=50), server_default="responded", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["enquiry_id"], ["farmer_enquiries.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_buyer_responses_enquiry_id", "buyer_enquiry_responses", ["enquiry_id"])
    op.create_index("ix_buyer_responses_buyer_id", "buyer_enquiry_responses", ["buyer_id"])

    # 7. Create buyer_audit_logs table
    op.create_table(
        "buyer_audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("previous_status", sa.String(length=50), nullable=True),
        sa.Column("new_status", sa.String(length=50), nullable=True),
        sa.Column("performed_by", sa.String(length=150), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_buyer_audit_logs_buyer_id", "buyer_audit_logs", ["buyer_id"])
    op.create_index("ix_buyer_audit_logs_action", "buyer_audit_logs", ["action"])


def downgrade() -> None:
    # Drop tables in reverse creation order
    op.drop_table("buyer_audit_logs")
    op.drop_table("buyer_enquiry_responses")
    op.drop_table("farmer_enquiries")
    op.drop_table("buyer_market_coverage")
    op.drop_table("buyer_verification_documents")
    op.drop_table("buyer_crops")

    # Drop indexes and added columns from buyers
    op.drop_index("ix_buyers_discovery_lookup", table_name="buyers")
    op.drop_index("ix_buyers_verification_status", table_name="buyers")
    op.drop_index("ix_buyers_registration_number", table_name="buyers")
    op.drop_index("ix_buyers_buyer_type", table_name="buyers")
    op.drop_index("ix_buyers_buyer_code", table_name="buyers")

    op.drop_column("buyers", "last_verified_at")
    op.drop_column("buyers", "verified_at")
    op.drop_column("buyers", "verification_notes")
    op.drop_column("buyers", "verification_status")
    op.drop_column("buyers", "website")
    op.drop_column("buyers", "public_email")
    op.drop_column("buyers", "public_phone")
    op.drop_column("buyers", "village")
    op.drop_column("buyers", "registration_number")
    op.drop_column("buyers", "description")
    op.drop_column("buyers", "buyer_type")
    op.drop_column("buyers", "buyer_code")
