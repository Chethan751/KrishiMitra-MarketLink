import math
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models.market import Market
from backend.app.repositories.market_repository import MarketRepository
from backend.app.schemas.market import (
    DistrictListResponse,
    DistrictSummaryItem,
    MarketListResponse,
    MarketNearbyResponse,
    MarketPaginationMetadata,
    MarketResponse,
    MarketSearchResponse,
)


def calculate_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Computes straight-line geodetic distance (in kilometres) between two coordinates
    using the spherical Haversine formula on Earth's mean radius (6371.0 km).
    """
    earth_radius_km = 6371.0

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2)
    )
    # Clamp to avoid precision out-of-range for antipodal coordinates
    a = min(1.0, max(0.0, a))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    return earth_radius_km * c


class MarketService:
    """
    Business service layer managing market discovery, spatial distance calculations,
    bounds validation, and district coverage summaries.
    """

    def __init__(self, repository: MarketRepository = MarketRepository()):
        self.repo = repository

    def get_market_by_id(self, db: Session, market_id: int) -> Market:
        """Retrieves a market by integer primary key or raises HTTP 404."""
        market = self.repo.get_by_id(db, market_id)
        if not market:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Market with ID {market_id} not found."
            )
        return market

    def get_market_by_code(self, db: Session, code: str) -> Market:
        """Retrieves a market by its unique code slug or raises HTTP 404."""
        clean_code = (code or "").strip()
        if not clean_code:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Market code parameter cannot be empty."
            )
        market = self.repo.get_by_code(db, clean_code)
        if not market:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Market with code '{clean_code}' not found."
            )
        return market

    def list_markets(
        self,
        db: Session,
        page: int = 1,
        page_size: int = 20,
        district: Optional[str] = None,
        taluk: Optional[str] = None,
        market_type: Optional[str] = None,
        verification_status: Optional[str] = None,
        is_apmc_registered: Optional[bool] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> MarketListResponse:
        """Lists markets with pagination, filtering, and optional search."""
        if page < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Page number must be an integer >= 1."
            )
        if page_size < 1 or page_size > 100:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Page size must be between 1 and 100."
            )

        skip = (page - 1) * page_size
        items, total_count = self.repo.list_markets(
            db=db,
            skip=skip,
            limit=page_size,
            district=district,
            taluk=taluk,
            market_type=market_type,
            verification_status=verification_status,
            is_apmc_registered=is_apmc_registered,
            is_active=is_active,
            search=search,
        )

        total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0
        has_next = page < total_pages
        has_previous = page > 1 and page <= total_pages + 1

        pagination = MarketPaginationMetadata(
            total=total_count,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=has_next,
            has_previous=has_previous,
        )

        return MarketListResponse(
            items=[MarketResponse.model_validate(m) for m in items],
            pagination=pagination,
        )

    def search_markets(
        self,
        db: Session,
        query: str,
        limit: int = 50,
    ) -> MarketSearchResponse:
        """Searches active markets across English name, Kannada name, district, and code."""
        clean_query = (query or "").strip()
        if not clean_query:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Search query 'q' cannot be empty or whitespace."
            )
        if len(clean_query) > 100:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Search query 'q' cannot exceed 100 characters."
            )

        items = self.repo.search(db, query_str=clean_query, limit=limit)
        return MarketSearchResponse(
            query=clean_query,
            total=len(items),
            items=[MarketResponse.model_validate(m) for m in items],
        )

    def list_districts(self, db: Session) -> DistrictListResponse:
        """Returns district summaries and market counts with research coverage status."""
        summaries = self.repo.get_district_aggregates(db)
        items = [DistrictSummaryItem(**s) for s in summaries]
        return DistrictListResponse(
            total_districts=len(items),
            items=items,
        )

    def find_nearby_markets(
        self,
        db: Session,
        latitude: float,
        longitude: float,
        radius_km: float = 50.0,
        limit: int = 20,
    ) -> List[MarketNearbyResponse]:
        """
        Discovers nearby markets within radius_km.
        Validates spatial bounds, calculates Haversine distance, excludes markets with NULL coordinates,
        and sorts nearest-first with explicit straight-line distance labelling.
        """
        if latitude < -90.0 or latitude > 90.0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Latitude must be between -90.0 and 90.0. Received {latitude}."
            )
        if longitude < -180.0 or longitude > 180.0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Longitude must be between -180.0 and 180.0. Received {longitude}."
            )
        if radius_km <= 0.0 or radius_km > 500.0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Radius radius_km must be > 0 and <= 500 km. Received {radius_km}."
            )
        if limit < 1 or limit > 100:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Limit must be between 1 and 100."
            )

        candidates = self.repo.get_markets_with_coordinates(db)
        nearby_results = []

        for market in candidates:
            if market.latitude is None or market.longitude is None:
                continue

            dist = calculate_haversine_distance(
                lat1=latitude,
                lon1=longitude,
                lat2=float(market.latitude),
                lon2=float(market.longitude),
            )

            if dist <= radius_km:
                nearby_results.append((dist, market))

        # Sort nearest first
        nearby_results.sort(key=lambda x: x[0])
        sliced = nearby_results[:limit]

        output = []
        for dist, market in sliced:
            m_resp = MarketResponse.model_validate(market)
            nearby_item = MarketNearbyResponse(
                **m_resp.model_dump(),
                distance_km=round(dist, 2),
                distance_type="straight_line",
                distance_note="Straight-line geodetic distance, not road travel distance."
            )
            output.append(nearby_item)

        return output

