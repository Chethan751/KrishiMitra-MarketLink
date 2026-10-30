"""
KrishiMitra MarketLink — Database Ingestion Loader (Phase 6.3B)

This module provides PriceIngestionLoader, a robust, idempotent database loader that
persists validated ParsedPriceRecord observations into the market_prices table.

Key Capabilities:
  1. Master Entity Resolution: Resolves crop_code -> Crop.id and market_code -> Market.id.
  2. Idempotency & Duplicate Prevention: Accurately checks uniqueness invariants across
     both non-null and NULL variety records before insertion.
  3. Transaction Safety: Employs savepoints (begin_nested()) to insulate transactions against
     unexpected integrity errors, and commits in configurable batches.
  4. Dry Run Execution: Allows full validation, resolution, and duplicate detection without
     mutating database state.
  5. Audit Traceability: Routes all unresolvable entities and duplicate records to the
     IngestionExceptionHandler.
  6. Verification Safety: New observations default to 'pending_verification'.
"""

import datetime
import logging
from typing import Any, Dict, List, Optional, Set, Tuple
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.ingestion.exception_handler import IngestionExceptionHandler
from backend.app.ingestion.parser import (
    IngestionExceptionRecord,
    ParsedPriceRecord,
)

logger = logging.getLogger(__name__)


class IngestionLoaderResult(BaseModel):
    """Structured audit summary returned by PriceIngestionLoader."""
    total_records: int = Field(0, description="Total input price records inspected")
    resolved_records: int = Field(0, description="Records successfully resolved to crop and market IDs")
    inserted_records: int = Field(0, description="Records successfully persisted (or would be inserted in dry-run)")
    duplicate_records: int = Field(0, description="Duplicate observations skipped to preserve idempotency")
    rejected_records: int = Field(0, description="Records rejected due to resolution or constraint failures")
    flagged_anomalies: int = Field(0, description="Observations flagged as statistical price anomalies")
    unresolved_crops: List[str] = Field(default_factory=list, description="Unique unresolved crop codes")
    unresolved_markets: List[str] = Field(default_factory=list, description="Unique unresolved market codes")
    failed_batches: int = Field(0, description="Number of database transaction batches that failed commit")
    dry_run: bool = Field(False, description="Whether execution was a non-mutating dry run")


