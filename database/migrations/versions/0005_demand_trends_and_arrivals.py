"""Add market arrivals entity and demand signal intelligence fields

Revision ID: 0005_demand_trends_and_arrivals
Revises: 0004_price_provenance_integrity
Create Date: 2026-10-31 02:15:00.000000

1. Creates the market_arrivals table:
   - crop_id (INTEGER, FK to crops.id)
   - crop_name (VARCHAR(100), verbatim reported crop title)
   - variety (VARCHAR(100), nullable cultivar)
   - market_id (INTEGER, FK to markets.id)
   - market_name (VARCHAR(150), verbatim reported market title)
   - district (VARCHAR(100), normalized district)
   - reported_date (DATE, arrival trade date)
   - arrival_quantity (NUMERIC(12, 2), reported physical arrival)
   - arrival_unit (VARCHAR(30), default 'Tonnes')
   - source (VARCHAR(100), statutory reporting agency)
   - source_url (TEXT, direct source citation)
   - raw_reference_id (VARCHAR(150), upstream row/batch identifier)
   - source_retrieved_at (TIMESTAMPTZ, retrieval timestamp)
   - verification_status (VARCHAR(50), default 'pending_verification')
   - data_quality_status (VARCHAR(50), default 'clean')
   - notes (TEXT, screening rationale/caveats)
   - ingestion_timestamp (TIMESTAMPTZ, default now())

2. Enforces integrity constraints on market_arrivals:
   - Check constraint: arrival_quantity >= 0
   - Unique constraint: (crop_id, market_id, variety, reported_date, source)
   - Partial unique index: uq_market_arrival_null_variety WHERE variety IS NULL
   - Partial verified query index: ix_market_arrivals_verified WHERE verification_status = 'verified'

3. Enhances demand_trends with transparent signal intelligence:
   - arrival_change_percentage (NUMERIC(6, 2), nullable)
   - demand_signal (VARCHAR(50), nullable)
   - data_sufficiency_status (VARCHAR(50), default 'insufficient_data')
   - confidence_level (VARCHAR(20), default 'low')
   - sample_size (INTEGER, default 0)
   - source_record_ids (TEXT, nullable audit lineage)
   - inferred_signal_rationale (TEXT, nullable transparent reasoning)
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0005_demand_trends_and_arrivals"
down_revision: Union[str, None] = "0004_price_provenance_integrity"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create market_arrivals table
    op.create_table(
        "market_arrivals",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("crop_id", sa.Integer(), nullable=False),
        sa.Column("crop_name", sa.String(length=100), nullable=False),
        sa.Column("variety", sa.String(length=100), nullable=True),
        sa.Column("market_id", sa.Integer(), nullable=False),
        sa.Column("market_name", sa.String(length=150), nullable=False),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("reported_date", sa.Date(), nullable=False),
        sa.Column("arrival_quantity", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("arrival_unit", sa.String(length=30), server_default="Tonnes", nullable=False),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("raw_reference_id", sa.String(length=150), nullable=True),
        sa.Column("source_retrieved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verification_status", sa.String(length=50), server_default="pending_verification", nullable=False),
        sa.Column("data_quality_status", sa.String(length=50), server_default="clean", nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("ingestion_timestamp", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("arrival_quantity >= 0", name="ck_market_arrival_non_negative"),
        sa.ForeignKeyConstraint(["crop_id"], ["crops.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["market_id"], ["markets.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("crop_id", "market_id", "variety", "reported_date", "source", name="uq_market_arrival_daily_source"),
    )

    # 2. Market arrivals indexes
    op.create_index("ix_market_arrivals_crop_id", "market_arrivals", ["crop_id"])
    op.create_index("ix_market_arrivals_market_id", "market_arrivals", ["market_id"])
    op.create_index("ix_market_arrivals_district", "market_arrivals", ["district"])
    op.create_index("ix_market_arrivals_reported_date", "market_arrivals", ["reported_date"])
    op.create_index("ix_market_arrivals_source", "market_arrivals", ["source"])
    op.create_index("ix_market_arrivals_verification_status", "market_arrivals", ["verification_status"])
    op.create_index("ix_market_arrivals_data_quality_status", "market_arrivals", ["data_quality_status"])
    op.create_index("ix_market_arrivals_lookup", "market_arrivals", ["crop_id", "district", "reported_date"])
    op.create_index("ix_market_arrivals_date_crop", "market_arrivals", ["reported_date", "crop_id"])

    # Partial indexes
    op.create_index(
        "uq_market_arrival_null_variety",
        "market_arrivals",
        ["crop_id", "market_id", "reported_date", "source"],
        unique=True,
        postgresql_where=sa.text("variety IS NULL"),
        sqlite_where=sa.text("variety IS NULL"),
    )
    op.create_index(
        "ix_market_arrivals_verified",
        "market_arrivals",
        ["crop_id", "market_id", "reported_date"],
        postgresql_where=sa.text("verification_status = 'verified'"),
        sqlite_where=sa.text("verification_status = 'verified'"),
    )

    # 3. Add demand signal intelligence fields to demand_trends
    op.add_column("demand_trends", sa.Column("arrival_change_percentage", sa.Numeric(precision=6, scale=2), nullable=True))
    op.add_column("demand_trends", sa.Column("demand_signal", sa.String(length=50), nullable=True))
    op.add_column("demand_trends", sa.Column("data_sufficiency_status", sa.String(length=50), server_default="insufficient_data", nullable=False))
    op.add_column("demand_trends", sa.Column("confidence_level", sa.String(length=20), server_default="low", nullable=False))
    op.add_column("demand_trends", sa.Column("sample_size", sa.Integer(), server_default=sa.text("0"), nullable=False))
    op.add_column("demand_trends", sa.Column("source_record_ids", sa.Text(), nullable=True))
    op.add_column("demand_trends", sa.Column("inferred_signal_rationale", sa.Text(), nullable=True))


def downgrade() -> None:
    # Remove columns from demand_trends
    op.drop_column("demand_trends", "inferred_signal_rationale")
    op.drop_column("demand_trends", "source_record_ids")
    op.drop_column("demand_trends", "sample_size")
    op.drop_column("demand_trends", "confidence_level")
    op.drop_column("demand_trends", "data_sufficiency_status")
    op.drop_column("demand_trends", "demand_signal")
    op.drop_column("demand_trends", "arrival_change_percentage")

    # Drop market_arrivals table and its indexes
    op.drop_index("ix_market_arrivals_verified", table_name="market_arrivals")
    op.drop_index("uq_market_arrival_null_variety", table_name="market_arrivals")
    op.drop_index("ix_market_arrivals_date_crop", table_name="market_arrivals")
    op.drop_index("ix_market_arrivals_lookup", table_name="market_arrivals")
    op.drop_index("ix_market_arrivals_data_quality_status", table_name="market_arrivals")
    op.drop_index("ix_market_arrivals_verification_status", table_name="market_arrivals")
    op.drop_index("ix_market_arrivals_source", table_name="market_arrivals")
    op.drop_index("ix_market_arrivals_reported_date", table_name="market_arrivals")
    op.drop_index("ix_market_arrivals_district", table_name="market_arrivals")
    op.drop_index("ix_market_arrivals_market_id", table_name="market_arrivals")
    op.drop_index("ix_market_arrivals_crop_id", table_name="market_arrivals")
    op.drop_table("market_arrivals")

