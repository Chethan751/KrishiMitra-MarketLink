import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { MarketPricesPage } from './MarketPricesPage';
import { cropService, marketService, priceService } from '../services';

describe('MarketPricesPage Integration & Filter Correctness', () => {
  let queryClient: QueryClient;

  const mockDistricts = {
    total_districts: 3,
    items: [
      { district: 'Kolar', total_markets: 2, principal_yards_count: 1, sub_yards_count: 1, apmc_registered_count: 2, research_status: 'verified', coverage_notes: '' },
      { district: 'Tumakuru', total_markets: 2, principal_yards_count: 1, sub_yards_count: 1, apmc_registered_count: 2, research_status: 'verified', coverage_notes: '' },
      { district: 'Ballari', total_markets: 1, principal_yards_count: 1, sub_yards_count: 0, apmc_registered_count: 1, research_status: 'verified', coverage_notes: '' },
    ],
  };

  const mockCrops = {
    items: [
      { id: 1, code: 'ragi', name: 'Ragi', kannada_name: 'ರಾಗಿ', category: 'Cereals', is_active: true },
      { id: 2, code: 'rice', name: 'Rice', kannada_name: 'ಅಕ್ಕಿ', category: 'Cereals', is_active: true },
      { id: 3, code: 'potato', name: 'Potato', kannada_name: 'ಆಲೂಗಡ್ಡೆ', category: 'Vegetables', is_active: true },
    ],
    pagination: {
      total: 3,
      page: 1,
      page_size: 100,
      total_pages: 1,
      has_next: false,
      has_previous: false,
    },
  };

  const mockPriceRecord = {
    id: 101,
    crop_id: 1,
    market_id: 5,
    crop_code: 'ragi',
    market_code: 'tumakuru-apmc',
    crop_name: 'Ragi',
    variety: 'Local',
    grade: 'FAQ',
    market_name: 'Tumakuru APMC',
    district: 'Tumakuru',
    min_price: 3200,
    max_price: 3500,
    modal_price: 3350,
    unit: '₹/Quintal',
    currency: 'INR',
    source: 'data.gov.in (AGMARKNET)',
    source_url: 'https://api.data.gov.in',
    reported_date: '2026-10-30',
    verification_status: 'verified',
    is_correction: false,
    ingestion_timestamp: '2026-10-30T10:00:00Z',
    freshness: {
      status: 'fresh' as const,
      badge: '🟢 Fresh',
      kannada_label: 'ಇಂದಿನ ದರ',
      days_elapsed: 1,
      calculation_method: 'calendar_days',
      as_of_date: '2026-10-30',
    },
    crop: {
      id: 1,
      code: 'ragi',
      name: 'Ragi',
      kannada_name: 'ರಾಗಿ',
      category: 'Cereals',
    },
    market: {
      id: 5,
      code: 'tumakuru-apmc',
      name: 'Tumakuru APMC Market Yard',
      kannada_name: 'ತುಮಕೂರು ಎಪಿಎಂಸಿ',
      district: 'Tumakuru',
    },
  };

  beforeEach(() => {
    vi.restoreAllMocks();
    queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
        },
      },
    });

    vi.spyOn(marketService, 'getDistricts').mockResolvedValue(mockDistricts);
    vi.spyOn(cropService, 'getCrops').mockResolvedValue(mockCrops);
  });

  const renderComponent = (initialEntries = ['/market-prices']) => {
    return render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={initialEntries}>
          <Routes>
            <Route path="/market-prices" element={<MarketPricesPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );
  };

  it('renders global honest empty state when 0 verified prices exist in the database', async () => {
    vi.spyOn(priceService, 'getPrices').mockResolvedValueOnce({
      items: [],
      pagination: { total: 0, page: 1, page_size: 20, total_pages: 0, has_next: false, has_previous: false },
    });

    renderComponent();

    expect(screen.getByText('Market Prices')).toBeInTheDocument();
    expect(screen.getByText('ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು')).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText('No verified market prices are currently available.')).toBeInTheDocument();
    });

    expect(screen.getByText(/The Karnataka Crop Master \(36 crops\) and Market Master \(43 APMCs\) are active/i)).toBeInTheDocument();
  });

  it('renders verified price table rows when authentic price records are returned', async () => {
    vi.spyOn(priceService, 'getPrices').mockResolvedValueOnce({
      items: [mockPriceRecord],
      pagination: { total: 1, page: 1, page_size: 20, total_pages: 1, has_next: false, has_previous: false },
    });

    renderComponent();

    await waitFor(() => {
      expect(screen.getByText('Tumakuru APMC')).toBeInTheDocument();
      expect(screen.getByText('₹3,350')).toBeInTheDocument();
      expect(screen.getByText('2026-10-30')).toBeInTheDocument();
    });
  });

  it('renders explanatory empty state when active filters match 0 records', async () => {
    vi.spyOn(priceService, 'getPrices').mockResolvedValueOnce({
      items: [],
      pagination: { total: 0, page: 1, page_size: 20, total_pages: 0, has_next: false, has_previous: false },
    });

    renderComponent(['/market-prices?crop_code=ragi&district=Tumakuru']);

    await waitFor(() => {
      expect(screen.getByText(/No Verified Market Prices Found Matching Selected Filters/i)).toBeInTheDocument();
      expect(screen.getByText(/Crop: Ragi • District: Tumakuru/i)).toBeInTheDocument();
      expect(screen.getByText('Clear All Filters')).toBeInTheDocument();
    });
  });

  it('applies crop shortcut pill and triggers refetch', async () => {
    const getPricesSpy = vi.spyOn(priceService, 'getPrices').mockResolvedValue({
      items: [mockPriceRecord],
      pagination: { total: 1, page: 1, page_size: 20, total_pages: 1, has_next: false, has_previous: false },
    });

    renderComponent();

    await waitFor(() => {
      expect(screen.getByText(/Ragi \(ರಾಗಿ\)/i)).toBeInTheDocument();
    });

    // Click Ragi pill
    const ragiPill = screen.getByRole('button', { name: /Ragi \(ರಾಗಿ\)/i });
    fireEvent.click(ragiPill);

    await waitFor(() => {
      expect(getPricesSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          crop_code: 'ragi',
          page: 1,
        })
      );
    });
  });

  it('applies district selection and composable AND filters with Reset button', async () => {
    const getPricesSpy = vi.spyOn(priceService, 'getPrices').mockResolvedValue({
      items: [mockPriceRecord],
      pagination: { total: 1, page: 1, page_size: 20, total_pages: 1, has_next: false, has_previous: false },
    });

    renderComponent();

    // Wait for district options to load from mockDistricts
    await waitFor(() => {
      expect(screen.getByRole('option', { name: 'Tumakuru' })).toBeInTheDocument();
    });

    // Select Tumakuru district
    const districtSelect = screen.getByDisplayValue('All Karnataka (ಎಲ್ಲ ಜಿಲ್ಲೆಗಳು)');
    fireEvent.change(districtSelect, { target: { value: 'Tumakuru' } });

    await waitFor(() => {
      expect(getPricesSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          district: 'Tumakuru',
          page: 1,
        })
      );
    });

    // Reset filters
    const resetBtn = screen.getByRole('button', { name: /Reset/i });
    fireEvent.click(resetBtn);

    await waitFor(() => {
      expect(getPricesSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          district: undefined,
          crop_code: undefined,
          page: 1,
        })
      );
    });
  });

  it('renders API error state separately with Retry button', async () => {
    vi.spyOn(priceService, 'getPrices').mockRejectedValueOnce(
      new Error('Database operational connection failure')
    );

    renderComponent();

    await waitFor(() => {
      expect(screen.getByText('Unable to Connect to Price Service')).toBeInTheDocument();
      expect(screen.getByText(/Database operational connection failure/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Retry Connection/i })).toBeInTheDocument();
    });
  });

  it('synchronizes filters from URL search parameters on initial load', async () => {
    const getPricesSpy = vi.spyOn(priceService, 'getPrices').mockResolvedValue({
      items: [mockPriceRecord],
      pagination: { total: 1, page: 1, page_size: 20, total_pages: 1, has_next: false, has_previous: false },
    });

    renderComponent(['/market-prices?q=davangere&crop_code=ragi&district=Tumakuru&preset=last_7d']);

    await waitFor(() => {
      expect(getPricesSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          q: 'davangere',
          crop_code: 'ragi',
          district: 'Tumakuru',
        })
      );
    });
  });

  it('normalizes legacy URL district spelling alias "Tumkur" to canonical "Tumakuru"', async () => {
    const getPricesSpy = vi.spyOn(priceService, 'getPrices').mockResolvedValue({
      items: [mockPriceRecord],
      pagination: { total: 1, page: 1, page_size: 20, total_pages: 1, has_next: false, has_previous: false },
    });

    renderComponent(['/market-prices?district=Tumkur']);

    await waitFor(() => {
      expect(getPricesSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          district: 'Tumakuru',
        })
      );
    });
  });

  it('renders distinct Tumakuru APMC and Tiptur APMC observations without merging them', async () => {
    const tipturRecord = {
      ...mockPriceRecord,
      id: 102,
      market_id: 6,
      market_code: 'tiptur-apmc',
      crop_name: 'Coconut',
      market_name: 'Tiptur APMC Copra Yard',
      modal_price: 10500,
    };

    vi.spyOn(priceService, 'getPrices').mockResolvedValue({
      items: [mockPriceRecord, tipturRecord],
      pagination: { total: 2, page: 1, page_size: 20, total_pages: 1, has_next: false, has_previous: false },
    });

    renderComponent(['/market-prices?district=Tumakuru']);

    await waitFor(() => {
      expect(screen.getByText('Tumakuru APMC')).toBeInTheDocument();
      expect(screen.getByText('₹3,350')).toBeInTheDocument();
      expect(screen.getByText('Tiptur APMC Copra Yard')).toBeInTheDocument();
      expect(screen.getByText('₹10,500')).toBeInTheDocument();
    });
  });
});
