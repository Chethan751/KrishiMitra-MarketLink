export interface Crop {
  id: number;
  code: string;
  name: string;
  kannada_name: string;
  category: string;
  is_active: boolean;
  source?: string | null;
  verification_status?: string | null;
  scientific_name?: string | null;
  source_page?: string | null;
  kannada_source?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface CropPaginationMetadata {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_previous: boolean;
}

export interface CropListResponse {
  items: Crop[];
  pagination: CropPaginationMetadata;
}

export interface CropSearchResponse {
  query: string;
  total: number;
  items: Crop[];
}

