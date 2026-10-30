"""
KrishiMitra MarketLink — Ingestion Orchestrator & CLI (Phase 6.3D)

This module provides the unified ingestion pipeline orchestrating:
  1. Source Data Retrieval:
     - Live Mode: OgdApiClient querying data.gov.in AGMARKNET Karnataka commodity bulletin.
     - Offline Mode: OfflinePriceReader parsing local CSV or JSON seed files.
  2. Parsing & Constraint Validation:
     - Canonical parse_upstream_record enforcing mathematical check constraints and normalization.
  3. Master Entity Resolution:
     - PriceIngestionLoader resolving canonical crop_code -> Crop.id and market_code -> Market.id.
  4. Statistical Price Anomaly Screening:
     - PriceAnomalyScreener checking Tukey's outlier fences against historical verified distributions.
  5. Idempotent Persistence:
     - Dual-uniqueness deduplication and savepoint-wrapped batch commits in PostgreSQL.
  6. Audit & Observability:
     - IngestionJobSummary tracking counts, unmapped entities, anomalies, and failures.
     - Strict secret redaction across all logs, exceptions, and stdout summaries.

Scheduler Compatibility:
  - Designed for execution via Windows Task Scheduler, cron, or Kubernetes CronJobs.
  - Returns standard exit codes: 0 (success), 1 (pipeline/network/database failure), 2 (argument error).
"""

import argparse
import datetime
import json
import logging
import os
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Optional, Tuple, Union
import uuid
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.db.session import get_session_factory
from backend.app.ingestion.anomaly import PriceAnomalyScreener
from backend.app.ingestion.client import (
    OfflinePriceReader,
    OgdApiClient,
    OgdClientError,
    redact_secrets,
)
from backend.app.ingestion.exception_handler import IngestionExceptionHandler
from backend.app.ingestion.loader import IngestionLoaderResult, PriceIngestionLoader
from backend.app.ingestion.parser import (
    IngestionExceptionRecord,
    ParsedPriceRecord,
    parse_upstream_record,
)

logger = logging.getLogger(__name__)


# ==============================================================================
# 1. AUDIT SUMMARY MODEL
# ==============================================================================

class IngestionJobSummary(BaseModel):
    """Structured audit summary produced by the ingestion orchestrator."""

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
    flagged_anomalies: int = Field(0, description="Observations flagged as statistical price anomalies")
    rejected_records: int = Field(0, description="Observations rejected across parsing, resolution, or constraints")
    unresolved_crops: List[str] = Field(default_factory=list, description="Unique unresolved crop codes")
    unresolved_markets: List[str] = Field(default_factory=list, description="Unique unresolved market codes")
    failed_batches: int = Field(0, description="Database transaction batches that failed commit")
    dry_run: bool = Field(False, description="Whether execution was a non-mutating dry run")
    status: str = Field("success", description="'success', 'partial', or 'failed'")
    error_message: Optional[str] = Field(None, description="Critical failure error message if any")


# ==============================================================================
# 2. CORE ORCHESTRATOR PIPELINE
# ==============================================================================

