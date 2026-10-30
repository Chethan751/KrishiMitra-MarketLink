"""
KrishiMitra MarketLink — Upstream Arrival Record Parser & Validation Pipeline (Phase 7.2)

Parses raw data.gov.in / AGMARKNET / ReMS arrival records against:
  - Canonical commodity resolution (36 crops)
  - Canonical market resolution (43 markets)
  - Normalized Karnataka districts (31 canonical districts)
  - Date format parsing (DD/MM/YYYY, YYYY-MM-DD, DD-MM-YYYY)
  - Non-negative arrival quantity constraint
  - Unit normalization and compatible conversion (Tonnes, Quintals)
"""

import datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Optional, Tuple
from pydantic import BaseModel, Field

from backend.app.ingestion.exception_handler import IngestionExceptionHandler
from backend.app.ingestion.mappings import (
    normalize_district,
    normalize_variety,
    resolve_commodity,
    resolve_market,
)
from backend.app.ingestion.parser import (
    IngestionExceptionRecord,
    parse_price_decimal,
    parse_reported_date,
)


class ParsedArrivalRecord(BaseModel):
    """Normalized, validated arrival observation ready for ingestion or review staging."""
    crop_code: str = Field(..., description="Canonical crop slug identifier")
    crop_name: str = Field(..., description="Verbatim reported crop title")
    market_code: str = Field(..., description="Canonical market slug identifier")
    market_name: str = Field(..., description="Verbatim reported APMC market name")
    district: str = Field(..., description="Normalized Karnataka district name")
    variety: Optional[str] = Field(None, description="Normalized cultivar or None if unstated")
    reported_date: datetime.date = Field(..., description="Date of market arrival session")
    arrival_quantity: Decimal = Field(..., ge=0, description="Recorded commodity arrival volume")
    arrival_unit: str = Field(default="Tonnes", description="Arrival measurement unit")
    source: str = Field(default="data.gov.in (AGMARKNET)", description="Statutory reporting agency")
    source_url: Optional[str] = Field(None, description="Resource URL or API endpoint")
    raw_reference_id: Optional[str] = Field(None, description="Upstream line or batch ID")
    data_quality_status: str = Field(default="clean", description="Data quality classification")
    notes: Optional[str] = Field(None, description="Screening rationale or caveats")


def normalize_arrival_unit(raw_unit: Any) -> Tuple[str, Decimal]:
    """
    Standardizes arrival units into canonical 'Tonnes' along with the multiplier factor.
    Returns (canonical_unit, conversion_multiplier_to_tonnes).
    Supported:
      - Tonnes / T / MT / Metric Tonnes -> ('Tonnes', Decimal("1.0"))
      - Quintals / Qtl / Q / Quintal -> ('Tonnes', Decimal("0.1")) [1 Quintal = 0.1 Tonne]
      - Bags / Box / Crate -> Incompatible without commodity-specific bag weight
    """
    if not raw_unit:
        return "Tonnes", Decimal("1.0")

    u = str(raw_unit).strip().lower()
    if u in {"tonnes", "tonne", "ton", "tons", "mt", "metric tonnes", "metric tonne", "t"}:
        return "Tonnes", Decimal("1.0")
    if u in {"quintals", "quintal", "qtl", "qtls", "q"}:
        return "Tonnes", Decimal("0.1")
    if u in {"kg", "kgs", "kilogram", "kilograms"}:
        return "Tonnes", Decimal("0.001")

    raise ValueError(f"Incompatible or unsupported arrival volume unit: '{raw_unit}'. Standard unit is Tonnes or Quintals.")


