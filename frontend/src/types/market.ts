export type FreshnessStatus = 'fresh' | 'stale' | 'awaiting_ingestion' | 'syncing' | 'delayed';

export interface FreshnessInfo {
  status: FreshnessStatus;
  lastUpdated?: string;
  source: string;
  notes?: string;
}

export interface Market {
  id: number;
  code: string;
  name: string;
  kannada_name?: string | null;
  district: string;
  taluk?: string | null;
  state: string;
  latitude?: number | null;
  longitude?: number | null;
  is_apmc_registered: boolean;
  market_type?: string | null;
  is_active: boolean;
  address?: string | null;
  phone?: string | null;
  source?: string | null;
  source_url?: string | null;
  source_market_id?: string | null;
  source_retrieved_at?: string | null;
  verification_status: string;
  last_verified_at?: string | null;
  location_verification_status?: string | null;
  contact_verification_status?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface MarketNearby extends Market {
  distance_km: number;
  distance_type: string;
  distance_note: string;
}

export interface MarketPaginationMetadata {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_previous: boolean;
}

export interface MarketListResponse {
  items: Market[];
  pagination: MarketPaginationMetadata;
}

export interface MarketSearchResponse {
  query: string;
  total: number;
  items: Market[];
}

export interface DistrictSummaryItem {
  district: string;
  total_markets: number;
  principal_yards_count: number;
  sub_yards_count: number;
  apmc_registered_count: number;
  research_status: string;
  coverage_notes: string;
}

export interface DistrictListResponse {
  total_districts: number;
  items: DistrictSummaryItem[];
}

// Legacy UI compatibility types
export interface MarketPrice {
  id: string;
  commodity: string;
  commodityKn?: string;
  district: string;
  districtKn?: string;
  marketName: string;
  marketNameKn?: string;
  minPrice: number;
  maxPrice: number;
  modalPrice: number;
  unit: string;
  arrivalQuantity?: number;
  reportingDate: string;
  freshness: FreshnessInfo;
}

export interface MarketFilterState {
  searchQuery: string;
  district: string;
  market: string;
  date: string;
}