def run_ingestion_job(
    mode: str,
    file_path: Optional[Union[str, Path]] = None,
    target_date: Optional[Union[datetime.date, str]] = None,
    dry_run: bool = False,
    batch_size: int = 100,
    api_key: Optional[str] = None,
    max_pages: Optional[int] = None,
    db_session: Optional[Session] = None,
    exception_handler: Optional[IngestionExceptionHandler] = None,
    screener: Optional[PriceAnomalyScreener] = None,
    loader: Optional[PriceIngestionLoader] = None,
    source_client: Optional[OgdApiClient] = None,
    offline_reader: Optional[OfflinePriceReader] = None,
) -> IngestionJobSummary:
    """
    Executes the end-to-end price ingestion pipeline in live or offline mode.

    Parameters:
      - mode: 'live' (data.gov.in API) or 'offline' (local file).
      - file_path: Path to offline CSV/JSON seed file (required if mode='offline').
      - target_date: Optional specific trade date to filter observations.
      - dry_run: If True, executes all parsing, resolution, and anomaly screening without DB mutation.
      - batch_size: Number of records to commit per transactional batch.
      - api_key: Optional OGD API key override.
      - max_pages: Optional page limit for live API pagination.
      - db_session: Optional active SQLAlchemy session (creates and closes managed session if None).
      - exception_handler: Optional collector for audit rejections.
      - screener: Optional custom PriceAnomalyScreener.
      - loader: Optional custom PriceIngestionLoader.
      - source_client: Optional custom OgdApiClient.
      - offline_reader: Optional custom OfflinePriceReader.

    Returns:
      IngestionJobSummary with comprehensive pipeline counts and status.
    """
    run_uuid = uuid.uuid4().hex[:8]
    start_time = datetime.datetime.now(datetime.timezone.utc)
    exec_id = f"exec_{start_time.strftime('%Y%m%d_%H%M%S')}_{run_uuid}"

    handler = exception_handler or IngestionExceptionHandler()
    parsed_target_date: Optional[datetime.date] = None
    if target_date:
        if isinstance(target_date, str):
            parsed_target_date = datetime.date.fromisoformat(target_date.strip())
        elif isinstance(target_date, datetime.date):
            parsed_target_date = target_date

    normalized_mode = mode.strip().lower()
    if normalized_mode not in ("live", "offline"):
        raise ValueError(f"Invalid mode '{mode}'. Supported modes: 'live', 'offline'")

    summary = IngestionJobSummary(
        execution_id=exec_id,
        execution_mode=normalized_mode,
        execution_started_at=start_time.isoformat(),
        execution_completed_at=start_time.isoformat(),  # updated on finish
        source_name="Unknown",
        dry_run=dry_run,
        status="success",
    )

    valid_records: List[ParsedPriceRecord] = []
    source_agency = "data.gov.in (AGMARKNET)"
    source_url: Optional[str] = None
    pre_loader_rejected_count = 0

    # --------------------------------------------------------------------------
    # Step 1: Source Data Retrieval & Parsing
    # --------------------------------------------------------------------------
    if normalized_mode == "offline":
        if not file_path:
            summary.status = "failed"
            summary.error_message = "file_path is required when running in offline mode."
            summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            return summary

        resolved_path = Path(file_path)
        summary.source_name = f"Offline File ({resolved_path.name})"
        source_url = str(resolved_path.resolve())

        reader = offline_reader or OfflinePriceReader(default_exception_handler=handler)
        try:
            read_result = reader.read_file(
                file_path=resolved_path,
                exception_handler=handler,
                source_agency=summary.source_name,
            )
        except Exception as exc:
            sanitized_err = redact_secrets(str(exc))
            logger.error(f"[{exec_id}] Failed reading offline seed file: {sanitized_err}")
            summary.status = "failed"
            summary.error_message = sanitized_err
            summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            return summary

        summary.total_records = read_result.total_rows
        pre_loader_rejected_count = read_result.rejected_count

        if parsed_target_date:
            valid_records = [r for r in read_result.valid_records if r.reported_date == parsed_target_date]
        else:
            valid_records = read_result.valid_records

    elif normalized_mode == "live":
        summary.source_name = source_agency

        try:
            client = source_client or OgdApiClient(api_key=api_key)
            source_url = client.endpoint_url
        except OgdClientError as exc:
            sanitized_err = redact_secrets(str(exc))
            logger.error(f"[{exec_id}] OgdApiClient initialization error: {sanitized_err}")
            summary.status = "failed"
            summary.error_message = sanitized_err
            summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            return summary

        # Fetch records from data.gov.in
        extra_filters = {}
        if parsed_target_date:
            extra_filters["arrival_date"] = parsed_target_date.strftime("%d/%m/%Y")

        try:
            raw_records, _ = client.fetch_all_karnataka_records(
                batch_size=batch_size,
                max_pages=max_pages,
                extra_filters=extra_filters,
            )
        except Exception as exc:
            sanitized_err = redact_secrets(str(exc), api_key=api_key or getattr(client, "api_key", None))
            logger.error(f"[{exec_id}] Live API retrieval failure: {sanitized_err}")
            summary.status = "failed"
            summary.error_message = sanitized_err
            summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            return summary

        summary.total_records = len(raw_records)

        # Parse upstream raw records
        for raw_dict in raw_records:
            parsed, parse_exc = parse_upstream_record(raw_dict, source_agency=source_agency)
            if parsed:
                if parsed_target_date and parsed.reported_date != parsed_target_date:
                    continue
                valid_records.append(parsed)
            elif parse_exc:
                handler.record_exception(parse_exc)
                pre_loader_rejected_count += 1

    summary.valid_records = len(valid_records)

    # --------------------------------------------------------------------------
    # Step 2: Database Session, Anomaly Screener & Ingestion Loader
    # --------------------------------------------------------------------------
    active_screener = screener or PriceAnomalyScreener(window_days=30, min_sample_size=5)
    active_loader = loader or PriceIngestionLoader(default_exception_handler=handler, screener=active_screener)

    owns_session = db_session is None
    session_to_use: Optional[Session] = db_session

    if owns_session:
        session_factory = get_session_factory()
        if session_factory is None:
            summary.status = "failed"
            summary.error_message = "Database session factory could not be initialized (DATABASE_URL missing or invalid)."
            summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
            return summary
        session_to_use = session_factory()

    try:
        loader_result: IngestionLoaderResult = active_loader.load_records(
            db=session_to_use,
            records=valid_records,
            batch_size=batch_size,
            dry_run=dry_run,
            source_url=source_url,
            exception_handler=handler,
            screener=active_screener,
        )

        # Populate summary counts
        summary.resolved_records = loader_result.resolved_records
        summary.inserted_records = loader_result.inserted_records
        summary.duplicate_records = loader_result.duplicate_records
        summary.flagged_anomalies = loader_result.flagged_anomalies
        summary.rejected_records = pre_loader_rejected_count + loader_result.rejected_records
        summary.unresolved_crops = loader_result.unresolved_crops
        summary.unresolved_markets = loader_result.unresolved_markets
        summary.failed_batches = loader_result.failed_batches

        if loader_result.failed_batches > 0:
            summary.status = "partial"
            summary.error_message = f"{loader_result.failed_batches} batch transaction(s) failed commit."
        else:
            summary.status = "success"

    except Exception as exc:
        sanitized_err = redact_secrets(str(exc))
        logger.error(f"[{exec_id}] Database ingestion loader failure: {sanitized_err}")
        summary.status = "failed"
        summary.error_message = sanitized_err
        if owns_session and session_to_use is not None:
            session_to_use.rollback()
    finally:
        if owns_session and session_to_use is not None:
            session_to_use.close()

    summary.execution_completed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    return summary


