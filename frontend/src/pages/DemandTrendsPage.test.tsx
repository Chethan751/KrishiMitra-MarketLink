import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { DemandTrendsPage } from './DemandTrendsPage';
import { demandService } from '../services';

describe('DemandTrendsPage Component', () => {
  let queryClient: QueryClient;

  const mockOverview = {
    total_canonical_crops: 36,
    reporting_crops_count: 18,
    total_canonical_markets: 43,
    reporting_markets_count: 26,
    reporting_districts_count: 20,
    total_reported_arrival_tonnes: null,
    average_modal_price: 3450.0,
    latest_reporting_date: '2026-10-30',
    data_sufficiency_breakdown: {
      sufficient: 0,
      single_observation_only: 18,
      no_data: 18,
    },
    data_reality_note: 'Official AGMARKNET bulletin supplies modal price data without arrival tonnage.',
    source_agency: 'data.gov.in (AGMARKNET)',
  };

  const mockCropsResponse = {
    total: 2,
    active_filters: {},
    items: [
      {
        crop_code: 'ragi',
        crop_name: 'Ragi',
        crop_kannada_name: 'ರಾಗಿ',
        category: 'Cereals',
        reporting_markets_count: 8,
        reporting_market_names: ['Yeshwanthpur APMC', 'Kolar APMC'],
        latest_modal_price: 3200.0,
        min_price: 3000.0,
        max_price: 3400.0,
        price_unit: '₹/Quintal',
        price_change_percentage: null,
        latest_arrival_quantity: null,
        arrival_unit: null,
        arrival_change_percentage: null,
        demand_signal: 'single_observation_only',
        demand_signal_label: 'Single Session (Baseline)',
        demand_signal_kannada: 'ಏಕ ದಿನದ ಮಾಹಿತಿ ಮಾತ್ರ',
        data_sufficiency_status: 'single_observation_only',
        confidence_level: 'low',
        latest_reporting_date: '2026-10-30',
        freshness_badge: '🟢 Fresh (Active)',
        rationale: 'Verified trade observation recorded on 2026-10-30 with modal price ₹3200.00/Quintal.',
      },
      {
        crop_code: 'potato',
        crop_name: 'Potato',
        crop_kannada_name: 'ಆಲೂಗಡ್ಡೆ',
        category: 'Vegetables',
        reporting_markets_count: 5,
        reporting_market_names: ['Kolar APMC', 'Bandipalya APMC'],
        latest_modal_price: 2400.0,
        min_price: 2100.0,
        max_price: 2700.0,
        price_unit: '₹/Quintal',
        price_change_percentage: null,
        latest_arrival_quantity: null,
        arrival_unit: null,
        arrival_change_percentage: null,
        demand_signal: 'single_observation_only',
        demand_signal_label: 'Single Session (Baseline)',
        demand_signal_kannada: 'ಏಕ ದಿನದ ಮಾಹಿತಿ ಮಾತ್ರ',
        data_sufficiency_status: 'single_observation_only',
        confidence_level: 'low',
        latest_reporting_date: '2026-10-30',
        freshness_badge: '🟢 Fresh (Active)',
        rationale: 'Verified trade observation recorded on 2026-10-30 with modal price ₹2400.00/Quintal.',
      },
    ],
  };

  const mockCompareResponse = {
    crop_code: 'ragi',
    crop_name: 'Ragi',
    crop_kannada_name: 'ರಾಗಿ',
    markets_compared_count: 2,
    mean_modal_price: 3100.0,
    price_unit: '₹/Quintal',
    methodology: 'Cross-market benchmark across 2 APMC mandis',
    notes: null,
    items: [
      {
        market_code: 'yeshwanthpur-apmc',
        market_name: 'Yeshwanthpur APMC',
        district: 'Bengaluru Urban',
        taluk: 'Bengaluru North',
        modal_price: 3200.0,
        min_price: 3000.0,
        max_price: 3400.0,
        price_unit: '₹/Quintal',
        arrival_quantity: null,
        arrival_unit: null,
        reported_date: '2026-10-30',
        price_difference_from_mean: 100.0,
        demand_signal: 'observed_session',
        data_sufficiency_status: 'single_observation_only',
      },
      {
        market_code: 'kolar-apmc',
        market_name: 'Kolar APMC',
        district: 'Kolar',
        taluk: 'Kolar',
        modal_price: 3000.0,
        min_price: 2800.0,
        max_price: 3200.0,
        price_unit: '₹/Quintal',
        arrival_quantity: null,
        arrival_unit: null,
        reported_date: '2026-10-30',
        price_difference_from_mean: -100.0,
        demand_signal: 'observed_session',
        data_sufficiency_status: 'single_observation_only',
      },
    ],
  };

  const mockCoverageResponse = {
    total_districts: 31,
    districts_with_reports: 20,
    districts_without_reports: 11,
    tumakuru_diagnostic_note:
      'Tumakuru District Coverage Status: Registered physical markets are Tumakuru APMC Market Yard and Tiptur APMC Copra Yard. In the statutory AGMARKNET bulletin for session date 2026-10-30, neither market reported trade sessions. In accordance with zero-fabrication rules, 0 price observations are displayed.',
    as_of_date: '2026-10-30',
    district_coverage: [
      {
        district: 'Bengaluru Urban',
        total_markets: 2,
        reporting_markets: 1,
        verified_observations_count: 14,
        latest_reporting_date: '2026-10-30',
        status: 'active' as const,
      },
      {
        district: 'Tumakuru',
        total_markets: 2,
        reporting_markets: 0,
        verified_observations_count: 0,
        latest_reporting_date: null,
        status: 'no_recent_trades' as const,
      },
    ],
  };

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false, gcTime: 0 },
      },
    });
    vi.clearAllMocks();

    vi.spyOn(demandService, 'getOverview').mockResolvedValue(mockOverview);
    vi.spyOn(demandService, 'getCropDemand').mockResolvedValue(mockCropsResponse);
    vi.spyOn(demandService, 'compareMarkets').mockResolvedValue(mockCompareResponse);
    vi.spyOn(demandService, 'getCoverage').mockResolvedValue(mockCoverageResponse);
  });

  const renderComponent = () =>
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <DemandTrendsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

  it('renders overview stats cards with authentic counts', async () => {
    renderComponent();

    await waitFor(() => {
      expect(screen.getByText(/18 \/ 36/i)).toBeInTheDocument();
      expect(screen.getByText(/26 \/ 43/i)).toBeInTheDocument();
      expect(screen.getByText(/20 \/ 31/i)).toBeInTheDocument();
      expect(screen.getByText(/₹3,450/i)).toBeInTheDocument();
    });
  });

  it('renders crop-wise demand intelligence cards with English and Kannada titles', async () => {
    renderComponent();

    await waitFor(() => {
      expect(screen.getByText('Ragi')).toBeInTheDocument();
      expect(screen.getByText('(ರಾಗಿ)')).toBeInTheDocument();
      expect(screen.getByText('Potato')).toBeInTheDocument();
      expect(screen.getByText('(ಆಲೂಗಡ್ಡೆ)')).toBeInTheDocument();
    });

    // Check modal price
    expect(screen.getByText('₹3,200')).toBeInTheDocument();
    expect(screen.getByText('₹2,400')).toBeInTheDocument();
  });

  it('displays honest contextual notice when Tumakuru district is selected', async () => {
    renderComponent();

    const districtSelect = screen.getByLabelText(/district/i);
    fireEvent.change(districtSelect, { target: { value: 'Tumakuru' } });

    await waitFor(() => {
      expect(screen.getByText(/Tumakuru District Trade Reality Notice:/i)).toBeInTheDocument();
      expect(screen.getByText(/Tumakuru APMC Market Yard \(tumakuru-apmc\) and Tiptur APMC Copra Yard/i)).toBeInTheDocument();
    });
  });

  it('allows switching to Market Comparison tab', async () => {
    renderComponent();

    const compareTabBtn = screen.getByRole('button', { name: /market comparison/i });
    fireEvent.click(compareTabBtn);

    await waitFor(() => {
      expect(screen.getByText(/Statewide Average Modal Price:/i)).toBeInTheDocument();
      expect(screen.getByText(/₹3,100/i)).toBeInTheDocument();
      expect(screen.getByText('Yeshwanthpur APMC')).toBeInTheDocument();
      expect(screen.getByText('Kolar APMC')).toBeInTheDocument();
    });
  });

  it('allows switching to District Coverage Audit tab', async () => {
    renderComponent();

    const coverageTabBtn = screen.getByRole('button', { name: /district coverage audit/i });
    fireEvent.click(coverageTabBtn);

    await waitFor(() => {
      expect(screen.getByText(/Karnataka 31-District Trade Coverage Audit/i)).toBeInTheDocument();
      expect(screen.getByText(/Tumakuru District Coverage Audit Diagnostic:/i)).toBeInTheDocument();
      expect(screen.getByText('Bengaluru Urban')).toBeInTheDocument();
    });
  });
});

