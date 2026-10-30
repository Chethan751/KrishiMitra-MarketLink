"""
KrishiMitra MarketLink — Arrival Ingestion Orchestrator & CLI (Phase 7.2)

Unified ingestion pipeline for authentic Karnataka agricultural mandi arrivals:
  1. Source Data Retrieval:
     - Live Mode: Connects to statutory data.gov.in AGMARKNET bulletin. Validates whether
       arrival quantities are present in the response schema. If absent, logs statutory
       limitation report without fabricating replacement datasets.
     - Offline Mode: Reads authentic CSV or JSON market arrival bulletins.
  2. Parsing & Constraint Validation:
     - Canonical parse_upstream_arrival_record enforcing non-negative arrival volume,
       compatible unit normalization (standardizing to Tonnes), and date parsing.
  3. Master Entity Resolution:
     - ArrivalIngestionLoader resolving canonical crop_code -> Crop.id and market_code -> Market.id.
  4. Idempotent Persistence:
     - Dual-uniqueness deduplication and savepoint-wrapped batch commits in PostgreSQL.
  5. Audit & Observability:
     - ArrivalJobSummary tracking counts, unmapped entities, duplicates, and failures.
"""

import argparse
import csv
import datetime
import json
import logging
import os
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Optional, Tuple, Union
import uuid

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.db.session import get_session_factory
from backend.app.ingestion.arrival_loader import ArrivalIngestionLoader, ArrivalLoaderResult
from backend.app.ingestion.arrival_parser import ParsedArrivalRecord, parse_upstream_arrival_record
from backend.app.ingestion.client import OgdApiClient, OgdClientError, redact_secrets
from backend.app.ingestion.exception_handler import IngestionExceptionHandler

logger = logging.getLogger(__name__)


class ArrivalJobSummary(BaseModel):
    """Structured audit summary produced by the arrival ingestion orchestrator."""
    execution_id: str = Field(..., description="Unique UUID-based execution run identifier")
    execution_mode: str = Field(..., description="'live' or 'offline'")
    execution_started_at: str = Field(..., description="ISO 8601 UTC timestamp of pipeline start")
    execution_completed_at: str = Field(..., description="ISO 8601 UTC timestamp of pipeline completion")
    source_name: str = Field(..., description="Reporting agency or seed file path")
    total_records: int = Field(0, description="Total raw observations received or read")
    valid_records: int = Field(0, description="Observations successfully parsed without constraint violations")
    resolved_records: int = Field(0, description="Observations successfully resolved to active crop and market masters")
    inserted_records: int = Field(0, description="Observations persisted to database (or prospective in dry-run)")
    duplicate_records: int = Field(0, description="Duplicate observations skipped to preserve idempotency")
    rejected_records: int = Field(0, description="Observations rejected due to schema, unit, or mapping failures")
    unresolved_crops: List[str] = Field(default_factory=list, description="Unique unmapped crop tokens")
    unresolved_markets: List[str] = Field(default_factory=list, description="Unique unmapped market tokens")
    failed_batches: int = Field(0, description="Transaction batches that failed commit")
    dry_run: bool = Field(False, description="Whether execution was a non-mutating dry run")
    source_limitation_notes: Optional[str] = Field(None, description="Honest notes regarding statutory source limitations")
    exit_code: int = Field(0, description="Process termination code (0: success, 1: failure, 2: args)")


