import React, { useState, useMemo } from 'react';
import { useOutletContext } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Search,
  Phone,
  Building2,
  RefreshCw,
  AlertCircle,
  ShieldCheck,
  Navigation,
  CheckCircle2,
  XCircle,
  RotateCcw,
} from 'lucide-react';
import { marketService } from '../services';
import { MarketNearby } from '../types';
import { MarketMap } from '../components/markets/MarketMap';

export const NearbyMarketsPage: React.FC = () => {
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en' } | null>();
  const currentLanguage = outletContext?.currentLanguage || 'en';
  const kn = currentLanguage === 'kn';

  // State: Honest origin management (explicitly tracks whether coordinates are from verified user GPS)
  const [origin, setOrigin] = useState<{
    lat: number;
    lng: number;
    name: string;
    isUserGps: boolean;
  }>({
    lat: 12.9716,
    lng: 77.5946,
    name: 'Bengaluru (Karnataka Default Reference)',
    isUserGps: false,
  });

  const [radiusKm, setRadiusKm] = useState<number>(100);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedMarketId, setSelectedMarketId] = useState<number | null>(null);
  const [isLocating, setIsLocating] = useState<boolean>(false);
  const [locationNotice, setLocationNotice] = useState<{
    type: 'success' | 'info' | 'warning' | 'error';
    message: string;
  } | null>(null);

  // Fetch nearby markets using geodetic distance API
  const {
    data: nearbyMarkets,
    isLoading,
    isError,
    error,
    refetch,
    isFetching,
  } = useQuery({
    queryKey: ['nearby-markets', origin.lat, origin.lng, radiusKm],
    queryFn: () =>
      marketService.getNearbyMarkets({
        latitude: origin.lat,
        longitude: origin.lng,
        radius_km: radiusKm,
        limit: 50,
      }),
    staleTime: 5 * 60 * 1000,
  });

  const rawMarkets: MarketNearby[] = nearbyMarkets || [];

  // Client-side search filtering
  const filteredMarkets = useMemo(() => {
    if (!searchQuery.trim()) return rawMarkets;
    const q = searchQuery.toLowerCase().trim();
    return rawMarkets.filter(
      (m) =>
        m.name.toLowerCase().includes(q) ||
        m.district.toLowerCase().includes(q) ||
        (m.taluk && m.taluk.toLowerCase().includes(q)) ||
        (m.kannada_name && m.kannada_name.includes(q))
    );
  }, [rawMarkets, searchQuery]);

  // Active / Selected market
  const activeMarket = useMemo(() => {
    if (selectedMarketId) {
      const found = filteredMarkets.find((m) => m.id === selectedMarketId);
      if (found) return found;
    }
    return filteredMarkets[0] || null;
  }, [filteredMarkets, selectedMarketId]);

  // Geolocation permission and coordinate acquisition workflow
  const handleRequestLocation = () => {
    if (!navigator.geolocation) {
      setLocationNotice({
        type: 'error',
        message: kn
          ? 'ನಿಮ್ಮ ಬ್ರೌಸರ್ ಜಿಪಿಎಸ್ ಸ್ಥಳವನ್ನು ಬೆಂಬಲಿಸುವುದಿಲ್ಲ.'
          : 'Geolocation is not supported by your browser.',
      });
      return;
    }

    setIsLocating(true);
    setLocationNotice({
      type: 'info',
      message: kn ? 'ನಿಮ್ಮ ಜಿಪಿಎಸ್ ಸ್ಥಳ ಪಡೆಯಲಾಗುತ್ತಿದೆ...' : 'Acquiring GPS location...',
    });

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setIsLocating(false);
        setOrigin({
          lat: position.coords.latitude,
          lng: position.coords.longitude,
          name: kn
            ? 'ನಿಮ್ಮ ಫಾರ್ಮ್ ಸ್ಥಳ (ಜಿಪಿಎಸ್ ಪರಿಶೀಲಿಸಲಾಗಿದೆ)'
            : 'Your Farm Location (GPS Verified)',
          isUserGps: true,
        });
        setLocationNotice({
          type: 'success',
          message: kn
            ? 'ನಿಮ್ಮ ಜಿಪಿಎಸ್ ಸ್ಥಳವನ್ನು ಯಶಸ್ವಿಯಾಗಿ ಗುರುತಿಸಲಾಗಿದೆ. ಹತ್ತಿರದ ಮಂಡಿಗಳನ್ನು ನವೀಕರಿಸಲಾಗಿದೆ.'
            : 'GPS location acquired. Nearby APMC markets updated based on your coordinates.',
        });
      },
      (err) => {
        setIsLocating(false);
        if (err.code === err.PERMISSION_DENIED) {
          setLocationNotice({
            type: 'warning',
            message: kn
              ? 'ಸ್ಥಳದ ಅನುಮತಿಯನ್ನು ನಿರಾಕರಿಸಲಾಗಿದೆ. ಕರ್ನಾಟಕ ಕೇಂದ್ರ ಉಲ್ಲೇಖವನ್ನು ಬಳಸಲಾಗುತ್ತಿದೆ.'
              : 'Location permission was denied. Continuing with Karnataka central reference center.',
          });
        } else {
          setLocationNotice({
            type: 'warning',
            message: kn
              ? 'ಜಿಪಿಎಸ್ ಸಿಗ್ನಲ್ ಪಡೆಯಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ. ಪೂರ್ವನಿಯೋಜಿತ ಉಲ್ಲೇಖವನ್ನು ಬಳಸಲಾಗುತ್ತಿದೆ.'
              : 'Unable to acquire GPS fix. Continuing with Karnataka central reference center.',
          });
        }
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 }
    );
  };

  const handleResetLocation = () => {
    setOrigin({
      lat: 12.9716,
      lng: 77.5946,
      name: 'Bengaluru (Karnataka Default Reference)',
      isUserGps: false,
    });
    setLocationNotice(null);
  };

  return (
    <div className="mx-auto max-w-[1440px] px-6 py-10 md:px-20 space-y-6">
      {/* Page Title & Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-foreground md:text-4xl">
            {kn ? 'ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆಗಳು' : 'Nearby Markets'}
          </h1>
          <p className="mt-1 text-muted-foreground">
            {kn
              ? 'ಕರ್ನಾಟಕದ ಅಧಿಕೃತ ಎಪಿಎಂಸಿ ಮಂಡಿಗಳನ್ನು ನೈಜ ನಕ್ಷೆ ಮತ್ತು ನೇರ ದೂರದೊಂದಿಗೆ ಅನ್ವೇಷಿಸಿ'
              : 'Explore verified Karnataka APMC wholesale markets with live OpenStreetMap tiles and straight-line distances.'}
          </p>
          <p className="text-sm text-primary font-medium mt-1 flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-primary" />
            <span>
              {kn
                ? 'ಅಧಿಕೃತ ಕೃಷಿ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಧಿಕಾರದಿಂದ ಪರಿಶೀಲಿಸಲಾದ ಸ್ಥಳಗಳು ಮತ್ತು ನಿರ್ದೇಶಾಂಕಗಳು'
                : 'Verified APMC Yards & Sub-Yards across Karnataka'}
            </span>
          </p>
        </div>

        <div className="flex items-center gap-2 self-start sm:self-center flex-wrap">
          <button
            type="button"
            onClick={handleRequestLocation}
            disabled={isLocating}
            className={`inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-lg border transition-colors cursor-pointer ${
              origin.isUserGps
                ? 'border-emerald-600 bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300'
                : 'border-border bg-card text-foreground hover:bg-secondary'
            }`}
          >
            <Navigation
              className={`w-3.5 h-3.5 ${
                isLocating
                  ? 'animate-spin text-primary'
                  : origin.isUserGps
                  ? 'text-emerald-600'
                  : 'text-primary'
              }`}
            />
            <span>
              {isLocating
                ? kn
                  ? 'ಸ್ಥಳ ಪತ್ತೆಮಾಡಲಾಗುತ್ತಿದೆ...'
                  : 'Locating...'
                : origin.isUserGps
                ? kn
                  ? 'ಜಿಪಿಎಸ್ ಸಕ್ರಿಯವಾಗಿದೆ'
                  : 'GPS Location Active'
                : kn
                ? 'ನನ್ನ ಸ್ಥಳ ಬಳಸಿ'
                : 'Use My Location'}
            </span>
          </button>

          {origin.isUserGps && (
            <button
              type="button"
              onClick={handleResetLocation}
              className="inline-flex items-center gap-1 px-2.5 py-2 text-xs font-semibold rounded-lg border border-border bg-card text-muted-foreground hover:text-foreground hover:bg-secondary transition-colors"
              title={kn ? 'ಮರುಹೊಂದಿಸಿ' : 'Reset to default center'}
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          )}

          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-lg border border-border bg-card text-foreground hover:bg-secondary transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-primary ${isFetching ? 'animate-spin' : ''}`} />
            <span>{kn ? 'ನವೀಕರಿಸಿ' : 'Refresh'}</span>
          </button>
        </div>
      </div>

      {/* Geolocation Feedback Notice */}
      {locationNotice && (
        <div
          className={`flex items-center justify-between p-3 rounded-xl border text-xs ${
            locationNotice.type === 'success'
              ? 'border-emerald-200 bg-emerald-50 dark:bg-emerald-950/30 text-emerald-900 dark:text-emerald-200'
              : locationNotice.type === 'error'
              ? 'border-destructive/20 bg-destructive/10 text-destructive'
              : 'border-amber-200 bg-amber-50 dark:bg-amber-950/30 text-amber-900 dark:text-amber-200'
          }`}
        >
          <div className="flex items-center gap-2">
            {locationNotice.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            ) : (
              <AlertCircle className="w-4 h-4 text-amber-600 shrink-0" />
            )}
            <span>{locationNotice.message}</span>
          </div>
          <button
            type="button"
            onClick={() => setLocationNotice(null)}
            className="text-xs font-bold hover:opacity-80 p-1"
          >
            <XCircle className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Origin Center Status Pill */}
      <div className="flex items-center justify-between flex-wrap gap-2 text-xs text-muted-foreground px-1 py-0.5">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-foreground">
            {kn ? 'ಲೆಕ್ಕಾಚಾರದ ಕೇಂದ್ರ:' : 'Distance Origin:'}
          </span>
          <span
            className={`font-medium px-2 py-0.5 rounded-full ${
              origin.isUserGps
                ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                : 'bg-secondary text-muted-foreground'
            }`}
          >
            {origin.name}
          </span>
        </div>
        <span className="text-[11px] text-muted-foreground">
          {origin.isUserGps
            ? kn
              ? 'ಪರಿಶೀಲಿಸಿದ ಜಿಪಿಎಸ್ ನಿರ್ದೇಶಾಂಕಗಳು'
              : 'Accurate to your device GPS'
            : kn
              ? 'ಪೂರ್ವನಿಯೋಜಿತ ಕರ್ನಾಟಕ ಉಲ್ಲೇಖ ಬಿಂದು'
              : 'Default Karnataka central reference point'}
        </span>
      </div>

      <div className="mt-4 grid gap-6 lg:grid-cols-5">
        {/* Left Column: Filter Controls and Market List */}
        <div className="space-y-4 lg:col-span-2">
          {/* Search & Radius Filter */}
          <div className="flex flex-col sm:flex-row gap-2 rounded-2xl border border-border bg-card p-2 shadow-xs">
            <div className="flex flex-1 items-center px-2">
              <Search className="text-muted-foreground shrink-0 mr-2" size={18} />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={kn ? 'ಮಾರುಕಟ್ಟೆ ಅಥವಾ ಜಿಲ್ಲೆ ಹುಡುಕಿ...' : 'Search market or district...'}
                className="w-full bg-transparent outline-none text-foreground text-sm py-1 font-medium"
              />
            </div>
            <div className="flex items-center gap-2">
              <select
                value={radiusKm}
                onChange={(e) => setRadiusKm(Number(e.target.value))}
                className="rounded-xl bg-secondary px-3 py-2 text-xs text-foreground font-semibold outline-none cursor-pointer"
              >
                <option value={25}>25 km radius</option>
                <option value={50}>50 km radius</option>
                <option value={100}>100 km radius</option>
                <option value={200}>200 km radius</option>
              </select>
            </div>
          </div>

          {/* Subheader with count */}
          <div className="flex items-center justify-between text-xs text-muted-foreground px-1">
            <span>
              {kn
                ? `${filteredMarkets.length} ಮಾರುಕಟ್ಟೆಗಳು (${radiusKm} ಕಿ.ಮೀ ಒಳಗೆ)`
                : `Showing ${filteredMarkets.length} markets within ${radiusKm} km`}
            </span>
            <span className="text-primary font-medium flex items-center gap-1">
              <ShieldCheck className="w-3.5 h-3.5" /> APMC Verified
            </span>
          </div>

          {/* Markets List Container */}
          <div className="space-y-3 max-h-[640px] overflow-y-auto pr-1">
            {isLoading ? (
              <div className="p-8 text-center bg-card rounded-2xl border border-border">
                <RefreshCw className="w-6 h-6 text-primary animate-spin mx-auto mb-2" />
                <p className="text-xs font-semibold text-foreground">
                  {kn ? 'ಮಾರುಕಟ್ಟೆ ಮಾಹಿತಿ ಪಡೆಯಲಾಗುತ್ತಿದೆ...' : 'Loading nearby markets from database...'}
                </p>
              </div>
            ) : isError ? (
              <div className="p-6 text-center bg-destructive/10 rounded-2xl border border-destructive/20 text-xs">
                <AlertCircle className="w-6 h-6 text-destructive mx-auto mb-2" />
                <p className="font-semibold text-destructive">
                  {error instanceof Error ? error.message : 'Failed to load markets'}
                </p>
                <button
                  type="button"
                  onClick={() => refetch()}
                  className="mt-3 px-3 py-1.5 rounded-lg bg-primary text-primary-foreground font-semibold"
                >
                  {kn ? 'ಮರುಪ್ರಯತ್ನಿಸಿ' : 'Retry'}
                </button>
              </div>
            ) : filteredMarkets.length === 0 ? (
              <div className="p-8 text-center bg-card rounded-2xl border border-border text-xs text-muted-foreground">
                <p className="font-semibold text-foreground">
                  {kn ? 'ಯಾವುದೇ ಮಾರುಕಟ್ಟೆಗಳು ಕಂಡುಬಂದಿಲ್ಲ' : 'No markets found within this radius'}
                </p>
                <p className="mt-1">
                  {kn ? 'ಹುಡುಕಾಟ ಪದ ಬದಲಿಸಿ ಅಥವಾ ತ್ರಿಜ್ಯ ಹೆಚ್ಚಿಸಿ.' : 'Try expanding the search radius to 100 km or 200 km.'}
                </p>
              </div>
            ) : (
              filteredMarkets.map((m) => {
                const isSelected = activeMarket?.id === m.id;
                return (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setSelectedMarketId(m.id)}
                    className={`w-full rounded-2xl border p-4 text-left transition-all cursor-pointer ${
                      isSelected
                        ? 'border-primary ring-2 ring-primary/30 shadow-md bg-card'
                        : 'border-border bg-card hover:border-primary/50'
                    }`}
                    style={{ boxShadow: 'var(--shadow-soft)' }}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="font-bold text-foreground text-base block">{m.name}</span>
                        {m.kannada_name && (
                          <span className="text-xs text-primary font-medium">{m.kannada_name}</span>
                        )}
                      </div>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-bold shrink-0 ${
                          m.is_apmc_registered
                            ? 'bg-secondary text-primary'
                            : 'bg-muted text-muted-foreground'
                        }`}
                      >
                        {m.market_type === 'sub_market_yard'
                          ? kn
                            ? 'ಉಪ ಪ್ರಾಂಗಣ'
                            : 'Sub-Yard'
                          : m.is_apmc_registered
                          ? kn
                            ? 'ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ'
                            : 'APMC Yard'
                          : kn
                          ? 'ಇತರೆ'
                          : 'Other'}
                      </span>
                    </div>

                    <p className="text-xs text-muted-foreground mt-1">
                      {m.district} {m.taluk ? `• Taluk: ${m.taluk}` : ''} •{' '}
                      <span className="font-semibold text-foreground">{m.distance_km} km</span>
                      <span className="text-[11px] ml-1 text-muted-foreground">(straight-line)</span>
                    </p>

                    {m.address && (
                      <p className="mt-1.5 text-xs text-muted-foreground line-clamp-1">
                        {m.address}
                      </p>
                    )}

                    <div className="mt-2.5 flex items-center justify-between text-xs text-muted-foreground pt-2 border-t border-border/50">
                      <span className="flex items-center gap-1">
                        <Building2 size={13} className="text-primary" />
                        {m.market_type ? m.market_type.replace(/_/g, ' ') : 'Market Yard'}
                      </span>
                      {m.phone && (
                        <span className="flex items-center gap-1 font-mono text-[11px]">
                          <Phone size={12} className="text-primary" /> {m.phone}
                        </span>
                      )}
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Right Column: Real Leaflet Map with OpenStreetMap Tiles */}
        <div className="space-y-4 lg:col-span-3">
          <div className="h-[520px] w-full">
            <MarketMap
              markets={filteredMarkets}
              selectedMarketId={activeMarket?.id || null}
              onSelectMarket={(market) => setSelectedMarketId(market.id)}
              origin={origin}
              radiusKm={radiusKm}
              currentLanguage={currentLanguage}
            />
          </div>

          {/* Selected Market Detail Highlight Card */}
          {activeMarket && (
            <div className="rounded-2xl border border-border bg-card p-4 shadow-sm backdrop-blur">
              <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <b className="text-foreground text-lg">{activeMarket.name}</b>
                    {activeMarket.kannada_name && (
                      <span className="text-xs text-primary font-medium">
                        ({activeMarket.kannada_name})
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">
                    District:{' '}
                    <span className="font-semibold text-foreground">{activeMarket.district}</span>
                    {activeMarket.taluk ? ` • Taluk: ${activeMarket.taluk}` : ''}
                  </p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <span className="text-xs font-bold text-primary bg-secondary px-3 py-1 rounded-full">
                    {activeMarket.distance_km} km away
                  </span>
                </div>
              </div>

              {activeMarket.address && (
                <p className="text-xs text-muted-foreground mt-2 line-clamp-2">
                  <span className="font-semibold text-foreground">
                    {kn ? 'ವಿಳಾಸ:' : 'Address:'}{' '}
                  </span>
                  {activeMarket.address}
                </p>
              )}

              <div className="mt-3 pt-2.5 border-t border-border flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-xs text-muted-foreground">
                <div className="flex items-center gap-3">
                  <span className="flex items-center gap-1">
                    <Building2 size={13} className="text-primary" />
                    <span>
                      {activeMarket.market_type
                        ? activeMarket.market_type.replace(/_/g, ' ')
                        : 'APMC Market Yard'}
                    </span>
                  </span>
                  {activeMarket.phone && (
                    <span className="flex items-center gap-1 font-mono">
                      <Phone size={12} className="text-primary" />
                      <span>{activeMarket.phone}</span>
                    </span>
                  )}
                </div>
                <span className="text-[11px] text-muted-foreground italic">
                  {activeMarket.distance_note || 'Straight-line geodetic distance'}
                </span>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
