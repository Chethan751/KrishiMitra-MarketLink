"""Initial KrishiMitra MarketLink PostgreSQL Schema

Revision ID: 0001_initial_schema
Revises: 
Create Date: 2026-10-30 13:20:00.000000

Normalized PostgreSQL schema for KrishiMitra MarketLink supporting the five official A4 information areas:
1. Market Prices
2. Demand Trends
3. Nearby Buyers
4. Transportation (Hybrid Model: Verified Quotations Priority + Vehicle Distance Benchmark)
5. Produce Quantity and Timing
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Crops Lookup Table
    op.create_table(
        "crops",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("kannada_name", sa.String(length=100), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_crops_code", "crops", ["code"], unique=True)
    op.create_index("ix_crops_name", "crops", ["name"])
    op.create_index("ix_crops_category", "crops", ["category"])

    # 2. Markets / APMC Mandis Table
    op.create_table(
        "markets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("kannada_name", sa.String(length=150), nullable=True),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("taluk", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=False, server_default="Karnataka"),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("is_apmc_registered", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_markets_code", "markets", ["code"], unique=True)
    op.create_index("ix_markets_name", "markets", ["name"])
    op.create_index("ix_markets_district", "markets", ["district"])

    # 3. Area 1: Market Prices Table
    op.create_table(
        "market_prices",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("crop_id", sa.Integer(), nullable=False),
        sa.Column("crop_name", sa.String(length=100), nullable=False),
        sa.Column("variety", sa.String(length=100), nullable=True, server_default="General"),
        sa.Column("market_id", sa.Integer(), nullable=False),
        sa.Column("market_name", sa.String(length=150), nullable=False),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("min_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("max_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("modal_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("unit", sa.String(length=50), nullable=False, server_default="₹/Quintal"),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("raw_reference_id", sa.String(length=150), nullable=True),
        sa.Column("reported_date", sa.Date(), nullable=False),
        sa.Column("ingestion_timestamp", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["crop_id"], ["crops.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["market_id"], ["markets.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("crop_id", "market_id", "variety", "reported_date", "source", name="uq_market_price_daily_source"),
    )
    op.create_index("ix_market_prices_crop_id", "market_prices", ["crop_id"])
    op.create_index("ix_market_prices_market_id", "market_prices", ["market_id"])
    op.create_index("ix_market_prices_district", "market_prices", ["district"])
    op.create_index("ix_market_prices_reported_date", "market_prices", ["reported_date"])
    op.create_index("ix_market_prices_source", "market_prices", ["source"])
    op.create_index("ix_market_prices_lookup", "market_prices", ["crop_id", "district", "reported_date"])
    op.create_index("ix_market_prices_date_crop", "market_prices", ["reported_date", "crop_id"])

    # 4. Area 2: Demand Trends Table
    op.create_table(
        "demand_trends",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("crop_id", sa.Integer(), nullable=False),
        sa.Column("market_id", sa.Integer(), nullable=True),
        sa.Column("district", sa.String(length=100), nullable=True),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("period_type", sa.String(length=30), nullable=False),
        sa.Column("average_modal_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("total_arrival_volume", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("volume_unit", sa.String(length=50), nullable=False, server_default="Quintals"),
        sa.Column("price_change_percentage", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("trend_direction", sa.String(length=20), nullable=True),
        sa.Column("calculation_methodology", sa.Text(), nullable=False),
        sa.Column("source_reference", sa.Text(), nullable=False),
        sa.Column("is_forecast", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("calculated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["crop_id"], ["crops.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["market_id"], ["markets.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_demand_trends_crop_id", "demand_trends", ["crop_id"])
    op.create_index("ix_demand_trends_market_id", "demand_trends", ["market_id"])
    op.create_index("ix_demand_trends_district", "demand_trends", ["district"])
    op.create_index("ix_demand_trends_period_end", "demand_trends", ["period_end"])
    op.create_index("ix_demand_trends_lookup", "demand_trends", ["crop_id", "district", "period_end"])
    op.create_index("ix_demand_trends_period", "demand_trends", ["period_start", "period_end"])

    # 5. Area 3: Buyers Table
    op.create_table(
        "buyers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("business_name", sa.String(length=200), nullable=False),
        sa.Column("business_type", sa.String(length=100), nullable=False),
        sa.Column("state", sa.String(length=100), nullable=False, server_default="Karnataka"),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("taluk", sa.String(length=100), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("verification_badge", sa.String(length=100), nullable=True),
        sa.Column("verification_source", sa.String(length=200), nullable=True),
        sa.Column("verification_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("contact_person", sa.String(length=150), nullable=True),
        sa.Column("contact_phone", sa.String(length=20), nullable=True),
        sa.Column("contact_email", sa.String(length=150), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_buyers_business_name", "buyers", ["business_name"])
    op.create_index("ix_buyers_business_type", "buyers", ["business_type"])
    op.create_index("ix_buyers_district", "buyers", ["district"])
    op.create_index("ix_buyers_is_verified", "buyers", ["is_verified"])

    # 6. Area 3: Buyer Requirements Table
    op.create_table(
        "buyer_requirements",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column("crop_id", sa.Integer(), nullable=False),
        sa.Column("variety", sa.String(length=100), nullable=True),
        sa.Column("quality_grade", sa.String(length=50), nullable=True),
        sa.Column("minimum_quantity", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("maximum_quantity", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("unit", sa.String(length=50), nullable=False, server_default="Quintals"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["crop_id"], ["crops.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_buyer_requirements_buyer_id", "buyer_requirements", ["buyer_id"])
    op.create_index("ix_buyer_requirements_crop_id", "buyer_requirements", ["crop_id"])

    # 7. Area 3: Buyer Offers Table
    op.create_table(
        "buyer_offers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("buyer_id", sa.Integer(), nullable=False),
        sa.Column("crop_id", sa.Integer(), nullable=False),
        sa.Column("variety", sa.String(length=100), nullable=True),
        sa.Column("offered_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("unit", sa.String(length=50), nullable=False, server_default="₹/Quintal"),
        sa.Column("minimum_lot_size", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("payment_terms", sa.String(length=150), nullable=False),
        sa.Column("is_verified_offer", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("valid_from", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("offer_status", sa.String(length=50), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["buyer_id"], ["buyers.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["crop_id"], ["crops.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_buyer_offers_buyer_id", "buyer_offers", ["buyer_id"])
    op.create_index("ix_buyer_offers_crop_id", "buyer_offers", ["crop_id"])
    op.create_index("ix_buyer_offers_is_verified_offer", "buyer_offers", ["is_verified_offer"])
    op.create_index("ix_buyer_offers_valid_until", "buyer_offers", ["valid_until"])

    # 8. Area 4: Transporters Table
    op.create_table(
        "transporters",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("operating_district", sa.String(length=100), nullable=False),
        sa.Column("contact_phone", sa.String(length=20), nullable=True),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("verification_details", sa.String(length=200), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_transporters_name", "transporters", ["name"])
    op.create_index("ix_transporters_operating_district", "transporters", ["operating_district"])
    op.create_index("ix_transporters_is_verified", "transporters", ["is_verified"])

    # 9. Area 4: Vehicles Table
    op.create_table(
        "vehicles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("transporter_id", sa.Integer(), nullable=True),
        sa.Column("vehicle_type", sa.String(length=100), nullable=False),
        sa.Column("capacity_quintals", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("registration_number", sa.String(length=50), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["transporter_id"], ["transporters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_vehicles_transporter_id", "vehicles", ["transporter_id"])
    op.create_index("ix_vehicles_vehicle_type", "vehicles", ["vehicle_type"])

    # 10. Area 4: Transport Rate Cards Table (Benchmark Rates)
    op.create_table(
        "transport_rate_cards",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("vehicle_type", sa.String(length=100), nullable=False),
        sa.Column("base_charge", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("per_km_rate", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("loading_unloading_charge", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("source", sa.String(length=200), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_transport_rate_cards_vehicle_type", "transport_rate_cards", ["vehicle_type"])

    # 11. Area 4: Transporter Quotations Table (Verified Priority Quotes)
    op.create_table(
        "transporter_quotations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("transporter_id", sa.Integer(), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), nullable=True),
        sa.Column("origin_district", sa.String(length=100), nullable=False),
        sa.Column("origin_taluk", sa.String(length=100), nullable=True),
        sa.Column("destination_market_id", sa.Integer(), nullable=False),
        sa.Column("quoted_price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("max_weight_quintals", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("is_verified_quotation", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["destination_market_id"], ["markets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["transporter_id"], ["transporters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["vehicle_id"], ["vehicles.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_transporter_quotations_transporter_id", "transporter_quotations", ["transporter_id"])
    op.create_index("ix_transporter_quotations_destination_market_id", "transporter_quotations", ["destination_market_id"])
    op.create_index("ix_transporter_quotations_origin_district", "transporter_quotations", ["origin_district"])
    op.create_index("ix_transporter_quotations_is_verified_quotation", "transporter_quotations", ["is_verified_quotation"])
    op.create_index("ix_transporter_quotations_valid_until", "transporter_quotations", ["valid_until"])

    # 12. Area 5: Farmer Produce Lots Table (Quantity and Timing)
    op.create_table(
        "farmer_produce_lots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("farmer_identifier", sa.String(length=100), nullable=True),
        sa.Column("crop_id", sa.Integer(), nullable=False),
        sa.Column("variety", sa.String(length=100), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("unit", sa.String(length=50), nullable=False, server_default="Quintals"),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("taluk", sa.String(length=100), nullable=True),
        sa.Column("village", sa.String(length=150), nullable=True),
        sa.Column("expected_harvest_date", sa.Date(), nullable=False),
        sa.Column("intended_selling_date", sa.Date(), nullable=False),
        sa.Column("storage_condition", sa.String(length=50), nullable=False, server_default="in_field"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_farmer_produce_quantity_positive"),
        sa.CheckConstraint("intended_selling_date >= expected_harvest_date", name="ck_farmer_produce_selling_after_harvest"),
        sa.ForeignKeyConstraint(["crop_id"], ["crops.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_farmer_produce_lots_farmer_identifier", "farmer_produce_lots", ["farmer_identifier"])
    op.create_index("ix_farmer_produce_lots_crop_id", "farmer_produce_lots", ["crop_id"])
    op.create_index("ix_farmer_produce_lots_district", "farmer_produce_lots", ["district"])
    op.create_index("ix_farmer_produce_lots_expected_harvest_date", "farmer_produce_lots", ["expected_harvest_date"])
    op.create_index("ix_farmer_produce_lots_intended_selling_date", "farmer_produce_lots", ["intended_selling_date"])

    # 13. Area 4: Transport Cost Calculations Table (Hybrid Approach Audit Log)
    op.create_table(
        "transport_cost_calculations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("farmer_lot_id", sa.Integer(), nullable=True),
        sa.Column("origin_location", sa.String(length=200), nullable=False),
        sa.Column("origin_district", sa.String(length=100), nullable=False),
        sa.Column("destination_market_id", sa.Integer(), nullable=False),
        sa.Column("distance_km", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("weight_quintals", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("vehicle_type", sa.String(length=100), nullable=False),
        sa.Column("calculation_method", sa.String(length=50), nullable=False),
        sa.Column("transporter_quotation_id", sa.Integer(), nullable=True),
        sa.Column("rate_card_id", sa.Integer(), nullable=True),
        sa.Column("base_charge", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("distance_charge", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("handling_charge", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("total_transport_cost", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("charge_breakdown", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(length=200), nullable=False),
        sa.Column("calculated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["destination_market_id"], ["markets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farmer_lot_id"], ["farmer_produce_lots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["rate_card_id"], ["transport_rate_cards.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["transporter_quotation_id"], ["transporter_quotations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_transport_cost_calculations_destination_market_id", "transport_cost_calculations", ["destination_market_id"])
    op.create_index("ix_transport_cost_calculations_farmer_lot_id", "transport_cost_calculations", ["farmer_lot_id"])


def downgrade() -> None:
    # Drop in exact reverse dependency order
    op.drop_table("transport_cost_calculations")
    op.drop_table("farmer_produce_lots")
    op.drop_table("transporter_quotations")
    op.drop_table("transport_rate_cards")
    op.drop_table("vehicles")
    op.drop_table("transporters")
    op.drop_table("buyer_offers")
    op.drop_table("buyer_requirements")
    op.drop_table("buyers")
    op.drop_table("demand_trends")
    op.drop_table("market_prices")
    op.drop_table("markets")
    op.drop_table("crops")

