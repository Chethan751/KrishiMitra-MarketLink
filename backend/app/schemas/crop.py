import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class CropBase(BaseModel):
    """Base Crop properties."""
    code: str = Field(..., description="Unique alphanumeric crop code / slug")
    name: str = Field(..., description="Standard English crop name")
    kannada_name: str = Field(..., description="Kannada script name")
    category: str = Field(..., description="Commodity category (cereals, pulses, oilseeds, etc.)")
    is_active: bool = Field(default=True, description="Active status of crop in the system")
    source: Optional[str] = Field(None, description="Authoritative dataset or report source citation")
    verification_status: Optional[str] = Field(
        None,
        description="Kannada naming verification status ('kannada_name_verified' or 'kannada_name_user_approved_pending_source_verification')"
    )
    scientific_name: Optional[str] = Field(None, description="Botanical or scientific nomenclature")
    source_page: Optional[str] = Field(None, description="Page or section in the source document")
    kannada_source: Optional[str] = Field(None, description="Legal / regulatory citation or verification rationale")


class CropResponse(CropBase):
    """Crop response representation including identifiers and audit timestamps."""
    id: int = Field(..., description="Unique integer primary key")
    created_at: datetime.datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime.datetime = Field(..., description="Record last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class CropPaginationMetadata(BaseModel):
    """Pagination metadata for paginated crop listings."""
    total: int = Field(..., description="Total number of matching records in the database")
    page: int = Field(..., ge=1, description="Current page number (1-indexed)")
    page_size: int = Field(..., ge=1, le=100, description="Number of records per page")
    total_pages: int = Field(..., description="Total number of available pages")
    has_next: bool = Field(..., description="Whether a subsequent page exists")
    has_previous: bool = Field(..., description="Whether a preceding page exists")


class CropListResponse(BaseModel):
    """Paginated list of active crops with metadata."""
    items: List[CropResponse] = Field(..., description="List of crop records")
    pagination: CropPaginationMetadata = Field(..., description="Pagination metadata")


class CropSearchResponse(BaseModel):
    """Search results response for crop queries."""
    query: str = Field(..., description="The search query string searched against")
    total: int = Field(..., description="Total number of matched crops")
    items: List[CropResponse] = Field(..., description="List of matched crop records")

