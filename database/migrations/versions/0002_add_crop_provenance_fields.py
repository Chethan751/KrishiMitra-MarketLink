"""Add crop provenance and Kannada verification fields

Revision ID: 0002_add_crop_provenance_fields
Revises: 0001_initial_schema
Create Date: 2026-10-30 18:50:00.000000

Adds provenance and source verification tracking columns to the crops table:
- source (dataset / publication attribution)
- verification_status (kannada_name_verified vs kannada_name_user_approved_pending_source_verification)
- scientific_name (botanical nomenclature, optional)
- source_page (page or section reference)
- kannada_source (statutory / legal source or verification rationale)
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0002_add_crop_provenance_fields"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Safely add nullable columns to preserve existing 36 records and IDs
    op.add_column("crops", sa.Column("source", sa.String(length=200), nullable=True))
    op.add_column("crops", sa.Column("verification_status", sa.String(length=100), nullable=True))
    op.create_index(op.f("ix_crops_verification_status"), "crops", ["verification_status"], unique=False)
    op.add_column("crops", sa.Column("scientific_name", sa.String(length=150), nullable=True))
    op.add_column("crops", sa.Column("source_page", sa.String(length=100), nullable=True))
    op.add_column("crops", sa.Column("kannada_source", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_index(op.f("ix_crops_verification_status"), table_name="crops")
    op.drop_column("crops", "kannada_source")
    op.drop_column("crops", "source_page")
    op.drop_column("crops", "scientific_name")
    op.drop_column("crops", "verification_status")
    op.drop_column("crops", "source")

