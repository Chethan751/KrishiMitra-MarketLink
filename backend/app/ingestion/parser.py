"""
KrishiMitra MarketLink — Upstream Record Parser & Validation Pipeline

Parses raw data.gov.in / AGMARKNET JSON and CSV records against:
  - Controlled commodity, market, and district alias dictionaries
  - Date format parsing (DD/MM/YYYY and YYYY-MM-DD)
  - Mathematical price check constraints (ck_market_price_modal_positive, etc.)
  - Commercial variety and grade normalization
"""

import datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, Optional, Tuple
from pydantic import BaseModel, Field

from backend.app.ingestion.mappings import (
    normalize_district,
    normalize_grade,
    normalize_unit,
    normalize_variety,
    resolve_commodity,
    resolve_market,
)


class ParsedPriceRecord(BaseModel):
    """Normalized, validated price observation ready for ingestion or review staging."""
    crop_code: str = Field(..., description="Canonical crop slug identifier")
    crop_name: str = Field(..., description="Verbatim reported crop title")
    market_code: str = Field(..., description="Canonical market slug identifier")
    market_name: str = Field(..., description="Verbatim reported APMC market name")
    district: str = Field(..., description="Normalized Karnataka district name")
    variety: Optional[str] = Field(None, description="Normalized cultivar or None if unstated")
    grade: Optional[str] = Field(None, description="Normalized commercial quality grade")
    reported_date: datetime.date = Field(..., description="Date of market trade session")
    min_price: Optional[Decimal] = Field(None, description="Minimum trade price in ₹ (NULL if unpublished)")
    max_price: Optional[Decimal] = Field(None, description="Maximum trade price in ₹ (NULL if unpublished)")
    modal_price: Decimal = Field(..., gt=0, description="Modal representative trade price in ₹")
    unit: str = Field(default="₹/Quintal", description="Standardized pricing unit")
    currency: str = Field(default="INR", description="ISO 4217 currency code")
    arrival_volume: Optional[Decimal] = Field(None, description="Reported commodity arrival quantity")
    arrival_unit: Optional[str] = Field(default="Tonnes", description="Arrival measurement unit")
    source: str = Field(default="data.gov.in (AGMARKNET)", description="Statutory reporting agency")
    raw_reference_id: Optional[str] = Field(None, description="Upstream line or batch ID")


class IngestionExceptionRecord(BaseModel):
    """Audit record capturing unmapped, ambiguous, or constraint-violating upstream rows."""
    raw_record: Dict[str, Any] = Field(..., description="Original unmodified upstream payload")
    error_code: str = Field(..., description="Classification category (e.g. UNMAPPED_COMMODITY)")
    rejection_reason: str = Field(..., description="Detailed explanation of mapping or validation failure")
    occurred_at: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.timezone.utc),
        description="Timestamp of rejection event",
    )


def parse_price_decimal(val: Any) -> Optional[Decimal]:
    """Safely parses string or float into Decimal. Returns None for empty/null values."""
    if val is None:
        return None
    s = str(val).strip().replace(",", "")
    if not s or s.lower() in {"null", "none", "-", "n/a", ""}:
        return None
    try:
        dec = Decimal(s)
        return dec
    except InvalidOperation:
        raise ValueError(f"Invalid numeric string: '{val}'")


def parse_reported_date(val: Any) -> datetime.date:
    """Parses trade arrival date supporting DD/MM/YYYY and YYYY-MM-DD formats."""
    if not val:
        raise ValueError("Missing reported trade date")
    s = str(val).strip()
    # Try DD/MM/YYYY (data.gov.in standard)
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unparseable date format: '{val}'. Expected DD/MM/YYYY or YYYY-MM-DD")


