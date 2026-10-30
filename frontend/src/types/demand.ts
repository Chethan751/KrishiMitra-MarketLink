/**
 * KrishiMitra MarketLink — Demand Trends Intelligence Types (Phase 7.7)
 */

export interface DemandOverviewData {
  total_canonical_crops: number;
  reporting_crops_count: number;
  total_canonical_markets: number;
  reporting_markets_count: number;
  reporting_districts_count: number;
  total_reported_arrival_tonnes: number | null;
  average_modal_price: number | null;
  latest_reporting_date: string | null;
  data_sufficiency_breakdown: Record<string, number>;
  data_reality_note: string;
  source_agency: string;
}

export interface DemandCropItem {
  crop_code: string;
  crop_name: string;
  crop_kannada_name: string;
  category: string;
  reporting_markets_count: number;
  reporting_market_names: string[];
  latest_modal_price: number | null;
  min_price: number | null;
  max_price: number | null;
  price_unit: string;
  price_change_percentage: number | null;
  latest_arrival_quantity: number | null;
  arrival_unit: string | null;
  arrival_change_percentage: number | null;
  demand_signal: string;
  demand_signal_label: string;
  demand_signal_kannada: string;
  data_sufficiency_status: string;
  confidence_level: string;
  latest_reporting_date: string | null;
  freshness_badge: string;
  rationale: string;
}

export interface DemandCropListResponse {
  items: DemandCropItem[];
  total: number;
  active_filters: Record<string, any>;
}

export interface DemandMarketItem {
  market_code: string;
  market_name: string;
  market_kannada_name: string | null;
  district: string;
  taluk: string | null;
  is_apmc: boolean;
  reporting_crops_count: number;
  reporting_crop_names: string[];
  total_arrival_tonnes: number | null;
  latest_reporting_date: string | null;
  data_sufficiency_status: string;
  has_active_observations: boolean;
  notes: string | null;
}

export interface DemandMarketListResponse {
  items: DemandMarketItem[];
  total: number;
  active_filters: Record<string, any>;
}

export interface DemandCompareItem {
  market_code: string;
  market_name: string;
  district: string;
  taluk: string | null;
  modal_price: number | null;
  min_price: number | null;
  max_price: number | null;
  price_unit: string;
  arrival_quantity: number | null;
  arrival_unit: string | null;
  reported_date: string | null;
  price_difference_from_mean: number | null;
  demand_signal: string;
  data_sufficiency_status: string;
}

export interface DemandCompareResponse {
  crop_code: string;
  crop_name: string;
  crop_kannada_name: string;
  markets_compared_count: number;
  mean_modal_price: number | null;
  price_unit: string;
  items: DemandCompareItem[];
  methodology: string;
  notes: string | null;
}

export interface DemandCoverageDistrict {
  district: string;
  total_markets: number;
  reporting_markets: number;
  verified_observations_count: number;
  latest_reporting_date: string | null;
  status: 'active' | 'no_recent_trades';
}

export interface DemandCoverageResponse {
  total_districts: number;
  districts_with_reports: number;
  districts_without_reports: number;
  district_coverage: DemandCoverageDistrict[];
  tumakuru_diagnostic_note: string;
  as_of_date: string | null;
}