def parse_upstream_arrival_record(
    raw: Dict[str, Any],
    source_agency: str = "data.gov.in (AGMARKNET)",
    source_url: Optional[str] = None,
) -> Tuple[Optional[ParsedArrivalRecord], Optional[IngestionExceptionRecord]]:
    """
    Parses a single upstream arrival record dictionary.
    Returns (ParsedArrivalRecord, None) on success, or (None, IngestionExceptionRecord) on rejection.
    Never raises unhandled exceptions.
    """
    # 1. Commodity resolution
    raw_commodity = raw.get("commodity") or raw.get("Commodity") or raw.get("crop_code") or raw.get("crop_name")
    crop_code, commodity_err = resolve_commodity(raw_commodity)
    if commodity_err or not crop_code:
        err_code = "AMBIGUOUS_COMMODITY" if commodity_err and "AMBIGUOUS_COMMODITY" in commodity_err else "UNMAPPED_COMMODITY"
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code=err_code,
            rejection_reason=commodity_err or "Unknown commodity",
        )

    # 2. Market resolution
    raw_market = raw.get("market") or raw.get("Market") or raw.get("market_code") or raw.get("market_name")
    market_code, market_err = resolve_market(raw_market)
    if market_err or not market_code:
        err_code = "AMBIGUOUS_MARKET" if market_err and "AMBIGUOUS_MARKET" in market_err else "UNMAPPED_MARKET"
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code=err_code,
            rejection_reason=market_err or "Unknown market yard",
        )

    # 3. District normalization
    raw_district = raw.get("district") or raw.get("District")
    canonical_district, district_err = normalize_district(raw_district)
    if district_err or not canonical_district:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="UNRESOLVED_DISTRICT",
            rejection_reason=district_err or "Unknown district",
        )

    # 4. Date parsing
    raw_date = raw.get("arrival_date") or raw.get("Arrival_Date") or raw.get("reported_date") or raw.get("date")
    try:
        reported_date = parse_reported_date(raw_date)
    except Exception as exc:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_DATE",
            rejection_reason=str(exc),
        )

    # 5. Arrival quantity parsing
    raw_qty = (
        raw.get("arrival_quantity")
        or raw.get("Arrival_Quantity")
        or raw.get("arrivals")
        or raw.get("Arrivals")
        or raw.get("arrival_volume")
        or raw.get("quantity")
    )
    if raw_qty is None or str(raw_qty).strip() == "":
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="MISSING_ARRIVAL_QUANTITY",
            rejection_reason="arrival_quantity is mandatory and cannot be null or empty",
        )

    try:
        raw_num = parse_price_decimal(raw_qty)
        if raw_num is None:
            return None, IngestionExceptionRecord(
                raw_record=raw,
                error_code="MISSING_ARRIVAL_QUANTITY",
                rejection_reason="arrival_quantity evaluates to null",
            )
    except ValueError as exc:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_NUMERIC_ARRIVAL",
            rejection_reason=str(exc),
        )

    if raw_num < 0:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_ARRIVAL_CONSTRAINT",
            rejection_reason=f"arrival_quantity ({raw_num}) cannot be negative",
        )

    # 6. Unit normalization
    raw_unit = raw.get("arrival_unit") or raw.get("Arrival_Unit") or raw.get("unit") or raw.get("Unit")
    try:
        canonical_unit, multiplier = normalize_arrival_unit(raw_unit)
    except ValueError as exc:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INCOMPATIBLE_UNIT",
            rejection_reason=str(exc),
        )

    # Normalize to canonical Tonnes
    normalized_quantity = (raw_num * multiplier).quantize(Decimal("0.01"))

    # 7. Variety
    raw_variety = raw.get("variety") or raw.get("Variety")
    variety = normalize_variety(raw_variety)

    raw_ref = str(raw.get("id") or raw.get("raw_reference_id") or "").strip() or None

    # Provenance tracking: preserve original reported unit & volume if converted
    raw_notes = str(raw.get("notes") or "").strip() or None
    conversion_note = None
    if multiplier != Decimal("1.0"):
        conversion_note = f"Reported as {raw_num} {raw_unit}. Standardized to {normalized_quantity} Tonnes (conversion factor: {multiplier})."

    final_notes = f"{conversion_note} {raw_notes}" if (conversion_note and raw_notes) else (conversion_note or raw_notes)

    parsed_record = ParsedArrivalRecord(
        crop_code=crop_code,
        crop_name=str(raw_commodity).strip(),
        market_code=market_code,
        market_name=str(raw_market).strip(),
        district=canonical_district,
        variety=variety,
        reported_date=reported_date,
        arrival_quantity=normalized_quantity,
        arrival_unit=canonical_unit,
        source=source_agency,
        source_url=source_url or str(raw.get("source_url") or "").strip() or None,
        raw_reference_id=raw_ref,
        data_quality_status="clean",
        notes=final_notes,
    )
    return parsed_record, None

