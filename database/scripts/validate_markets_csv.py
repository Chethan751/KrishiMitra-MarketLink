"""
KrishiMitra MarketLink — Market CSV Validator
Strictly validates market_master.csv against data quality rules, coordinate bounds,
explicit APMC registration evidence, and duplicate identity detection.
"""

import csv
import sys
from pathlib import Path
from typing import Dict, List, Set

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = PROJECT_ROOT / "database" / "seed" / "markets" / "market_master.csv"

MANDATORY_HEADERS = {
    "code",
    "name",
    "kannada_name",
    "district",
    "taluk",
    "state",
    "market_type",
    "address",
    "phone",
    "latitude",
    "longitude",
    "is_apmc_registered",
    "source",
    "source_url",
    "source_market_id",
    "source_retrieved_at",
    "verification_status",
    "last_verified_at",
    "location_verification_status",
    "contact_verification_status",
}

VALID_MARKET_TYPES = {"principal_market_yard", "sub_market_yard", "other", ""}
VALID_VERIFICATION_STATUSES = {"verified", "partially_verified", "pending_verification"}
VALID_LOCATION_STATUSES = {"verified", "approximate", "unverified", ""}
VALID_CONTACT_STATUSES = {"verified", "unverified", ""}


def validate_market_csv() -> List[Dict[str, str]]:
    """
    Validates market_master.csv:
    - Asserts mandatory column headers.
    - Validates strictly explicit boolean values for is_apmc_registered.
    - Asserts latitude and longitude range constraints (-90..90, -180..180) or empty.
    - Asserts enum values for market_type and verification statuses.
    - Detects duplicate codes and candidate duplicate market identities.
    """
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Market CSV not found at: {CSV_PATH}")

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = set(reader.fieldnames or [])

        if not MANDATORY_HEADERS.issubset(fieldnames):
            missing = MANDATORY_HEADERS - fieldnames
            raise ValueError(f"CSV header validation failed. Missing columns: {sorted(missing)}")

        rows = list(reader)

    if not rows:
        raise ValueError("Market CSV is empty. Zero records found.")

    seen_codes: Set[str] = set()
    seen_source_ids: Set[str] = set()
    seen_district_names: Set[str] = set()
    errors: List[str] = []

    for idx, row in enumerate(rows, start=2):
        code = (row.get("code") or "").strip().lower()
        name = (row.get("name") or "").strip()
        district = (row.get("district") or "").strip()
        is_apmc_str = (row.get("is_apmc_registered") or "").strip().lower()
        market_type = (row.get("market_type") or "").strip()
        verif_status = (row.get("verification_status") or "").strip()
        loc_status = (row.get("location_verification_status") or "").strip()
        con_status = (row.get("contact_verification_status") or "").strip()
        lat_str = (row.get("latitude") or "").strip()
        lon_str = (row.get("longitude") or "").strip()
        source_id = (row.get("source_market_id") or "").strip()

        # 1. Non-empty required fields
        if not code:
            errors.append(f"Row {idx}: 'code' is empty.")
        if not name:
            errors.append(f"Row {idx}: 'name' is empty.")
        if not district:
            errors.append(f"Row {idx}: 'district' is empty.")

        # 2. Duplicate detection
        if code in seen_codes:
            errors.append(f"Row {idx}: Duplicate market code '{code}'.")
        seen_codes.add(code)

        if source_id:
            if source_id in seen_source_ids:
                errors.append(f"Row {idx}: Duplicate source_market_id '{source_id}'.")
            seen_source_ids.add(source_id)

        name_district_key = f"{district.lower()}::{name.lower()}"
        if name_district_key in seen_district_names:
            errors.append(f"Row {idx}: Potential duplicate identity detected: '{name}' in district '{district}'.")
        seen_district_names.add(name_district_key)

        # 3. Explicit is_apmc_registered validation (No guessing permitted)
        if is_apmc_str not in {"true", "false"}:
            errors.append(
                f"Row {idx}: 'is_apmc_registered' must be explicitly 'true' or 'false', found '{is_apmc_str}'."
            )

        # 4. Market type validation
        if market_type not in VALID_MARKET_TYPES:
            errors.append(f"Row {idx}: Invalid market_type '{market_type}'. Allowed: {sorted(VALID_MARKET_TYPES)}")

        # 5. Verification status validation
        if verif_status not in VALID_VERIFICATION_STATUSES:
            errors.append(f"Row {idx}: Invalid verification_status '{verif_status}'.")

        if loc_status not in VALID_LOCATION_STATUSES:
            errors.append(f"Row {idx}: Invalid location_verification_status '{loc_status}'.")

        if con_status not in VALID_CONTACT_STATUSES:
            errors.append(f"Row {idx}: Invalid contact_verification_status '{con_status}'.")

        # 6. Coordinate validation
        if lat_str:
            try:
                lat = float(lat_str)
                if lat < -90.0 or lat > 90.0:
                    errors.append(f"Row {idx}: Latitude out of range (-90 to 90): {lat}")
            except ValueError:
                errors.append(f"Row {idx}: Invalid latitude format: '{lat_str}'")

        if lon_str:
            try:
                lon = float(lon_str)
                if lon < -180.0 or lon > 180.0:
                    errors.append(f"Row {idx}: Longitude out of range (-180 to 180): {lon}")
            except ValueError:
                errors.append(f"Row {idx}: Invalid longitude format: '{lon_str}'")

        if (lat_str and not lon_str) or (lon_str and not lat_str):
            errors.append(f"Row {idx}: Both latitude and longitude must be provided together or both left empty.")

    if errors:
        error_msg = "\n  - " + "\n  - ".join(errors)
        raise ValueError(f"CSV Validation failed with {len(errors)} error(s):{error_msg}")

    print(f"✓ CSV validation succeeded: {len(rows)} market records cleanly verified.")
    return rows


if __name__ == "__main__":
    try:
        rows = validate_market_csv()
        print(f"Validated {len(rows)} records successfully.")
    except Exception as exc:
        print(f"Validation FAILED: {exc}", file=sys.stderr)
        sys.exit(1)

