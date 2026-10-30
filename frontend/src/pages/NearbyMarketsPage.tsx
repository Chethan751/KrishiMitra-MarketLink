import React, { useState, useMemo } from 'react';
import { useOutletContext } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Search, MapPin, Phone, Building2, RefreshCw, AlertCircle, ShieldCheck } from 'lucide-react';
import { marketService } from '../services';
import { MarketNearby } from '../types';

export const NearbyMarketsPage: React.FC = () => {
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en' } | null>();
  const currentLanguage = outletContext?.currentLanguage || 'en';
  const kn = currentLanguage === 'kn';

  // State
  const [origin] = useState<{ lat: number; lng: number; name: string }>({
    lat: 12.9716,
    lng: 77.5946,
    name: 'Bengaluru (Karnataka)',
  });
  const [radiusKm, setRadiusKm] = useState<number>(100);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedMarketId, setSelectedMarketId] = useState<number | null>(null);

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
        limit: 30,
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

  // Selected market
  const activeMarket = useMemo(() => {
    if (selectedMarketId) {
      const found = filteredMarkets.find((m) => m.id === selectedMarketId);
      if (found) return found;
    }
    return filteredMarkets[0] || null;
  }, [filteredMarkets, selectedMarketId]);

  // Compute map canvas normalized positions (percentage 10% - 90%)
  const mappedPinCoordinates = useMemo(() => {
    if (filteredMarkets.length === 0) return [];

    const validWithCoords = filteredMarkets.filter(
      (m) => m.latitude != null && m.longitude != null
    );
    if (validWithCoords.length === 0) return [];

    let minLat = Math.min(...validWithCoords.map((m) => Number(m.latitude)));
    let maxLat = Math.max(...validWithCoords.map((m) => Number(m.latitude)));
    let minLng = Math.min(...validWithCoords.map((m) => Number(m.longitude)));
    let maxLng = Math.max(...validWithCoords.map((m) => Number(m.longitude)));

    // Prevent divide-by-zero if single point
    if (minLat === maxLat) {
      minLat -= 0.1;
      maxLat += 0.1;
    }
    if (minLng === maxLng) {
      minLng -= 0.1;
      maxLng += 0.1;
    }

    return validWithCoords.map((m) => {
      const lat = Number(m.latitude);
      const lng = Number(m.longitude);
      const x = 12 + ((lng - minLng) / (maxLng - minLng)) * 76;
      // Invert Y because latitude increases northward (top of map)
      const y = 88 - ((lat - minLat) / (maxLat - minLat)) * 76;
      return {
        market: m,
        x: Math.min(88, Math.max(12, x)),
        y: Math.min(88, Math.max(12, y)),
      };
    });
  }, [filteredMarkets]);

  return (
    <div className="mx-auto max-w-[1440px] px-6 py-10 md:px-20 space-y-6">
      {/* Page Title */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-foreground md:text-4xl">
            {kn ? 'ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆಗಳು' : 'Nearby Markets'}
          </h1>
          <p className="mt-1 text-muted-foreground">
            {kn
              ? 'ಕರ್ನಾಟಕದ ಅಧಿಕೃತ ಎಪಿಎಂಸಿ ಮಂಡಿಗಳನ್ನು ನೇರ ದೂರ ಮತ್ತು ವಿಳಾಸದೊಂದಿಗೆ ಹುಡುಕಿ'
              : 'Find verified Karnataka APMC wholesale markets by straight-line distance and district.'}
          </p>
          <p className="text-sm text-primary font-medium mt-1">
            {kn
              ? 'ಅಧಿಕೃತ ಕೃಷಿ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಧಿಕಾರದಿಂದ ಪರಿಶೀಲಿಸಲಾದ ಸ್ಥಳಗಳು'
              : 'Verified APMC Yards & Sub-Yards across Karnataka'}
          </p>
        </div>

        <button
          type="button"
          onClick={() => refetch()}
          disabled={isFetching}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold rounded-lg border border-border bg-card text-foreground hover:bg-secondary transition-colors self-start sm:self-center disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 text-primary ${isFetching ? 'animate-spin' : ''}`} />
          <span>{kn ? 'ನವೀಕರಿಸಿ' : 'Refresh'}</span>
        </button>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-5">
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
          <div className="space-y-3 max-h-[620px] overflow-y-auto pr-1">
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
                        {m.is_apmc_registered
                          ? kn
                            ? 'ಎಪಿಎಂಸಿ ನೋಂದಾಯಿತ'
                            : 'APMC Yard'
                          : kn
                          ? 'ಇತರೆ'
                          : 'Other'}
                      </span>
                    </div>

                    <p className="text-xs text-muted-foreground mt-1">
                      {m.district} {m.taluk ? `• Taluk: ${m.taluk}` : ''} •{' '}
                      <span className="font-semibold text-foreground">{m.distance_km} km</span>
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

        {/* Right Column: Spatial Map Canvas with Geodetic Placement */}
        <div
          className="relative min-h-[500px] overflow-hidden rounded-3xl border border-border bg-secondary p-0 lg:col-span-3 shadow-md flex flex-col justify-between"
          style={{ boxShadow: 'var(--shadow-soft)' }}
        >
          {/* Background Map Graphic Grid */}
          <svg className="absolute inset-0 h-full w-full" preserveAspectRatio="none" viewBox="0 0 100 100">
            <path d="M0 60 Q30 50 50 55 T100 45" className="stroke-border" strokeWidth="1.5" fill="none" />
            <path d="M45 0 Q50 40 55 100" className="stroke-border" strokeWidth="1.5" fill="none" />
            <path d="M0 20 L100 80" className="stroke-border" strokeWidth="1" fill="none" />
            <circle cx="50" cy="50" r="40" className="stroke-border" strokeWidth="0.8" strokeDasharray="3 3" fill="none" />
            <circle cx="50" cy="50" r="20" className="stroke-border" strokeWidth="0.8" strokeDasharray="3 3" fill="none" />
          </svg>

          {/* Center Origin Indicator */}
          <div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 pointer-events-none text-center">
            <span className="inline-block w-3 h-3 rounded-full bg-emerald-600 ring-4 ring-emerald-200 animate-pulse" />
            <p className="text-[11px] font-bold text-foreground/80 mt-1 bg-card/80 px-2 py-0.5 rounded backdrop-blur border border-border">
              Origin: {origin.name}
            </p>
          </div>

          {/* Dynamic Pin Coordinates */}
          {mappedPinCoordinates.map(({ market: m, x, y }) => {
            const isSelected = activeMarket?.id === m.id;
            return (
              <button
                key={m.id}
                type="button"
                onClick={() => setSelectedMarketId(m.id)}
                className="absolute -translate-x-1/2 -translate-y-full transition-transform hover:scale-125 cursor-pointer z-10"
                style={{ left: `${x}%`, top: `${y}%` }}
                title={`${m.name} (${m.distance_km} km)`}
              >
                <MapPin
                  size={isSelected ? 42 : 30}
                  className={
                    isSelected
                      ? 'fill-amber-500 text-amber-950 drop-shadow-md'
                      : 'fill-primary text-primary-foreground drop-shadow-sm'
                  }
                />
              </button>
            );
          })}

          {/* Selected Market Info Card Overlay */}
          {activeMarket ? (
            <div className="relative z-20 m-4 sm:m-6 self-end max-w-sm rounded-2xl border border-border bg-card/95 p-4 shadow-xl backdrop-blur">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <b className="text-foreground text-base block">{activeMarket.name}</b>
                  {activeMarket.kannada_name && (
                    <span className="text-xs text-primary font-medium">{activeMarket.kannada_name}</span>
                  )}
                </div>
                <span className="text-xs font-bold text-primary bg-secondary px-2 py-0.5 rounded-full shrink-0">
                  {activeMarket.distance_km} km away
                </span>
              </div>
              <p className="text-xs text-muted-foreground mt-1.5">
                District: <span className="font-semibold text-foreground">{activeMarket.district}</span>
                {activeMarket.taluk ? ` • Taluk: ${activeMarket.taluk}` : ''}
              </p>
              {activeMarket.address && (
                <p className="text-xs text-muted-foreground mt-1 line-clamp-2">
                  {activeMarket.address}
                </p>
              )}
              {activeMarket.phone && (
                <p className="text-xs text-muted-foreground mt-1 flex items-center gap-1 font-mono">
                  <Phone size={12} className="text-primary" /> {activeMarket.phone}
                </p>
              )}
              <div className="mt-3 pt-2 border-t border-border flex items-center justify-between text-[11px] text-muted-foreground">
                <span>{activeMarket.distance_note}</span>
                <span className="font-semibold text-primary">APMC Yard</span>
              </div>
            </div>
          ) : (
            <div />
          )}

          {/* Footnote on geodetic distance */}
          <div className="relative z-10 p-4 text-[11px] text-muted-foreground bg-card/70 border-t border-border backdrop-blur">
            Straight-line geodetic distances calculated from Karnataka APMC verified coordinates. Road routing and driving directions will be integrated with map tile services.
          </div>
        </div>
      </div>
    </div>
  );
};