def parse_upstream_record(
    raw: Dict[str, Any],
    source_agency: str = "data.gov.in (AGMARKNET)",
) -> Tuple[Optional[ParsedPriceRecord], Optional[IngestionExceptionRecord]]:
    """
    Parses a single upstream record dictionary.
    Returns (ParsedPriceRecord, None) on success, or (None, IngestionExceptionRecord) on failure.
    Never raises unhandled exceptions.
    """
    # 1. Commodity resolution
    raw_commodity = raw.get("commodity") or raw.get("Commodity")
    crop_code, commodity_err = resolve_commodity(raw_commodity)
    if commodity_err or not crop_code:
        err_code = "AMBIGUOUS_COMMODITY" if commodity_err and "AMBIGUOUS_COMMODITY" in commodity_err else "UNMAPPED_COMMODITY"
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code=err_code,
            rejection_reason=commodity_err or "Unknown commodity",
        )

    # 2. Market resolution
    raw_market = raw.get("market") or raw.get("Market")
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

    # 4. Unit validation
    raw_unit = raw.get("unit") or raw.get("Unit")
    canonical_unit, unit_err = normalize_unit(raw_unit)
    if unit_err or not canonical_unit:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INCOMPATIBLE_UNIT",
            rejection_reason=unit_err or "Incompatible price unit",
        )

    # 5. Date parsing
    raw_date = raw.get("arrival_date") or raw.get("Arrival_Date") or raw.get("reported_date")
    try:
        reported_date = parse_reported_date(raw_date)
    except Exception as exc:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_DATE",
            rejection_reason=str(exc),
        )

    # 6. Price parsing and mathematical constraints
    try:
        modal_price = parse_price_decimal(raw.get("modal_price") or raw.get("Modal_Price"))
        min_price = parse_price_decimal(raw.get("min_price") or raw.get("Min_Price"))
        max_price = parse_price_decimal(raw.get("max_price") or raw.get("Max_Price"))
    except ValueError as exc:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_NUMERIC_PRICE",
            rejection_reason=str(exc),
        )

    if modal_price is None:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="MISSING_MODAL_PRICE",
            rejection_reason="modal_price is strictly mandatory and cannot be null",
        )

    # Mathematical price constraints
    if modal_price <= 0:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_PRICE_CONSTRAINT",
            rejection_reason=f"modal_price ({modal_price}) must be strictly positive (> 0)",
        )
    if min_price is not None and min_price < 0:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_PRICE_CONSTRAINT",
            rejection_reason=f"min_price ({min_price}) cannot be negative",
        )
    if max_price is not None and max_price < 0:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_PRICE_CONSTRAINT",
            rejection_reason=f"max_price ({max_price}) cannot be negative",
        )
    if min_price is not None and min_price > modal_price:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_PRICE_CONSTRAINT",
            rejection_reason=f"min_price ({min_price}) exceeds modal_price ({modal_price})",
        )
    if max_price is not None and modal_price > max_price:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_PRICE_CONSTRAINT",
            rejection_reason=f"modal_price ({modal_price}) exceeds max_price ({max_price})",
        )
    if min_price is not None and max_price is not None and min_price > max_price:
        return None, IngestionExceptionRecord(
            raw_record=raw,
            error_code="INVALID_PRICE_CONSTRAINT",
            rejection_reason=f"min_price ({min_price}) exceeds max_price ({max_price})",
        )

    # 7. Variety & grade normalization
    raw_variety = raw.get("variety") or raw.get("Variety")
    variety = normalize_variety(raw_variety)

    raw_grade = raw.get("grade") or raw.get("Grade")
    grade = normalize_grade(raw_grade)

    # 8. Arrival volume
    arrival_vol = None
    raw_vol = raw.get("arrival_volume") or raw.get("Arrival_Volume") or raw.get("arrivals")
    if raw_vol is not None:
        try:
            arrival_vol = parse_price_decimal(raw_vol)
        except Exception:
            arrival_vol = None

    parsed_record = ParsedPriceRecord(
        crop_code=crop_code,
        crop_name=str(raw_commodity).strip(),
        market_code=market_code,
        market_name=str(raw_market).strip(),
        district=canonical_district,
        variety=variety,
        grade=grade,
        reported_date=reported_date,
        min_price=min_price,
        max_price=max_price,
        modal_price=modal_price,
        unit=canonical_unit,
        currency="INR",
        arrival_volume=arrival_vol,
        arrival_unit="Tonnes" if arrival_vol is not None else None,
        source=source_agency,
        raw_reference_id=str(raw.get("id") or raw.get("raw_reference_id") or "").strip() or None,
    )
    return parsed_record, None
