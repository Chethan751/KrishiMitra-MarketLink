export type TransportMode = 'self_arranged' | 'local_pickup' | 'shared_freight';

export interface SmartSellInput {
  district: string;
  taluk: string;
  commodity: string;
  quantityQuintals: number;
  readyDate: string;
  transportPreference: TransportMode;
}

export interface MarketComparisonItem {
  id: string;
  marketName: string;
  marketNameKn?: string;
  district: string;
  distanceKm: number;
  modalPricePerQtl: number;
  estimatedGrossRevenue: number;
  estimatedTransportCost: number;
  estimatedMandiFees: number;
  estimatedNetProfit: number;
  isVerifiedQuote: boolean;
  notes: string;
}

