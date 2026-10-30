import datetime
from decimal import Decimal
import math
from typing import List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.repositories.crop_repository import CropRepository
from backend.app.repositories.market_repository import MarketRepository
from backend.app.repositories.price_repository import PriceRepository
from backend.app.schemas.price import (
    MarketPriceResponse,
    PriceCropBrief,
    PriceMarketBrief,
    PriceFreshnessResponse,
    PriceListResponse,
    PricePaginationMetadata,
    PriceComparisonItem,
    PriceComparisonResponse,
    PriceHistoricalItem,
    PriceHistoricalResponse,
)


def compute_price_freshness(
    reported_date: datetime.date,
    as_of: Optional[datetime.date] = None,
) -> PriceFreshnessResponse:
    """
    Computes dynamic freshness status based on calendar days elapsed since official reported date.
    - Fresh: <= 1 day elapsed (🟢 Fresh / ಇಂದಿನ ದರ)
    - Delayed: 2 to 4 days elapsed (🟡 Delayed / ವಿಳಂಬಿತ ದರ)
    - Stale: > 4 days elapsed (🔴 Stale / ಹಳೆಯ ದರ)
    """
    if as_of is None:
        as_of = datetime.date.today()

    days_elapsed = (as_of - reported_date).days
    if days_elapsed < 0:
        days_elapsed = 0

    if days_elapsed <= 1:
        freshness_status = "fresh"
        badge = "🟢 Fresh"
        kannada_label = "ಇಂದಿನ ದರ"
    elif 2 <= days_elapsed <= 4:
        freshness_status = "delayed"
        badge = "🟡 Delayed"
        kannada_label = "ವಿಳಂಬಿತ ದರ"
    else:
        freshness_status = "stale"
        badge = "🔴 Stale"
        kannada_label = "ಹಳೆಯ ದರ"

    return PriceFreshnessResponse(
        status=freshness_status,
        badge=badge,
        kannada_label=kannada_label,
        days_elapsed=days_elapsed,
        calculation_method="calendar_days",
        as_of_date=as_of,
    )