def read_offline_arrival_file(file_path: Union[str, Path]) -> List[Dict[str, Any]]:
    """Reads raw arrival records from a local CSV or JSON file."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Offline arrival seed file not found: {file_path}")

    ext = path.suffix.lower()
    raw_records: List[Dict[str, Any]] = []

    if ext == ".json":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                raw_records = data
            elif isinstance(data, dict):
                raw_records = data.get("records") or data.get("data") or []
    elif ext == ".csv":
        with open(path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            raw_records = [dict(row) for row in reader]
    else:
        raise ValueError(f"Unsupported seed file format '{ext}'. Expected .csv or .json")

    return raw_records


def run_arrival_ingestion_pipeline(
    mode: str = "offline",
    file_path: Optional[str] = None,
    filter_date: Optional[str] = None,
    dry_run: bool = False,
    batch_size: int = 100,
    verification_status: str = "pending_verification",
    api_key: Optional[str] = None,
) -> ArrivalJobSummary:
    """
    Executes the complete end-to-end arrival ingestion pipeline.
    """
    exec_id = f"arr_job_{uuid.uuid4().hex[:12]}"
    start_time = datetime.datetime.now(datetime.timezone.utc)
    handler = IngestionExceptionHandler()

    summary = ArrivalJobSummary(
        execution_id=exec_id,
        execution_mode=mode,
        execution_started_at=start_time.isoformat(),
        execution_completed_at="",
        source_name=file_path or "data.gov.in (AGMARKNET)",
        dry_run=dry_run,
    )

    raw_records: List[Dict[str, Any]] = []
    source_agency = "data.gov.in (AGMARKNET)"
    source_url: Optional[str] = None

    if mode == "live":
        source_url = f"{settings.OGD_API_BASE_URL}/{settings.OGD_RESOURCE_ID}"
        client = OgdApiClient(api_key=api_key)
        if not client.is_configured():
            summary.source_limitation_notes = (
                "OGD_API_KEY is not configured in settings. Live arrival ingestion cannot proceed without valid statutory credentials."
            )
            summary.exit_code = 1
            summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            return summary

        try:
            # Fetch a sample to verify schema capabilities
            extra_filters = {}
            if filter_date:
                extra_filters["arrival_date"] = filter_date

            response_data = client.fetch_records(offset=0, limit=batch_size, state="Karnataka", extra_filters=extra_filters)
            fetched_records = response_data.get("records", [])

            # Check if arrival fields exist in the official API response
            has_arrival_field = False
            for rec in fetched_records:
                if any(k in rec for k in ("arrival_quantity", "Arrival_Quantity", "arrivals", "Arrivals", "arrival_volume")):
                    has_arrival_field = True
                    break

            if not has_arrival_field and fetched_records:
                limitation_msg = (
                    f"Official OGD resource {settings.OGD_RESOURCE_ID} returns commodity price fields only "
                    f"(min_price, max_price, modal_price). Arrival quantity fields ('arrival_quantity', 'arrivals') "
                    f"are not provided in this statutory feed. Per Phase 7.2 rule, KrishiMitra documents this limitation "
                    f"without fabricating replacement arrival datasets."
                )
                logger.info(limitation_msg)
                summary.source_limitation_notes = limitation_msg
                summary.total_records = len(fetched_records)
                summary.exit_code = 0
                summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
                return summary

            raw_records = fetched_records
        except OgdClientError as exc:
            logger.error(f"Failed to query live OGD arrival API: {redact_secrets(str(exc))}")
            summary.source_limitation_notes = f"Live OGD API error: {redact_secrets(str(exc))}"
            summary.exit_code = 1
            summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            return summary

    elif mode == "offline":
        if not file_path:
            summary.source_limitation_notes = "Offline mode requires a valid --file argument."
            summary.exit_code = 2
            summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            return summary

        try:
            raw_records = read_offline_arrival_file(file_path)
            source_agency = f"Offline Seed Bulletin ({Path(file_path).name})"
            source_url = f"file:///{Path(file_path).resolve()}"
        except Exception as exc:
            summary.source_limitation_notes = f"Failed to read offline seed file: {str(exc)}"
            summary.exit_code = 1
            summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            return summary

    summary.total_records = len(raw_records)

    # 2. Parse & Validate
    parsed_records: List[ParsedArrivalRecord] = []
    for raw in raw_records:
        parsed, exc_rec = parse_upstream_arrival_record(raw, source_agency=source_agency, source_url=source_url)
        if exc_rec:
            summary.rejected_records += 1
            handler.record_exception(
                raw_record=exc_rec.raw_record,
                error_code=exc_rec.error_code,
                rejection_reason=exc_rec.rejection_reason,
            )
        elif parsed:
            # Date filter if specified
            if filter_date:
                try:
                    target_d = datetime.date.fromisoformat(filter_date)
                    if parsed.reported_date != target_d:
                        continue
                except ValueError:
                    pass
            parsed_records.append(parsed)

    summary.valid_records = len(parsed_records)

    # 3. Resolve & Persist
    factory = get_session_factory()
    if not factory:
        summary.source_limitation_notes = "Database session factory is not configured. Database persistence skipped."
        summary.exit_code = 1
        summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
        return summary

    with factory() as db:
        loader = ArrivalIngestionLoader(default_exception_handler=handler)
        loader_result = loader.load_records(
            db=db,
            records=parsed_records,
            batch_size=batch_size,
            dry_run=dry_run,
            source_url=source_url,
            verification_status=verification_status,
        )

        summary.resolved_records = loader_result.resolved_records
        summary.inserted_records = loader_result.inserted_records
        summary.duplicate_records = loader_result.duplicate_records
        summary.rejected_records += loader_result.rejected_records
        summary.unresolved_crops = loader_result.unresolved_crops
        summary.unresolved_markets = loader_result.unresolved_markets
        summary.failed_batches = loader_result.failed_batches

    summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    summary.exit_code = 0
    return summary


def main():
    parser = argparse.ArgumentParser(description="KrishiMitra MarketLink Arrival Ingestion Pipeline (Phase 7.2)")
    parser.add_argument("--mode", choices=["live", "offline"], default="offline", help="Ingestion source mode")
    parser.add_argument("--file", type=str, help="Path to offline arrival CSV or JSON seed file")
    parser.add_argument("--date", type=str, help="Filter for specific trade arrival date (YYYY-MM-DD)")
    parser.add_argument("--dry-run", action="store_true", help="Execute without mutating database state")
    parser.add_argument("--batch-size", type=int, default=100, help="Batch commit size")
    parser.add_argument("--status", choices=["pending_verification", "verified"], default="pending_verification", help="Verification status for inserted records")
    parser.add_argument("--json", action="store_true", help="Output summary in JSON format")

    args = parser.parse_args()

    summary = run_arrival_ingestion_pipeline(
        mode=args.mode,
        file_path=args.file,
        filter_date=args.date,
        dry_run=args.dry_run,
        batch_size=args.batch_size,
        verification_status=args.status,
    )

    if args.json:
        print(summary.model_dump_json(indent=2))
    else:
        print("\n" + "=" * 70)
        print(" KRISHIMITRA MARKETLINK — ARRIVAL INGESTION SUMMARY (Phase 7.2)")
        print("=" * 70)
        print(f" Execution ID:       {summary.execution_id}")
        print(f" Mode:               {summary.execution_mode} {'(DRY RUN)' if summary.dry_run else ''}")
        print(f" Source:             {summary.source_name}")
        print(f" Total Received:     {summary.total_records}")
        print(f" Valid Records:      {summary.valid_records}")
        print(f" Resolved Records:   {summary.resolved_records}")
        print(f" Persisted Records:  {summary.inserted_records}")
        print(f" Duplicate Skipped:  {summary.duplicate_records}")
        print(f" Rejected Records:   {summary.rejected_records}")
        if summary.source_limitation_notes:
            print(f" Note:               {summary.source_limitation_notes}")
        print("=" * 70)

    sys.exit(summary.exit_code)


if __name__ == "__main__":
    main()
