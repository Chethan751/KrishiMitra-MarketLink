import React, { useEffect, useRef, useState, useMemo } from 'react';
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  Circle,
  useMap,
  ScaleControl,
} from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Building2, Phone, MapPin, AlertTriangle, ShieldCheck } from 'lucide-react';
import { MarketNearby } from '../../types';

// Fix default Leaflet icon paths in bundler environments
import iconRetinaUrl from 'leaflet/dist/images/marker-icon-2x.png';
import iconUrl from 'leaflet/dist/images/marker-icon.png';
import shadowUrl from 'leaflet/dist/images/marker-shadow.png';

// @ts-expect-error - Leaflet private property
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl,
  iconUrl,
  shadowUrl,
});

export interface MarketMapProps {
  markets: MarketNearby[];
  selectedMarketId: number | null;
  onSelectMarket: (market: MarketNearby) => void;
  origin: {
    lat: number;
    lng: number;
    name: string;
    isUserGps: boolean;
  };
  radiusKm: number;
  currentLanguage?: 'kn' | 'en';
}

/**
 * Creates custom SVG DivIcons for APMC markets.
 */
export const createMarketPinIcon = (market: MarketNearby, isSelected: boolean) => {
  const isSubYard = market.market_type === 'sub_market_yard';

  if (isSelected) {
    return L.divIcon({
      className: 'custom-leaflet-marker selected-market-marker',
      html: `
        <div style="position: relative; width: 44px; height: 44px; display: flex; align-items: center; justify-content: center; transform: translate(-50%, -100%);">
          <div style="position: absolute; bottom: -3px; width: 22px; height: 7px; background: rgba(0,0,0,0.35); border-radius: 50%; filter: blur(2px);"></div>
          <div style="width: 38px; height: 38px; border-radius: 50%; background: #f59e0b; border: 3px solid #ffffff; box-shadow: 0 0 16px rgba(245, 158, 11, 0.7); display: flex; align-items: center; justify-content: center; color: #451a03;">
            <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>
              <polyline points="9 22 9 12 15 12 15 22"/>
            </svg>
          </div>
        </div>
      `,
      iconSize: [44, 44],
      iconAnchor: [0, 0],
      popupAnchor: [0, -40],
    });
  }

  if (isSubYard) {
    return L.divIcon({
      className: 'custom-leaflet-marker sub-yard-marker',
      html: `
        <div style="position: relative; width: 34px; height: 34px; display: flex; align-items: center; justify-content: center; transform: translate(-50%, -100%);">
          <div style="position: absolute; bottom: -2px; width: 16px; height: 5px; background: rgba(0,0,0,0.25); border-radius: 50%; filter: blur(1.5px);"></div>
          <div style="width: 28px; height: 28px; border-radius: 50%; background: #0d9488; border: 2.5px solid #ffffff; box-shadow: 0 3px 6px rgba(0,0,0,0.25); display: flex; align-items: center; justify-content: center; color: #ffffff;">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <rect x="3" y="4" width="18" height="16" rx="2"/>
              <path d="M7 8h10M7 12h10M7 16h6"/>
            </svg>
          </div>
        </div>
      `,
      iconSize: [34, 34],
      iconAnchor: [0, 0],
      popupAnchor: [0, -30],
    });
  }

  // APMC Principal Yard
  return L.divIcon({
    className: 'custom-leaflet-marker principal-yard-marker',
    html: `
      <div style="position: relative; width: 36px; height: 36px; display: flex; align-items: center; justify-content: center; transform: translate(-50%, -100%);">
        <div style="position: absolute; bottom: -2px; width: 18px; height: 6px; background: rgba(0,0,0,0.28); border-radius: 50%; filter: blur(1.5px);"></div>
        <div style="width: 32px; height: 32px; border-radius: 50%; background: #15803d; border: 2.5px solid #ffffff; box-shadow: 0 3px 8px rgba(21, 128, 61, 0.45); display: flex; align-items: center; justify-content: center; color: #ffffff;">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
          </svg>
        </div>
      </div>
    `,
    iconSize: [36, 36],
    iconAnchor: [0, 0],
    popupAnchor: [0, -32],
  });
};

/**
 * Creates custom Origin marker pin.
 */
