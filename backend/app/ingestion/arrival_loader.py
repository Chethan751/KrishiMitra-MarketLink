"""
KrishiMitra MarketLink — Arrival Database Ingestion Loader (Phase 7.2)

This module provides ArrivalIngestionLoader, a robust, idempotent database loader that
persists validated ParsedArrivalRecord observations into the market_arrivals table.

Key Capabilities:
  1. Master Entity Resolution: Resolves crop_code -> Crop.id and market_code -> Market.id.
  2. Idempotency & Duplicate Prevention: Accurately checks uniqueness invariants across
     both non-null and NULL variety records before insertion.
  3. Transaction Safety: Employs savepoints (begin_nested()) to insulate transactions against
     unexpected integrity errors, and commits in configurable batches.
  4. Dry Run Execution: Allows full validation, resolution, and duplicate detection without
     mutating database state.
  5. Audit Traceability: Routes unresolvable entities and duplicate records to the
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
from backend.app.models.arrival import MarketArrival
from backend.app.ingestion.arrival_parser import ParsedArrivalRecord
from backend.app.ingestion.exception_handler import IngestionExceptionHandler
from backend.app.ingestion.parser import IngestionExceptionRecord

logger = logging.getLogger(__name__)


class ArrivalLoaderResult(BaseModel):
    """Structured audit summary returned by ArrivalIngestionLoader."""
    total_records: int = Field(0, description="Total input arrival records inspected")
    resolved_records: int = Field(0, description="Records successfully resolved to crop and market IDs")
    inserted_records: int = Field(0, description="Records successfully persisted (or would be inserted in dry-run)")
    duplicate_records: int = Field(0, description="Duplicate observations skipped to preserve idempotency")
    rejected_records: int = Field(0, description="Records rejected due to resolution or constraint failures")
    unresolved_crops: List[str] = Field(default_factory=list, description="Unique unresolved crop codes")
    unresolved_markets: List[str] = Field(default_factory=list, description="Unique unresolved market codes")
    failed_batches: int = Field(0, description="Number of database transaction batches that failed commit")
    dry_run: bool = Field(False, description="Whether execution was a non-mutating dry run")


class ArrivalIngestionLoader:
    """
    Idempotent database loader for persisting validated commodity arrival observations.
    """

    def __init__(
        self,
        default_exception_handler: Optional[IngestionExceptionHandler] = None,
    ):
        self.default_exception_handler = default_exception_handler or IngestionExceptionHandler()

    def _preload_master_registries(self, db: Session) -> Tuple[Dict[str, int], Dict[str, int]]:
        """Preloads active crop and market slugs into in-memory lookup dictionaries."""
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
        Distinguishes NULL variety (uq_market_arrival_null_variety) from explicit varieties.
        """
        stmt = select(MarketArrival.id).where(
            MarketArrival.crop_id == crop_id,
            MarketArrival.market_id == market_id,
            MarketArrival.reported_date == reported_date,
            MarketArrival.source == source,
        )
        if variety is not None:
            stmt = stmt.where(MarketArrival.variety == variety)
        else:
            stmt = stmt.where(MarketArrival.variety.is_(None))

        return db.scalar(stmt) is not None

    def load_records(
        self,
        db: Session,
        records: List[ParsedArrivalRecord],
        batch_size: int = 100,
        dry_run: bool = False,
        source_url: Optional[str] = None,
        retrieval_timestamp: Optional[datetime.datetime] = None,
        verification_status: str = "pending_verification",
        exception_handler: Optional[IngestionExceptionHandler] = None,
    ) -> ArrivalLoaderResult:
        """
        Persists a batch of ParsedArrivalRecord instances into market_arrivals.
        """
        handler = exception_handler or self.default_exception_handler
        retrieved_at = retrieval_timestamp or datetime.datetime.now(datetime.timezone.utc)

        result = ArrivalLoaderResult(
            total_records=len(records),
            dry_run=dry_run,
        )

        if not records:
            return result

        crops_map, markets_map = self._preload_master_registries(db)
        unresolved_crops_set: Set[str] = set()
        unresolved_markets_set: Set[str] = set()

        # Batch-level in-memory deduplication tracking
        in_memory_seen: Set[Tuple[int, int, Optional[str], datetime.date, str]] = set()

        current_batch: List[MarketArrival] = []

        for record in records:
            norm_crop = record.crop_code.strip().lower()
            norm_market = record.market_code.strip().lower()

            crop_id = crops_map.get(norm_crop)
            if crop_id is None:
                unresolved_crops_set.add(record.crop_code)
                result.rejected_records += 1
                handler.record_exception(
                    IngestionExceptionRecord(
                        raw_record=record.model_dump(mode="json"),
                        error_code="UNRESOLVED_CROP_CODE",
                        rejection_reason=f"Crop code '{record.crop_code}' does not match any active Master crop",
                    )
                )
                continue

            market_id = markets_map.get(norm_market)
            if market_id is None:
                unresolved_markets_set.add(record.market_code)
                result.rejected_records += 1
                handler.record_exception(
                    IngestionExceptionRecord(
                        raw_record=record.model_dump(mode="json"),
                        error_code="UNRESOLVED_MARKET_CODE",
                        rejection_reason=f"Market code '{record.market_code}' does not match any active Master market",
                    )
                )
                continue

            result.resolved_records += 1

            dedup_key = (crop_id, market_id, record.variety, record.reported_date, record.source)

            # In-memory batch duplicate check
            if dedup_key in in_memory_seen:
                result.duplicate_records += 1
                handler.record_exception(
                    IngestionExceptionRecord(
                        raw_record=record.model_dump(mode="json"),
                        error_code="BATCH_DUPLICATE_ARRIVAL",
                        rejection_reason=f"Duplicate arrival observation inside the same input stream: {dedup_key}",
                    )
                )
                continue

            # Database duplicate check
            if self._is_database_duplicate(
                db=db,
                crop_id=crop_id,
                market_id=market_id,
                variety=record.variety,
                reported_date=record.reported_date,
                source=record.source,
            ):
                result.duplicate_records += 1
                handler.record_exception(
                    IngestionExceptionRecord(
                        raw_record=record.model_dump(mode="json"),
                        error_code="DATABASE_DUPLICATE_ARRIVAL",
                        rejection_reason=f"Arrival record already exists in database for {dedup_key}",
                    )
                )
                continue

            in_memory_seen.add(dedup_key)

            arrival_entity = MarketArrival(
                crop_id=crop_id,
                crop_name=record.crop_name,
                variety=record.variety,
                market_id=market_id,
                market_name=record.market_name,
                district=record.district,
                reported_date=record.reported_date,
                arrival_quantity=record.arrival_quantity,
                arrival_unit=record.arrival_unit,
                source=record.source,
                source_url=record.source_url or source_url,
                raw_reference_id=record.raw_reference_id,
                source_retrieved_at=retrieved_at,
                verification_status=verification_status,
                data_quality_status=record.data_quality_status,
                notes=record.notes,
            )

            current_batch.append(arrival_entity)

            # Batch flush if limit reached
            if len(current_batch) >= batch_size:
                self._flush_batch(
                    db=db,
                    batch=current_batch,
                    result=result,
                    dry_run=dry_run,
                    handler=handler,
                )
                current_batch = []

        # Flush remaining records
        if current_batch:
            self._flush_batch(
                db=db,
                batch=current_batch,
                result=result,
                dry_run=dry_run,
                handler=handler,
            )

        result.unresolved_crops = sorted(list(unresolved_crops_set))
        result.unresolved_markets = sorted(list(unresolved_markets_set))

        return result

    def _flush_batch(
        self,
        db: Session,
        batch: List[MarketArrival],
        result: ArrivalLoaderResult,
        dry_run: bool,
        handler: IngestionExceptionHandler,
    ) -> None:
        """Flushes a batch of MarketArrival objects using transactional savepoints."""
        if dry_run:
            result.inserted_records += len(batch)
            return

        try:
            with db.begin_nested():
                db.add_all(batch)
                db.flush()
            db.commit()
            result.inserted_records += len(batch)
        except IntegrityError as exc:
            db.rollback()
            result.failed_batches += 1
            logger.warning(f"Batch insert encountered integrity violation. Falling back to single-record recovery: {exc}")
            self._recover_single_records(db, batch, result, handler)
        except Exception as exc:
            db.rollback()
            result.failed_batches += 1
            result.rejected_records += len(batch)
            logger.error(f"Unexpected batch insert failure: {exc}")
            handler.record_exception(
                IngestionExceptionRecord(
                    raw_record={"batch_count": len(batch)},
                    error_code="BATCH_TRANSACTION_FAILURE",
                    rejection_reason=str(exc),
                )
            )

    def _recover_single_records(
        self,
        db: Session,
        batch: List[MarketArrival],
        result: ArrivalLoaderResult,
        handler: IngestionExceptionHandler,
    ) -> None:
        """Isolates failing records within a failed batch so valid records are safely saved."""
        for item in batch:
            try:
                with db.begin_nested():
                    db.add(item)
                    db.flush()
                db.commit()
                result.inserted_records += 1
            except IntegrityError as exc:
                db.rollback()
                result.duplicate_records += 1
                handler.record_exception(
                    IngestionExceptionRecord(
                        raw_record={"crop_id": item.crop_id, "market_id": item.market_id, "date": str(item.reported_date)},
                        error_code="INDIVIDUAL_INTEGRITY_VIOLATION",
                        rejection_reason=str(exc),
                    )
                )
            except Exception as exc:
                db.rollback()
                result.rejected_records += 1
                handler.record_exception(
                    IngestionExceptionRecord(
                        raw_record={"crop_id": item.crop_id, "market_id": item.market_id, "date": str(item.reported_date)},
                        error_code="INDIVIDUAL_INSERT_FAILURE",
                        rejection_reason=str(exc),
                    )
                )
