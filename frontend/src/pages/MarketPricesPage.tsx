import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Search,
  Calendar,
  IndianRupee,
  MapPin,
  RefreshCw,
  Eye,
  Info,
  ExternalLink,
  AlertCircle,
  ShieldCheck,
  ChevronLeft,
  ChevronRight,
  Filter,
  X,
  Wheat,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { EmptyState } from '../components/common/EmptyState';
import { FreshnessIndicator } from '../components/common/FreshnessIndicator';
import { cropService, marketService, priceService } from '../services';
import { MarketPriceRecord } from '../types';

export const POPULAR_CROPS: { code: string; label: string; knLabel: string }[] = [
  { code: 'ragi', label: 'Ragi', knLabel: 'ರಾಗಿ' },
  { code: 'rice', label: 'Paddy / Rice', knLabel: 'ಭತ್ತ / ಅಕ್ಕಿ' },
  { code: 'maize', label: 'Maize', knLabel: 'ಮೆಕ್ಕೆಜೋಳ' },
  { code: 'tur', label: 'Red Gram (Tur)', knLabel: 'ತೊಗರಿ' },
  { code: 'bengal_gram', label: 'Bengal Gram', knLabel: 'ಕಡಲೆ' },
  { code: 'groundnut', label: 'Groundnut', knLabel: 'ಕಡಲೆಕಾಯಿ' },
  { code: 'potato', label: 'Potato', knLabel: 'ಆಲೂಗಡ್ಡೆ' },
  { code: 'arecanut', label: 'Arecanut', knLabel: 'ಅಡಿಕೆ' },
];

export type DatePreset =
  | 'all'
  | 'today'
  | 'yesterday'
  | 'last_7d'
  | 'last_30d'
  | 'last_3m'
  | 'last_6m'
  | 'last_1y'
  | 'custom';

const DATE_PRESETS: { value: DatePreset; label: string; knLabel: string }[] = [
  { value: 'all', label: 'All Dates', knLabel: 'ಎಲ್ಲ ದಿನಾಂಕಗಳು' },
  { value: 'today', label: 'Today', knLabel: 'ಇಂದು' },
  { value: 'yesterday', label: 'Yesterday', knLabel: 'ನಿನ್ನೆ' },
  { value: 'last_7d', label: 'Last 7 Days', knLabel: 'ಕಳೆದ 7 ದಿನಗಳು' },
  { value: 'last_30d', label: 'Last 30 Days', knLabel: 'ಕಳೆದ 30 ದಿನಗಳು' },
  { value: 'last_3m', label: 'Last 3 Months', knLabel: 'ಕಳೆದ 3 ತಿಂಗಳು' },
  { value: 'last_6m', label: 'Last 6 Months', knLabel: 'ಕಳೆದ 6 ತಿಂಗಳು' },
  { value: 'last_1y', label: 'Last 1 Year', knLabel: 'ಕಳೆದ 1 ವರ್ಷ' },
  { value: 'custom', label: 'Custom Range', knLabel: 'ಕಸ್ಟಮ್ ದಿನಾಂಕ' },
];