export const createOriginPinIcon = (isUserGps: boolean) => {
  if (isUserGps) {
    return L.divIcon({
      className: 'custom-leaflet-marker origin-marker-gps',
      html: `
        <div style="position: relative; width: 32px; height: 32px; display: flex; align-items: center; justify-content: center; transform: translate(-50%, -50%);">
          <div style="position: absolute; width: 32px; height: 32px; border-radius: 50%; background: rgba(34, 197, 94, 0.35); animation: ping 1.8s cubic-bezier(0, 0, 0.2, 1) infinite;"></div>
          <div style="width: 18px; height: 18px; border-radius: 50%; background: #16a34a; border: 3px solid #ffffff; box-shadow: 0 0 10px rgba(22, 163, 74, 0.9);"></div>
        </div>
      `,
      iconSize: [32, 32],
      iconAnchor: [0, 0],
      popupAnchor: [0, -16],
    });
  }

  return L.divIcon({
    className: 'custom-leaflet-marker origin-marker-reference',
    html: `
      <div style="position: relative; width: 28px; height: 28px; display: flex; align-items: center; justify-content: center; transform: translate(-50%, -50%);">
        <div style="width: 16px; height: 16px; border-radius: 50%; background: #2563eb; border: 2.5px solid #ffffff; box-shadow: 0 2px 8px rgba(37, 99, 235, 0.5);"></div>
      </div>
    `,
    iconSize: [28, 28],
    iconAnchor: [0, 0],
    popupAnchor: [0, -14],
  });
};

/**
 * Controller sub-component interacting with the Leaflet map instance.
 */
const MapBoundsController: React.FC<{
  markets: MarketNearby[];
  selectedMarketId: number | null;
  origin: { lat: number; lng: number };
}> = ({ markets, selectedMarketId, origin }) => {
  const map = useMap();

  // Auto-fit bounds on markets or origin update
  useEffect(() => {
    if (!map) return;

    const validCoordinates: [number, number][] = markets
      .filter((m) => m.latitude != null && m.longitude != null)
      .map((m) => [Number(m.latitude), Number(m.longitude)]);

    if (validCoordinates.length > 0) {
      const allPoints: [number, number][] = [...validCoordinates, [origin.lat, origin.lng]];
      const bounds = L.latLngBounds(allPoints);
      map.fitBounds(bounds, {
        padding: [45, 45],
        maxZoom: 13,
      });
    } else {
      map.setView([origin.lat, origin.lng], 9);
    }
  }, [map, markets, origin.lat, origin.lng]);

  // Smoothly pan to the selected market
  useEffect(() => {
    if (!map || !selectedMarketId) return;

    const target = markets.find((m) => m.id === selectedMarketId);
    if (target && target.latitude != null && target.longitude != null) {
      map.flyTo([Number(target.latitude), Number(target.longitude)], Math.max(map.getZoom(), 12), {
        duration: 0.7,
      });
    }
  }, [map, selectedMarketId, markets]);

  // Ensure proper tile sizing when container size shifts
  useEffect(() => {
    if (!map) return;
    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 200);
    return () => clearTimeout(timer);
  }, [map]);

  return null;
};

