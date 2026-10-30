export type BuyerType =
  | 'Wholesale Trader'
  | 'FPO Aggregator'
  | 'Food Processor'
  | 'Institutional Buyer'
  | 'Commission Agent';

export interface BuyerCropItem {
  id: number;
  buyer_id: number;
  crop_id: number;
  crop_code?: string;
  crop_name?: string;
  crop_kannada_name?: string;
  crop_category?: string;
  variety?: string;
  minimum_quantity?: number | string;
  maximum_quantity?: number | string;
  quantity_unit: string;
  quality_requirements?: string;
  purchase_preferences?: string;
  is_active: boolean;
}

export interface BuyerMarketCoverageItem {
  id: number;
  buyer_id: number;
  market_id: number;
  market_code?: string;
  market_name?: string;
  district: string;
  coverage_type: string;
  created_at: string;
}

export interface BuyerDocumentItem {
  id: number;
  buyer_id: number;
  document_type: string;
  document_reference?: string;
  review_status: string;
  reviewed_by?: string;
  reviewed_at?: string;
  rejection_reason?: string;
  created_at: string;
}

export interface BuyerAuditLogItem {
  id: number;
  buyer_id: number;
  action: string;
  previous_status?: string;
  new_status?: string;
  performed_by: string;
  reason?: string;
  created_at: string;
}

export interface BuyerProfile {
  id: number;
  buyer_code?: string;
  business_name: string;
  buyer_type: BuyerType | string;
  description?: string;
  state: string;
  district: string;
  taluk?: string;
  village?: string;
  address?: string;
  latitude?: number;
  longitude?: number;
  public_phone?: string;
  public_email?: string;
  website?: string;

  verification_status: string;
  is_verified: boolean;
  verification_badge?: string;
  verification_source?: string;
  verified_at?: string;
  last_verified_at?: string;
  is_active: boolean;

  crops: BuyerCropItem[];
  market_coverages: BuyerMarketCoverageItem[];

  distance_km?: number;
  distance_calculation_method?: string;
  is_self_reported: boolean;

  // Admin-only fields (present when retrieved via review/admin endpoint)
  registration_number?: string;
  contact_person?: string;
  contact_phone?: string;
  contact_email?: string;
  verification_notes?: string;
  created_at?: string;
  updated_at?: string;
  verification_documents?: BuyerDocumentItem[];
  audit_logs?: BuyerAuditLogItem[];

  // Compatibility aliases
  name?: string;
  businessType?: BuyerType;
  commoditiesInterested?: string[];
  contactAvailable?: boolean;
}

export interface BuyerListResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  items: BuyerProfile[];
  verified_count: number;
  pending_count: number;
}

export interface BuyerFilterState {
  searchQuery: string;
  cropCode: string;
  variety: string;
  district: string;
  taluk: string;
  businessType: string;
  verifiedOnly: boolean;
  minQuantity?: number;
  useLiveLocation?: boolean;
  radiusKm?: number;
  lat?: number;
  lon?: number;
}
