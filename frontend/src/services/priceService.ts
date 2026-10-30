import { apiFetch } from './apiClient';
import {
  MarketPriceRecord,
  PriceListResponse,
  PriceComparisonResponse,
  PriceHistoricalResponse,
} from '../types';

export interface PriceListParams {
  page?: number;
  page_size?: number;
  crop_code?: string;
  market_code?: string;
  district?: string;
  variety?: string;
  grade?: string;
  date_from?: string;
  date_to?: string;
  reported_date_from?: string;
  reported_date_to?: string;
  verification_status?: string;
  include_superseded?: boolean;
  q?: string;
  search?: string;
  sort_by?: string;
  sort_order?: string;
}

export interface LatestPricesParams {
  page?: number;
  page_size?: number;
  district?: string;
  category?: string;
}

export interface PriceHistoryParams {
  crop_code: string;
  market_code: string;
  date_from: string;
  date_to: string;
  variety?: string;
  grade?: string;
  include_superseded?: boolean;
}

export const priceService = {
  /**
   * List market prices with pagination, filtering, and strict verification safety.
   * By default, returns verified, non-superseded records.
   * Supports composable filters across crop_code, district, date_from, date_to, q, and sort.
   */
  async getPrices(params?: PriceListParams): Promise<PriceListResponse> {
    const dateFrom = params?.date_from || params?.reported_date_from;
    const dateTo = params?.date_to || params?.reported_date_to;
    const q = params?.q || params?.search;

    return apiFetch<PriceListResponse>('/prices', {
      params: {
        page: params?.page ?? 1,
        page_size: params?.page_size ?? 20,
        crop_code: params?.crop_code,
        market_code: params?.market_code,
        district: params?.district,
        variety: params?.variety,
        grade: params?.grade,
        date_from: dateFrom,
        date_to: dateTo,
        reported_date_from: dateFrom,
        reported_date_to: dateTo,
        verification_status: params?.verification_status ?? 'verified',
        include_superseded: params?.include_superseded ?? false,
        q: q || undefined,
        sort_by: params?.sort_by,
        sort_order: params?.sort_order,
      },
    });
  },

  /**
   * Get latest verified prices across Karnataka mandis.
   */
  async getLatestPrices(params?: LatestPricesParams): Promise<PriceListResponse> {
    return apiFetch<PriceListResponse>('/prices/latest', {
      params: {
        page: params?.page ?? 1,
        page_size: params?.page_size ?? 20,
        district: params?.district,
        category: params?.category,
      },
    });
  },

  /**
   * Get latest verified prices for a specific crop across all reporting mandis.
   */
  async getLatestForCrop(
    cropCode: string,
    district?: string
  ): Promise<MarketPriceRecord[]> {
    return apiFetch<MarketPriceRecord[]>(
      `/prices/latest/crop/${encodeURIComponent(cropCode)}`,
      {
        params: { district },
      }
    );
  },

  /**
   * Get latest verified price bulletin for a specific APMC market.
   */
  async getLatestForMarket(marketCode: string): Promise<MarketPriceRecord[]> {
    return apiFetch<MarketPriceRecord[]>(
      `/prices/latest/market/${encodeURIComponent(marketCode)}`
    );
  },

  /**
   * Compare crop prices across candidate APMC markets.
   */
  async comparePrices(
    cropCode: string,
    marketCodes: string[],
    variety?: string,
    grade?: string
  ): Promise<PriceComparisonResponse> {
    return apiFetch<PriceComparisonResponse>('/prices/compare', {
      params: {
        crop_code: cropCode,
        market_codes: marketCodes,
        variety,
        grade,
      },
    });
  },

  /**
   * Get chronological daily price observations and summary statistics for a crop and market.
   */
  async getPriceHistory(
    params: PriceHistoryParams
  ): Promise<PriceHistoricalResponse> {
    return apiFetch<PriceHistoricalResponse>('/prices/history', {
      params: {
        crop_code: params.crop_code,
        market_code: params.market_code,
        date_from: params.date_from,
        date_to: params.date_to,
        variety: params.variety,
        grade: params.grade,
        include_superseded: params.include_superseded ?? false,
      },
    });
  },

  /**
   * Retrieve a single market price observation by integer primary key ID.
   */
  async getPriceById(id: number): Promise<MarketPriceRecord> {
    return apiFetch<MarketPriceRecord>(`/prices/${id}`);
  },
};