class PriceIngestionLoader:
    """
    Idempotent database loader for persisting validated commodity trade observations.

    Guarantees:
      - Preserves verbatim source titles, trade dates, units, and source references.
      - Preserves nullability of variety and commercial grade.
      - Never commits unhandled transaction failures.
      - Leaves new records in 'pending_verification' by default.
      - Supports optional statistical anomaly screening prior to persistence.
    """

    def __init__(
        self,
        default_exception_handler: Optional[IngestionExceptionHandler] = None,
        screener: Optional[Any] = None,
    ):
        self.default_exception_handler = default_exception_handler or IngestionExceptionHandler()
        self.screener = screener

    def _preload_master_registries(self, db: Session) -> Tuple[Dict[str, int], Dict[str, int]]:
        """
        Preloads active crop and market slugs into in-memory lookup dictionaries.
        Keys are normalized lowercase slugs.
        """
        crop_stmt = select(Crop.id, Crop.code).where(Crop.is_active.is_(True))
        crops_map = {row.code.strip().lower(): row.id for row in db.execute(crop_stmt)}

        market_stmt = select(Market.id, Market.code).where(Market.is_active.is_(True))
        markets_map = {row.code.strip().lower(): row.id for row in db.execute(market_stmt)}

        return crops_map, markets_map

    def _is_database_duplicate(
        self,
        db: Session,
        crop_id: int,
        market_id: int,
        variety: Optional[str],
        reported_date: datetime.date,
        source: str,
    ) -> bool:
        """
        Queries the database to detect if an observation already exists for the uniqueness key.
        Correctly distinguishes NULL variety (uq_market_price_null_variety) from
        explicit varieties (uq_market_price_daily_source).
        """
        stmt = select(MarketPrice.id).where(
            MarketPrice.crop_id == crop_id,
            MarketPrice.market_id == market_id,
            MarketPrice.reported_date == reported_date,
            MarketPrice.source == source,
        )
        if variety is not None:
            stmt = stmt.where(MarketPrice.variety == variety)
        else:
            stmt = stmt.where(MarketPrice.variety.is_(None))

        return db.scalar(stmt) is not None

    def load_records(
        self,
        db: Session,
        records: List[ParsedPriceRecord],
        batch_size: int = 100,
        dry_run: bool = False,
        source_url: Optional[str] = None,
        source_retrieved_at: Optional[datetime.datetime] = None,
        initial_verification_status: str = "pending_verification",
        exception_handler: Optional[IngestionExceptionHandler] = None,
        screener: Optional[Any] = None,
    ) -> IngestionLoaderResult:
        """
        Ingests a list of ParsedPriceRecord objects into the PostgreSQL database.

        Parameters:
          - db: Active SQLAlchemy database session.
          - records: List of validated ParsedPriceRecord objects.
          - batch_size: Number of records to commit per transactional batch (default: 100).
          - dry_run: If True, resolves and validates without adding/committing to DB (default: False).
          - source_url: Optional source bulletin URL override.
          - source_retrieved_at: Timestamp when records were gathered (default: UTC now).
          - initial_verification_status: Initial status (default: 'pending_verification').
          - exception_handler: Optional collector for rejections and duplicate tracking.
          - screener: Optional PriceAnomalyScreener instance for statistical price outlier detection.

        Returns:
          IngestionLoaderResult summary.
        """
        result = IngestionLoaderResult(total_records=len(records), dry_run=dry_run)
        handler = exception_handler or self.default_exception_handler
        active_screener = screener if screener is not None else self.screener

        if not records:
            return result

        if batch_size < 1:
            raise ValueError(f"batch_size must be >= 1, received {batch_size}")

        retrieved_at = source_retrieved_at or datetime.datetime.now(datetime.timezone.utc)
        crops_map, markets_map = self._preload_master_registries(db)

        # In-memory tracking of composite keys to prevent intra-batch duplicate collisions:
        # Key: (crop_id, market_id, variety, reported_date, source)
        seen_keys: Set[Tuple[int, int, Optional[str], datetime.date, str]] = set()

        # Process in batches
        for batch_start in range(0, len(records), batch_size):
            batch = records[batch_start : batch_start + batch_size]
            pending_db_models: List[MarketPrice] = []

            for rec in batch:
                crop_key = rec.crop_code.strip().lower()
                crop_id = crops_map.get(crop_key)
                if not crop_id:
                    result.rejected_records += 1
                    if rec.crop_code not in result.unresolved_crops:
                        result.unresolved_crops.append(rec.crop_code)
                    handler.record_exception(
                        IngestionExceptionRecord(
                            raw_record=rec.model_dump(mode="json"),
                            error_code="UNRESOLVED_CROP_CODE",
                            rejection_reason=f"Crop code '{rec.crop_code}' does not exist in master crop registry.",
                        )
                    )
                    continue

                market_key = rec.market_code.strip().lower()
                market_id = markets_map.get(market_key)
                if not market_id:
                    result.rejected_records += 1
                    if rec.market_code not in result.unresolved_markets:
                        result.unresolved_markets.append(rec.market_code)
                    handler.record_exception(
                        IngestionExceptionRecord(
                            raw_record=rec.model_dump(mode="json"),
                            error_code="UNRESOLVED_MARKET_CODE",
                            rejection_reason=f"Market code '{rec.market_code}' does not exist in master market registry.",
                        )
                    )
                    continue

                # Record resolved
                result.resolved_records += 1

                # Idempotency / Duplicate Check
                unique_key = (crop_id, market_id, rec.variety, rec.reported_date, rec.source)

                # 1. Check intra-run cache
                if unique_key in seen_keys:
                    result.duplicate_records += 1
                    handler.record_exception(
                        IngestionExceptionRecord(
                            raw_record=rec.model_dump(mode="json"),
                            error_code="DUPLICATE_RECORD",
                            rejection_reason=(
                                f"Duplicate observation in current batch for {rec.crop_code} at "
                                f"{rec.market_code} on {rec.reported_date}."
                            ),
                        )
                    )
                    continue

                # 2. Check existing database records
                if self._is_database_duplicate(db, crop_id, market_id, rec.variety, rec.reported_date, rec.source):
                    result.duplicate_records += 1
                    handler.record_exception(
                        IngestionExceptionRecord(
                            raw_record=rec.model_dump(mode="json"),
                            error_code="DUPLICATE_RECORD",
                            rejection_reason=(
                                f"Observation already exists in database for {rec.crop_code} at "
                                f"{rec.market_code} on {rec.reported_date} (variety={rec.variety})."
                            ),
                        )
                    )
                    continue

                seen_keys.add(unique_key)

                # Statistical anomaly screening (if screener configured)
                rec_status = initial_verification_status
                rec_anomaly_reason = None

                if active_screener is not None:
                    screening = active_screener.screen_record(
                        db=db,
                        crop_id=crop_id,
                        market_id=market_id,
                        candidate=rec,
                        initial_status=initial_verification_status,
                    )
                    rec_status = screening.recommended_status
                    rec_anomaly_reason = screening.anomaly_reason
                    if screening.is_anomaly:
                        result.flagged_anomalies += 1

                if dry_run:
                    result.inserted_records += 1
                    continue

                # Build ORM model preserving verbatim provenance
                mp = MarketPrice(
                    crop_id=crop_id,
                    crop_name=rec.crop_name,
                    variety=rec.variety,
                    grade=rec.grade,
                    market_id=market_id,
                    market_name=rec.market_name,
                    district=rec.district,
                    min_price=rec.min_price,
                    max_price=rec.max_price,
                    modal_price=rec.modal_price,
                    unit=rec.unit,
                    currency=rec.currency,
                    arrival_volume=rec.arrival_volume,
                    arrival_unit=rec.arrival_unit or "Tonnes",
                    source=rec.source,
                    source_url=source_url or rec.source,
                    raw_reference_id=rec.raw_reference_id,
                    source_retrieved_at=retrieved_at,
                    reported_date=rec.reported_date,
                    verification_status=rec_status,
                    anomaly_reason=rec_anomaly_reason,
                    is_correction=False,
                )
                pending_db_models.append(mp)

            if dry_run:
                continue

            # Insert batch using savepoints for individual record isolation
            batch_success_count = 0
            for model in pending_db_models:
                savepoint = db.begin_nested()
                try:
                    db.add(model)
                    db.flush()
                    savepoint.commit()
                    batch_success_count += 1
                except IntegrityError as exc:
                    savepoint.rollback()
                    result.duplicate_records += 1
                    handler.record_exception(
                        IngestionExceptionRecord(
                            raw_record={
                                "crop_id": model.crop_id,
                                "market_id": model.market_id,
                                "variety": model.variety,
                                "reported_date": str(model.reported_date),
                                "source": model.source,
                            },
                            error_code="DATABASE_INTEGRITY_CONFLICT",
                            rejection_reason=f"Integrity conflict: {str(exc.orig)}",
                        )
                    )
                except Exception as exc:
                    savepoint.rollback()
                    result.rejected_records += 1
                    handler.record_exception(
                        IngestionExceptionRecord(
                            raw_record={"crop_id": model.crop_id, "market_id": model.market_id},
                            error_code="DATABASE_INSERT_ERROR",
                            rejection_reason=f"Database insertion failure: {str(exc)}",
                        )
                    )

            # Commit batch to PostgreSQL
            if batch_success_count > 0:
                try:
                    db.commit()
                    result.inserted_records += batch_success_count
                except Exception as exc:
                    db.rollback()
                    result.failed_batches += 1
                    logger.error(f"Failed committing batch transaction: {exc}")

        return result

