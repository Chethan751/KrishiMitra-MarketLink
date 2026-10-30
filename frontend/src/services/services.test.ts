import { describe, it, expect, vi, beforeEach } from 'vitest';
import { buildQueryString } from './apiClient';
import { cropService } from './cropService';
import { marketService } from './marketService';
import { priceService } from './priceService';

describe('API Services & Client', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  describe('buildQueryString', () => {
    it('returns empty string when no params provided or empty object', () => {
      expect(buildQueryString()).toBe('');
      expect(buildQueryString({})).toBe('');
    });

    it('formats single and multiple query parameters properly', () => {
      const qs = buildQueryString({
        page: 1,
        page_size: 20,
        district: 'Kolar',
      });
      expect(qs).toBe('?page=1&page_size=20&district=Kolar');
    });

    it('skips undefined, null, and empty string parameters', () => {
      const qs = buildQueryString({
        page: 2,
        crop: undefined,
        district: null,
        empty: '',
        active: true,
      });
      expect(qs).toBe('?page=2&active=true');
    });

    it('formats array parameters correctly for repeated queries like market_codes', () => {
      const qs = buildQueryString({
        crop_code: 'tomato',
        market_codes: ['kolar-apmc', 'yeshwanthpur-apmc'],
      });
      expect(qs).toBe('?crop_code=tomato&market_codes=kolar-apmc&market_codes=yeshwanthpur-apmc');
    });
  });

  describe('cropService', () => {
    it('fetches crop listings with pagination and category', async () => {
      const mockResponse = {
        items: [{ id: 1, code: 'ragi', name: 'Ragi', kannada_name: 'ರಾಗಿ', category: 'cereals', is_active: true }],
        pagination: { total: 1, page: 1, page_size: 20, total_pages: 1, has_next: false, has_previous: false },
      };

      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const result = await cropService.getCrops({ page: 1, category: 'cereals' });
      expect(result.items.length).toBe(1);
      expect(result.items[0].code).toBe('ragi');
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/crops?page=1&page_size=50&category=cereals'),
        expect.anything()
      );
    });

    it('searches crops using query string q', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => ({ query: 'rag', total: 1, items: [{ id: 1, code: 'ragi', name: 'Ragi' }] }),
      } as Response);

      const res = await cropService.searchCrops('rag');
      expect(res.total).toBe(1);
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/crops/search?q=rag&limit=50'),
        expect.anything()
      );
    });
  });

  describe('marketService', () => {
    it('fetches documented districts summary', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => ({ total_districts: 31, items: [{ district: 'Kolar', total_markets: 3 }] }),
      } as Response);

      const res = await marketService.getDistricts();
      expect(res.total_districts).toBe(31);
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/markets/districts'),
        expect.anything()
      );
    });

    it('fetches nearby markets with coordinates and radius', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => [{ id: 1, code: 'kolar-apmc', name: 'Kolar APMC', distance_km: 65.4 }],
      } as Response);

      const res = await marketService.getNearbyMarkets({ latitude: 12.9716, longitude: 77.5946, radius_km: 100 });
      expect(res.length).toBe(1);
      expect(res[0].distance_km).toBe(65.4);
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/markets/nearby?latitude=12.9716&longitude=77.5946&radius_km=100&limit=20'),
        expect.anything()
      );
    });
  });

  describe('priceService', () => {
    it('enforces verified verification_status and include_superseded=false by default', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => ({ items: [], pagination: { total: 0, page: 1, page_size: 20, total_pages: 0, has_next: false, has_previous: false } }),
      } as Response);

      await priceService.getPrices({ page: 1, district: 'Kolar' });
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('verification_status=verified&include_superseded=false'),
        expect.anything()
      );
    });

    it('fetches price history for crop and market pair', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          crop_code: 'ragi',
          crop_name: 'Ragi',
          market_code: 'yeshwanthpur-apmc',
          market_name: 'Yeshwanthpur APMC',
          total_observations: 0,
          items: [],
        }),
      } as Response);

      const res = await priceService.getPriceHistory({
        crop_code: 'ragi',
        market_code: 'yeshwanthpur-apmc',
        date_from: '2026-10-01',
        date_to: '2026-10-30',
      });

      expect(res.crop_code).toBe('ragi');
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/prices/history?crop_code=ragi&market_code=yeshwanthpur-apmc&date_from=2026-10-01&date_to=2026-10-30&include_superseded=false'),
        expect.anything()
      );
    });
  });
});
