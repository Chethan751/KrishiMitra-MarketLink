export type FreshnessStatus = 'fresh' | 'stale' | 'awaiting_ingestion' | 'syncing';

export interface FreshnessInfo {
  status: FreshnessStatus;
  lastUpdated?: string;
  source: string;
  notes?: string;
}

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

