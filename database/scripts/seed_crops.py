"""
KrishiMitra MarketLink — Crop Master Seeder & Metadata Synchronizer
Synchronizes official Karnataka crop master records from CSV with PostgreSQL.
Preserves existing crop IDs, manually corrected names, and updates provenance metadata safely.
"""

import csv
import sys
from pathlib import Path
from typing import Dict, List, Set

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

# --------------------------------------------------
# PROJECT PATH CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.db.session import get_session_factory
from backend.app.models import Crop

CSV_PATH = (
    PROJECT_ROOT
    / "database"
    / "seed"
    / "crops"
    / "crop_master.csv"
)

# Mandatory CSV headers required for a valid crop master dataset
EXPECTED_HEADERS = {
    "code",
    "name",
    "kannada_name",
    "category",
    "source",
    "verification_status",
    "scientific_name",
    "source_page",
    "kannada_source",
}

# Required non-empty fields in each row
REQUIRED_NON_EMPTY_FIELDS = {
    "code",
    "name",
    "kannada_name",
    "category",
    "source",
    "verification_status",
}

EXPECTED_CROP_COUNT = 36
EXPECTED_VERIFIED_COUNT = 6
EXPECTED_PENDING_COUNT = 30


# --------------------------------------------------
# LOAD AND VALIDATE CSV
# --------------------------------------------------

def load_and_validate_csv() -> List[Dict[str, str]]:
    """
    Loads and performs strict validation on crop_master.csv:
    - Verifies file existence
    - Validates expected header columns
    - Validates mandatory non-empty fields per row
    - Detects duplicate crop codes
    - Enforces exact master dataset record count (36)
    - Validates verification_status categories
    """
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Crop CSV file not found at: {CSV_PATH}")

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fieldnames = set(reader.fieldnames or [])

        if not EXPECTED_HEADERS.issubset(fieldnames):
            missing = EXPECTED_HEADERS - fieldnames
            raise ValueError(f"CSV header validation failed. Missing required columns: {sorted(missing)}")

        rows = list(reader)

    if len(rows) != EXPECTED_CROP_COUNT:
        raise ValueError(
            f"Dataset record count validation failed: Expected exactly {EXPECTED_CROP_COUNT} crop records, "
            f"found {len(rows)}."
        )

    seen_codes: Set[str] = set()
    verified_kannada_count = 0
    pending_kannada_count = 0

    for row_idx, row in enumerate(rows, start=2):
        # Validate required fields are not empty or whitespace
        for field in REQUIRED_NON_EMPTY_FIELDS:
            val = (row.get(field) or "").strip()
            if not val:
                raise ValueError(f"Data validation failed: Missing '{field}' at CSV line {row_idx}.")

        code = row["code"].strip().lower()
        if code in seen_codes:
            raise ValueError(f"Duplicate crop code detected: '{code}' at CSV line {row_idx}.")
        seen_codes.add(code)

        status = row["verification_status"].strip()
        if status == "kannada_name_verified":
            verified_kannada_count += 1
        elif status == "kannada_name_user_approved_pending_source_verification":
            pending_kannada_count += 1
        else:
            raise ValueError(f"Unrecognized verification_status '{status}' at CSV line {row_idx}.")

    if verified_kannada_count != EXPECTED_VERIFIED_COUNT:
        raise ValueError(
            f"Verification status check failed: Expected {EXPECTED_VERIFIED_COUNT} verified records, "
            f"found {verified_kannada_count}."
        )

    if pending_kannada_count != EXPECTED_PENDING_COUNT:
        raise ValueError(
            f"Verification status check failed: Expected {EXPECTED_PENDING_COUNT} pending records, "
            f"found {pending_kannada_count}."
        )

    return rows


# --------------------------------------------------
# SYNCHRONIZE CROPS INTO POSTGRESQL
# --------------------------------------------------

