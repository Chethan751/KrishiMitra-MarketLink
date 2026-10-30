import datetime
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from backend.app.ingestion.mappings import DISTRICT_ALIASES, normalize_district
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice


def _resolve_district_targets(district: str) -> List[str]:
    """Resolves raw district search input into canonical name and all bidirectional regional aliases."""
    raw = district.strip().lower()
    targets = {raw}
    canonical, _ = normalize_district(district)
    if canonical:
        canon_lower = canonical.lower()
        targets.add(canon_lower)
        for alias, c_name in DISTRICT_ALIASES.items():
            if c_name.lower() == canon_lower:
                targets.add(alias.lower())
    return list(targets)


class PriceRepository:
    """
    Data access repository for Karnataka agricultural market prices.
    Executes optimized parameterized queries, windowed partitions for latest observations,
    and relationship eager-loading to prevent N+1 query patterns.
    """

    @staticmethod
    def get_by_id(db: Session, price_id: int) -> Optional[MarketPrice]:
        """Retrieve single price record with eagerly loaded crop and market relationships."""
        stmt = (
            select(MarketPrice)
            .options(
                joinedload(MarketPrice.crop),
                joinedload(MarketPrice.market),
            )
            .where(MarketPrice.id == price_id)
        )
        return db.scalar(stmt)

    @staticmethod
    def list_prices(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        crop_id: Optional[int] = None,
        market_id: Optional[int] = None,
        district: Optional[str] = None,
        variety: Optional[str] = None,
        grade: Optional[str] = None,
        reported_date_from: Optional[datetime.date] = None,
        reported_date_to: Optional[datetime.date] = None,
        verification_status: Optional[str] = "verified",
        include_superseded: bool = False,
        search: Optional[str] = None,
        sort_by: Optional[str] = "reported_date",
        sort_order: Optional[str] = "desc",
    ) -> Tuple[List[MarketPrice], int]:
        """
        Retrieves paginated price records with multi-dimensional filtering.
        Defaults to verified and non-superseded records only.
        District filtering is performed through the associated market's canonical district field
        and verbatim recorded district, resolving regional aliases (e.g. Tumkur -> Tumakuru, Bellary -> Ballari).
        """
        query = select(MarketPrice).options(
            joinedload(MarketPrice.crop),
            joinedload(MarketPrice.market),
        )

        if not include_superseded:
            query = query.where(MarketPrice.superseded_by_id.is_(None))

        if verification_status:
            query = query.where(MarketPrice.verification_status == verification_status)

        if crop_id is not None:
            query = query.where(MarketPrice.crop_id == crop_id)

        if market_id is not None:
            query = query.where(MarketPrice.market_id == market_id)

        is_market_joined = False

        if district and district.strip():
            targets = _resolve_district_targets(district)
            query = query.join(Market, MarketPrice.market_id == Market.id)
            is_market_joined = True
            query = query.where(
                or_(
                    func.lower(Market.district).in_(targets),
                    func.lower(MarketPrice.district).in_(targets),
                )
            )

        if variety and variety.strip():
            query = query.where(func.lower(MarketPrice.variety) == variety.strip().lower())

        if grade and grade.strip():
            query = query.where(func.lower(MarketPrice.grade) == grade.strip().lower())

        if reported_date_from:
            query = query.where(MarketPrice.reported_date >= reported_date_from)

        if reported_date_to:
            query = query.where(MarketPrice.reported_date <= reported_date_to)

        if search and search.strip():
            term = f"%{search.strip().lower()}%"
            query = query.outerjoin(Crop, MarketPrice.crop_id == Crop.id)
            if not is_market_joined:
                query = query.join(Market, MarketPrice.market_id == Market.id)
                is_market_joined = True
            query = query.where(
                or_(
                    func.lower(MarketPrice.crop_name).like(term),
                    func.lower(MarketPrice.market_name).like(term),
                    func.lower(MarketPrice.district).like(term),
                    func.lower(Crop.name).like(term),
                    func.lower(Crop.code).like(term),
                    Crop.kannada_name.like(f"%{search.strip()}%"),
                    func.lower(Market.name).like(term),
                    func.lower(Market.district).like(term),
                    Market.kannada_name.like(f"%{search.strip()}%"),
                )
            )

        # Dynamic Sorting
        order_col = MarketPrice.reported_date
        if sort_by == "modal_price":
            order_col = MarketPrice.modal_price
        elif sort_by == "crop_name":
            order_col = MarketPrice.crop_name
        elif sort_by == "market_name":
            order_col = MarketPrice.market_name

        if sort_order and sort_order.lower() == "asc":
            order_clauses = [order_col.asc(), MarketPrice.id.asc()]
        else:
            order_clauses = [order_col.desc(), MarketPrice.id.desc()]

        count_query = select(func.count()).select_from(query.order_by(None).subquery())
        total_count = db.scalar(count_query) or 0

        items = db.scalars(
            query.order_by(*order_clauses)
            .offset(skip)
            .limit(limit)
        ).unique().all()

        return list(items), total_count

    @staticmethod
    def get_latest_prices(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        district: Optional[str] = None,
        category: Optional[str] = None,
    ) -> Tuple[List[MarketPrice], int]:
        """
        Retrieves the latest verified, non-superseded price observation for each (crop, market) pair
        using standard SQL window function ROW_NUMBER().
        District filtering resolves through the associated market's canonical district field and aliases.
        """
        # Base filter for active verified prices
        base_filter = [
            MarketPrice.superseded_by_id.is_(None),
            MarketPrice.verification_status == "verified",
        ]

        # Subquery assigning row numbers partitioned by crop and market
        rn_col = func.row_number().over(
            partition_by=[MarketPrice.crop_id, MarketPrice.market_id],
            order_by=[MarketPrice.reported_date.desc(), MarketPrice.id.desc()],
        ).label("rn")

        subq_stmt = (
            select(
                MarketPrice.id.label("mp_id"),
                rn_col,
            )
            .where(*base_filter)
        )

        if district and district.strip():
            targets = _resolve_district_targets(district)
            subq_stmt = subq_stmt.join(Market, MarketPrice.market_id == Market.id).where(
                or_(
                    func.lower(Market.district).in_(targets),
                    func.lower(MarketPrice.district).in_(targets),
                )
            )

        if category:
            subq_stmt = subq_stmt.join(Crop, MarketPrice.crop_id == Crop.id).where(
                func.lower(Crop.category) == category.strip().lower()
            )

        ranked_subq = subq_stmt.subquery()

        # Main query joining subquery where rn == 1
        main_query = (
            select(MarketPrice)
            .join(ranked_subq, MarketPrice.id == ranked_subq.c.mp_id)
            .where(ranked_subq.c.rn == 1)
            .options(
                joinedload(MarketPrice.crop),
                joinedload(MarketPrice.market),
            )
        )

        count_query = select(func.count()).select_from(main_query.order_by(None).subquery())
        total_count = db.scalar(count_query) or 0

        items = db.scalars(
            main_query.order_by(MarketPrice.reported_date.desc(), MarketPrice.id.desc())
            .offset(skip)
            .limit(limit)
        ).unique().all()

        return list(items), total_count

    @staticmethod
    def get_latest_by_crop(
        db: Session,
        crop_id: int,
        district: Optional[str] = None,
    ) -> List[MarketPrice]:
        """
        Retrieves the latest verified price across all markets for a specific crop.
        District filtering resolves through the associated market's canonical district field and aliases.
        """
        base_filter = [
            MarketPrice.crop_id == crop_id,
            MarketPrice.superseded_by_id.is_(None),
            MarketPrice.verification_status == "verified",
        ]

        rn_col = func.row_number().over(
            partition_by=[MarketPrice.market_id],
            order_by=[MarketPrice.reported_date.desc(), MarketPrice.id.desc()],
        ).label("rn")

        if district and district.strip():
            targets = _resolve_district_targets(district)
            ranked_subq = (
                select(MarketPrice.id.label("mp_id"), rn_col)
                .join(Market, MarketPrice.market_id == Market.id)
                .where(
                    *base_filter,
                    or_(
                        func.lower(Market.district).in_(targets),
                        func.lower(MarketPrice.district).in_(targets),
                    ),
                )
                .subquery()
            )
        else:
            ranked_subq = (
                select(MarketPrice.id.label("mp_id"), rn_col)
                .where(*base_filter)
                .subquery()
            )

        query = (
            select(MarketPrice)
            .join(ranked_subq, MarketPrice.id == ranked_subq.c.mp_id)
            .where(ranked_subq.c.rn == 1)
            .options(
                joinedload(MarketPrice.crop),
                joinedload(MarketPrice.market),
            )
            .order_by(MarketPrice.modal_price.desc())
        )

        return list(db.scalars(query).unique().all())

    @staticmethod
    def get_latest_by_market(
        db: Session,
        market_id: int,
    ) -> List[MarketPrice]:
        """
        Retrieves the latest verified price across all crops for a specific market.
        """
        base_filter = [
            MarketPrice.market_id == market_id,
            MarketPrice.superseded_by_id.is_(None),
            MarketPrice.verification_status == "verified",
        ]

        rn_col = func.row_number().over(
            partition_by=[MarketPrice.crop_id],
            order_by=[MarketPrice.reported_date.desc(), MarketPrice.id.desc()],
        ).label("rn")

        ranked_subq = (
            select(MarketPrice.id.label("mp_id"), rn_col)
            .where(*base_filter)
            .subquery()
        )

        query = (
            select(MarketPrice)
            .join(ranked_subq, MarketPrice.id == ranked_subq.c.mp_id)
            .where(ranked_subq.c.rn == 1)
            .options(
                joinedload(MarketPrice.crop),
                joinedload(MarketPrice.market),
            )
            .order_by(MarketPrice.crop_name.asc())
        )

        return list(db.scalars(query).unique().all())

    @staticmethod
    def get_latest_for_crop_and_markets(
        db: Session,
        crop_id: int,
        market_ids: List[int],
        variety: Optional[str] = None,
        grade: Optional[str] = None,
    ) -> List[MarketPrice]:
        """
        Retrieves the latest verified price for a specific crop across candidate markets.
        Used for multi-market price comparison.
        """
        if not market_ids:
            return []

        base_filter = [
            MarketPrice.crop_id == crop_id,
            MarketPrice.market_id.in_(market_ids),
            MarketPrice.superseded_by_id.is_(None),
            MarketPrice.verification_status == "verified",
        ]
        if variety:
            base_filter.append(func.lower(MarketPrice.variety) == variety.strip().lower())
        if grade:
            base_filter.append(func.lower(MarketPrice.grade) == grade.strip().lower())

        rn_col = func.row_number().over(
            partition_by=[MarketPrice.market_id],
            order_by=[MarketPrice.reported_date.desc(), MarketPrice.id.desc()],
        ).label("rn")

        ranked_subq = (
            select(MarketPrice.id.label("mp_id"), rn_col)
            .where(*base_filter)
            .subquery()
        )

        query = (
            select(MarketPrice)
            .join(ranked_subq, MarketPrice.id == ranked_subq.c.mp_id)
            .where(ranked_subq.c.rn == 1)
            .options(
                joinedload(MarketPrice.crop),
                joinedload(MarketPrice.market),
            )
            .order_by(MarketPrice.modal_price.desc())
        )

        return list(db.scalars(query).unique().all())

    @staticmethod
    def get_history(
        db: Session,
        crop_id: int,
        market_id: int,
        date_from: datetime.date,
        date_to: datetime.date,
        variety: Optional[str] = None,
        grade: Optional[str] = None,
        include_superseded: bool = False,
    ) -> List[MarketPrice]:
        """
        Retrieves historical price observations for a given crop and market within date range.
        Ordered chronologically ascending for time-series charting.
        """
        query = (
            select(MarketPrice)
            .where(
                MarketPrice.crop_id == crop_id,
                MarketPrice.market_id == market_id,
                MarketPrice.reported_date >= date_from,
                MarketPrice.reported_date <= date_to,
            )
            .options(
                joinedload(MarketPrice.crop),
                joinedload(MarketPrice.market),
            )
        )

        if not include_superseded:
            query = query.where(
                MarketPrice.superseded_by_id.is_(None),
                MarketPrice.verification_status == "verified",
            )

        if variety:
            query = query.where(func.lower(MarketPrice.variety) == variety.strip().lower())

        if grade:
            query = query.where(func.lower(MarketPrice.grade) == grade.strip().lower())

        query = query.order_by(MarketPrice.reported_date.asc(), MarketPrice.id.asc())
        return list(db.scalars(query).unique().all())

    @staticmethod
    def get_review_queue(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        status_filter: Optional[str] = None,
    ) -> Tuple[List[MarketPrice], int]:
        """
        Retrieves unverified, pending, or flagged anomaly observations for administrative review.
        """
        query = select(MarketPrice).options(
            joinedload(MarketPrice.crop),
            joinedload(MarketPrice.market),
        )

        if status_filter:
            query = query.where(MarketPrice.verification_status == status_filter)
        else:
            query = query.where(
                MarketPrice.verification_status.in_(["pending_verification", "flagged_anomaly", "rejected"])
            )

        count_query = select(func.count()).select_from(query.order_by(None).subquery())
        total_count = db.scalar(count_query) or 0

        items = db.scalars(
            query.order_by(MarketPrice.ingestion_timestamp.desc(), MarketPrice.id.desc())
            .offset(skip)
            .limit(limit)
        ).unique().all()

        return list(items), total_count

    @staticmethod
    def detect_lineage_cycle(db: Session, candidate_record_id: int, target_replaced_id: int) -> bool:
        """
        Detects whether establishing candidate_record -> target_replaced creates a cycle.
        Traverses the replaces_record_id chain starting from target_replaced_id.
        Returns True if candidate_record_id is encountered (indicating a cycle), False otherwise.
        """
        if candidate_record_id == target_replaced_id:
            return True

        visited = {candidate_record_id}
        current_id = target_replaced_id
        max_hops = 50

        for _ in range(max_hops):
            if current_id in visited:
                return True
            visited.add(current_id)

            # Query predecessor
            stmt = select(MarketPrice.replaces_record_id).where(MarketPrice.id == current_id)
            predecessor_id = db.scalar(stmt)
            if predecessor_id is None:
                break
            current_id = predecessor_id

        return False

    @staticmethod
    def update_verification_status(
        db: Session,
        price_id: int,
        new_status: str,
        anomaly_reason: Optional[str] = None,
    ) -> Optional[MarketPrice]:
        """
        Updates the verification status of a market price observation during administrative review.
        """
        record = db.scalar(
            select(MarketPrice)
            .options(
                joinedload(MarketPrice.crop),
                joinedload(MarketPrice.market),
            )
            .where(MarketPrice.id == price_id)
        )
        if not record:
            return None

        record.verification_status = new_status
        if anomaly_reason is not None:
            record.anomaly_reason = anomaly_reason

        db.commit()
        db.refresh(record)
        return record