# ==============================================================================
# 3. CLI FORMATTING & ENTRY POINT
# ==============================================================================

def print_summary_table(summary: IngestionJobSummary, stream=sys.stdout) -> None:
    """Prints a structured, human-readable execution summary to the specified stream."""
    sep = "=" * 80
    sub_sep = "-" * 80

    lines = [
        sep,
        "KrishiMitra MarketLink — Price Ingestion Job Summary",
        sep,
        f"Execution ID:          {summary.execution_id}",
        f"Execution Mode:        {summary.execution_mode.upper()}",
        f"Pipeline Status:       {summary.status.upper()}",
        f"Dry Run:               {summary.dry_run}",
        f"Started At:            {summary.execution_started_at}",
        f"Completed At:          {summary.execution_completed_at}",
        f"Source:                {summary.source_name}",
        sub_sep,
        "PIPELINE METRICS:",
        f"  Total Raw Records:   {summary.total_records}",
        f"  Valid Parsed:        {summary.valid_records}",
        f"  Resolved to Master:  {summary.resolved_records}",
        f"  Persisted/Inserted:  {summary.inserted_records}",
        f"  Duplicate Records:   {summary.duplicate_records}",
        f"  Flagged Anomalies:   {summary.flagged_anomalies}",
        f"  Rejected Records:    {summary.rejected_records}",
        f"  Failed Batches:      {summary.failed_batches}",
    ]

    if summary.unresolved_crops:
        lines.append(f"  Unresolved Crops:    {summary.unresolved_crops}")
    if summary.unresolved_markets:
        lines.append(f"  Unresolved Markets:  {summary.unresolved_markets}")
    if summary.error_message:
        lines.append(sub_sep)
        lines.append(f"ERROR / DIAGNOSTIC:    {summary.error_message}")

    lines.append(sep)
    stream.write("\n".join(lines) + "\n")
    stream.flush()


def build_parser() -> argparse.ArgumentParser:
    """Builds and returns the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="python -m backend.app.jobs.ingest_prices",
        description="KrishiMitra MarketLink — Agricultural Market Price Ingestion CLI Orchestrator",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--mode",
        choices=["live", "offline"],
        required=True,
        help="Ingestion source mode: 'live' (data.gov.in AGMARKNET API) or 'offline' (local CSV/JSON seed file)",
    )
    parser.add_argument(
        "--file",
        type=str,
        default=None,
        help="Path to offline price seed file (.csv or .json). Required when --mode is 'offline'.",
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Filter trade observations by session date (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Execute parsing, validation, entity resolution, and anomaly screening without mutating database.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Number of records per transactional database batch.",
    )
    parser.add_argument(
        "--json-output",
        action="store_true",
        default=False,
        help="Output audit summary as machine-readable JSON to stdout.",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """
    Main entry point for CLI and scheduler invocation.

    Exit codes:
      0: Pipeline succeeded cleanly.
      1: Pipeline failure (network, authentication, database error).
      2: Command-line syntax or argument validation error.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # Validate offline mode arguments
    if args.mode == "offline" and not args.file:
        error_msg = "Error: --file argument is required when --mode is 'offline'."
        logger.error(error_msg)
        print(error_msg, file=sys.stderr)
        return 2

    # Validate date argument
    target_date = None
    if args.date:
        try:
            target_date = datetime.date.fromisoformat(args.date.strip())
        except ValueError:
            error_msg = f"Error: Invalid date format '{args.date}'. Expected YYYY-MM-DD."
            logger.error(error_msg)
            print(error_msg, file=sys.stderr)
            return 2

    try:
        summary = run_ingestion_job(
            mode=args.mode,
            file_path=args.file,
            target_date=target_date,
            dry_run=args.dry_run,
            batch_size=args.batch_size,
        )
    except Exception as exc:
        sanitized = redact_secrets(str(exc))
        logger.error(f"Fatal unhandled exception in ingestion job: {sanitized}")
        print(f"FATAL ERROR: {sanitized}", file=sys.stderr)
        return 1

    if args.json_output:
        print(summary.model_dump_json(indent=2))
    else:
        print_summary_table(summary)

    if summary.status == "failed" or summary.failed_batches > 0:
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

