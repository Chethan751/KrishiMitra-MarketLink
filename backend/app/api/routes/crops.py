from typing import Optional
from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from backend.app.db.session import get_db
from backend.app.schemas.crop import (
    CropListResponse,
    CropResponse,
    CropSearchResponse,
)
from backend.app.services.crop_service import CropService

router = APIRouter(prefix="/crops", tags=["crops"])


def get_crop_service() -> CropService:
    """Dependency provider for CropService."""
    return CropService()


@router.get(
    "",
    response_model=CropListResponse,
    summary="List active crops with pagination and filtering",
    description="Returns a paginated list of active agricultural crops with total counts, category filter, and search.",
)
def list_crops(
    page: int = Query(1, ge=1, description="Page number starting at 1"),
    page_size: int = Query(20, ge=1, le=100, description="Number of items per page (1-100)"),
    category: Optional[str] = Query(None, description="Filter by crop category (e.g. 'cereals', 'pulses', 'oilseeds', 'horticulture', 'commercial_crops')"),
    search: Optional[str] = Query(None, description="Optional text search across crop name, code, or Kannada name"),
    db: Session = Depends(get_db),
    service: CropService = Depends(get_crop_service),
) -> CropListResponse:
    return service.list_crops(
        db=db,
        page=page,
        page_size=page_size,
        category=category,
        search=search,
    )


@router.get(
    "/search",
    response_model=CropSearchResponse,
    summary="Search crops across English name, Kannada name, and code",
    description="Searches active crops by query string 'q'. Matches case-insensitively across English names, crop codes, and Unicode Kannada names.",
)
def search_crops(
    q: str = Query(..., min_length=1, max_length=100, description="Search keyword in English or Kannada (1-100 characters)"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of search results to return"),
    db: Session = Depends(get_db),
    service: CropService = Depends(get_crop_service),
) -> CropSearchResponse:
    return service.search_crops(db=db, query=q, limit=limit)


@router.get(
    "/code/{code}",
    response_model=CropResponse,
    summary="Retrieve crop by unique code",
    description="Fetches full crop details and provenance attribution by unique alphanumeric crop code (e.g. 'ragi', 'rice', 'groundnut'). Returns 404 if not found.",
)
def get_crop_by_code(
    code: str = Path(..., min_length=1, max_length=50, description="Unique crop code slug"),
    db: Session = Depends(get_db),
    service: CropService = Depends(get_crop_service),
) -> CropResponse:
    return service.get_crop_by_code(db=db, code=code)


@router.get(
    "/{crop_id}",
    response_model=CropResponse,
    summary="Retrieve crop by ID",
    description="Fetches full crop details and provenance metadata by integer primary key ID. Returns 404 if not found.",
)
def get_crop_by_id(
    crop_id: int = Path(..., ge=1, description="Crop integer primary key"),
    db: Session = Depends(get_db),
    service: CropService = Depends(get_crop_service),
) -> CropResponse:
    return service.get_crop_by_id(db=db, crop_id=crop_id)

