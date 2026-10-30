import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { NearbyMarketsPage } from './NearbyMarketsPage';
import { marketService } from '../services';
import { MarketNearby } from '../types';

describe('NearbyMarketsPage Real Map & Geolocation Integration', () => {
  let queryClient: QueryClient;

  const mockNearbyMarkets: MarketNearby[] = [
    {
      id: 1,
      code: 'yeshwanthpur-apmc',
      name: 'Yeshwanthpur APMC',
      kannada_name: 'ಯಶವಂತಪುರ ಎಪಿಎಂಸಿ',
      district: 'Bengaluru Urban',
      taluk: 'Bengaluru North',
      state: 'Karnataka',
      latitude: 13.0234,
      longitude: 77.5512,
      is_apmc_registered: true,
      market_type: 'principal_market_yard',
      is_active: true,
      address: 'APMC Yard, Yeshwanthpur, Bengaluru - 560022',
      phone: '080-23371234',
      distance_km: 7.2,
      distance_type: 'geodetic_haversine',
      distance_note: 'Straight-line geodetic distance',
      verification_status: 'verified',
    },
    {
      id: 2,
      code: 'ramanagara-apmc',
      name: 'Ramanagara APMC',
      kannada_name: 'ರಾಮನಗರ ಎಪಿಎಂಸಿ',
      district: 'Ramanagara',
      taluk: 'Ramanagara',
      state: 'Karnataka',
      latitude: 12.7208,
      longitude: 77.2798,
      is_apmc_registered: true,
      market_type: 'principal_market_yard',
      is_active: true,
      address: 'Silk Market Yard, Ramanagara - 562159',
      phone: '08113-222333',
      distance_km: 44.5,
      distance_type: 'geodetic_haversine',
      distance_note: 'Straight-line geodetic distance',
      verification_status: 'verified',
    },
    {
      id: 3,
      code: 'magadi-sub-yard',
      name: 'Magadi Sub-Market Yard',
      kannada_name: 'ಮಾಗಡಿ ಉಪ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ',
      district: 'Ramanagara',
      taluk: 'Magadi',
      state: 'Karnataka',
      latitude: 12.9566,
      longitude: 77.2289,
      is_apmc_registered: true,
      market_type: 'sub_market_yard',
      is_active: true,
      address: 'Magadi Town APMC Sub-Yard',
      phone: null,
      distance_km: 42.1,
      distance_type: 'geodetic_haversine',
      distance_note: 'Straight-line geodetic distance',
      verification_status: 'verified',
    },
  ];

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: {
        queries: {
          retry: false,
        },
      },
    });
    vi.clearAllMocks();
    vi.spyOn(marketService, 'getNearbyMarkets').mockResolvedValue(mockNearbyMarkets);
  });

  const renderComponent = () =>
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <NearbyMarketsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

  it('renders page header with authentic verified Karnataka APMC status', async () => {
    renderComponent();

    expect(screen.getByRole('heading', { level: 1, name: /Nearby Markets/i })).toBeInTheDocument();
    expect(
      screen.getByText(/Verified APMC Yards & Sub-Yards across Karnataka/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Distance Origin:/i)).toBeInTheDocument();
    expect(screen.getByText(/Bengaluru \(Karnataka Default Reference\)/i)).toBeInTheDocument();
  });

  it('renders market cards with accurate distances and APMC badges', async () => {
    renderComponent();

    await waitFor(() => {
      expect(screen.getAllByText(/Yeshwanthpur APMC/i).length).toBeGreaterThan(0);
    });

    expect(screen.getAllByText(/Ramanagara APMC/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Magadi Sub-Market Yard/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/7.2 km/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Sub-Yard/i).length).toBeGreaterThan(0);
  });

  it('renders OpenStreetMap attribution and map legend', async () => {
    renderComponent();

    await waitFor(() => {
      expect(screen.getAllByText(/OpenStreetMap/i).length).toBeGreaterThan(0);
    });

    expect(screen.getByText(/Map Legend/i)).toBeInTheDocument();
    expect(screen.getByText(/Principal APMC Yard/i)).toBeInTheDocument();
    expect(screen.getByText(/Sub-Market Yard/i)).toBeInTheDocument();
    expect(screen.getByText(/Mandi Coordinates Mapped/i)).toBeInTheDocument();
  });

  it('filters markets dynamically via search input', async () => {
    renderComponent();

    await waitFor(() => {
      expect(screen.getAllByText(/Ramanagara APMC/i).length).toBeGreaterThan(0);
    });

    const searchInput = screen.getByPlaceholderText(/Search market or district/i);
    fireEvent.change(searchInput, { target: { value: 'Magadi' } });

    expect(screen.getAllByText(/Magadi Sub-Market Yard/i).length).toBeGreaterThan(0);
    expect(screen.queryByText(/Yeshwanthpur APMC/i)).not.toBeInTheDocument();
  });

  it('allows clicking a market card to focus and view its details', async () => {
    renderComponent();

    await waitFor(() => {
      expect(screen.getAllByText(/Ramanagara APMC/i).length).toBeGreaterThan(0);
    });

    const ramanagaraButtons = screen.getAllByRole('button');
    const ramanagaraCard = ramanagaraButtons.find((btn) =>
      btn.textContent?.includes('Ramanagara APMC')
    );
    expect(ramanagaraCard).toBeDefined();
    if (ramanagaraCard) {
      fireEvent.click(ramanagaraCard);
    }

    await waitFor(() => {
      expect(
        screen.getAllByText(/Silk Market Yard, Ramanagara - 562159/i).length
      ).toBeGreaterThan(0);
    });
  });

  it('handles user geolocation request when permission is granted', async () => {
    const mockGeolocation = {
      getCurrentPosition: vi.fn().mockImplementation((success) =>
        success({
          coords: {
            latitude: 12.5218,
            longitude: 76.8951,
          },
        })
      ),
    };
    // @ts-expect-error - mock navigator
    navigator.geolocation = mockGeolocation;

    renderComponent();

    const locateBtn = screen.getByRole('button', { name: /Use My Location/i });
    fireEvent.click(locateBtn);

    await waitFor(() => {
      expect(screen.getByText(/GPS location acquired/i)).toBeInTheDocument();
      expect(screen.getByText(/Your Farm Location \(GPS Verified\)/i)).toBeInTheDocument();
    });

    expect(marketService.getNearbyMarkets).toHaveBeenCalledWith(
      expect.objectContaining({
        latitude: 12.5218,
        longitude: 76.8951,
      })
    );
  });

  it('handles user geolocation denial honestly without pretending fake coordinates', async () => {
    const mockGeolocation = {
      getCurrentPosition: vi.fn().mockImplementation((_success, error) =>
        error({
          code: 1, // PERMISSION_DENIED
          PERMISSION_DENIED: 1,
        })
      ),
    };
    // @ts-expect-error - mock navigator
    navigator.geolocation = mockGeolocation;

    renderComponent();

    const locateBtn = screen.getByRole('button', { name: /Use My Location/i });
    fireEvent.click(locateBtn);

    await waitFor(() => {
      expect(screen.getByText(/Location permission was denied/i)).toBeInTheDocument();
      // Keeps honest default reference label
      expect(screen.getByText(/Bengaluru \(Karnataka Default Reference\)/i)).toBeInTheDocument();
    });
  });
});
