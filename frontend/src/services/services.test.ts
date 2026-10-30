import { describe, it, expect, vi, beforeEach } from 'vitest';
import { buildQueryString } from './apiClient';
import { cropService } from './cropService';
import { marketService } from './marketService';
import { priceService } from './priceService';
import { buyerService } from './buyerService';
import { enquiryService } from './enquiryService';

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
        total: 1,
        page: 1,
        page_size: 20,
        total_pages: 1,
      };

      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const res = await cropService.getCrops({ page: 1, category: 'cereals' });
      expect(res.items.length).toBe(1);
      expect(res.items[0].code).toBe('ragi');
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/crops?page=1&page_size=50&category=cereals'),
        expect.anything()
      );
    });

    it('searches crops by keyword with Kannada or English query', async () => {
      const mockResponse = {
        items: [{ id: 1, code: 'tomato', name: 'Tomato', kannada_name: 'ಟೊಮ್ಯಾಟೊ', category: 'vegetables', is_active: true }],
        total: 1,
        query: 'ಟೊಮ್ಯಾಟೊ',
      };

      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const res = await cropService.searchCrops('ಟೊಮ್ಯಾಟೊ');
      expect(res.items[0].name).toBe('Tomato');
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/crops/search?q=%E0%B2%9F%E0%B3%8A%E0%B2%AE%E0%B3%8D%E0%B2%AF%E0%B2%BE%E0%B2%9F%E0%B3%8A&limit=50'),
        expect.anything()
      );
    });
  });

  describe('marketService', () => {
    it('fetches markets with district filter and APMC flag', async () => {
      const mockResponse = {
        items: [{ id: 1, code: 'kolar-apmc', name: 'Kolar APMC', district: 'Kolar', is_active: true }],
        total: 1,
        page: 1,
        page_size: 20,
        total_pages: 1,
      };

      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
      } as Response);

      const res = await marketService.getMarkets({ district: 'Kolar', is_apmc_registered: true });
      expect(res.items[0].code).toBe('kolar-apmc');
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/markets?page=1&page_size=50&district=Kolar&is_apmc_registered=true'),
        expect.anything()
      );
    });
  });

  describe('priceService', () => {
    it('fetches price listings enforcing verified-only default invariant', async () => {
      const mockResponse = {
        total: 0,
        page: 1,
        page_size: 20,
        total_pages: 0,
        items: [],
      };

      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => mockResponse,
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

  describe('buyerService', () => {
    it('fetches verified buyers by crop slug', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          total: 1,
          page: 1,
          page_size: 20,
          total_pages: 1,
          items: [{ id: 1, business_name: 'Mandya Millers', is_verified: true }],
        }),
      } as Response);

      const res = await buyerService.getBuyersByCrop('ragi', { district: 'Mandya' });
      expect(res.items.length).toBe(1);
      expect(res.items[0].business_name).toBe('Mandya Millers');
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/buyers/by-crop/ragi?district=Mandya'),
        expect.anything()
      );
    });

    it('fetches nearby buyers with straight-line Haversine parameters', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          total: 1,
          page: 1,
          page_size: 20,
          total_pages: 1,
          items: [{ id: 1, business_name: 'Mandya Millers', distance_km: 1.2 }],
        }),
      } as Response);

      const res = await buyerService.getNearbyBuyers({ lat: 12.52, lon: 76.89, radius_km: 25 });
      expect(res.items[0].distance_km).toBe(1.2);
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/buyers/nearby?lat=12.52&lon=76.89&radius_km=25'),
        expect.anything()
      );
    });
  });

  describe('enquiryService', () => {
    it('submits a farmer enquiry and serializes payload with consent', async () => {
      vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
        ok: true,
        json: async () => ({
          id: 42,
          farmer_reference: 'FMR-101',
          farmer_name: 'Basavaraju',
          quantity: 50,
          enquiry_status: 'submitted',
        }),
      } as Response);

      const res = await enquiryService.submitEnquiry({
        buyer_id: 1,
        crop_code: 'ragi',
        quantity: 50,
        farmer_name: 'Basavaraju',
        farmer_phone: '9845012345',
        consent_status: true,
      });

      expect(res.id).toBe(42);
      expect(res.enquiry_status).toBe('submitted');
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/enquiries'),
        expect.objectContaining({
          method: 'POST',
          body: expect.stringContaining('"consent_status":true'),
        })
      );
    });
  });
});
