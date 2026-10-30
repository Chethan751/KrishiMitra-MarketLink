import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { BuyersPage } from './BuyersPage';
import { buyerService, cropService } from '../services';

describe('BuyersPage Component', () => {
  let queryClient: QueryClient;

  const mockCrops = {
    items: [
      { id: 1, code: 'ragi', name: 'Ragi', kannada_name: 'ರಾಗಿ', category: 'Cereals', is_active: true },
      { id: 2, code: 'tomato', name: 'Tomato', kannada_name: 'ಟೊಮ್ಯಾಟೊ', category: 'Vegetables', is_active: true },
    ],
    pagination: {
      total: 2,
      page: 1,
      page_size: 50,
      total_pages: 1,
      has_next: false,
      has_previous: false,
    },
  };

  const mockBuyersResponse = {
    total: 1,
    page: 1,
    page_size: 50,
    total_pages: 1,
    verified_count: 1,
    pending_count: 0,
    items: [
      {
        id: 1,
        buyer_code: 'BYR-MAN-4A1B',
        business_name: 'Cauvery Agri Traders',
        buyer_type: 'Wholesale Trader',
        district: 'Mandya',
        taluk: 'Mandya',
        state: 'Karnataka',
        public_phone: '08232-224411',
        is_verified: true,
        verification_status: 'verified',
        verification_badge: 'APMC Licensed Trader',
        is_active: true,
        crops: [
          {
            id: 1,
            buyer_id: 1,
            crop_id: 1,
            crop_code: 'ragi',
            crop_name: 'Ragi',
            variety: 'Local',
            minimum_quantity: 25.0,
            quantity_unit: 'Quintals',
            is_active: true,
          },
        ],
        market_coverages: [],
        is_self_reported: false,
      },
    ],
  };

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();

    vi.spyOn(cropService, 'getCrops').mockResolvedValue(mockCrops);
    vi.spyOn(buyerService, 'listBuyers').mockResolvedValue(mockBuyersResponse);
    vi.spyOn(buyerService, 'getNearbyBuyers').mockResolvedValue(mockBuyersResponse);
  });

  const renderComponent = () =>
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <BuyersPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

  it('renders page title and honest verification notice', async () => {
    renderComponent();

    expect(screen.getByText(/Nearby Buyers & Aggregators/i)).toBeInTheDocument();
    expect(screen.getByText(/Authentic Karnataka Buyer Verification Policy/i)).toBeInTheDocument();
  });

  it('renders verified buyer card with commodities and badges', async () => {
    renderComponent();

    await waitFor(() => {
      expect(screen.getByText('Cauvery Agri Traders')).toBeInTheDocument();
    });

    expect(screen.getByText('BYR-MAN-4A1B')).toBeInTheDocument();
    expect(screen.getByText(/APMC Licensed Trader/i)).toBeInTheDocument();
    expect(screen.getByText(/08232-224411/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Ragi/i).length).toBeGreaterThan(0);
  });

  it('renders honest empty state when 0 buyers match filters', async () => {
    vi.spyOn(buyerService, 'listBuyers').mockResolvedValue({
      total: 0,
      page: 1,
      page_size: 50,
      total_pages: 1,
      verified_count: 0,
      pending_count: 0,
      items: [],
    });

    renderComponent();

    await waitFor(() => {
      expect(screen.getByText(/No Verified Market Buyers Found Matching Selected Filters/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Register as a Karnataka Buyer \/ Trader/i)).toBeInTheDocument();
  });

  it('opens enquiry submission modal and displays consent checkbox', async () => {
    renderComponent();

    await waitFor(() => {
      expect(screen.getByText('Cauvery Agri Traders')).toBeInTheDocument();
    });

    const sendEnquiryBtn = screen.getByRole('button', { name: /Send Enquiry/i });
    fireEvent.click(sendEnquiryBtn);

    expect(screen.getByText(/Send Produce Enquiry/i)).toBeInTheDocument();
    expect(screen.getByText(/I give affirmative consent to share my telephone number/i)).toBeInTheDocument();
  });

  it('allows adding to comparison modal', async () => {
    renderComponent();

    await waitFor(() => {
      expect(screen.getByText('Cauvery Agri Traders')).toBeInTheDocument();
    });

    const compareBtn = screen.getByRole('button', { name: /\+ Compare/i });
    fireEvent.click(compareBtn);

    expect(screen.getByRole('button', { name: /Compare \(1\)/i })).toBeInTheDocument();
  });
});
