import { apiFetch } from './apiClient';
import {
  BuyerProfile,
  BuyerListResponse,
} from '../types/buyer';

export interface BuyerSearchParams {
  crop_code?: string;
  variety?: string;
  district?: string;
  taluk?: string;
  buyer_type?: string;
  min_quantity?: number;
  query?: string;
  verified_only?: boolean;
  page?: number;
  page_size?: number;
}

export interface BuyerNearbyParams {
  lat?: number;
  lon?: number;
  district?: string;
  taluk?: string;
  radius_km?: number;
  crop_code?: string;
  buyer_type?: string;
  verified_only?: boolean;
  page?: number;
  page_size?: number;
}

export interface BuyerRegisterPayload {
  business_name: string;
  buyer_type: string;
  description?: string;
  registration_number?: string;
  state?: string;
  district: string;
  taluk?: string;
  village?: string;
  address?: string;
  latitude?: number;
  longitude?: number;
  public_phone?: string;
  public_email?: string;
  website?: string;
  contact_person?: string;
  contact_phone?: string;
  contact_email?: string;
  crops?: Array<{
    crop_code: string;
    variety?: string;
    minimum_quantity?: number;
    maximum_quantity?: number;
    quantity_unit?: string;
    quality_requirements?: string;
    purchase_preferences?: string;
  }>;
  verification_documents?: Array<{
    document_type: string;
    document_reference?: string;
  }>;
}

export interface BuyerReviewActionPayload {
  reason?: string;
  verification_badge?: string;
  verification_source?: string;
  notes?: string;
}

