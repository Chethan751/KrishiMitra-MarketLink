import math
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models.crop import Crop
from backend.app.repositories.crop_repository import CropRepository
from backend.app.schemas.crop import (
    CropListResponse,
    CropPaginationMetadata,
    CropResponse,
    CropSearchResponse,
)


class CropService:
    """
    Business service layer managing crop validation, business constraints,
    search formatting, and pagination calculations.
    """

    def __init__(self, repository: CropRepository = CropRepository()):
        self.repo = repository

    def get_crop_by_id(self, db: Session, crop_id: int) -> Crop:
        """
        Retrieves a crop by primary key ID or raises HTTP 404.
        """
        crop = self.repo.get_by_id(db, crop_id)
        if not crop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Crop with ID {crop_id} not found."
            )
        return crop

    def get_crop_by_code(self, db: Session, code: str) -> Crop:
        """
        Retrieves a crop by its unique code slug or raises HTTP 404.
        """
        clean_code = (code or "").strip()
        if not clean_code:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Crop code parameter cannot be empty."
            )
        crop = self.repo.get_by_code(db, clean_code)
        if not crop:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Crop with code '{clean_code}' not found."
            )
        return crop

    def list_crops(
        self,
        db: Session,
        page: int = 1,
        page_size: int = 20,
        category: Optional[str] = None,
        search: Optional[str] = None,
    ) -> CropListResponse:
        """
        Lists active crops with pagination, optional category filter, and optional search.
        """
        if page < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Page number must be an integer greater than or equal to 1."
            )
        if page_size < 1 or page_size > 100:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Page size must be between 1 and 100 records."
            )

        skip = (page - 1) * page_size
        items, total_count = self.repo.list_active(
            db, skip=skip, limit=page_size, category=category, search=search
        )

        total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0
        has_next = page < total_pages
        has_previous = page > 1 and page <= total_pages + 1

        pagination = CropPaginationMetadata(
            total=total_count,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=has_next,
            has_previous=has_previous,
        )

        return CropListResponse(
            items=[CropResponse.model_validate(c) for c in items],
            pagination=pagination,
        )

    def search_crops(
        self,
        db: Session,
        query: str,
        limit: int = 50,
    ) -> CropSearchResponse:
        """
        Searches active crops across English name, Kannada name, and crop code.
        Validates query constraints (non-empty, maximum length 100).
        """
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
        return CropSearchResponse(
            query=clean_query,
            total=len(items),
            items=[CropResponse.model_validate(c) for c in items],
        )

