from typing import List, Optional, Tuple
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.app.models.crop import Crop


class CropRepository:
    """
    Data access repository for agricultural crop records.
    Provides parameterized queries preventing SQL injection and supporting Unicode Kannada characters.
    """

    @staticmethod
    def get_by_id(db: Session, crop_id: int) -> Optional[Crop]:
        """Retrieve a single crop record by its integer primary key ID."""
        return db.scalar(select(Crop).where(Crop.id == crop_id))

    @staticmethod
    def get_by_code(db: Session, code: str) -> Optional[Crop]:
        """Retrieve a single crop record by its unique slug code (case-insensitive)."""
        clean_code = code.strip().lower()
        return db.scalar(select(Crop).where(func.lower(Crop.code) == clean_code))

    @staticmethod
    def list_active(
        db: Session,
        skip: int = 0,
        limit: int = 20,
        category: Optional[str] = None,
        search: Optional[str] = None,
    ) -> Tuple[List[Crop], int]:
        """
        List active crops with optional category filtering, text search, and pagination.
        Returns a tuple of (items, total_count).
        """
        query = select(Crop).where(Crop.is_active.is_(True))

        if category:
            clean_category = category.strip().lower()
            query = query.where(func.lower(Crop.category) == clean_category)

        if search:
            clean_search = search.strip()
            pattern = f"%{clean_search}%"
            query = query.where(
                or_(
                    Crop.name.ilike(pattern),
                    Crop.code.ilike(pattern),
                    Crop.kannada_name.contains(clean_search),
                )
            )

        # Count total matching records
        count_query = select(func.count()).select_from(query.subquery())
        total_count = db.scalar(count_query) or 0

        # Retrieve paginated items ordered by ID
        items = db.scalars(query.order_by(Crop.id.asc()).offset(skip).limit(limit)).all()
        return list(items), total_count

    @staticmethod
    def search(db: Session, query_str: str, limit: int = 50) -> List[Crop]:
        """
        Performs multi-field search across English name, Kannada name, and crop code.
        """
        clean_query = query_str.strip()
        pattern = f"%{clean_query}%"

        stmt = (
            select(Crop)
            .where(
                Crop.is_active.is_(True),
                or_(
                    Crop.name.ilike(pattern),
                    Crop.code.ilike(pattern),
                    Crop.kannada_name.contains(clean_query),
                ),
            )
            .order_by(Crop.name.asc())
            .limit(limit)
        )
        return list(db.scalars(stmt).all())

