export interface PriceTrendPoint {
  date: string;
  modalPrice: number;
  minPrice: number;
  maxPrice: number;
  volumeQtl?: number;
}

export type TrendTimeRange = '7d' | '1m' | '3m' | '6m' | '1y';

export interface TrendFilterState {
  commodity: string;
  district: string;
  market: string;
  timeRange: TrendTimeRange;
}

