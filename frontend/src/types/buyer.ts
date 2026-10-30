export type BuyerType = 'Wholesale Trader' | 'FPO Aggregator' | 'Food Processor' | 'Institutional Buyer';

export interface BuyerProfile {
  id: string;
  name: string;
  nameKn?: string;
  businessType: BuyerType;
  district: string;
  taluk?: string;
  commoditiesInterested: string[];
  minimumLotSizeQuintals: number;
  paymentTerms: string;
  isVerified: boolean;
  contactAvailable: boolean;
}

export interface BuyerFilterState {
  searchQuery: string;
  district: string;
  businessType: string;
  verifiedOnly: boolean;
}

