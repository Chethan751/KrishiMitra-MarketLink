from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.app.models.market import Market, DistrictMarketCoverage


class MarketRepository:
    """
    Data access repository for Karnataka agricultural market entities.
    Executes parameterized queries supporting Unicode Kannada matching and geographic spatial queries.
    """

    @staticmethod
    def get_by_id(db: Session, market_id: int) -> Optional[Market]:
        """Retrieve single market by integer ID."""
        return db.scalar(select(Market).where(Market.id == market_id))

    @staticmethod
    def get_by_code(db: Session, code: str) -> Optional[Market]:
        """Retrieve single market by unique code slug."""
        clean_code = (code or "").strip().lower()
        return db.scalar(select(Market).where(func.lower(Market.code) == clean_code))

    @staticmethod
    def list_markets(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        district: Optional[str] = None,
        taluk: Optional[str] = None,
        market_type: Optional[str] = None,
        verification_status: Optional[str] = None,
        is_apmc_registered: Optional[bool] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Market], int]:
        """
        Retrieves paginated markets with optional multi-field filtering and keyword search.
        Returns (items, total_count).
        """
        query = select(Market)

        if is_active is not None:
            query = query.where(Market.is_active.is_(is_active))

        if is_apmc_registered is not None:
            query = query.where(Market.is_apmc_registered.is_(is_apmc_registered))

        if district:
            query = query.where(func.lower(Market.district) == district.strip().lower())

        if taluk:
            query = query.where(func.lower(Market.taluk) == taluk.strip().lower())

        if market_type:
            query = query.where(func.lower(Market.market_type) == market_type.strip().lower())

        if verification_status:
            query = query.where(func.lower(Market.verification_status) == verification_status.strip().lower())

        if search:
            clean_search = search.strip()
            pattern = f"%{clean_search}%"
            query = query.where(
                or_(
                    Market.name.ilike(pattern),
                    Market.code.ilike(pattern),
                    Market.district.ilike(pattern),
                    Market.kannada_name.contains(clean_search),
                )
            )

        count_query = select(func.count()).select_from(query.subquery())
        total_count = db.scalar(count_query) or 0

        items = db.scalars(query.order_by(Market.id.asc()).offset(skip).limit(limit)).all()
        return list(items), total_count

    @staticmethod
    def search(db: Session, query_str: str, limit: int = 50) -> List[Market]:
        """
        Searches active markets across English name, Kannada name, district, and code.
        """
        clean_query = query_str.strip()
        pattern = f"%{clean_query}%"

        stmt = (
            select(Market)
            .where(
                Market.is_active.is_(True),
                or_(
                    Market.name.ilike(pattern),
                    Market.code.ilike(pattern),
                    Market.district.ilike(pattern),
                    Market.kannada_name.contains(clean_query),
                ),
            )
            .order_by(Market.name.asc())
            .limit(limit)
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def get_district_aggregates(db: Session) -> List[Dict[str, Any]]:
        """
        Aggregates market metrics per district from documented markets,
        cross-referenced with district_market_coverage records if present.
        """
        stmt = (
            select(
                Market.district,
                func.count(Market.id).label("total_markets"),
                func.count(Market.id).filter(Market.market_type == "principal_market_yard").label("principal_yards_count"),
                func.count(Market.id).filter(Market.market_type == "sub_market_yard").label("sub_yards_count"),
                func.count(Market.id).filter(Market.is_apmc_registered.is_(True)).label("apmc_registered_count"),
            )
            .group_by(Market.district)
            .order_by(Market.district.asc())
        )
        results = db.execute(stmt).all()

        # Query explicit coverage records if populated
        coverage_records = {
            c.district.lower(): c
            for c in db.scalars(select(DistrictMarketCoverage)).all()
        }

        summaries = []
        for row in results:
            dist_name = row.district
            cov = coverage_records.get(dist_name.lower())

            if cov:
                status = cov.research_status
                notes = cov.coverage_notes or f"Documented APMC market records verified for {dist_name}."
            else:
                status = "verified" if row.total_markets > 0 else "not_yet_researched"
                notes = f"{row.total_markets} active agricultural market yard(s) verified in {dist_name}."

            summaries.append(
                {
                    "district": dist_name,
                    "total_markets": row.total_markets,
                    "principal_yards_count": row.principal_yards_count,
                    "sub_yards_count": row.sub_yards_count,
                    "apmc_registered_count": row.apmc_registered_count,
                    "research_status": status,
                    "coverage_notes": notes,
                }
            )
        return summaries

    @staticmethod
    def get_markets_with_coordinates(db: Session) -> List[Market]:
        """
        Retrieves all active markets that possess non-null latitude and longitude coordinates.
        Excludes markets with unknown coordinates from spatial calculations.
        """
        stmt = (
            select(Market)
            .where(
                Market.is_active.is_(True),
                Market.latitude.isnot(None),
                Market.longitude.isnot(None),
            )
        )
        return list(db.scalars(stmt).all())

