import React, { useState } from 'react';
import {
  Search,
  Calendar,
  IndianRupee,
  MapPin,
  RefreshCw,
  Eye,
  Info,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { EmptyState } from '../components/common/EmptyState';
import { FreshnessIndicator } from '../components/common/FreshnessIndicator';
import { StatusNotice } from '../components/common/StatusNotice';
import { MarketFilterState } from '../types';

const KARNATAKA_DISTRICTS = [
  'All Karnataka (ಎಲ್ಲ ಜಿಲ್ಲೆಗಳು)',
  'Bagalkote',
  'Ballari',
  'Belagavi',
  'Bengaluru Rural',
  'Bengaluru Urban',
  'Bidar',
  'Chamarajanagar',
  'Chikkaballapur',
  'Chikkamagaluru',
  'Chitradurga',
  'Dakshina Kannada',
  'Davanagere',
  'Dharwad',
  'Gadag',
  'Hassan',
  'Haveri',
  'Kalaburagi',
  'Kodagu',
  'Kolar',
  'Koppal',
  'Mandya',
  'Mysuru',
  'Raichur',
  'Ramanagara',
  'Shivamogga',
  'Tumakuru',
  'Udupi',
  'Uttara Kannada',
  'Vijayapura',
  'Yadgir',
];

const POPULAR_CROPS = [
  'Ragi (ರಾಗಿ)',
  'Maize (ಮೆಕ್ಕೆಜೋಳ)',
  'Tomato (ಟೊಮೆಟೊ)',
  'Onion (ಈರುಳ್ಳಿ)',
  'Bengal Gram (ಕಡಲೆ)',
  'Groundnut (ಕಡಲೆಕಾಯಿ)',
  'Arecanut (ಅಡಿಕೆ)',
  'Paddy (ಭತ್ತ)',
];

export const MarketPricesPage: React.FC = () => {
  const [filters, setFilters] = useState<MarketFilterState>({
    searchQuery: '',
    district: 'All Karnataka (ಎಲ್ಲ ಜಿಲ್ಲೆಗಳು)',
    market: 'All Mandis',
    date: new Date().toISOString().split('T')[0],
  });

  const [previewTableStructure, setPreviewTableStructure] = useState(false);

  const handleResetFilters = () => {
    setFilters({
      searchQuery: '',
      district: 'All Karnataka (ಎಲ್ಲ ಜಿಲ್ಲೆಗಳು)',
      market: 'All Mandis',
      date: new Date().toISOString().split('T')[0],
    });
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Page Header */}
      <div>
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
                Market Prices
              </h1>
              <span className="text-base font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-md border border-emerald-200">
                ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು
              </span>
            </div>
            <p className="text-sm text-gray-600 mt-1">
              APMC mandi prices across Karnataka districts with modal, minimum, and maximum rates.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setPreviewTableStructure(!previewTableStructure)}
              className="inline-flex items-center space-x-1.5 px-3 py-2 text-xs font-semibold rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <Eye className="w-4 h-4 text-gray-500" />
              <span>{previewTableStructure ? 'Hide Table Columns' : 'Preview Table Columns'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Freshness Bar */}
      <FreshnessIndicator
        status="awaiting_ingestion"
        source="Karnataka APMC Mandis (KSAMB) & AGMARKNET Feed"
        lastUpdated="Scheduled for Phase 3"
      />

      {/* Honest Status Notice */}
      <StatusNotice
        type="placeholder"
        title="Live Mandi Rates Not Yet Ingested"
      >
        Real commodity prices, modal rates, and market arrivals are not connected to live APMC feeds yet.
        In compliance with project specifications, we do not fabricate fake market rates.
        Real data will be integrated via the Phase 3 backend ingestion pipeline.
      </StatusNotice>

      {/* Search and Filter Interface */}
      <Card noPadding className="overflow-hidden">
        <div className="p-4 sm:p-5 bg-white space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
            {/* Search Input */}
            <div className="md:col-span-5 relative">
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Crop / Commodity (ಬೆಳೆ)
              </label>
              <div className="relative">
                <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="e.g. Ragi, Tomato, Maize, Onion..."
                  value={filters.searchQuery}
                  onChange={(e) => setFilters({ ...filters, searchQuery: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 outline-hidden bg-gray-50/50"
                />
              </div>
            </div>

            {/* District Filter */}
            <div className="md:col-span-4 relative">
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                District (ಜಿಲ್ಲೆ)
              </label>
              <div className="relative">
                <MapPin className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <select
                  value={filters.district}
                  onChange={(e) => setFilters({ ...filters, district: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 outline-hidden bg-gray-50/50"
                >
                  {KARNATAKA_DISTRICTS.map((d) => (
                    <option key={d} value={d}>
                      {d}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Date Filter */}
            <div className="md:col-span-3 relative">
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Reporting Date (ದಿನಾಂಕ)
              </label>
              <div className="relative">
                <Calendar className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="date"
                  value={filters.date}
                  onChange={(e) => setFilters({ ...filters, date: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 outline-hidden bg-gray-50/50"
                />
              </div>
            </div>
          </div>

          {/* Quick Crop Selector Pills */}
          <div className="pt-2 border-t border-gray-100 flex items-center gap-2 flex-wrap text-xs">
            <span className="text-gray-500 font-medium">Common Crops:</span>
            {POPULAR_CROPS.map((crop) => (
              <button
                key={crop}
                type="button"
                onClick={() => setFilters({ ...filters, searchQuery: crop.split(' ')[0] })}
                className="px-2.5 py-1 rounded-md bg-gray-100 hover:bg-emerald-50 hover:text-emerald-800 text-gray-700 transition-colors"
              >
                {crop}
              </button>
            ))}
            {(filters.searchQuery || filters.district !== 'All Karnataka (ಎಲ್ಲ ಜಿಲ್ಲೆಗಳು)') && (
              <button
                type="button"
                onClick={handleResetFilters}
                className="ml-auto text-xs text-rose-600 hover:underline flex items-center gap-1"
              >
                <RefreshCw className="w-3 h-3" /> Reset Filters
              </button>
            )}
          </div>
        </div>
      </Card>

      {/* Price Table Layout / Column Structure */}
      {previewTableStructure ? (
        <Card noPadding className="overflow-hidden">
          <div className="p-4 bg-emerald-50/60 border-b border-emerald-100 flex items-center justify-between text-xs">
            <div className="flex items-center gap-2 text-emerald-900 font-semibold">
              <Info className="w-4 h-4 text-emerald-700" />
              <span>Table Schema Preview — Ready for Phase 3 Data Bindings</span>
            </div>
            <Badge variant="emerald" size="sm">
              Columns Defined
            </Badge>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs sm:text-sm">
              <thead>
                <tr className="bg-gray-100 text-gray-700 uppercase tracking-wider text-[11px] font-bold border-b border-gray-200">
                  <th className="py-3 px-4">Commodity / Crop (ಬೆಳೆ)</th>
                  <th className="py-3 px-4">Market & District (ಮಾರುಕಟ್ಟೆ)</th>
                  <th className="py-3 px-4 text-center">Unit</th>
                  <th className="py-3 px-4 text-right">Min Price (₹)</th>
                  <th className="py-3 px-4 text-right">Max Price (₹)</th>
                  <th className="py-3 px-4 text-right bg-emerald-50/70 text-emerald-900">
                    Modal Price (₹)
                  </th>
                  <th className="py-3 px-4 text-center">Arrival Date</th>
                  <th className="py-3 px-4 text-center">Freshness</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 text-gray-500">
                <tr className="bg-gray-50/50 italic">
                  <td className="py-4 px-4 font-mono text-gray-400">e.g. Tomato (ಟೊಮೆಟೊ)</td>
                  <td className="py-4 px-4 font-mono text-gray-400">Kolar APMC</td>
                  <td className="py-4 px-4 text-center font-mono text-gray-400">₹ / Quintal</td>
                  <td className="py-4 px-4 text-right font-mono text-gray-400">—</td>
                  <td className="py-4 px-4 text-right font-mono text-gray-400">—</td>
                  <td className="py-4 px-4 text-right font-mono text-emerald-700 bg-emerald-50/30">—</td>
                  <td className="py-4 px-4 text-center font-mono text-gray-400">—</td>
                  <td className="py-4 px-4 text-center">
                    <Badge variant="amber" size="sm" dot>
                      Awaiting Feed
                    </Badge>
                  </td>
                </tr>
                <tr className="bg-gray-50/50 italic">
                  <td className="py-4 px-4 font-mono text-gray-400">e.g. Ragi (ರಾಗಿ)</td>
                  <td className="py-4 px-4 font-mono text-gray-400">Bengaluru APMC</td>
                  <td className="py-4 px-4 text-center font-mono text-gray-400">₹ / Quintal</td>
                  <td className="py-4 px-4 text-right font-mono text-gray-400">—</td>
                  <td className="py-4 px-4 text-right font-mono text-gray-400">—</td>
                  <td className="py-4 px-4 text-right font-mono text-emerald-700 bg-emerald-50/30">—</td>
                  <td className="py-4 px-4 text-center font-mono text-gray-400">—</td>
                  <td className="py-4 px-4 text-center">
                    <Badge variant="amber" size="sm" dot>
                      Awaiting Feed
                    </Badge>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div className="p-3 bg-gray-50 border-t border-gray-100 text-[11px] text-gray-500 text-center">
            Schema initialized with columns: Commodity, District, Unit, Min, Max, Modal Price, Arrival Date, and Freshness.
          </div>
        </Card>
      ) : (
        /* Honest Empty State */
        <EmptyState
          icon={<IndianRupee className="w-8 h-8 text-emerald-700" />}
          title="No Market Prices Ingested"
          description="Official APMC mandi price feeds across Karnataka will be connected in Phase 3. Real rates with minimum, maximum, and modal price points will appear here without fabricated placeholders."
          phaseInfo="Phase 3: Market Data Ingestion"
          secondaryNote="You can click 'Preview Table Columns' above to inspect the table layout structure."
        />
      )}
    </div>
  );
};