/** Formats date into ISO YYYY-MM-DD using local calendar components to prevent UTC shift */
export function formatLocalDate(d: Date): string {
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

/** Computes inclusive start and end ISO dates for presets without UTC timezone distortion */
export function computePresetDateRange(
  preset: DatePreset,
  customFrom: string,
  customTo: string
): { dateFrom?: string; dateTo?: string } {
  const now = new Date();
  const todayStr = formatLocalDate(now);

  switch (preset) {
    case 'today':
      return { dateFrom: todayStr, dateTo: todayStr };
    case 'yesterday': {
      const yd = new Date();
      yd.setDate(yd.getDate() - 1);
      const ydStr = formatLocalDate(yd);
      return { dateFrom: ydStr, dateTo: ydStr };
    }
    case 'last_7d': {
      const fromD = new Date();
      fromD.setDate(fromD.getDate() - 7);
      return { dateFrom: formatLocalDate(fromD), dateTo: todayStr };
    }
    case 'last_30d': {
      const fromD = new Date();
      fromD.setDate(fromD.getDate() - 30);
      return { dateFrom: formatLocalDate(fromD), dateTo: todayStr };
    }
    case 'last_3m': {
      const fromD = new Date();
      fromD.setMonth(fromD.getMonth() - 3);
      return { dateFrom: formatLocalDate(fromD), dateTo: todayStr };
    }
    case 'last_6m': {
      const fromD = new Date();
      fromD.setMonth(fromD.getMonth() - 6);
      return { dateFrom: formatLocalDate(fromD), dateTo: todayStr };
    }
    case 'last_1y': {
      const fromD = new Date();
      fromD.setFullYear(fromD.getFullYear() - 1);
      return { dateFrom: formatLocalDate(fromD), dateTo: todayStr };
    }
    case 'custom':
      return {
        dateFrom: customFrom || undefined,
        dateTo: customTo || undefined,
      };
    case 'all':
    default:
      return {};
  }
}

export function normalizeDistrictName(dist: string): string {
  const clean = dist.trim();
  const lower = clean.toLowerCase();
  if (lower === 'tumkur') return 'Tumakuru';
  if (lower === 'bellary') return 'Ballari';
  if (lower === 'belgaum') return 'Belagavi';
  if (lower === 'bengaluru south' || lower === 'bangalore south') return 'Ramanagara';
  if (lower === 'bangalore' || lower === 'bangalore urban') return 'Bengaluru Urban';
  if (lower === 'bangalore rural') return 'Bengaluru Rural';
  if (lower === 'mysore') return 'Mysuru';
  if (lower === 'gulbarga') return 'Kalaburagi';
  if (lower === 'bijapur') return 'Vijayapura';
  if (lower === 'shimoga') return 'Shivamogga';
  if (lower === 'chikmagalur') return 'Chikkamagaluru';
  return clean;
}

export const MarketPricesPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();

  // Read initial parameters from URL
  const initialQ = searchParams.get('q') || '';
  const initialCrop = searchParams.get('crop_code') || searchParams.get('crop') || '';
  const rawInitialDistrict = searchParams.get('district') || '';
  const initialDistrict = rawInitialDistrict ? normalizeDistrictName(rawInitialDistrict) : '';
  const initialPreset = (searchParams.get('preset') as DatePreset) || 'all';
  const initialDateFrom = searchParams.get('date_from') || '';
  const initialDateTo = searchParams.get('date_to') || '';
  const initialPage = parseInt(searchParams.get('page') || '1', 10);

  // Form input states
  const [searchInput, setSearchInput] = useState(initialQ);
  const [selectedCropCode, setSelectedCropCode] = useState(initialCrop);
  const [selectedDistrict, setSelectedDistrict] = useState(
    initialDistrict && initialDistrict !== 'Karnataka' ? initialDistrict : 'All Karnataka'
  );
  const [datePreset, setDatePreset] = useState<DatePreset>(initialPreset);
  const [customDateFrom, setCustomDateFrom] = useState(initialDateFrom);
  const [customDateTo, setCustomDateTo] = useState(initialDateTo);

  // Active query parameters applied to backend request
  const [appliedFilters, setAppliedFilters] = useState({
    q: initialQ,
    cropCode: initialCrop,
    district: initialDistrict && initialDistrict !== 'Karnataka' ? initialDistrict : '',
    datePreset: initialPreset,
    dateFrom: initialDateFrom,
    dateTo: initialDateTo,
  });

  const [page, setPage] = useState(isNaN(initialPage) || initialPage < 1 ? 1 : initialPage);
  const pageSize = 20;
  const [previewTableStructure, setPreviewTableStructure] = useState(false);

  // 1. Fetch Crop Master for full canonical dropdown
  const { data: cropsData } = useQuery({
    queryKey: ['crops-master-dropdown'],
    queryFn: () => cropService.getCrops({ page_size: 100 }),
    staleTime: 10 * 60 * 1000,
  });
  const cropsList = cropsData?.items || [];

  // 2. Fetch District Master from Market Master API
  const { data: districtsData } = useQuery({
    queryKey: ['market-districts'],
    queryFn: () => marketService.getDistricts(),
    staleTime: 10 * 60 * 1000,
  });
  const districtsList = districtsData?.items.map((item) => item.district) || [];

  // 3. Compute effective date bounds for API query
  const { dateFrom: effDateFrom, dateTo: effDateTo } = useMemo(
    () =>
      computePresetDateRange(
        appliedFilters.datePreset,
        appliedFilters.dateFrom,
        appliedFilters.dateTo
      ),
    [appliedFilters.datePreset, appliedFilters.dateFrom, appliedFilters.dateTo]
  );

  // Synchronize state if URL search parameters change externally
  useEffect(() => {
    const qParam = searchParams.get('q') || '';
    const cropParam = searchParams.get('crop_code') || searchParams.get('crop') || '';
    const rawDistParam = searchParams.get('district') || '';
    const distParam = rawDistParam ? normalizeDistrictName(rawDistParam) : '';
    const presetParam = (searchParams.get('preset') as DatePreset) || 'all';
    const fromParam = searchParams.get('date_from') || '';
    const toParam = searchParams.get('date_to') || '';
    const pageParam = parseInt(searchParams.get('page') || '1', 10);

    setSearchInput(qParam);
    setSelectedCropCode(cropParam);
    setSelectedDistrict(distParam && distParam !== 'Karnataka' ? distParam : 'All Karnataka');
    setDatePreset(presetParam);
    setCustomDateFrom(fromParam);
    setCustomDateTo(toParam);

    setAppliedFilters({
      q: qParam,
      cropCode: cropParam,
      district: distParam && distParam !== 'Karnataka' ? distParam : '',
      datePreset: presetParam,
      dateFrom: fromParam,
      dateTo: toParam,
    });

    setPage(isNaN(pageParam) || pageParam < 1 ? 1 : pageParam);
  }, [searchParams]);

  // Synchronize applied filters to URL query string
  const updateUrlParams = useCallback(
    (
      filters: typeof appliedFilters,
      newPage: number
    ) => {
      const nextParams: Record<string, string> = {};
      if (filters.q) nextParams.q = filters.q;
      if (filters.cropCode) nextParams.crop_code = filters.cropCode;
      if (filters.district && filters.district !== 'All Karnataka') {
        nextParams.district = filters.district;
      }
      if (filters.datePreset && filters.datePreset !== 'all') {
        nextParams.preset = filters.datePreset;
      }
      if (filters.datePreset === 'custom') {
        if (filters.dateFrom) nextParams.date_from = filters.dateFrom;
        if (filters.dateTo) nextParams.date_to = filters.dateTo;
      }
      if (newPage > 1) {
        nextParams.page = String(newPage);
      }
      setSearchParams(nextParams, { replace: true });
    },
    [setSearchParams]
  );

  // 4. Fetch market prices via backend API with composable AND filters
  const {
    data: priceData,
    isLoading: isPricesLoading,
    isError: isPricesError,
    error: pricesError,
    refetch: refetchPrices,
    isFetching,
  } = useQuery({
    queryKey: [
      'market-prices',
      page,
      appliedFilters.q,
      appliedFilters.cropCode,
      appliedFilters.district,
      effDateFrom,
      effDateTo,
    ],
    queryFn: () =>
      priceService.getPrices({
        page,
        page_size: pageSize,
        crop_code: appliedFilters.cropCode || undefined,
        district:
          appliedFilters.district && appliedFilters.district !== 'All Karnataka'
            ? appliedFilters.district
            : undefined,
        date_from: effDateFrom || undefined,
        date_to: effDateTo || undefined,
        q: appliedFilters.q.trim() || undefined,
        verification_status: 'verified',
        include_superseded: false,
      }),
  });

  const prices: MarketPriceRecord[] = priceData?.items || [];
  const pagination = priceData?.pagination;

  // Handler for explicit Apply Filters button
  const handleApplyFilters = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const nextFilters = {
      q: searchInput.trim(),
      cropCode: selectedCropCode,
      district: selectedDistrict !== 'All Karnataka' ? selectedDistrict : '',
      datePreset,
      dateFrom: customDateFrom,
      dateTo: customDateTo,
    };
    setAppliedFilters(nextFilters);
    setPage(1);
    updateUrlParams(nextFilters, 1);
  };

  // Handler for Reset Filters
  const handleResetFilters = () => {
    setSearchInput('');
    setSelectedCropCode('');
    setSelectedDistrict('All Karnataka');
    setDatePreset('all');
    setCustomDateFrom('');
    setCustomDateTo('');
    const resetFilters = {
      q: '',
      cropCode: '',
      district: '',
      datePreset: 'all' as DatePreset,
      dateFrom: '',
      dateTo: '',
    };
    setAppliedFilters(resetFilters);
    setPage(1);
    setSearchParams({});
  };

  // Handler for Crop shortcut pill clicks
  const handleCropPillClick = (code: string) => {
    const nextCrop = selectedCropCode === code ? '' : code;
    setSelectedCropCode(nextCrop);
    const nextFilters = {
      ...appliedFilters,
      cropCode: nextCrop,
    };
    setAppliedFilters(nextFilters);
    setPage(1);
    updateUrlParams(nextFilters, 1);
  };

  // Handler for removing individual active filter chip
  const handleRemoveFilter = (filterKey: 'q' | 'crop' | 'district' | 'date') => {
    const nextFilters = { ...appliedFilters };
    if (filterKey === 'q') {
      setSearchInput('');
      nextFilters.q = '';
    } else if (filterKey === 'crop') {
      setSelectedCropCode('');
      nextFilters.cropCode = '';
    } else if (filterKey === 'district') {
      setSelectedDistrict('All Karnataka');
      nextFilters.district = '';
    } else if (filterKey === 'date') {
      setDatePreset('all');
      setCustomDateFrom('');
      setCustomDateTo('');
      nextFilters.datePreset = 'all';
      nextFilters.dateFrom = '';
      nextFilters.dateTo = '';
    }
    setAppliedFilters(nextFilters);
    setPage(1);
    updateUrlParams(nextFilters, 1);
  };

  // Check if any filter is currently applied
  const isAnyFilterActive = Boolean(
    appliedFilters.q ||
      appliedFilters.cropCode ||
      (appliedFilters.district && appliedFilters.district !== 'All Karnataka') ||
      appliedFilters.datePreset !== 'all' ||
      effDateFrom ||
      effDateTo
  );

  // Find crop name for active filter chip
  const activeCropObject = useMemo(() => {
    if (!appliedFilters.cropCode) return null;
    return cropsList.find((c) => c.code === appliedFilters.cropCode);
  }, [appliedFilters.cropCode, cropsList]);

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
              Authoritative APMC mandi prices across Karnataka districts with modal, minimum, and maximum trade rates.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => refetchPrices()}
              disabled={isFetching}
              className="inline-flex items-center space-x-1.5 px-3 py-2 text-xs font-semibold rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 transition-colors disabled:opacity-50"
              title="Refresh price feed"
            >
              <RefreshCw
                className={`w-3.5 h-3.5 text-gray-500 ${isFetching ? 'animate-spin text-emerald-600' : ''}`}
              />
              <span>Refresh</span>
            </button>
            <button
              type="button"
              onClick={() => setPreviewTableStructure(!previewTableStructure)}
              className="inline-flex items-center space-x-1.5 px-3 py-2 text-xs font-semibold rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <Eye className="w-4 h-4 text-gray-500" />
              <span>{previewTableStructure ? 'Hide Column Guide' : 'Preview Column Guide'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* Freshness Bar */}
      <FreshnessIndicator
        status={prices.length > 0 ? 'fresh' : 'awaiting_ingestion'}
        source="Karnataka APMC Mandis (KSAMB) & Official AGMARKNET Feed"
        lastUpdated={
          prices.length > 0 && prices[0]?.reported_date
            ? `Latest session: ${prices[0].reported_date}`
            : 'Karnataka Masters Connected (36 Crops, 43 APMCs)'
        }
      />

      {/* Verification Integrity Notice */}
      <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 flex items-start gap-3">
        <ShieldCheck className="w-5 h-5 text-emerald-700 shrink-0 mt-0.5" />
        <div className="text-xs text-emerald-950 space-y-1">
          <p className="font-semibold text-emerald-900">
            Strict Farmer-Facing Provenance & Anomaly Safeguards
          </p>
          <p className="text-emerald-800">
            KrishiMitra MarketLink displays solely verified, official market trade sessions. Observations flagged
            for statistical anomalies or superseded by official errata are held in review and never exposed as active farmer prices.
          </p>
        </div>
      </div>

      {/* Search and Composable Filter Interface */}
      <Card noPadding className="overflow-hidden">
        <form onSubmit={handleApplyFilters} className="p-4 sm:p-5 bg-white space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-12 gap-3 items-end">
            {/* Text Search Input (Crop, Market, or Keyword) */}
            <div className="md:col-span-3 relative">
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Search Keyword (ಹುಡುಕಿ)
              </label>
              <div className="relative">
                <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="e.g. Ragi, Davangere, ರಾಗಿ..."
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 outline-hidden bg-gray-50/50"
                />
              </div>
            </div>

            {/* Crop Master Dropdown */}
            <div className="md:col-span-3 relative">
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Crop / Commodity (ಬೆಳೆ)
              </label>
              <div className="relative">
                <Wheat className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <select
                  value={selectedCropCode}
                  onChange={(e) => {
                    const code = e.target.value;
                    setSelectedCropCode(code);
                    const nextFilters = { ...appliedFilters, cropCode: code };
                    setAppliedFilters(nextFilters);
                    setPage(1);
                    updateUrlParams(nextFilters, 1);
                  }}
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 outline-hidden bg-gray-50/50"
                >
                  <option value="">All Crops (ಎಲ್ಲ ಬೆಳೆಗಳು)</option>
                  {cropsList.map((c) => (
                    <option key={c.id} value={c.code}>
                      {c.name} {c.kannada_name ? `(${c.kannada_name})` : ''}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* District Master Dropdown */}
            <div className="md:col-span-3 relative">
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                District (ಜಿಲ್ಲೆ)
              </label>
              <div className="relative">
                <MapPin className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <select
                  value={selectedDistrict}
                  onChange={(e) => {
                    const dist = e.target.value;
                    setSelectedDistrict(dist);
                    const nextFilters = {
                      ...appliedFilters,
                      district: dist !== 'All Karnataka' ? dist : '',
                    };
                    setAppliedFilters(nextFilters);
                    setPage(1);
                    updateUrlParams(nextFilters, 1);
                  }}
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 outline-hidden bg-gray-50/50"
                >
                  <option value="All Karnataka">All Karnataka (ಎಲ್ಲ ಜಿಲ್ಲೆಗಳು)</option>
                  {districtsList.map((d) => (
                    <option key={d} value={d}>
                      {d}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Date Preset Filter */}
            <div className="md:col-span-3 relative">
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Trade Date Range (ದಿನಾಂಕ)
              </label>
              <div className="relative">
                <Calendar className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <select
                  value={datePreset}
                  onChange={(e) => {
                    const preset = e.target.value as DatePreset;
                    setDatePreset(preset);
                    if (preset !== 'custom') {
                      const nextFilters = {
                        ...appliedFilters,
                        datePreset: preset,
                        dateFrom: '',
                        dateTo: '',
                      };
                      setAppliedFilters(nextFilters);
                      setPage(1);
                      updateUrlParams(nextFilters, 1);
                    }
                  }}
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 focus:border-emerald-500 outline-hidden bg-gray-50/50"
                >
                  {DATE_PRESETS.map((p) => (
                    <option key={p.value} value={p.value}>
                      {p.label} ({p.knLabel})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          {/* Custom Date Range Inputs if 'custom' is selected */}
          {datePreset === 'custom' && (
            <div className="pt-2 border-t border-gray-100 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3 bg-emerald-50/30 p-3 rounded-lg border">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  From Date (ಪ್ರಾರಂಭ ದಿನಾಂಕ)
                </label>
                <input
                  type="date"
                  value={customDateFrom}
                  onChange={(e) => setCustomDateFrom(e.target.value)}
                  className="w-full px-3 py-1.5 text-xs border border-gray-300 rounded-md focus:ring-2 focus:ring-emerald-500 bg-white"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  To Date (ಅಂತಿಮ ದಿನಾಂಕ)
                </label>
                <input
                  type="date"
                  value={customDateTo}
                  onChange={(e) => setCustomDateTo(e.target.value)}
                  className="w-full px-3 py-1.5 text-xs border border-gray-300 rounded-md focus:ring-2 focus:ring-emerald-500 bg-white"
                />
              </div>
              <div className="sm:col-span-2 flex items-end gap-2">
                <button
                  type="button"
                  onClick={handleApplyFilters}
                  className="px-3 py-1.5 text-xs font-semibold text-white bg-emerald-700 rounded-md hover:bg-emerald-800 transition-colors"
                >
                  Apply Date Range
                </button>
                {customDateFrom && customDateTo && customDateFrom > customDateTo && (
                  <span className="text-xs text-rose-600 font-medium">
                    ⚠️ Start date must be on or before end date.
                  </span>
                )}
              </div>
            </div>
          )}

          {/* Quick Crop Selector Pills */}
          <div className="pt-2 border-t border-gray-100 flex items-center gap-2 flex-wrap text-xs">
            <span className="text-gray-500 font-medium">Common Crops:</span>
            {POPULAR_CROPS.map((crop) => {
              const isSelected = selectedCropCode === crop.code;
              return (
                <button
                  key={crop.code}
                  type="button"
                  onClick={() => handleCropPillClick(crop.code)}
                  className={`px-2.5 py-1 rounded-md transition-colors font-medium ${
                    isSelected
                      ? 'bg-emerald-700 text-white shadow-2xs'
                      : 'bg-gray-100 hover:bg-emerald-50 hover:text-emerald-800 text-gray-700'
                  }`}
                >
                  {crop.label} ({crop.knLabel})
                </button>
              );
            })}

            <div className="ml-auto flex items-center gap-2">
              <button
                type="submit"
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 text-xs font-semibold rounded-lg bg-emerald-700 text-white hover:bg-emerald-800 transition-colors shadow-2xs"
              >
                <Filter className="w-3.5 h-3.5" />
                <span>Apply Filters</span>
              </button>

              {isAnyFilterActive && (
                <button
                  type="button"
                  onClick={handleResetFilters}
                  className="text-xs text-rose-600 hover:underline flex items-center gap-1 font-medium"
                >
                  <RefreshCw className="w-3 h-3" /> Reset
                </button>
              )}
            </div>
          </div>

          {/* Active Filter Chips / Pills */}
          {isAnyFilterActive && (
            <div className="pt-2 border-t border-gray-100 flex items-center gap-2 flex-wrap text-xs">
              <span className="text-gray-400 font-medium">Active:</span>

              {appliedFilters.q && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-900 border border-emerald-200">
                  Search: &ldquo;{appliedFilters.q}&rdquo;
                  <button
                    type="button"
                    onClick={() => handleRemoveFilter('q')}
                    className="hover:text-emerald-700"
                    title="Remove search query"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              )}

              {appliedFilters.cropCode && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-900 border border-emerald-200">
                  Crop: {activeCropObject ? `${activeCropObject.name} (${activeCropObject.kannada_name})` : appliedFilters.cropCode}
                  <button
                    type="button"
                    onClick={() => handleRemoveFilter('crop')}
                    className="hover:text-emerald-700"
                    title="Remove crop filter"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              )}

              {appliedFilters.district && appliedFilters.district !== 'All Karnataka' && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-900 border border-emerald-200">
                  District: {appliedFilters.district}
                  <button
                    type="button"
                    onClick={() => handleRemoveFilter('district')}
                    className="hover:text-emerald-700"
                    title="Remove district filter"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              )}

              {appliedFilters.datePreset !== 'all' && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-900 border border-emerald-200">
                  Date: {effDateFrom && effDateTo ? `${effDateFrom} to ${effDateTo}` : appliedFilters.datePreset}
                  <button
                    type="button"
                    onClick={() => handleRemoveFilter('date')}
                    className="hover:text-emerald-700"
                    title="Remove date filter"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              )}

              <button
                type="button"
                onClick={handleResetFilters}
                className="text-[11px] text-gray-500 hover:text-rose-600 underline ml-1"
              >
                Clear all
              </button>
            </div>
          )}
        </form>
      </Card>

      {/* Column Preview Guide if toggled */}
      {previewTableStructure && (
        <Card noPadding className="overflow-hidden border border-emerald-200">
          <div className="p-4 bg-emerald-50/70 border-b border-emerald-100 flex items-center justify-between text-xs">
            <div className="flex items-center gap-2 text-emerald-900 font-semibold">
              <Info className="w-4 h-4 text-emerald-700" />
              <span>Table Column Schema Guide — Official Karnataka APMC Specification</span>
            </div>
            <Badge variant="emerald" size="sm">
              Schema Active
            </Badge>
          </div>
          <div className="p-4 text-xs text-gray-600 space-y-2 bg-white">
            <p>
              Each observation records verbatim reported crop and APMC names, verified modal prices in INR per Quintal,
              reporting trade session date, statutory agency citation, and dynamic calendar-day freshness indicators.
            </p>
          </div>
        </Card>
      )}

      {/* Real Data Display, Loading, Error, or Explanatory Empty State */}
      {isPricesLoading ? (
        <div className="p-12 text-center bg-white rounded-xl border border-gray-200 shadow-2xs">
          <RefreshCw className="w-8 h-8 text-emerald-600 animate-spin mx-auto mb-3" />
          <p className="text-sm font-semibold text-gray-700">Connecting to Karnataka Market Price API...</p>
          <p className="text-xs text-gray-500 mt-1">Fetching verified trade sessions from PostgreSQL database</p>
        </div>
      ) : isPricesError ? (
        <div className="p-8 bg-rose-50 rounded-xl border border-rose-200 text-center space-y-3">
          <AlertCircle className="w-8 h-8 text-rose-600 mx-auto" />
          <h3 className="text-base font-bold text-rose-900">Unable to Connect to Price Service</h3>
          <p className="text-xs text-rose-700 max-w-lg mx-auto">
            {pricesError instanceof Error ? pricesError.message : 'Failed to retrieve market prices from backend.'}
          </p>
          <button
            type="button"
            onClick={() => refetchPrices()}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold text-white bg-rose-600 rounded-lg hover:bg-rose-700 transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Retry Connection
          </button>
        </div>
      ) : prices.length > 0 ? (
        /* Real API Data Table */
        <Card noPadding className="overflow-hidden relative">
          {/* Subtle loading overlay during refetching */}
          {isFetching && !isPricesLoading && (
            <div className="absolute inset-0 bg-white/60 backdrop-blur-2xs z-10 flex items-center justify-center">
              <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-white border border-gray-200 rounded-lg shadow-sm text-xs font-medium text-emerald-800">
                <RefreshCw className="w-3.5 h-3.5 animate-spin text-emerald-600" />
                <span>Updating results...</span>
              </div>
            </div>
          )}

          <div className="p-4 bg-gray-50/80 border-b border-gray-200 flex items-center justify-between text-xs">
            <div className="flex items-center gap-2 text-gray-700 font-semibold">
              <span className="w-2 h-2 rounded-full bg-emerald-500 inline-block" />
              <span>
                Verified Market Price Observations ({pagination?.total ?? prices.length} records)
              </span>
            </div>
            <span className="text-gray-500 text-[11px]">Strictly verified observations</span>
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
                  <th className="py-3 px-4 text-center">Trade Date</th>
                  <th className="py-3 px-4 text-center">Freshness</th>
                  <th className="py-3 px-4 text-center">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {prices.map((p) => (
                  <tr key={p.id} className="hover:bg-gray-50/60 transition-colors">
                    <td className="py-3 px-4">
                      <div className="font-semibold text-gray-900">{p.crop_name}</div>
                      {p.crop?.kannada_name && (
                        <div className="text-[11px] text-emerald-800">{p.crop.kannada_name}</div>
                      )}
                      {(p.variety || p.grade) && (
                        <div className="text-[10px] text-gray-500 mt-0.5">
                          {[p.variety, p.grade].filter(Boolean).join(' • ')}
                        </div>
                      )}
                    </td>
                    <td className="py-3 px-4">
                      <div className="font-medium text-gray-900">{p.market_name}</div>
                      <div className="text-[11px] text-gray-500">{p.district}</div>
                    </td>
                    <td className="py-3 px-4 text-center text-gray-600 font-mono text-xs">
                      {p.unit}
                    </td>
                    <td className="py-3 px-4 text-right text-gray-600 font-mono">
                      {p.min_price != null ? `₹${Number(p.min_price).toLocaleString('en-IN')}` : '—'}
                    </td>
                    <td className="py-3 px-4 text-right text-gray-600 font-mono">
                      {p.max_price != null ? `₹${Number(p.max_price).toLocaleString('en-IN')}` : '—'}
                    </td>
                    <td className="py-3 px-4 text-right font-bold text-emerald-900 bg-emerald-50/40 font-mono text-sm">
                      ₹{Number(p.modal_price).toLocaleString('en-IN')}
                    </td>
                    <td className="py-3 px-4 text-center text-gray-600 text-xs font-mono">
                      {p.reported_date}
                    </td>
                    <td className="py-3 px-4 text-center">
                      <div className="inline-flex flex-col items-center">
                        <span className="text-xs font-medium">{p.freshness.badge}</span>
                        <span className="text-[10px] text-gray-500">{p.freshness.kannada_label}</span>
                      </div>
                    </td>
                    <td className="py-3 px-4 text-center text-xs">
                      {p.source_url ? (
                        <a
                          href={p.source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 text-emerald-700 hover:underline"
                        >
                          <span>{p.source}</span>
                          <ExternalLink className="w-3 h-3" />
                        </a>
                      ) : (
                        <span className="text-gray-600">{p.source}</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination Controls */}
          {pagination && pagination.total_pages > 1 && (
            <div className="p-3 bg-gray-50 border-t border-gray-200 flex items-center justify-between text-xs text-gray-600">
              <div>
                Showing page <span className="font-semibold text-gray-900">{pagination.page}</span> of{' '}
                <span className="font-semibold text-gray-900">{pagination.total_pages}</span> (
                {pagination.total} total records)
              </div>
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  disabled={!pagination.has_previous}
                  onClick={() => {
                    const prevPage = Math.max(1, page - 1);
                    setPage(prevPage);
                    updateUrlParams(appliedFilters, prevPage);
                  }}
                  className="px-2.5 py-1 rounded border border-gray-300 bg-white hover:bg-gray-50 disabled:opacity-40 transition-colors flex items-center gap-1"
                >
                  <ChevronLeft className="w-3.5 h-3.5" /> Previous
                </button>
                <button
                  type="button"
                  disabled={!pagination.has_next}
                  onClick={() => {
                    const nextPage = page + 1;
                    setPage(nextPage);
                    updateUrlParams(appliedFilters, nextPage);
                  }}
                  className="px-2.5 py-1 rounded border border-gray-300 bg-white hover:bg-gray-50 disabled:opacity-40 transition-colors flex items-center gap-1"
                >
                  Next <ChevronRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          )}
        </Card>
      ) : isAnyFilterActive ? (
        /* Explanatory Empty State when filters return 0 matching items */
        <div className="p-8 bg-white rounded-xl border border-gray-200 text-center space-y-4 shadow-2xs">
          <div className="w-12 h-12 rounded-full bg-amber-50 border border-amber-200 flex items-center justify-center mx-auto text-amber-600">
            <Filter className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-base font-bold text-gray-900">
              No Verified Market Prices Found Matching Selected Filters
            </h3>
            <p className="text-xs text-gray-600 max-w-md mx-auto mt-1">
              No trade sessions matched your active criteria:{' '}
              <span className="font-semibold text-gray-800">
                {[
                  appliedFilters.q && `Keyword: "${appliedFilters.q}"`,
                  appliedFilters.cropCode && `Crop: ${activeCropObject?.name || appliedFilters.cropCode}`,
                  appliedFilters.district && `District: ${appliedFilters.district}`,
                  effDateFrom && effDateTo && `Dates: ${effDateFrom} to ${effDateTo}`,
                ]
                  .filter(Boolean)
                  .join(' • ')}
              </span>
            </p>
          </div>
          <div className="flex items-center justify-center gap-3 pt-2">
            <button
              type="button"
              onClick={handleResetFilters}
              className="px-4 py-2 text-xs font-semibold rounded-lg bg-emerald-700 text-white hover:bg-emerald-800 transition-colors"
            >
              Clear All Filters
            </button>
          </div>
        </div>
      ) : (
        /* Global Honest Empty State */
        <EmptyState
          icon={<IndianRupee className="w-8 h-8 text-emerald-700" />}
          title="No verified market prices are currently available."
          description="The Karnataka Crop Master (36 crops) and Market Master (43 APMCs) are active, but price feeds have not yet been verified for publication."
          phaseInfo="Phase 6 Ingestion Pipeline Verified & Ready"
          secondaryNote="We do not fabricate fake market rates. Ingested observations from official AGMARKNET feeds undergo automated anomaly screening before appearing here."
        />
      )}
    </div>
  );
};
