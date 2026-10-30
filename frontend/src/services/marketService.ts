import { apiFetch } from './apiClient';
import {
  Market,
  MarketListResponse,
  MarketNearby,
  MarketSearchResponse,
  DistrictListResponse,
} from '../types';

export interface MarketListParams {
  page?: number;
  page_size?: number;
  district?: string;
  taluk?: string;
  market_type?: string;
  verification_status?: string;
  is_apmc_registered?: boolean;
  is_active?: boolean;
  search?: string;
}

export interface NearbyMarketParams {
  latitude: number;
  longitude: number;
  radius_km?: number;
  limit?: number;
}

export const marketService = {
  /**
   * List agricultural markets with pagination and multi-field filtering.
   */
  async getMarkets(params?: MarketListParams): Promise<MarketListResponse> {
    return apiFetch<MarketListResponse>('/markets', {
      params: {
        page: params?.page ?? 1,
        page_size: params?.page_size ?? 50,
        district: params?.district,
        taluk: params?.taluk,
        market_type: params?.market_type,
        verification_status: params?.verification_status,
        is_apmc_registered: params?.is_apmc_registered,
        is_active: params?.is_active,
        search: params?.search,
      },
    });
  },

  /**
   * Get documented Karnataka districts with market aggregation summaries.
   */
  async getDistricts(): Promise<DistrictListResponse> {
    return apiFetch<DistrictListResponse>('/markets/districts');
  },

  /**
   * Discover nearby markets using straight-line geodetic distance from coordinates.
   */
  async getNearbyMarkets(params: NearbyMarketParams): Promise<MarketNearby[]> {
    return apiFetch<MarketNearby[]>('/markets/nearby', {
      params: {
        latitude: params.latitude,
        longitude: params.longitude,
        radius_km: params.radius_km ?? 50,
        limit: params.limit ?? 20,
      },
    });
  },

  /**
   * Multi-field keyword search across markets.
   */
  async searchMarkets(query: string, limit = 50): Promise<MarketSearchResponse> {
    return apiFetch<MarketSearchResponse>('/markets/search', {
      params: {
        q: query,
        limit,
      },
    });
  },

  /**
   * Retrieve market by unique alphanumeric code slug (e.g. 'kolar-apmc').
   */
  async getMarketByCode(code: string): Promise<Market> {
    return apiFetch<Market>(`/markets/code/${encodeURIComponent(code)}`);
  },

  /**
   * Retrieve market by integer primary key ID.
   */
  async getMarketById(id: number): Promise<Market> {
    return apiFetch<Market>(`/markets/${id}`);
  },
};

