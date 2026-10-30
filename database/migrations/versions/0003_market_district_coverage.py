"""Add market provenance, classification, contact, and district coverage table

Revision ID: 0003_market_district_coverage
Revises: 0002_add_crop_provenance_fields
Create Date: 2026-10-30 20:30:00.000000

1. Adds field-level provenance, distinct source retrieval timestamps, physical yard
   classification, and independent verification statuses to the markets table:
   - market_type (nullable, default None: 'principal_market_yard', 'sub_market_yard', 'other')
   - address (verified physical yard address)
   - phone (verified official office phone)
   - source (originating agency / directory)
   - source_url (official source reference link)
   - source_market_id (upstream stable identifier e.g. ReMS/AGMARKNET code)
   - source_retrieved_at (timestamp when source data was collected)
   - verification_status ('verified', 'partially_verified', 'pending_verification')
   - last_verified_at (timestamp of authoritative verification)
   - location_verification_status ('verified', 'approximate', 'unverified')
   - contact_verification_status ('verified', 'unverified')

2. Creates the district_market_coverage table to track Karnataka district-level research coverage
   independently of individual market records with an enforced unique constraint on district.
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0003_market_district_coverage"
down_revision: Union[str, None] = "0002_add_crop_provenance_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --------------------------------------------------
    # 1. EXTEND MARKETS TABLE
    # --------------------------------------------------
    # Physical facility classification (strictly decoupled from is_apmc_registered, defaults to NULL)
    op.add_column("markets", sa.Column("market_type", sa.String(length=50), nullable=True))
    op.create_index(op.f("ix_markets_market_type"), "markets", ["market_type"], unique=False)

    # Verified contact & physical address
    op.add_column("markets", sa.Column("address", sa.Text(), nullable=True))
    op.add_column("markets", sa.Column("phone", sa.String(length=50), nullable=True))

    # Provenance and source retrieval metadata
    op.add_column("markets", sa.Column("source", sa.String(length=200), nullable=True))
    op.add_column("markets", sa.Column("source_url", sa.Text(), nullable=True))
    op.add_column("markets", sa.Column("source_market_id", sa.String(length=100), nullable=True))
    op.create_index(op.f("ix_markets_source_market_id"), "markets", ["source_market_id"], unique=False)
    op.add_column("markets", sa.Column("source_retrieved_at", sa.DateTime(timezone=True), nullable=True))

    # Independent multi-level verification tracking
    op.add_column("markets", sa.Column("verification_status", sa.String(length=50), server_default="pending_verification", nullable=False))
    op.create_index(op.f("ix_markets_verification_status"), "markets", ["verification_status"], unique=False)
    op.add_column("markets", sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("markets", sa.Column("location_verification_status", sa.String(length=50), server_default="unverified", nullable=True))
    op.add_column("markets", sa.Column("contact_verification_status", sa.String(length=50), server_default="unverified", nullable=True))

    # --------------------------------------------------
    # 2. CREATE DISTRICT_MARKET_COVERAGE TABLE
    # --------------------------------------------------
    op.create_table(
        "district_market_coverage",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("kannada_name", sa.String(length=100), nullable=True),
        sa.Column("research_status", sa.String(length=50), server_default="not_yet_researched", nullable=False),
        sa.Column("coverage_notes", sa.Text(), nullable=True),
        sa.Column("last_researched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_reference", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("district", name="uq_district_market_coverage_district"),
    )
    # Sole index on research_status for filtering queries (district unique constraint handles its own unique index)
    op.create_index(op.f("ix_district_market_coverage_research_status"), "district_market_coverage", ["research_status"], unique=False)


def downgrade() -> None:
    # 1. Drop district_market_coverage table and indexes
    op.drop_index(op.f("ix_district_market_coverage_research_status"), table_name="district_market_coverage")
    op.drop_table("district_market_coverage")

    # 2. Drop added columns and indexes from markets table
    op.drop_index(op.f("ix_markets_verification_status"), table_name="markets")
    op.drop_index(op.f("ix_markets_source_market_id"), table_name="markets")
    op.drop_index(op.f("ix_markets_market_type"), table_name="markets")
    op.drop_column("markets", "contact_verification_status")
    op.drop_column("markets", "location_verification_status")
    op.drop_column("markets", "last_verified_at")
    op.drop_column("markets", "verification_status")
    op.drop_column("markets", "source_retrieved_at")
    op.drop_column("markets", "source_market_id")
    op.drop_column("markets", "source_url")
    op.drop_column("markets", "source")
    op.drop_column("markets", "phone")
    op.drop_column("markets", "address")
    op.drop_column("markets", "market_type")

