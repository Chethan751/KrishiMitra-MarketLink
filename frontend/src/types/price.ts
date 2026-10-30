export interface PriceFreshness {
  status: 'fresh' | 'delayed' | 'stale';
  badge: string;
  kannada_label: string;
  days_elapsed: number;
  calculation_method: string;
  as_of_date: string;
}

export interface PriceCropBrief {
  id: number;
  code: string;
  name: string;
  kannada_name?: string | null;
  category: string;
}

export interface PriceMarketBrief {
  id: number;
  code: string;
  name: string;
  kannada_name?: string | null;
  district: string;
  taluk?: string | null;
}

export interface MarketPriceRecord {
  id: number;
  crop_id: number;
  market_id: number;
  crop_code?: string | null;
  market_code?: string | null;
  crop_name: string;
  variety?: string | null;
  grade?: string | null;
  market_name: string;
  district: string;
  min_price?: number | null;
  max_price?: number | null;
  modal_price: number;
  unit: string;
  currency: string;
  arrival_volume?: number | null;
  arrival_unit?: string | null;
  source: string;
  source_url?: string | null;
  source_retrieved_at?: string | null;
  reported_date: string;
  verification_status: string;
  anomaly_reason?: string | null;
  is_correction: boolean;
  replaces_record_id?: number | null;
  superseded_by_id?: number | null;
  raw_reference_id?: string | null;
  ingestion_timestamp: string;
  freshness: PriceFreshness;
  crop?: PriceCropBrief | null;
  market?: PriceMarketBrief | null;
}

export interface PricePaginationMetadata {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_previous: boolean;
}

export interface PriceListResponse {
  items: MarketPriceRecord[];
  pagination: PricePaginationMetadata;
}

export interface PriceComparisonItem {
  market_id: number;
  market_code: string;
  market_name: string;
  district: string;
  variety?: string | null;
  grade?: string | null;
  min_price?: number | null;
  max_price?: number | null;
  modal_price: number;
  unit: string;
  currency: string;
  reported_date: string;
  source: string;
  freshness: PriceFreshness;
  verification_status: string;
  is_best_price: boolean;
}

export interface PriceComparisonResponse {
  crop_code: string;
  crop_name: string;
  kannada_name?: string | null;
  variety?: string | null;
  grade?: string | null;
  unit: string;
  currency: string;
  total_compared: number;
  markets: PriceComparisonItem[];
}

export interface PriceHistoricalItem {
  id: number;
  reported_date: string;
  min_price?: number | null;
  max_price?: number | null;
  modal_price: number;
  arrival_volume?: number | null;
  arrival_unit?: string | null;
  source: string;
  freshness: PriceFreshness;
  verification_status: string;
  is_correction: boolean;
  superseded_by_id?: number | null;
}

export interface PriceHistoricalResponse {
  crop_code: string;
  crop_name: string;
  market_code: string;
  market_name: string;
  district: string;
  variety?: string | null;
  grade?: string | null;
  unit: string;
  currency: string;
  date_from: string;
  date_to: string;
  total_observations: number;
  min_recorded_modal?: number | null;
  max_recorded_modal?: number | null;
  avg_recorded_modal?: number | null;
  items: PriceHistoricalItem[];
}