def seed_crops() -> Dict[str, int]:
    """
    Seeds and synchronizes the crop master records safely:
    - Preserves existing database records and IDs
    - Preserves existing crop names and manually corrected Kannada names
    - Synchronizes provenance metadata (source, verification_status, scientific_name, source_page, kannada_source)
    - Operates inside an explicit database transaction with rollback on failure
    - Validates post-condition counts against expected totals
    """
    print("\n==================================================")
    print("      KRISHIMITRA CROP MASTER SYNCHRONIZER        ")
    print("==================================================")

    rows = load_and_validate_csv()
    print(f"✓ CSV validation passed: {len(rows)} records verified.")

    session_factory = get_session_factory()
    if session_factory is None:
        raise RuntimeError("Database session factory could not be initialized from environment configuration.")

    inserted_count = 0
    updated_count = 0
    unchanged_count = 0
    preserved_names_count = 0

    with session_factory() as db:
        try:
            for row in rows:
                code = row["code"].strip().lower()
                name = row["name"].strip()
                kannada_name = row["kannada_name"].strip()
                category = row["category"].strip()
                source = (row.get("source") or "").strip() or None
                verification_status = (row.get("verification_status") or "").strip() or None
                scientific_name = (row.get("scientific_name") or "").strip() or None
                source_page = (row.get("source_page") or "").strip() or None
                kannada_source = (row.get("kannada_source") or "").strip() or None

                existing: Crop | None = db.scalar(
                    select(Crop).where(Crop.code == code)
                )

                if existing:
                    # Preserve existing English and Kannada names if already populated
                    if existing.kannada_name and existing.kannada_name != kannada_name:
                        # Existing manually approved name is preserved
                        preserved_names_count += 1

                    # Check if provenance metadata needs synchronization
                    needs_update = False
                    if existing.source != source:
                        existing.source = source
                        needs_update = True
                    if existing.verification_status != verification_status:
                        existing.verification_status = verification_status
                        needs_update = True
                    if existing.scientific_name != scientific_name:
                        existing.scientific_name = scientific_name
                        needs_update = True
                    if existing.source_page != source_page:
                        existing.source_page = source_page
                        needs_update = True
                    if existing.kannada_source != kannada_source:
                        existing.kannada_source = kannada_source
                        needs_update = True

                    if needs_update:
                        updated_count += 1
                    else:
                        unchanged_count += 1
                else:
                    # New crop insertion
                    new_crop = Crop(
                        code=code,
                        name=name,
                        kannada_name=kannada_name,
                        category=category,
                        is_active=True,
                        source=source,
                        verification_status=verification_status,
                        scientific_name=scientific_name,
                        source_page=source_page,
                        kannada_source=kannada_source,
                    )
                    db.add(new_crop)
                    inserted_count += 1

            # Commit all changes atomically
            db.commit()

            # Post-condition database validations
            total_crops = db.scalar(select(func.count(Crop.id)))
            verified_count = db.scalar(
                select(func.count(Crop.id)).where(Crop.verification_status == "kannada_name_verified")
            )
            pending_count = db.scalar(
                select(func.count(Crop.id)).where(
                    Crop.verification_status == "kannada_name_user_approved_pending_source_verification"
                )
            )

        except Exception as exc:
            db.rollback()
            print(f"✗ Database transaction rolled back due to error: {exc}", file=sys.stderr)
            raise

    print("\n----------------- SUMMARY -----------------")
    print(f"  CSV Records Read:              {len(rows)}")
    print(f"  New Crops Inserted:            {inserted_count}")
    print(f"  Provenance Metadata Updated:   {updated_count}")
    print(f"  Crops Unchanged:               {unchanged_count}")
    print(f"  Names Preserved Intact:        {preserved_names_count}")
    print("-------------------------------------------")
    print(f"  Total PostgreSQL Crops:        {total_crops}")
    print(f"  Verified Kannada Names:        {verified_count}")
    print(f"  Pending Source Verification:   {pending_count}")
    print("-------------------------------------------")

    if total_crops != EXPECTED_CROP_COUNT:
        raise RuntimeError(
            f"Database total crop count mismatch: Expected {EXPECTED_CROP_COUNT}, found {total_crops}."
        )

    if verified_count != EXPECTED_VERIFIED_COUNT:
        raise RuntimeError(
            f"Database verified count mismatch: Expected {EXPECTED_VERIFIED_COUNT}, found {verified_count}."
        )

    if pending_count != EXPECTED_PENDING_COUNT:
        raise RuntimeError(
            f"Database pending count mismatch: Expected {EXPECTED_PENDING_COUNT}, found {pending_count}."
        )

    print("✓ SUCCESS: All 36 crop records and provenance statuses synchronized perfectly.\n")
    return {
        "total": total_crops or 0,
        "inserted": inserted_count,
        "updated": updated_count,
        "unchanged": unchanged_count,
        "verified": verified_count or 0,
        "pending": pending_count or 0,
    }


# --------------------------------------------------
# MAIN EXECUTION
# --------------------------------------------------

if __name__ == "__main__":
    try:
        seed_crops()
    except (ValueError, FileNotFoundError, RuntimeError, SQLAlchemyError) as exc:
        print(f"\nSEEDING FAILED: {exc}\n", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"\nUNEXPECTED SYSTEM ERROR: {exc}\n", file=sys.stderr)
        sys.exit(1)