class PriceService:
    """
    Business service layer managing market price discovery, cross-mandi comparisons,
    historical trend aggregations, and verification lifecycle policies.
    """

    def __init__(
        self,
        price_repository: PriceRepository = PriceRepository(),
        crop_repository: CropRepository = CropRepository(),
        market_repository: MarketRepository = MarketRepository(),
    ):
        self.price_repo = price_repository
        self.crop_repo = crop_repository
        self.market_repo = market_repository

    def _to_price_response(
        self,
        mp: MarketPrice,
        as_of: Optional[datetime.date] = None,
    ) -> MarketPriceResponse:
        """Serializes a MarketPrice entity and eager relationships into MarketPriceResponse."""
        freshness = compute_price_freshness(mp.reported_date, as_of)

        crop_brief = None
        crop_code = None
        if mp.crop:
            crop_code = mp.crop.code
            crop_brief = PriceCropBrief(
                id=mp.crop.id,
                code=mp.crop.code,
                name=mp.crop.name,
                kannada_name=mp.crop.kannada_name,
                category=mp.crop.category,
            )

        market_brief = None
        market_code = None
        if mp.market:
            market_code = mp.market.code
            market_brief = PriceMarketBrief(
                id=mp.market.id,
                code=mp.market.code,
                name=mp.market.name,
                kannada_name=mp.market.kannada_name,
                district=mp.market.district,
                taluk=mp.market.taluk,
            )

        return MarketPriceResponse(
            id=mp.id,
            crop_id=mp.crop_id,
            market_id=mp.market_id,
            crop_code=crop_code,
            market_code=market_code,
            crop_name=mp.crop_name,
            variety=mp.variety,
            grade=mp.grade,
            market_name=mp.market_name,
            district=mp.district,
            min_price=mp.min_price,
            max_price=mp.max_price,
            modal_price=mp.modal_price,
            unit=mp.unit,
            currency=mp.currency,
            arrival_volume=mp.arrival_volume,
            arrival_unit=mp.arrival_unit,
            source=mp.source,
            source_url=mp.source_url,
            source_retrieved_at=mp.source_retrieved_at,
            reported_date=mp.reported_date,
            verification_status=mp.verification_status,
            raw_reference_id=mp.raw_reference_id,
            anomaly_reason=mp.anomaly_reason,
            is_correction=mp.is_correction,
            replaces_record_id=mp.replaces_record_id,
            superseded_by_id=mp.superseded_by_id,
            ingestion_timestamp=mp.ingestion_timestamp,
            freshness=freshness,
            crop=crop_brief,
            market=market_brief,
        )

    def list_prices(
        self,
        db: Session,
        page: int = 1,
        page_size: int = 20,
        crop_code: Optional[str] = None,
        market_code: Optional[str] = None,
        district: Optional[str] = None,
        variety: Optional[str] = None,
        grade: Optional[str] = None,
        date_from: Optional[datetime.date] = None,
        date_to: Optional[datetime.date] = None,
        reported_date_from: Optional[datetime.date] = None,
        reported_date_to: Optional[datetime.date] = None,
        verification_status: Optional[str] = "verified",
        include_superseded: bool = False,
        search: Optional[str] = None,
        sort_by: Optional[str] = "reported_date",
        sort_order: Optional[str] = "desc",
        as_of: Optional[datetime.date] = None,
    ) -> PriceListResponse:
        """
        Retrieves paginated price records matching query criteria.
        Farmer-facing queries default to verified, non-superseded observations only.
        Composes filters using strict logical AND conditions.
        """
        eff_date_from = date_from or reported_date_from
        eff_date_to = date_to or reported_date_to

        if eff_date_from and eff_date_to and eff_date_from > eff_date_to:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid date range: date_from must be on or before date_to",
            )

        crop_id = None
        if crop_code:
            crop = self.crop_repo.get_by_code(db, crop_code)
            if not crop:
                return PriceListResponse(
                    items=[],
                    pagination=PricePaginationMetadata(
                        total=0,
                        page=page,
                        page_size=page_size,
                        total_pages=0,
                        has_next=False,
                        has_previous=False,
                    ),
                )
            crop_id = crop.id

        market_id = None
        if market_code:
            market = self.market_repo.get_by_code(db, market_code)
            if not market:
                return PriceListResponse(
                    items=[],
                    pagination=PricePaginationMetadata(
                        total=0,
                        page=page,
                        page_size=page_size,
                        total_pages=0,
                        has_next=False,
                        has_previous=False,
                    ),
                )
            market_id = market.id

        skip = (page - 1) * page_size
        items, total = self.price_repo.list_prices(
            db=db,
            skip=skip,
            limit=page_size,
            crop_id=crop_id,
            market_id=market_id,
            district=district,
            variety=variety,
            grade=grade,
            reported_date_from=eff_date_from,
            reported_date_to=eff_date_to,
            verification_status=verification_status,
            include_superseded=include_superseded,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
        )

        total_pages = math.ceil(total / page_size) if total > 0 else 0
        pagination = PricePaginationMetadata(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1 and total_pages > 0,
        )

        response_items = [self._to_price_response(mp, as_of) for mp in items]
        return PriceListResponse(items=response_items, pagination=pagination)

    def get_latest_prices(
        self,
        db: Session,
        page: int = 1,
        page_size: int = 20,
        district: Optional[str] = None,
        category: Optional[str] = None,
        as_of: Optional[datetime.date] = None,
    ) -> PriceListResponse:
        """
        Retrieves the latest verified price for each (crop, market) pair across Karnataka.
        """
        skip = (page - 1) * page_size
        items, total = self.price_repo.get_latest_prices(
            db=db,
            skip=skip,
            limit=page_size,
            district=district,
            category=category,
        )

        total_pages = math.ceil(total / page_size) if total > 0 else 0
        pagination = PricePaginationMetadata(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1 and total_pages > 0,
        )

        response_items = [self._to_price_response(mp, as_of) for mp in items]
        return PriceListResponse(items=response_items, pagination=pagination)

    def get_latest_for_crop(
        self,
        db: Session,
        crop_code: str,
        district: Optional[str] = None,
        as_of: Optional[datetime.date] = None,
    ) -> List[MarketPriceResponse]:
        """
        Retrieves the newest verified prices across all markets reporting prices for a crop.
        Sorted by modal_price descending to highlight best realization opportunities.
        """
        crop = self.crop_repo.get_by_code(db, crop_code)
        if not crop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Crop with code '{crop_code}' not found.",
            )

        items = self.price_repo.get_latest_by_crop(db, crop.id, district=district)
        return [self._to_price_response(mp, as_of) for mp in items]

    def get_latest_for_market(
        self,
        db: Session,
        market_code: str,
        as_of: Optional[datetime.date] = None,
    ) -> List[MarketPriceResponse]:
        """
        Retrieves the newest verified prices across all crops reported by a specific market.
        Sorted alphabetically by crop name.
        """
        market = self.market_repo.get_by_code(db, market_code)
        if not market:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Market with code '{market_code}' not found.",
            )

        items = self.price_repo.get_latest_by_market(db, market.id)
        return [self._to_price_response(mp, as_of) for mp in items]

    def compare_prices(
        self,
        db: Session,
        crop_code: str,
        market_codes: List[str],
        variety: Optional[str] = None,
        grade: Optional[str] = None,
        as_of: Optional[datetime.date] = None,
    ) -> PriceComparisonResponse:
        """
        Compares latest verified prices of a crop across candidate markets.
        Enforces commodity, unit, and currency compatibility invariants.
        Flags best modal price in the set.
        """
        crop = self.crop_repo.get_by_code(db, crop_code)
        if not crop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Crop with code '{crop_code}' not found.",
            )

        # Clean and deduplicate market codes while preserving input order
        clean_codes = []
        for c in market_codes:
            code = c.strip().lower()
            if code and code not in clean_codes:
                clean_codes.append(code)

        if not clean_codes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="At least one valid market code must be provided for comparison.",
            )

        # Validate markets
        markets_map = {}
        for code in clean_codes:
            m = self.market_repo.get_by_code(db, code)
            if not m:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Market with code '{code}' not found.",
                )
            markets_map[m.id] = m

        items = self.price_repo.get_latest_for_crop_and_markets(
            db=db,
            crop_id=crop.id,
            market_ids=list(markets_map.keys()),
            variety=variety,
            grade=grade,
        )

        if not items:
            return PriceComparisonResponse(
                crop_code=crop.code,
                crop_name=crop.name,
                kannada_name=crop.kannada_name,
                variety=variety,
                grade=grade,
                unit="₹/Quintal",
                currency="INR",
                total_compared=0,
                markets=[],
            )

        # Enforce unit and currency compatibility
        units_found = {item.unit for item in items}
        currencies_found = {item.currency for item in items}

        if len(units_found) > 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot compare prices with mismatched units: {sorted(list(units_found))}. Unit normalization required.",
            )
        if len(currencies_found) > 1:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot compare prices with mismatched currencies: {sorted(list(currencies_found))}.",
            )

        unit = list(units_found)[0]
        currency = list(currencies_found)[0]

        max_modal = max(item.modal_price for item in items)

        comparison_items = []
        for item in items:
            m = markets_map.get(item.market_id) or item.market
            freshness = compute_price_freshness(item.reported_date, as_of)
            comparison_items.append(
                PriceComparisonItem(
                    market_id=item.market_id,
                    market_code=m.code if m else str(item.market_id),
                    market_name=item.market_name,
                    district=item.district,
                    variety=item.variety,
                    grade=item.grade,
                    min_price=item.min_price,
                    max_price=item.max_price,
                    modal_price=item.modal_price,
                    unit=item.unit,
                    currency=item.currency,
                    reported_date=item.reported_date,
                    source=item.source,
                    freshness=freshness,
                    verification_status=item.verification_status,
                    is_best_price=(item.modal_price == max_modal),
                )
            )

        # Sort by modal_price descending
        comparison_items.sort(key=lambda x: x.modal_price, reverse=True)

        return PriceComparisonResponse(
            crop_code=crop.code,
            crop_name=crop.name,
            kannada_name=crop.kannada_name,
            variety=variety,
            grade=grade,
            unit=unit,
            currency=currency,
            total_compared=len(comparison_items),
            markets=comparison_items,
        )

    def get_history(
        self,
        db: Session,
        crop_code: str,
        market_code: str,
        date_from: datetime.date,
        date_to: datetime.date,
        variety: Optional[str] = None,
        grade: Optional[str] = None,
        include_superseded: bool = False,
        as_of: Optional[datetime.date] = None,
    ) -> PriceHistoricalResponse:
        """
        Retrieves chronological price observations for a given crop and market within date range.
        Computes summary statistics (min, max, average modal price).
        """
        if date_from > date_to:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"date_from ({date_from}) cannot be after date_to ({date_to}).",
            )

        crop = self.crop_repo.get_by_code(db, crop_code)
        if not crop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Crop with code '{crop_code}' not found.",
            )

        market = self.market_repo.get_by_code(db, market_code)
        if not market:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Market with code '{market_code}' not found.",
            )

        items = self.price_repo.get_history(
            db=db,
            crop_id=crop.id,
            market_id=market.id,
            date_from=date_from,
            date_to=date_to,
            variety=variety,
            grade=grade,
            include_superseded=include_superseded,
        )

        history_items = []
        modal_values: List[Decimal] = []

        for item in items:
            modal_values.append(item.modal_price)
            freshness = compute_price_freshness(item.reported_date, as_of)
            history_items.append(
                PriceHistoricalItem(
                    id=item.id,
                    reported_date=item.reported_date,
                    min_price=item.min_price,
                    max_price=item.max_price,
                    modal_price=item.modal_price,
                    arrival_volume=item.arrival_volume,
                    arrival_unit=item.arrival_unit,
                    source=item.source,
                    freshness=freshness,
                    verification_status=item.verification_status,
                    is_correction=item.is_correction,
                    superseded_by_id=item.superseded_by_id,
                )
            )

        min_modal = min(modal_values) if modal_values else None
        max_modal = max(modal_values) if modal_values else None
        avg_modal = (
            round(sum(modal_values) / Decimal(len(modal_values)), 2)
            if modal_values
            else None
        )

        unit = items[0].unit if items else "₹/Quintal"
        currency = items[0].currency if items else "INR"

        return PriceHistoricalResponse(
            crop_code=crop.code,
            crop_name=crop.name,
            market_code=market.code,
            market_name=market.name,
            district=market.district,
            variety=variety,
            grade=grade,
            unit=unit,
            currency=currency,
            date_from=date_from,
            date_to=date_to,
            total_observations=len(history_items),
            min_recorded_modal=min_modal,
            max_recorded_modal=max_modal,
            avg_recorded_modal=avg_modal,
            items=history_items,
        )

    def get_price_by_id(
        self,
        db: Session,
        price_id: int,
        as_of: Optional[datetime.date] = None,
    ) -> MarketPriceResponse:
        """Retrieves a single price record by primary key or raises HTTP 404."""
        mp = self.price_repo.get_by_id(db, price_id)
        if not mp:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Market price observation with ID {price_id} not found.",
            )
        return self._to_price_response(mp, as_of)

    def get_review_queue(
        self,
        db: Session,
        page: int = 1,
        page_size: int = 20,
        status_filter: Optional[str] = None,
        as_of: Optional[datetime.date] = None,
    ) -> PriceListResponse:
        """
        Retrieves unverified, pending, or flagged anomaly observations for administrative review.
        """
        skip = (page - 1) * page_size
        items, total = self.price_repo.get_review_queue(
            db=db,
            skip=skip,
            limit=page_size,
            status_filter=status_filter,
        )

        total_pages = math.ceil(total / page_size) if total > 0 else 0
        pagination = PricePaginationMetadata(
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1 and total_pages > 0,
        )

        response_items = [self._to_price_response(mp, as_of) for mp in items]
        return PriceListResponse(items=response_items, pagination=pagination)

    def validate_correction_lineage(
        self,
        db: Session,
        candidate_record_id: int,
        target_replaced_id: int,
    ) -> None:
        """
        Validates that establishing a correction pointer between candidate_record_id and
        target_replaced_id does not form a self-referential or multi-hop cycle.
        Raises HTTP 400 if a cycle is detected.
        """
        if self.price_repo.detect_lineage_cycle(db, candidate_record_id, target_replaced_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cycle detected in price correction lineage between record {candidate_record_id} and record {target_replaced_id}.",
            )

    def approve_price(
        self,
        db: Session,
        price_id: int,
        as_of: Optional[datetime.date] = None,
    ) -> MarketPriceResponse:
        """
        Approves an unverified or flagged price observation, transitioning it to 'verified'.
        """
        record = self.price_repo.get_by_id(db=db, price_id=price_id)
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Market price observation with ID {price_id} not found.",
            )

        updated = self.price_repo.update_verification_status(
            db=db,
            price_id=price_id,
            new_status="verified",
        )
        return self._to_price_response(updated, as_of)

    def reject_price(
        self,
        db: Session,
        price_id: int,
        rejection_reason: str,
        as_of: Optional[datetime.date] = None,
    ) -> MarketPriceResponse:
        """
        Rejects an unverified or anomalous observation, recording the mandatory audit explanation.
        """
        record = self.price_repo.get_by_id(db=db, price_id=price_id)
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Market price observation with ID {price_id} not found.",
            )

        updated = self.price_repo.update_verification_status(
            db=db,
            price_id=price_id,
            new_status="rejected",
            anomaly_reason=rejection_reason,
        )
        return self._to_price_response(updated, as_of)


