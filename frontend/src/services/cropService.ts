import { apiFetch } from './apiClient';
import { Crop, CropListResponse, CropSearchResponse } from '../types';

export interface CropListParams {
  page?: number;
  page_size?: number;
  category?: string;
  search?: string;
}

export const cropService = {
  /**
   * List active crops with pagination, optional category filter and keyword search.
   */
  async getCrops(params?: CropListParams): Promise<CropListResponse> {
    return apiFetch<CropListResponse>('/crops', {
      params: {
        page: params?.page ?? 1,
        page_size: params?.page_size ?? 50,
        category: params?.category,
        search: params?.search,
      },
    });
  },

  /**
   * Search active crops by English or Kannada keyword.
   */
  async searchCrops(query: string, limit = 50): Promise<CropSearchResponse> {
    return apiFetch<CropSearchResponse>('/crops/search', {
      params: {
        q: query,
        limit,
      },
    });
  },

  /**
   * Retrieve crop details by unique alphanumeric code slug (e.g. 'ragi', 'tomato').
   */
  async getCropByCode(code: string): Promise<Crop> {
    return apiFetch<Crop>(`/crops/code/${encodeURIComponent(code)}`);
  },

  /**
   * Retrieve crop details by integer primary key ID.
   */
  async getCropById(id: number): Promise<Crop> {
    return apiFetch<Crop>(`/crops/${id}`);
  },
};