export const MarketMap: React.FC<MarketMapProps> = ({
  markets,
  selectedMarketId,
  onSelectMarket,
  origin,
  radiusKm,
  currentLanguage = 'en',
}) => {
  const kn = currentLanguage === 'kn';
  const markerRefs = useRef<Record<number, L.Marker | null>>({});
  const [hasTileError, setHasTileError] = useState<boolean>(false);

  // Filter only markets with verified geographic coordinates
  const verifiedMarketsWithCoords = useMemo(() => {
    return markets.filter(
      (m) =>
        m.latitude != null &&
        m.longitude != null &&
        !isNaN(Number(m.latitude)) &&
        !isNaN(Number(m.longitude))
    );
  }, [markets]);

  // Programmatically open popup when a market is selected externally
  useEffect(() => {
    if (selectedMarketId && markerRefs.current[selectedMarketId]) {
      markerRefs.current[selectedMarketId]?.openPopup();
    }
  }, [selectedMarketId]);

  return (
    <div className="relative w-full h-full min-h-[500px] rounded-3xl overflow-hidden border border-border bg-card shadow-md flex flex-col justify-between">
      {/* Map Tile Loading Error Banner */}
      {hasTileError && (
        <div className="absolute top-3 left-12 right-12 z-[1000] rounded-xl border border-amber-300 bg-amber-50/95 dark:bg-amber-950/90 dark:border-amber-800 p-2.5 text-xs text-amber-900 dark:text-amber-200 shadow-lg backdrop-blur flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
            <span>
              {kn
                ? 'ಓಪನ್‌ಸ್ಟ್ರೀಟ್‌ಮ್ಯಾಪ್ ಟೈಲ್ ಲೋಡಿಂಗ್‌ನಲ್ಲಿ ಅಡಚಣೆ ಕಂಡುಬಂದಿದೆ. ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ ಸ್ಥಳಗಳು ಮತ್ತು ದೂರ ಲೆಕ್ಕಾಚಾರಗಳು ಸಕ್ರಿಯವಾಗಿವೆ.'
                : 'OpenStreetMap tiles are experiencing network latency. APMC market coordinates and distance calculations remain accurate.'}
            </span>
          </div>
          <button
            type="button"
            onClick={() => setHasTileError(false)}
            className="text-[11px] underline font-semibold text-amber-800 dark:text-amber-300 hover:text-amber-950 shrink-0"
          >
            {kn ? 'ಮುಚ್ಚಿ' : 'Dismiss'}
          </button>
        </div>
      )}

      {/* Map Legend Overlay */}
      <div className="absolute top-3 right-3 z-[400] rounded-xl border border-border bg-card/90 backdrop-blur px-3 py-2 text-[11px] text-foreground shadow-md space-y-1 hidden sm:block">
        <div className="font-bold text-xs mb-1 text-primary flex items-center gap-1">
          <ShieldCheck className="w-3.5 h-3.5" />
          <span>{kn ? 'ಮಂಡಿ ಸೂಚಿ' : 'Map Legend'}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-full bg-emerald-700 border border-white shrink-0 inline-block"></span>
          <span>{kn ? 'ಪ್ರಮುಖ ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ' : 'Principal APMC Yard'}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-teal-600 border border-white shrink-0 inline-block"></span>
          <span>{kn ? 'ಉಪ ಮಾರುಕಟ್ಟೆ ಪ್ರಾಂಗಣ' : 'Sub-Market Yard'}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-full bg-amber-500 border border-white shrink-0 inline-block"></span>
          <span>{kn ? 'ಆಯ್ಕೆಮಾಡಿದ ಮಾರುಕಟ್ಟೆ' : 'Selected Market'}</span>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={`w-2.5 h-2.5 rounded-full border border-white shrink-0 inline-block ${
              origin.isUserGps ? 'bg-emerald-500' : 'bg-blue-600'
            }`}
          ></span>
          <span>
            {origin.isUserGps
              ? kn
                ? 'ನಿಮ್ಮ ಜಿಪಿಎಸ್ ಸ್ಥಳ'
                : 'Your GPS Location'
              : kn
              ? 'ಕರ್ನಾಟಕ ಕೇಂದ್ರ ಉಲ್ಲೇಖ'
              : 'Default Reference Center'}
          </span>
        </div>
      </div>

      {/* Leaflet React Map Container */}
      <MapContainer
        center={[origin.lat, origin.lng]}
        zoom={9}
        scrollWheelZoom={true}
        className="w-full h-full min-h-[500px] z-0"
        style={{ width: '100%', height: '100%', minHeight: '500px' }}
      >
        <MapBoundsController
          markets={verifiedMarketsWithCoords}
          selectedMarketId={selectedMarketId}
          origin={origin}
        />

        {/* Real OpenStreetMap Tiles */}
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors'
          maxZoom={19}
          eventHandlers={{
            tileerror: () => setHasTileError(true),
          }}
        />

        <ScaleControl position="bottomleft" imperial={false} />

        {/* Search Radius Circle Around Origin */}
        <Circle
          center={[origin.lat, origin.lng]}
          radius={radiusKm * 1000}
          pathOptions={{
            color: '#16a34a',
            fillColor: '#16a34a',
            fillOpacity: 0.04,
            weight: 1.5,
            dashArray: '5, 5',
          }}
        />

        {/* Farmer Origin Marker */}
        <Marker
          position={[origin.lat, origin.lng]}
          icon={createOriginPinIcon(origin.isUserGps)}
        >
          <Popup className="krishi-origin-popup">
            <div className="p-2.5 text-xs text-foreground max-w-[220px]">
              <div className="flex items-center gap-1.5 font-bold text-sm">
                <MapPin
                  size={15}
                  className={origin.isUserGps ? 'text-emerald-600' : 'text-blue-600'}
                />
                <span>{origin.name}</span>
              </div>
              <p className="text-[11px] text-muted-foreground mt-1">
                {origin.isUserGps
                  ? kn
                    ? 'ನಿಮ್ಮ ಬ್ರೌಸರ್ ಜಿಪಿಎಸ್ ಸ್ಥಳ. ಈ ಬಿಂದುವಿನಿಂದ ನೇರ ದೂರ ಲೆಕ್ಕಹಾಕಲಾಗಿದೆ.'
                    : 'Your verified browser GPS origin. Distances are calculated from this point.'
                  : kn
                  ? 'ಕರ್ನಾಟಕ ಕೇಂದ್ರ ಉಲ್ಲೇಖ ಬಿಂದು (ಬೆಂಗಳೂರು). ನಿಖರ ದೂರಕ್ಕಾಗಿ "ನನ್ನ ಸ್ಥಳ ಬಳಸಿ" ಕ್ಲಿಕ್ ಮಾಡಿ.'
                  : 'Karnataka central reference center. Click "Use My Location" for exact local distance.'}
              </p>
            </div>
          </Popup>
        </Marker>

        {/* Verified Market Markers */}
        {verifiedMarketsWithCoords.map((market) => {
          const isSelected = selectedMarketId === market.id;
          const lat = Number(market.latitude);
          const lng = Number(market.longitude);

          return (
            <Marker
              key={market.id}
              position={[lat, lng]}
              icon={createMarketPinIcon(market, isSelected)}
              ref={(ref) => {
                if (ref) {
                  markerRefs.current[market.id] = ref;
                }
              }}
              eventHandlers={{
                click: () => onSelectMarket(market),
              }}
            >
              <Popup className="krishi-market-popup">
                <div className="p-3 max-w-[260px] text-foreground">
                  <div className="flex items-start justify-between gap-1.5 mb-1">
                    <div>
                      <h4 className="font-bold text-sm leading-tight text-foreground">
                        {market.name}
                      </h4>
                      {market.kannada_name && (
                        <span className="text-xs text-primary font-medium block">
                          {market.kannada_name}
                        </span>
                      )}
                    </div>
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-secondary text-primary shrink-0">
                      {market.market_type === 'sub_market_yard'
                        ? kn
                          ? 'ಉಪ ಪ್ರಾಂಗಣ'
                          : 'Sub-Yard'
                        : kn
                        ? 'ಎಪಿಎಂಸಿ ಪ್ರಾಂಗಣ'
                        : 'APMC Yard'}
                    </span>
                  </div>

                  <p className="text-xs text-muted-foreground mt-1">
                    District:{' '}
                    <span className="font-semibold text-foreground">{market.district}</span>
                    {market.taluk ? ` • Taluk: ${market.taluk}` : ''}
                  </p>

                  <div className="my-2 py-1 px-2.5 rounded-lg bg-secondary/80 flex items-center justify-between text-xs font-semibold">
                    <span className="text-muted-foreground">{kn ? 'ನೇರ ದೂರ:' : 'Distance:'}</span>
                    <span className="text-primary font-bold">{market.distance_km} km</span>
                  </div>

                  {market.address && (
                    <p className="text-[11px] text-muted-foreground line-clamp-2 mt-1">
                      {market.address}
                    </p>
                  )}

                  {market.phone && (
                    <p className="text-[11px] text-muted-foreground font-mono mt-1.5 flex items-center gap-1.5">
                      <Phone size={12} className="text-primary shrink-0" />
                      <span>{market.phone}</span>
                    </p>
                  )}

                  <button
                    type="button"
                    onClick={() => onSelectMarket(market)}
                    className="mt-3 w-full py-1.5 px-3 text-xs font-bold rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 transition-colors cursor-pointer text-center flex items-center justify-center gap-1.5"
                  >
                    <Building2 size={13} />
                    <span>{kn ? 'ಮಾರುಕಟ್ಟೆ ಆಯ್ಕೆಮಾಡಿ' : 'Select Market'}</span>
                  </button>
                </div>
              </Popup>
            </Marker>
          );
        })}
      </MapContainer>

      {/* Honest Geodetic Distance Disclaimer */}
      <div className="relative z-10 px-4 py-2 text-[11px] text-muted-foreground bg-card/85 border-t border-border backdrop-blur flex flex-col sm:flex-row sm:items-center sm:justify-between gap-1">
        <span>
          {kn
            ? 'ದೂರಗಳು ಪರಿಶೀಲಿಸಲಾದ ಎಪಿಎಂಸಿ ನಿರ್ದೇಶಾಂಕಗಳಿಂದ ಲೆಕ್ಕಹಾಕಲಾದ ನೇರ (ಹ್ಯಾವರ್ಸಿನ್) ದೂರಗಳಾಗಿವೆ.'
            : 'Distances are straight-line geodetic (Haversine) estimates from verified APMC coordinates.'}
        </span>
        <span className="font-semibold text-primary">
          {verifiedMarketsWithCoords.length}{' '}
          {kn ? 'ಮಂಡಿ ನಿರ್ದೇಶಾಂಕಗಳು ಸಕ್ರಿಯವಾಗಿವೆ' : 'Mandi Coordinates Mapped'}
        </span>
      </div>
    </div>
  );
};