export const buyerService = {
  /**
   * Search and list verified buyers across Karnataka with multi-filter parameters.
   */
  async listBuyers(params?: BuyerSearchParams): Promise<BuyerListResponse> {
    const queryParams: Record<string, any> = {};
    if (params?.crop_code && params.crop_code !== 'all') queryParams.crop_code = params.crop_code;
    if (params?.variety && params.variety !== 'all' && params.variety !== 'All Varieties') queryParams.variety = params.variety;
    if (params?.district && params.district !== 'all' && params.district !== 'All Districts') queryParams.district = params.district;
    if (params?.taluk && params.taluk !== 'all' && params.taluk !== 'All Taluks') queryParams.taluk = params.taluk;
    if (params?.buyer_type && params.buyer_type !== 'all' && params.buyer_type !== 'All Types') queryParams.buyer_type = params.buyer_type;
    if (params?.min_quantity) queryParams.min_quantity = params.min_quantity;
    if (params?.query) queryParams.query = params.query;
    if (params?.verified_only !== undefined) queryParams.verified_only = params.verified_only;
    if (params?.page) queryParams.page = params.page;
    if (params?.page_size) queryParams.page_size = params.page_size;

    return apiFetch<BuyerListResponse>('/buyers', { params: queryParams });
  },

  /**
   * Search nearby buyers with straight-line Haversine distance or honest district fallback.
   */
  async getNearbyBuyers(params: BuyerNearbyParams): Promise<BuyerListResponse> {
    const queryParams: Record<string, any> = {};
    if (params.lat !== undefined && params.lon !== undefined) {
      queryParams.lat = params.lat;
      queryParams.lon = params.lon;
    }
    if (params.district && params.district !== 'all' && params.district !== 'All Districts') {
      queryParams.district = params.district;
    }
    if (params.taluk && params.taluk !== 'all' && params.taluk !== 'All Taluks') {
      queryParams.taluk = params.taluk;
    }
    if (params.radius_km) queryParams.radius_km = params.radius_km;
    if (params.crop_code && params.crop_code !== 'all') queryParams.crop_code = params.crop_code;
    if (params.buyer_type && params.buyer_type !== 'all') queryParams.buyer_type = params.buyer_type;
    if (params.verified_only !== undefined) queryParams.verified_only = params.verified_only;
    if (params.page) queryParams.page = params.page;
    if (params.page_size) queryParams.page_size = params.page_size;

    return apiFetch<BuyerListResponse>('/buyers/nearby', { params: queryParams });
  },

  /**
   * Find buyers purchasing a specific canonical crop.
   */
  async getBuyersByCrop(cropCode: string, params?: BuyerSearchParams): Promise<BuyerListResponse> {
    const queryParams: Record<string, any> = {};
    if (params?.variety && params.variety !== 'all' && params.variety !== 'All Varieties') queryParams.variety = params.variety;
    if (params?.district && params.district !== 'all' && params.district !== 'All Districts') queryParams.district = params.district;
    if (params?.buyer_type && params.buyer_type !== 'all' && params.buyer_type !== 'All Types') queryParams.buyer_type = params.buyer_type;
    if (params?.min_quantity) queryParams.min_quantity = params.min_quantity;
    if (params?.verified_only !== undefined) queryParams.verified_only = params.verified_only;
    if (params?.page) queryParams.page = params.page;
    if (params?.page_size) queryParams.page_size = params.page_size;

    return apiFetch<BuyerListResponse>(`/buyers/by-crop/${encodeURIComponent(cropCode)}`, { params: queryParams });
  },

  /**
   * Get single public buyer detail.
   */
  async getBuyerDetail(buyerId: number): Promise<BuyerProfile> {
    return apiFetch<BuyerProfile>(`/buyers/${buyerId}`);
  },

  /**
   * Register a new buyer on KrishiMitra MarketLink.
   */
  async registerBuyer(payload: BuyerRegisterPayload): Promise<BuyerProfile> {
    return apiFetch<BuyerProfile>('/buyers/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  /**
   * Update existing buyer profile.
   */
  async updateBuyer(buyerId: number, payload: Partial<BuyerRegisterPayload>): Promise<BuyerProfile> {
    return apiFetch<BuyerProfile>(`/buyers/${buyerId}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
  },

  /**
   * Administrative Review: Fetch review queue.
   */
  async getReviewQueue(statusFilter?: string, district?: string, role: string = 'reviewer'): Promise<BuyerListResponse> {
    const queryParams: Record<string, any> = {};
    if (statusFilter) queryParams.status_filter = statusFilter;
    if (district && district !== 'All Districts') queryParams.district = district;

    return apiFetch<BuyerListResponse>('/buyers/review/queue', {
      params: queryParams,
      headers: { 'X-Role': role },
    });
  },

  /**
   * Administrative Review: Get full detail with documents and audit log.
   */
  async getReviewDetail(buyerId: number, role: string = 'reviewer'): Promise<BuyerProfile> {
    return apiFetch<BuyerProfile>(`/buyers/review/${buyerId}`, {
      headers: { 'X-Role': role },
    });
  },

  /**
   * Administrative Review: Approve buyer.
   */
  async approveBuyer(buyerId: number, payload?: BuyerReviewActionPayload, role: string = 'admin'): Promise<BuyerProfile> {
    return apiFetch<BuyerProfile>(`/buyers/review/${buyerId}/approve`, {
      method: 'POST',
      body: JSON.stringify(payload || {}),
      headers: { 'X-Role': role },
    });
  },

  /**
   * Administrative Review: Reject buyer with mandatory reason.
   */
  async rejectBuyer(buyerId: number, reason: string, role: string = 'admin'): Promise<BuyerProfile> {
    return apiFetch<BuyerProfile>(`/buyers/review/${buyerId}/reject`, {
      method: 'POST',
      body: JSON.stringify({ reason }),
      headers: { 'X-Role': role },
    });
  },

  /**
   * Administrative Review: Request additional information.
   */
  async requestInformation(buyerId: number, notes: string, role: string = 'reviewer'): Promise<BuyerProfile> {
    return apiFetch<BuyerProfile>(`/buyers/review/${buyerId}/request-information`, {
      method: 'POST',
      body: JSON.stringify({ notes }),
      headers: { 'X-Role': role },
    });
  },
};
