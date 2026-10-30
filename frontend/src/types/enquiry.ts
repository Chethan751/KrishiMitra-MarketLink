export interface BuyerEnquiryResponseView {
  id: number;
  enquiry_id: number;
  buyer_id: number;
  buyer_name?: string;
  buyer_type?: string;
  response_message: string;
  offered_price?: number | string;
  price_unit: string;
  quantity_available?: number | string;
  response_status: string;
  is_indicative_offer: boolean;
  created_at: string;
  updated_at: string;
}

export interface FarmerEnquiry {
  id: number;
  farmer_reference: string;
  farmer_name: string;
  farmer_phone?: string;
  farmer_location?: string;
  buyer_id: number;
  buyer_name?: string;
  buyer_type?: string;
  buyer_district?: string;
  crop_id: number;
  crop_code?: string;
  crop_name?: string;
  variety?: string;
  quantity: number | string;
  quantity_unit: string;
  expected_price?: number | string;
  harvest_date?: string;
  message?: string;
  consent_status: boolean;
  enquiry_status: string;
  created_at: string;
  updated_at: string;
  responses: BuyerEnquiryResponseView[];
}

export interface FarmerEnquiryListResponse {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  items: FarmerEnquiry[];
}

export interface CreateEnquiryPayload {
  buyer_id: number;
  crop_code: string;
  variety?: string;
  quantity: number;
  quantity_unit?: string;
  expected_price?: number;
  harvest_date?: string;
  message?: string;
  farmer_name: string;
  farmer_phone?: string;
  farmer_location?: string;
  farmer_reference?: string;
  consent_status: boolean;
}

export interface CreateBuyerResponsePayload {
  response_message: string;
  offered_price?: number;
  price_unit?: string;
  quantity_available?: number;
  response_status?: string;
}

