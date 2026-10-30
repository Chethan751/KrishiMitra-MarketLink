import { apiFetch } from './apiClient';
import {
  DemandOverviewData,
  DemandCropListResponse,
  DemandMarketListResponse,
  DemandCompareResponse,
  DemandCoverageResponse,
} from '../types/demand';

export interface DemandCropParams {
  category?: string;
  district?: string;
  status?: string;
  crop_code?: string;
}

export interface DemandMarketParams {
  district?: string;
  is_apmc?: boolean;
}

export interface DemandCompareParams {
  crop_code: string;
  market_codes?: string[];
  district?: string;
}

export const demandService = {
  /**
   * Statewide agricultural demand overview.
   */
  async getOverview(): Promise<DemandOverviewData> {
    return apiFetch<DemandOverviewData>('/demand/overview');
  },

  /**
   * Crop-wise demand intelligence and signals.
   */
  async getCropDemand(params?: DemandCropParams): Promise<DemandCropListResponse> {
    const queryParams: Record<string, any> = {};
    if (params?.category && params.category !== 'all') queryParams.category = params.category;
    if (params?.district && params.district !== 'all') queryParams.district = params.district;
    if (params?.status && params.status !== 'all') queryParams.status = params.status;
    if (params?.crop_code && params.crop_code !== 'all') queryParams.crop_code = params.crop_code;

    return apiFetch<DemandCropListResponse>('/demand/crops', { params: queryParams });
  },

  /**
   * Single crop demand report.
   */
  async getSingleCropDemand(cropCode: string, district?: string): Promise<any> {
    const params: Record<string, any> = {};
    if (district && district !== 'all') params.district = district;
    return apiFetch<any>(`/demand/crops/${encodeURIComponent(cropCode)}`, { params });
  },

  /**
   * Market-wise arrival and trading activity.
   */
  async getMarketDemand(params?: DemandMarketParams): Promise<DemandMarketListResponse> {
    const queryParams: Record<string, any> = {};
    if (params?.district && params.district !== 'all') queryParams.district = params.district;
    if (params?.is_apmc !== undefined) queryParams.is_apmc = params.is_apmc;

    return apiFetch<DemandMarketListResponse>('/demand/markets', { params: queryParams });
  },

  /**
   * Cross-market comparison for a single crop.
   */
  async compareMarkets(params: DemandCompareParams): Promise<DemandCompareResponse> {
    const queryParams: Record<string, any> = { crop_code: params.crop_code };
    if (params.market_codes && params.market_codes.length > 0) {
      queryParams.market_codes = params.market_codes;
    }
    if (params.district && params.district !== 'all') {
      queryParams.district = params.district;
    }
    return apiFetch<DemandCompareResponse>('/demand/compare', { params: queryParams });
  },

  /**
   * Statewide 31-District trade data availability and coverage audit.
   */
  async getCoverage(): Promise<DemandCoverageResponse> {
    return apiFetch<DemandCoverageResponse>('/demand/coverage');
  },
};

