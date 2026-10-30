"""Add price provenance, grade, lineage, and independent integrity check constraints

Revision ID: 0004_price_provenance_integrity
Revises: 0003_market_district_coverage
Create Date: 2026-10-30 21:50:00.000000

1. Upgrades the market_prices table with field-level provenance, commercial grading,
   arrival volumes, and self-referencing correction lineage:
   - grade (VARCHAR(50), nullable: commercial quality grading)
   - currency (VARCHAR(10), default 'INR')
   - arrival_volume (NUMERIC(12, 2), nullable)
   - arrival_unit (VARCHAR(30), default 'Tonnes')
   - source_url (TEXT, direct source bulletin link)
   - source_retrieved_at (TIMESTAMPTZ, retrieval timestamp)
   - verification_status (VARCHAR(50), default 'pending_verification')
   - anomaly_reason (TEXT, screening rationale if flagged)
   - is_correction (BOOLEAN, default False)
   - replaces_record_id (BIGINT, FK self-reference ondelete SET NULL)
   - superseded_by_id (BIGINT, FK self-reference ondelete SET NULL)

2. Safely removes implicit server_default on variety ('General') to distinguish
   unstated cultivars (NULL) from explicitly verified 'General' cultivars.

3. Enforces 6 independent mathematical price check constraints:
   - modal_price > 0
   - min_price >= 0 (when present)
   - max_price >= 0 (when present)
   - min_price <= modal_price (when present)
   - modal_price <= max_price (when present)
   - min_price <= max_price (when both present)

4. Enforces self-referential lineage check constraints:
   - superseded_by_id != id
   - replaces_record_id != id

5. Creates partial unique index for NULL variety:
   - uq_market_price_null_variety ON (crop_id, market_id, reported_date, source) WHERE variety IS NULL

6. Creates query acceleration index for verified current prices:
   - ix_market_prices_current_verified ON (crop_id, market_id, reported_date DESC)
     WHERE superseded_by_id IS NULL AND verification_status = 'verified'
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0004_price_provenance_integrity"
down_revision: Union[str, None] = "0003_market_district_coverage"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --------------------------------------------------
    # 1. REMOVE IMPLICIT 'General' VARIETY DEFAULT
    # --------------------------------------------------
    # Safely drops server_default so unstated varieties become NULL rather than coerced 'General'
    op.alter_column("market_prices", "variety", server_default=None)

    # --------------------------------------------------
    # 2. ADD PROVENANCE, GRADING, AND LINEAGE COLUMNS
    # --------------------------------------------------
    op.add_column("market_prices", sa.Column("grade", sa.String(length=50), nullable=True))
    op.add_column("market_prices", sa.Column("currency", sa.String(length=10), nullable=False, server_default="INR"))
    op.add_column("market_prices", sa.Column("arrival_volume", sa.Numeric(precision=12, scale=2), nullable=True))
    op.add_column("market_prices", sa.Column("arrival_unit", sa.String(length=30), nullable=False, server_default="Tonnes"))
    op.add_column("market_prices", sa.Column("source_url", sa.Text(), nullable=True))
    op.add_column("market_prices", sa.Column("source_retrieved_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("market_prices", sa.Column("verification_status", sa.String(length=50), nullable=False, server_default="pending_verification"))
    op.add_column("market_prices", sa.Column("anomaly_reason", sa.Text(), nullable=True))
    op.add_column("market_prices", sa.Column("is_correction", sa.Boolean(), nullable=False, server_default=sa.text("false")))
    op.add_column("market_prices", sa.Column("replaces_record_id", sa.BigInteger(), nullable=True))
    op.add_column("market_prices", sa.Column("superseded_by_id", sa.BigInteger(), nullable=True))

    # --------------------------------------------------
    # 3. ADD SELF-REFERENTIAL FOREIGN KEYS FOR LINEAGE
    # --------------------------------------------------
    op.create_foreign_key(
        "fk_market_prices_replaces_record",
        "market_prices", "market_prices",
        ["replaces_record_id"], ["id"],
        ondelete="SET NULL"
    )
    op.create_foreign_key(
        "fk_market_prices_superseded_by",
        "market_prices", "market_prices",
        ["superseded_by_id"], ["id"],
        ondelete="SET NULL"
    )

    # --------------------------------------------------
    # 4. ADD INDEPENDENT MATHEMATICAL PRICE CONSTRAINTS
    # --------------------------------------------------
    op.create_check_constraint(
        "ck_market_price_modal_positive",
        "market_prices",
        "modal_price > 0"
    )
    op.create_check_constraint(
        "ck_market_price_min_non_negative",
        "market_prices",
        "min_price IS NULL OR min_price >= 0"
    )
    op.create_check_constraint(
        "ck_market_price_max_non_negative",
        "market_prices",
        "max_price IS NULL OR max_price >= 0"
    )
    op.create_check_constraint(
        "ck_market_price_min_lte_modal",
        "market_prices",
        "min_price IS NULL OR min_price <= modal_price"
    )
    op.create_check_constraint(
        "ck_market_price_modal_lte_max",
        "market_prices",
        "max_price IS NULL OR modal_price <= max_price"
    )
    op.create_check_constraint(
        "ck_market_price_min_lte_max",
        "market_prices",
        "(min_price IS NULL OR max_price IS NULL) OR min_price <= max_price"
    )

    # --------------------------------------------------
    # 5. ADD LINEAGE CYCLE SAFEGUARD CONSTRAINTS
    # --------------------------------------------------
    op.create_check_constraint(
        "ck_market_price_no_self_supersede",
        "market_prices",
        "superseded_by_id IS NULL OR superseded_by_id != id"
    )
    op.create_check_constraint(
        "ck_market_price_no_self_replace",
        "market_prices",
        "replaces_record_id IS NULL OR replaces_record_id != id"
    )

    # --------------------------------------------------
    # 6. ADD ACCELERATION AND UNIQUE INDEXES
    # --------------------------------------------------
    op.create_index(
        "ix_market_prices_verification_status",
        "market_prices",
        ["verification_status"]
    )
    op.create_index(
        "ix_market_prices_replaces_record_id",
        "market_prices",
        ["replaces_record_id"]
    )
    # Partial unique index for NULL variety to enforce daily idempotency when variety is unstated
    op.create_index(
        "uq_market_price_null_variety",
        "market_prices",
        ["crop_id", "market_id", "reported_date", "source"],
        unique=True,
        postgresql_where=sa.text("variety IS NULL")
    )
    # Query index for verified current prices
    op.create_index(
        "ix_market_prices_current_verified",
        "market_prices",
        ["crop_id", "market_id", sa.text("reported_date DESC")],
        postgresql_where=sa.text("superseded_by_id IS NULL AND verification_status = 'verified'")
    )


def downgrade() -> None:
    # --------------------------------------------------
    # 1. DROP INDEXES
    # --------------------------------------------------
    op.drop_index(
        "ix_market_prices_current_verified",
        table_name="market_prices",
        postgresql_where=sa.text("superseded_by_id IS NULL AND verification_status = 'verified'")
    )
    op.drop_index(
        "uq_market_price_null_variety",
        table_name="market_prices",
        postgresql_where=sa.text("variety IS NULL")
    )
    op.drop_index("ix_market_prices_replaces_record_id", table_name="market_prices")
    op.drop_index("ix_market_prices_verification_status", table_name="market_prices")

    # --------------------------------------------------
    # 2. DROP CHECK CONSTRAINTS
    # --------------------------------------------------
    op.drop_constraint("ck_market_price_no_self_replace", "market_prices", type_="check")
    op.drop_constraint("ck_market_price_no_self_supersede", "market_prices", type_="check")
    op.drop_constraint("ck_market_price_min_lte_max", "market_prices", type_="check")
    op.drop_constraint("ck_market_price_modal_lte_max", "market_prices", type_="check")
    op.drop_constraint("ck_market_price_min_lte_modal", "market_prices", type_="check")
    op.drop_constraint("ck_market_price_max_non_negative", "market_prices", type_="check")
    op.drop_constraint("ck_market_price_min_non_negative", "market_prices", type_="check")
    op.drop_constraint("ck_market_price_modal_positive", "market_prices", type_="check")

    # --------------------------------------------------
    # 3. DROP FOREIGN KEYS
    # --------------------------------------------------
    op.drop_constraint("fk_market_prices_superseded_by", "market_prices", type_="foreignkey")
    op.drop_constraint("fk_market_prices_replaces_record", "market_prices", type_="foreignkey")

    # --------------------------------------------------
    # 4. DROP NEW COLUMNS
    # --------------------------------------------------
    op.drop_column("market_prices", "superseded_by_id")
    op.drop_column("market_prices", "replaces_record_id")
    op.drop_column("market_prices", "is_correction")
    op.drop_column("market_prices", "anomaly_reason")
    op.drop_column("market_prices", "verification_status")
    op.drop_column("market_prices", "source_retrieved_at")
    op.drop_column("market_prices", "source_url")
    op.drop_column("market_prices", "arrival_unit")
    op.drop_column("market_prices", "arrival_volume")
    op.drop_column("market_prices", "currency")
    op.drop_column("market_prices", "grade")

    # --------------------------------------------------
    # 5. RESTORE IMPLICIT 'General' VARIETY DEFAULT
    # --------------------------------------------------
    op.alter_column("market_prices", "variety", server_default="General")

