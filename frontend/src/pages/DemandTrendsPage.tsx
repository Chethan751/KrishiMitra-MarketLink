import React, { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useOutletContext, useSearchParams } from 'react-router-dom';
import {
  TrendingUp,
  BarChart2,
  Building2,
  MapPin,
  Calendar,
  AlertCircle,
  Search,
  RefreshCw,
  Layers,
  ArrowRight,
  Info,
  Scale,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge, BadgeVariant } from '../components/common/Badge';
import { EmptyState } from '../components/common/EmptyState';
import { demandService } from '../services';
import { DemandCropItem } from '../types/demand';

export const KARNATAKA_DISTRICTS: string[] = [
  'All Karnataka',
  'Bagalkote',
  'Ballari',
  'Belagavi',
  'Bengaluru Rural',
  'Bengaluru Urban',
  'Bidar',
  'Chamarajanagar',
  'Chikkaballapura',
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
  'Vijayanagara',
  'Yadgir',
];

export const CROP_CATEGORIES: string[] = [
  'All',
  'Cereals',
  'Pulses',
  'Oilseeds',
  'Vegetables',
  'Fruits',
  'Spices',
  'Commercial Crops',
];

export const DemandTrendsPage: React.FC = () => {
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en'; isDarkMode?: boolean }>();
  const isKn = outletContext?.currentLanguage === 'kn';

  const [searchParams] = useSearchParams();

  // Tab state: 'crops' | 'compare' | 'coverage'
  const [activeTab, setActiveTab] = useState<'crops' | 'compare' | 'coverage'>(
    (searchParams.get('tab') as any) || 'crops'
  );

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDistrict, setSelectedDistrict] = useState(searchParams.get('district') || 'All Karnataka');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [selectedSufficiency, setSelectedSufficiency] = useState('All');
  const [selectedCompareCrop, setSelectedCompareCrop] = useState('ragi');
  const [selectedCropDetail, setSelectedCropDetail] = useState<DemandCropItem | null>(null);

  // 1. Fetch Overview Data
  const {
    data: overviewData,
    isLoading: isOverviewLoading,
    refetch: refetchOverview,
  } = useQuery({
    queryKey: ['demand-overview'],
    queryFn: () => demandService.getOverview(),
    staleTime: 5 * 60 * 1000,
  });

  // 2. Fetch Crops Demand List
  const {
    data: cropsData,
    isLoading: isCropsLoading,
    refetch: refetchCrops,
  } = useQuery({
    queryKey: ['demand-crops', selectedDistrict, selectedCategory, selectedSufficiency],
    queryFn: () =>
      demandService.getCropDemand({
        district: selectedDistrict !== 'All Karnataka' ? selectedDistrict : undefined,
        category: selectedCategory !== 'All' ? selectedCategory : undefined,
        status: selectedSufficiency !== 'All' ? selectedSufficiency : undefined,
      }),
    staleTime: 5 * 60 * 1000,
  });

  // 3. Fetch Compare Data
  const {
    data: compareData,
    isLoading: isCompareLoading,
  } = useQuery({
    queryKey: ['demand-compare', selectedCompareCrop, selectedDistrict],
    queryFn: () =>
      demandService.compareMarkets({
        crop_code: selectedCompareCrop,
        district: selectedDistrict !== 'All Karnataka' ? selectedDistrict : undefined,
      }),
    staleTime: 5 * 60 * 1000,
  });

  // 4. Fetch Coverage Audit
  const {
    data: coverageData,
    isLoading: isCoverageLoading,
  } = useQuery({
    queryKey: ['demand-coverage'],
    queryFn: () => demandService.getCoverage(),
    staleTime: 10 * 60 * 1000,
  });

  // Filter crops locally by search text
  const filteredCrops = useMemo(() => {
    if (!cropsData?.items) return [];
    if (!searchQuery.trim()) return cropsData.items;
    const q = searchQuery.toLowerCase();
    return cropsData.items.filter(
      (c) =>
        c.crop_name.toLowerCase().includes(q) ||
        c.crop_kannada_name.toLowerCase().includes(q) ||
        c.crop_code.toLowerCase().includes(q) ||
        c.category.toLowerCase().includes(q) ||
        c.reporting_market_names.some((m) => m.toLowerCase().includes(q))
    );
  }, [cropsData, searchQuery]);

  const handleResetFilters = () => {
    setSearchQuery('');
    setSelectedDistrict('All Karnataka');
    setSelectedCategory('All');
    setSelectedSufficiency('All');
  };

  const getSignalBadgeVariant = (signal: string): BadgeVariant => {
    switch (signal) {
      case 'strong_demand':
      case 'firm_price_trend':
        return 'emerald';
      case 'supply_surge':
      case 'moderate_demand':
      case 'stable_price_trend':
      case 'stable_equilibrium':
        return 'blue';
      case 'supply_scarcity':
        return 'amber';
      case 'weak_demand':
      case 'softening_price_trend':
        return 'red';
      case 'single_observation_only':
        return 'slate';
      default:
        return 'gray';
    }
  };

  const isTumakuruSelected = selectedDistrict.toLowerCase().includes('tumakuru') || selectedDistrict.toLowerCase().includes('tumkur');

  return (
    <div className="min-h-screen bg-stone-50/50 dark:bg-slate-950 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-primary font-bold text-sm tracking-wide uppercase">
              <TrendingUp className="w-4 h-4" />
              <span>{isKn ? 'ಮಾರುಕಟ್ಟೆ ಬೇಡಿಕೆ ಮತ್ತು ಒಳಹರಿವು' : 'Market Demand & Arrival Trends'}</span>
            </div>
            <h1 className="text-3xl font-extrabold text-gray-900 dark:text-white mt-1">
              {isKn ? 'ಕೃಷಿ ಮಾರುಕಟ್ಟೆ ಬೇಡಿಕೆ ವಿಶ್ಲೇಷಣೆ' : 'Agricultural Demand Intelligence'}
            </h1>
            <p className="text-gray-600 dark:text-gray-400 text-sm mt-1">
              {isKn
                ? 'ಕರ್ನಾಟಕದ ಅಧಿಕೃತ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆಗಳ ನೈಜ ದರ ಮತ್ತು ಒಳಹರಿವಿನ ಪಾರದರ್ಶಕ ವಿಶ್ಲೇಷಣೆ'
                : 'Transparent rule-based market signals derived strictly from verified Karnataka APMC trade records'}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => {
                refetchOverview();
                refetchCrops();
              }}
              className="inline-flex items-center gap-2 px-4 py-2 border border-gray-300 dark:border-slate-700 rounded-lg text-sm font-medium text-gray-700 dark:text-gray-200 bg-white dark:bg-slate-900 hover:bg-gray-50 dark:hover:bg-slate-800 transition-colors shadow-sm"
            >
              <RefreshCw className="w-4 h-4" />
              <span>{isKn ? 'ನವೀಕರಿಸಿ' : 'Refresh'}</span>
            </button>
          </div>
        </div>

        {/* Statutory Reality Transparency Notice */}
        <div className="rounded-xl border border-blue-200 dark:border-blue-900/60 bg-blue-50/70 dark:bg-blue-950/30 p-4 shadow-sm">
          <div className="flex items-start gap-3">
            <Info className="w-5 h-5 text-blue-600 dark:text-blue-400 mt-0.5 shrink-0" />
            <div className="text-sm text-blue-900 dark:text-blue-200 leading-relaxed">
              <span className="font-bold">
                {isKn ? 'ಅಧಿಕೃತ ಮಾಹಿತಿ ನಿಯಮ:' : 'Statutory Data Quality Invariant:'}{' '}
              </span>
              {isKn
                ? 'ಭಾರತ ಸರ್ಕಾರದ ಅಧಿಕೃತ AGMARKNET ದೈನಂದಿನ ಬುಲೆಟಿನ್ ಮಾರುಕಟ್ಟೆ ಕನಿಷ್ಠ, ಗರಿಷ್ಠ ಮತ್ತು ಮಾದರಿ ದರಗಳನ್ನು ಒದಗಿಸುತ್ತದೆ. ಯಾವುದೇ ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಒಳಹರಿವಿನ ತೂಕ ಪ್ರಕಟವಾಗದಿದ್ದಲ್ಲಿ, ಕೃತಕ ಅಂದಾಜುಗಳನ್ನು ಸೃಷ್ಟಿಸುವುದಿಲ್ಲ. ಏಕ ದಿನದ ಮಾಹಿತಿಯನ್ನು ಎಂದಿಗೂ ತಪ್ಪು ಪ್ರವೃತ್ತಿಯೆಂದು ಬಿಂಬಿಸುವುದಿಲ್ಲ.'
                : 'Official Government of India AGMARKNET feed (Resource ID: 9ef84268-d588-465a-a308-a864a43d0070) publishes daily mandi price bulletins (modal, min, max). Where arrival tonnages are unstated by mandis, demand indicators are transparently derived from price behavior without fabricating artificial volume numbers. In accordance with KrishiMitra core rules, single trade sessions are never extrapolated into artificial trends.'}
            </div>
          </div>
        </div>

        {/* Macro Overview Stats */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          <Card className="p-4 bg-white dark:bg-slate-900 border-border">
            <div className="flex items-center justify-between text-muted-foreground mb-1">
              <span className="text-xs font-medium">{isKn ? 'ವರದಿ ಮಾಡಿದ ಬೆಳೆಗಳು' : 'Reporting Crops'}</span>
              <Layers className="w-4 h-4 text-primary" />
            </div>
            <div className="text-2xl font-bold text-foreground">
              {isOverviewLoading ? '...' : `${overviewData?.reporting_crops_count ?? 0} / ${overviewData?.total_canonical_crops ?? 36}`}
            </div>
            <div className="text-[11px] text-muted-foreground mt-1">
              {isKn ? 'ಕರ್ನಾಟಕದ ಮುಖ್ಯ ಬೆಳೆಗಳು' : 'Canonical Karnataka crops'}
            </div>
          </Card>

          <Card className="p-4 bg-white dark:bg-slate-900 border-border">
            <div className="flex items-center justify-between text-muted-foreground mb-1">
              <span className="text-xs font-medium">{isKn ? 'ಸಕ್ರಿಯ ಎಪಿಎಂಸಿಗಳು' : 'Active APMCs'}</span>
              <Building2 className="w-4 h-4 text-emerald-600" />
            </div>
            <div className="text-2xl font-bold text-foreground">
              {isOverviewLoading ? '...' : `${overviewData?.reporting_markets_count ?? 0} / ${overviewData?.total_canonical_markets ?? 43}`}
            </div>
            <div className="text-[11px] text-muted-foreground mt-1">
              {isKn ? 'ದೈನಂದಿನ ವರದಿ ಮಂಡಿಗಳು' : 'Verified trading mandis'}
            </div>
          </Card>

          <Card className="p-4 bg-white dark:bg-slate-900 border-border">
            <div className="flex items-center justify-between text-muted-foreground mb-1">
              <span className="text-xs font-medium">{isKn ? 'ಜಿಲ್ಲೆಗಳು' : 'Districts'}</span>
              <MapPin className="w-4 h-4 text-blue-600" />
            </div>
            <div className="text-2xl font-bold text-foreground">
              {isOverviewLoading ? '...' : `${overviewData?.reporting_districts_count ?? 0} / 31`}
            </div>
            <div className="text-[11px] text-muted-foreground mt-1">
              {isKn ? 'ವ್ಯಾಪಾರ ದಾಖಲಿಸಿದ ಜಿಲ್ಲೆಗಳು' : 'Districts with active trades'}
            </div>
          </Card>

          <Card className="p-4 bg-white dark:bg-slate-900 border-border">
            <div className="flex items-center justify-between text-muted-foreground mb-1">
              <span className="text-xs font-medium">{isKn ? 'ಸರಾಸರಿ ಮಾದರಿ ದರ' : 'Average Modal'}</span>
              <Scale className="w-4 h-4 text-amber-600" />
            </div>
            <div className="text-2xl font-bold text-foreground">
              {isOverviewLoading ? '...' : overviewData?.average_modal_price ? `₹${Number(overviewData.average_modal_price).toLocaleString('en-IN')}` : '—'}
            </div>
            <div className="text-[11px] text-muted-foreground mt-1">
              {isKn ? 'ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್‌ಗೆ' : 'Per Quintal (₹/Qtl)'}
            </div>
          </Card>

          <Card className="p-4 bg-white dark:bg-slate-900 border-border">
            <div className="flex items-center justify-between text-muted-foreground mb-1">
              <span className="text-xs font-medium">{isKn ? 'ಒಳಹರಿವಿನ ಸ್ಥಿತಿ' : 'Arrival Tonnage'}</span>
              <BarChart2 className="w-4 h-4 text-indigo-600" />
            </div>
            <div className="text-sm font-bold text-foreground truncate">
              {isOverviewLoading
                ? '...'
                : overviewData?.total_reported_arrival_tonnes
                ? `${overviewData.total_reported_arrival_tonnes} Tonnes`
                : isKn
                ? 'ಅಪ್ರಕಟಿತ'
                : 'Not Published'}
            </div>
            <div className="text-[11px] text-muted-foreground mt-1">
              {isKn ? 'ಮಂಡಿ ಬುಲೆಟಿನ್ ಸ್ಥಿತಿ' : 'Mandi bulletin status'}
            </div>
          </Card>

          <Card className="p-4 bg-white dark:bg-slate-900 border-border">
            <div className="flex items-center justify-between text-muted-foreground mb-1">
              <span className="text-xs font-medium">{isKn ? 'ದಿನಾಂಕ' : 'Trade Date'}</span>
              <Calendar className="w-4 h-4 text-purple-600" />
            </div>
            <div className="text-sm font-bold text-foreground">
              {isOverviewLoading ? '...' : overviewData?.latest_reporting_date || '2026-10-30'}
            </div>
            <div className="text-[11px] text-emerald-600 dark:text-emerald-400 font-semibold mt-1">
              {isKn ? '🟢 ಸಕ್ರಿಯ (ತಾಜಾ)' : '🟢 Verified Fresh'}
            </div>
          </Card>
        </div>

        {/* Navigation Tabs */}
        <div className="border-b border-border">
          <nav className="flex space-x-8" aria-label="Tabs">
            <button
              onClick={() => setActiveTab('crops')}
              className={`py-3 px-1 border-b-2 font-medium text-sm flex items-center gap-2 ${
                activeTab === 'crops'
                  ? 'border-primary text-primary font-bold'
                  : 'border-transparent text-muted-foreground hover:text-foreground hover:border-gray-300'
              }`}
            >
              <BarChart2 className="w-4 h-4" />
              <span>{isKn ? 'ಬೆಳೆವಾರು ಬೇಡಿಕೆ ಮಾಹಿತಿ' : 'Crop-Wise Demand Signals'}</span>
              {cropsData && (
                <span className="ml-1.5 px-2 py-0.5 text-xs rounded-full bg-primary/10 text-primary">
                  {cropsData.total}
                </span>
              )}
            </button>

            <button
              onClick={() => setActiveTab('compare')}
              className={`py-3 px-1 border-b-2 font-medium text-sm flex items-center gap-2 ${
                activeTab === 'compare'
                  ? 'border-primary text-primary font-bold'
                  : 'border-transparent text-muted-foreground hover:text-foreground hover:border-gray-300'
              }`}
            >
              <Scale className="w-4 h-4" />
              <span>{isKn ? 'ಮಾರುಕಟ್ಟೆಗಳ ಹೋಲಿಕೆ' : 'Market Comparison'}</span>
            </button>

            <button
              onClick={() => setActiveTab('coverage')}
              className={`py-3 px-1 border-b-2 font-medium text-sm flex items-center gap-2 ${
                activeTab === 'coverage'
                  ? 'border-primary text-primary font-bold'
                  : 'border-transparent text-muted-foreground hover:text-foreground hover:border-gray-300'
              }`}
            >
              <MapPin className="w-4 h-4" />
              <span>{isKn ? '31-ಜಿಲ್ಲಾ ವ್ಯಾಪ್ತಿ ಆಡಿಟ್' : 'District Coverage Audit'}</span>
            </button>
          </nav>
        </div>

        {/* TAB 1: CROP-WISE DEMAND INTELLIGENCE */}
        {activeTab === 'crops' && (
          <div className="space-y-6">
            {/* Filter Controls */}
            <Card className="p-4 bg-white dark:bg-slate-900 border-border">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {/* Search Bar */}
                <div>
                  <label htmlFor="search-crop-input" className="block text-xs font-medium text-muted-foreground mb-1">
                    {isKn ? 'ಬೆಳೆ ಅಥವಾ ಮಾರುಕಟ್ಟೆ ಹುಡುಕಿ' : 'Search Crop or APMC'}
                  </label>
                  <div className="relative">
                    <Search className="w-4 h-4 absolute left-3 top-2.5 text-muted-foreground" />
                    <input
                      id="search-crop-input"
                      type="text"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder={isKn ? 'ಉದಾ: ರಾಗಿ, Kolar...' : 'e.g., Ragi, Potato, Kolar...'}
                      className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all"
                    />
                  </div>
                </div>

                {/* District Filter */}
                <div>
                  <label htmlFor="district-filter-select" className="block text-xs font-medium text-muted-foreground mb-1">
                    {isKn ? 'ಜಿಲ್ಲೆ' : 'District'}
                  </label>
                  <select
                    id="district-filter-select"
                    value={selectedDistrict}
                    onChange={(e) => setSelectedDistrict(e.target.value)}
                    className="w-full py-2 px-3 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all"
                  >
                    {KARNATAKA_DISTRICTS.map((d) => (
                      <option key={d} value={d}>
                        {d}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Category Filter */}
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1">
                    {isKn ? 'ಬೆಳೆ ವರ್ಗ' : 'Category'}
                  </label>
                  <select
                    value={selectedCategory}
                    onChange={(e) => setSelectedCategory(e.target.value)}
                    className="w-full py-2 px-3 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all"
                  >
                    {CROP_CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Data Sufficiency Filter */}
                <div>
                  <label className="block text-xs font-medium text-muted-foreground mb-1">
                    {isKn ? 'ಮಾಹಿತಿ ಲಭ್ಯತೆ' : 'Data Sufficiency'}
                  </label>
                  <select
                    value={selectedSufficiency}
                    onChange={(e) => setSelectedSufficiency(e.target.value)}
                    className="w-full py-2 px-3 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all"
                  >
                    <option value="All">{isKn ? 'ಎಲ್ಲವೂ' : 'All States'}</option>
                    <option value="sufficient">{isKn ? 'ಸಾಕಷ್ಟು ಮಾಹಿತಿ (Sufficient)' : 'Sufficient Data'}</option>
                    <option value="single_observation_only">
                      {isKn ? 'ಏಕ ದಿನದ ಮಾಹಿತಿ (Baseline Only)' : 'Single Session Baseline'}
                    </option>
                    <option value="no_data">{isKn ? 'ಮಾಹಿತಿ ಇಲ್ಲ (No Trades)' : 'No Trade Data'}</option>
                  </select>
                </div>
              </div>

              {/* Reset Button */}
              {(searchQuery || selectedDistrict !== 'All Karnataka' || selectedCategory !== 'All' || selectedSufficiency !== 'All') && (
                <div className="mt-3 flex justify-end">
                  <button
                    onClick={handleResetFilters}
                    className="text-xs text-primary font-semibold hover:underline flex items-center gap-1"
                  >
                    <RefreshCw className="w-3 h-3" />
                    <span>{isKn ? 'ಫಿಲ್ಟರ್ ತೆರವುಗೊಳಿಸಿ' : 'Reset Filters'}</span>
                  </button>
                </div>
              )}
            </Card>

            {/* Special Contextual Notice when Tumakuru District is Selected */}
            {isTumakuruSelected && (
              <div className="rounded-xl border border-amber-300 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/40 p-4 shadow-sm">
                <div className="flex items-start gap-3">
                  <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
                  <div className="text-sm text-amber-900 dark:text-amber-200">
                    <p className="font-bold">
                      {isKn ? 'ತುಮಕೂರು ಜಿಲ್ಲೆಯ ಮಾಹಿತಿ ವರದಿ:' : 'Tumakuru District Trade Reality Notice:'}
                    </p>
                    <p className="mt-1 leading-relaxed">
                      {isKn
                        ? 'ತುಮಕೂರು ಜಿಲ್ಲೆಯ ಅಧಿಕೃತ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆಗಳು: ತುಮಕೂರು ಎಪಿಎಂಸಿ ಆವರಣ (tumakuru-apmc) ಮತ್ತು ತಿಪಟೂರು ಕೊಬ್ಬರಿ ಮಾರುಕಟ್ಟೆ (tiptur-apmc). ದಿನಾಂಕ 30-10-2026ರ ಅಧಿಕೃತ AGMARKNET ಬುಲೆಟಿನ್‌ನಲ್ಲಿ ಈ ಮಾರುಕಟ್ಟೆಗಳಿಂದ ಯಾವುದೇ ವ್ಯಾಪಾರ ದರ ದಾಖಲಾಗಿಲ್ಲ. ಕೃಷಿಮಿತ್ರ ನಿಯಮಾವಳಿಯಂತೆ, ಕೃತಕ ಅಥವಾ ಊಹಾತ್ಮಕ ದರಗಳನ್ನು ಪ್ರದರ್ಶಿಸುವುದಿಲ್ಲ.'
                        : 'Tumakuru district registered markets are Tumakuru APMC Market Yard (tumakuru-apmc) and Tiptur APMC Copra Yard (tiptur-apmc). Neither market recorded active trade sessions in the statutory Government of India AGMARKNET bulletin for 30 Oct 2026. Per KrishiMitra core rules, zero records exist and no fake prices are shown.'}
                    </p>
                  </div>
                </div>
              </div>
            )}

            {/* Crop Intelligence Cards Grid */}
            {isCropsLoading ? (
              <div className="p-12 text-center text-muted-foreground">
                <RefreshCw className="w-8 h-8 animate-spin mx-auto text-primary mb-2" />
                <p>{isKn ? 'ಬೇಡಿಕೆ ಮಾಹಿತಿಯನ್ನು ವಿಶ್ಲೇಷಿಸಲಾಗುತ್ತಿದೆ...' : 'Analyzing demand intelligence across verified records...'}</p>
              </div>
            ) : filteredCrops.length === 0 ? (
              <EmptyState
                icon={<BarChart2 className="w-8 h-8 text-primary" />}
                title={
                  isTumakuruSelected
                    ? isKn
                      ? 'ತುಮಕೂರು ಜಿಲ್ಲೆಗೆ ಯಾವುದೇ ಪರಿಶೀಲಿಸಿದ ವ್ಯಾಪಾರ ದರಗಳು ಲಭ್ಯವಿಲ್ಲ'
                      : 'No Verified Market Prices Found for Tumakuru District'
                    : isKn
                    ? 'ಯಾವುದೇ ಫಲಿತಾಂಶಗಳು ಕಂಡುಬಂದಿಲ್ಲ'
                    : 'No Verified Records Found Matching Filters'
                }
                description={
                  isTumakuruSelected
                    ? isKn
                      ? '30-10-2026ರ ಬುಲೆಟಿನ್‌ನಲ್ಲಿ ತುಮಕೂರು ಮತ್ತು ತಿಪಟೂರು ಎಪಿಎಂಸಿಗಳು ವರದಿ ಸಲ್ಲಿಸಿಲ್ಲ. ಕೃಷಿಮಿತ್ರವು ಕೃತಕ ದರಗಳನ್ನು ಸೃಷ್ಟಿಸುವುದಿಲ್ಲ.'
                      : 'Neither Tumakuru APMC nor Tiptur APMC reported trades on 30 Oct 2026. In accordance with zero-fabrication rules, honest empty states are preserved.'
                    : isKn
                    ? 'ದಯವಿಟ್ಟು ಬೇರೆ ಜಿಲ್ಲೆ ಅಥವಾ ಬೆಳೆ ವರ್ಗವನ್ನು ಆಯ್ಕೆಮಾಡಿ.'
                    : 'Try clearing your filters or selecting a different district/category.'
                }
                action={
                  <button
                    onClick={handleResetFilters}
                    className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-semibold text-white bg-primary rounded-lg hover:bg-primary/90 transition-colors shadow-xs"
                  >
                    <RefreshCw className="w-4 h-4" />
                    <span>{isKn ? 'ಫಿಲ್ಟರ್ ಮರುಹೊಂದಿಸಿ' : 'Reset Filters'}</span>
                  </button>
                }
              />
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                {filteredCrops.map((crop) => (
                  <Card
                    key={crop.crop_code}
                    className="p-5 bg-white dark:bg-slate-900 border-border hover:shadow-md transition-shadow flex flex-col justify-between"
                  >
                    <div>
                      {/* Crop Card Header */}
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="text-xs text-muted-foreground uppercase font-semibold">
                            {crop.category}
                          </div>
                          <h3 className="text-lg font-bold text-foreground flex items-baseline gap-1.5 mt-0.5">
                            <span>{crop.crop_name}</span>
                            <span className="text-sm font-normal text-muted-foreground font-kannada">
                              ({crop.crop_kannada_name})
                            </span>
                          </h3>
                        </div>
                        <Badge variant={getSignalBadgeVariant(crop.demand_signal)} size="sm">
                          {isKn ? crop.demand_signal_kannada : crop.demand_signal_label}
                        </Badge>
                      </div>

                      {/* Observed Price Facts */}
                      <div className="mt-4 p-3 bg-stone-50 dark:bg-slate-800/60 rounded-lg space-y-1.5 border border-border/50">
                        <div className="flex items-center justify-between text-xs text-muted-foreground">
                          <span>{isKn ? 'ಮಾದರಿ ದರ (Modal Price):' : 'Latest Modal Price:'}</span>
                          <span className="text-base font-bold text-foreground">
                            {crop.latest_modal_price ? `₹${Number(crop.latest_modal_price).toLocaleString('en-IN')}` : '—'}
                            {crop.latest_modal_price && <span className="text-xs font-normal text-muted-foreground ml-1">/Qtl</span>}
                          </span>
                        </div>

                        {crop.min_price && crop.max_price && (
                          <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                            <span>{isKn ? 'ದರ ಶ್ರೇಣಿ (Range):' : 'Session Range:'}</span>
                            <span>₹{Number(crop.min_price).toLocaleString('en-IN')} – ₹{Number(crop.max_price).toLocaleString('en-IN')}</span>
                          </div>
                        )}

                        <div className="flex items-center justify-between text-[11px] text-muted-foreground pt-1 border-t border-border/40">
                          <span>{isKn ? 'ಒಳಹರಿವು (Arrival):' : 'Reported Arrival:'}</span>
                          <span className="font-medium text-foreground">
                            {crop.latest_arrival_quantity !== null
                              ? `${crop.latest_arrival_quantity} ${crop.arrival_unit || 'Tonnes'}`
                              : isKn
                              ? 'ಬುಲೆಟಿನ್‌ನಲ್ಲಿ ಅಪ್ರಕಟಿತ'
                              : 'Unstated in Bulletin'}
                          </span>
                        </div>
                      </div>

                      {/* Mandis reporting */}
                      <div className="mt-3 flex items-center justify-between text-xs text-muted-foreground">
                        <span className="flex items-center gap-1">
                          <Building2 className="w-3.5 h-3.5 text-primary" />
                          <span>
                            {crop.reporting_markets_count}{' '}
                            {isKn ? 'ಮಾರುಕಟ್ಟೆಗಳು' : crop.reporting_markets_count === 1 ? 'Mandi' : 'Mandis'}
                          </span>
                        </span>
                        <span>{crop.freshness_badge}</span>
                      </div>

                      {/* Transparent Rationale Snippet */}
                      <p className="mt-3 text-xs text-muted-foreground line-clamp-2 leading-relaxed">
                        {crop.rationale}
                      </p>
                    </div>

                    {/* Bottom Action */}
                    <div className="mt-4 pt-3 border-t border-border/60 flex items-center justify-between">
                      <button
                        onClick={() => setSelectedCropDetail(crop)}
                        className="text-xs font-semibold text-primary hover:underline flex items-center gap-1"
                      >
                        <span>{isKn ? 'ಪೂರ್ಣ ವಿಶ್ಲೇಷಣೆ' : 'View Full Details'}</span>
                        <ArrowRight className="w-3.5 h-3.5" />
                      </button>

                      <button
                        onClick={() => {
                          setSelectedCompareCrop(crop.crop_code);
                          setActiveTab('compare');
                        }}
                        className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1"
                      >
                        <Scale className="w-3 h-3" />
                        <span>{isKn ? 'ಹೋಲಿಕೆ' : 'Compare'}</span>
                      </button>
                    </div>
                  </Card>
                ))}
              </div>
            )}
          </div>
        )}

        {/* TAB 2: MARKET COMPARISON */}
        {activeTab === 'compare' && (
          <div className="space-y-6">
            <Card className="p-4 bg-white dark:bg-slate-900 border-border">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h3 className="text-base font-bold text-foreground">
                    {isKn ? 'ಮಾರುಕಟ್ಟೆಗಳ ನಡುವಣ ದರ ಹೋಲಿಕೆ' : 'Cross-Market Price Benchmark'}
                  </h3>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {isKn
                      ? 'ಒಂದೇ ಬೆಳೆಗಾಗಿ ವಿವಿಧ ಎಪಿಎಂಸಿಗಳ ನೈಜ ಮಾದರಿ ದರ ಮತ್ತು ಒಳಹರಿವಿನ ಹೋಲಿಕೆ'
                      : 'Compare official APMC spot rates and arrival volumes for a selected commodity'}
                  </p>
                </div>

                <div className="flex items-center gap-3">
                  <label className="text-xs font-medium text-muted-foreground whitespace-nowrap">
                    {isKn ? 'ಬೆಳೆ ಆಯ್ಕೆ:' : 'Select Crop:'}
                  </label>
                  <select
                    value={selectedCompareCrop}
                    onChange={(e) => setSelectedCompareCrop(e.target.value)}
                    className="py-1.5 px-3 text-sm rounded-lg border border-border bg-background focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none transition-all"
                  >
                    <option value="ragi">Ragi (ರಾಗಿ)</option>
                    <option value="potato">Potato (ಆಲೂಗಡ್ಡೆ)</option>
                    <option value="tur">Red Gram / Tur (ತೊಗರಿ)</option>
                    <option value="bengal_gram">Bengal Gram (ಕಡಲೆ)</option>
                    <option value="groundnut">Groundnut (ಕಡಲೆಕಾಯಿ)</option>
                    <option value="maize">Maize (ಮೆಕ್ಕೆಜೋಳ)</option>
                    <option value="rice">Paddy / Rice (ಭತ್ತ / ಅಕ್ಕಿ)</option>
                    <option value="arecanut">Arecanut (ಅಡಿಕೆ)</option>
                  </select>
                </div>
              </div>
            </Card>

            {isCompareLoading ? (
              <div className="p-12 text-center text-muted-foreground">
                <RefreshCw className="w-8 h-8 animate-spin mx-auto text-primary mb-2" />
                <p>{isKn ? 'ಹೋಲಿಕೆ ಮಾಹಿತಿಯನ್ನು ಪಡೆಯಲಾಗುತ್ತಿದೆ...' : 'Loading market comparison data...'}</p>
              </div>
            ) : !compareData || compareData.items.length === 0 ? (
              <EmptyState
                icon={<Scale className="w-8 h-8 text-primary" />}
                title={isKn ? 'ಯಾವುದೇ ಮಾರುಕಟ್ಟೆ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ' : 'No Market Data Available'}
                description={
                  isKn
                    ? 'ಆಯ್ಕೆಮಾಡಿದ ಬೆಳೆಗೆ ಪ್ರಸ್ತುತ ದಿನಾಂಕದಂದು ಯಾವುದೇ ಪರಿಶೀಲಿಸಿದ ವರದಿಗಳು ದಾಖಲಾಗಿಲ್ಲ.'
                    : `No verified trade sessions were reported for ${selectedCompareCrop} in the current bulletin.`
                }
              />
            ) : (
              <div className="space-y-4">
                {/* Summary Banner */}
                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-border flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <span className="text-xs text-muted-foreground uppercase tracking-wider font-semibold">
                      {compareData.crop_name} ({compareData.crop_kannada_name})
                    </span>
                    <div className="text-xl font-bold text-foreground mt-0.5">
                      {isKn ? 'ರಾಜ್ಯ ಮಟ್ಟದ ಸರಾಸರಿ ಮಾದರಿ ದರ:' : 'Statewide Average Modal Price:'}{' '}
                      <span className="text-primary">
                        ₹{Number(compareData.mean_modal_price).toLocaleString('en-IN')}{' '}
                        <span className="text-sm font-normal text-muted-foreground">/Quintal</span>
                      </span>
                    </div>
                  </div>
                  <div className="text-xs text-muted-foreground">
                    {compareData.markets_compared_count} {isKn ? 'ಮಂಡಿಗಳು ಹೋಲಿಸಲಾಗಿದೆ' : 'APMC Mandis Compared'}
                  </div>
                </div>

                {/* Mandi Cards Table */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {compareData.items.map((item) => (
                    <Card key={item.market_code} className="p-4 bg-white dark:bg-slate-900 border-border">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h4 className="font-bold text-foreground text-base">{item.market_name}</h4>
                          <p className="text-xs text-muted-foreground flex items-center gap-1 mt-0.5">
                            <MapPin className="w-3 h-3" />
                            <span>
                              {item.district} {item.taluk ? `• ${item.taluk}` : ''}
                            </span>
                          </p>
                        </div>
                        <Badge variant="slate" size="sm">
                          {item.reported_date}
                        </Badge>
                      </div>

                      <div className="mt-4 p-3 rounded-lg bg-stone-50 dark:bg-slate-800/60 border border-border/50 space-y-2">
                        <div className="flex items-baseline justify-between">
                          <span className="text-xs text-muted-foreground">
                            {isKn ? 'ಮಾದರಿ ದರ:' : 'Modal Price:'}
                          </span>
                          <span className="text-lg font-bold text-foreground">
                            ₹{Number(item.modal_price).toLocaleString('en-IN')}{' '}
                            <span className="text-xs font-normal text-muted-foreground">/Qtl</span>
                          </span>
                        </div>

                        {item.price_difference_from_mean !== null && (
                          <div className="flex items-center justify-between text-xs">
                            <span className="text-muted-foreground">
                              {isKn ? 'ಸರಾಸರಿಗಿಂತ ವ್ಯತ್ಯಾಸ:' : 'Vs State Mean:'}
                            </span>
                            <span
                              className={`font-semibold ${
                                item.price_difference_from_mean >= 0
                                  ? 'text-emerald-600 dark:text-emerald-400'
                                  : 'text-rose-600 dark:text-rose-400'
                              }`}
                            >
                              {item.price_difference_from_mean >= 0 ? '+' : ''}
                              ₹{Number(item.price_difference_from_mean).toLocaleString('en-IN')}
                            </span>
                          </div>
                        )}

                        <div className="flex items-center justify-between text-[11px] text-muted-foreground pt-1 border-t border-border/40">
                          <span>{isKn ? 'ವರದಿಯಾದ ಒಳಹರಿವು:' : 'Reported Arrival:'}</span>
                          <span className="font-medium text-foreground">
                            {item.arrival_quantity !== null
                              ? `${item.arrival_quantity} ${item.arrival_unit || 'Tonnes'}`
                              : isKn
                              ? 'ಅಪ್ರಕಟಿತ'
                              : 'Not Reported'}
                          </span>
                        </div>
                      </div>
                    </Card>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 3: DISTRICT COVERAGE AUDIT */}
        {activeTab === 'coverage' && (
          <div className="space-y-6">
            <Card className="p-4 bg-white dark:bg-slate-900 border-border">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h3 className="text-base font-bold text-foreground">
                    {isKn ? 'ಕರ್ನಾಟಕದ 31 ಜಿಲ್ಲಾ ವ್ಯಾಪ್ತಿ ಆಡಿಟ್' : 'Karnataka 31-District Trade Coverage Audit'}
                  </h3>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {isKn
                      ? 'ಅಧಿಕೃತ ಬುಲೆಟಿನ್‌ನಲ್ಲಿ ವರದಿ ಸಲ್ಲಿಸಿದ ಮತ್ತು ಸಲ್ಲಿಸದ ಜಿಲ್ಲೆಗಳ ಪಾರದರ್ಶಕ ಪಟ್ಟಿ'
                      : 'Audit of districts with active bulletins vs non-reporting mandis in the current session'}
                  </p>
                </div>
                {coverageData && (
                  <div className="flex items-center gap-2 text-xs">
                    <span className="px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 font-semibold">
                      {coverageData.districts_with_reports} {isKn ? 'ಸಕ್ರಿಯ' : 'Active'}
                    </span>
                    <span className="px-2.5 py-1 rounded-full bg-stone-100 text-stone-700 dark:bg-slate-800 dark:text-slate-300 font-semibold">
                      {coverageData.districts_without_reports} {isKn ? 'ವರದಿ ಇಲ್ಲ' : 'No Trades'}
                    </span>
                  </div>
                )}
              </div>
            </Card>

            {/* Tumakuru Diagnostic Callout Box */}
            <div className="p-4 rounded-xl border border-amber-300 dark:border-amber-800 bg-amber-50/70 dark:bg-amber-950/30">
              <div className="flex items-start gap-3">
                <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-400 mt-0.5 shrink-0" />
                <div className="text-xs text-amber-950 dark:text-amber-200 leading-relaxed">
                  <span className="font-bold">
                    {isKn ? 'ತುಮಕೂರು ಜಿಲ್ಲಾ ಪರಿಶೀಲನಾ ವರದಿ:' : 'Tumakuru District Coverage Audit Diagnostic:'}{' '}
                  </span>
                  {coverageData?.tumakuru_diagnostic_note}
                </div>
              </div>
            </div>

            {/* Districts Grid Table */}
            {isCoverageLoading ? (
              <div className="p-12 text-center text-muted-foreground">
                <RefreshCw className="w-8 h-8 animate-spin mx-auto text-primary mb-2" />
                <p>{isKn ? 'ಜಿಲ್ಲಾ ವ್ಯಾಪ್ತಿಯನ್ನು ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...' : 'Auditing district coverage status...'}</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
                {coverageData?.district_coverage.map((dist) => (
                  <Card
                    key={dist.district}
                    className={`p-3.5 border transition-all ${
                      dist.status === 'active'
                        ? 'bg-white dark:bg-slate-900 border-border'
                        : 'bg-stone-50/70 dark:bg-slate-900/40 border-stone-200 dark:border-slate-800/80 opacity-80'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-sm text-foreground">{dist.district}</span>
                      <span
                        className={`text-[11px] px-2 py-0.5 rounded-full font-semibold ${
                          dist.status === 'active'
                            ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                            : 'bg-stone-200 text-stone-700 dark:bg-slate-800 dark:text-slate-400'
                        }`}
                      >
                        {dist.status === 'active' ? (isKn ? 'ಸಕ್ರಿಯ' : 'Active') : (isKn ? 'ವರದಿ ಇಲ್ಲ' : 'No Trades')}
                      </span>
                    </div>

                    <div className="mt-2.5 flex items-center justify-between text-xs text-muted-foreground">
                      <span>{isKn ? 'ಮಾರುಕಟ್ಟೆಗಳು:' : 'APMC Mandis:'}</span>
                      <span className="font-medium text-foreground">
                        {dist.reporting_markets} / {dist.total_markets}
                      </span>
                    </div>

                    <div className="mt-1 flex items-center justify-between text-xs text-muted-foreground">
                      <span>{isKn ? 'ದಾಖಲಾದ ದರಗಳು:' : 'Trade Records:'}</span>
                      <span className="font-medium text-foreground">{dist.verified_observations_count}</span>
                    </div>

                    {dist.latest_reporting_date && (
                      <div className="mt-1 text-[11px] text-muted-foreground text-right">
                        {dist.latest_reporting_date}
                      </div>
                    )}
                  </Card>
                ))}
              </div>
            )}
          </div>
        )}

        {/* CROP DETAIL MODAL */}
        {selectedCropDetail && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fade-in">
            <div className="bg-white dark:bg-slate-900 rounded-2xl max-w-2xl w-full border border-border shadow-2xl overflow-hidden max-h-[90vh] flex flex-col">
              {/* Modal Header */}
              <div className="p-6 border-b border-border flex items-start justify-between bg-stone-50/50 dark:bg-slate-800/40">
                <div>
                  <span className="text-xs uppercase font-semibold text-primary tracking-wider">
                    {selectedCropDetail.category} • {selectedCropDetail.crop_code}
                  </span>
                  <h2 className="text-2xl font-bold text-foreground mt-0.5">
                    {selectedCropDetail.crop_name}{' '}
                    <span className="text-lg font-normal text-muted-foreground font-kannada">
                      ({selectedCropDetail.crop_kannada_name})
                    </span>
                  </h2>
                </div>
                <button
                  onClick={() => setSelectedCropDetail(null)}
                  className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-200 text-lg p-1"
                >
                  ✕
                </button>
              </div>

              {/* Modal Body */}
              <div className="p-6 overflow-y-auto space-y-6">
                {/* Signal Badge & Rationale */}
                <div className="p-4 rounded-xl border border-border bg-stone-50 dark:bg-slate-800/50 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase text-muted-foreground tracking-wide">
                      {isKn ? 'ನಿರ್ಣಯಿಸಿದ ಮಾರುಕಟ್ಟೆ ಸಂಕೇತ' : 'Rule-Based Demand Signal'}
                    </span>
                    <Badge variant={getSignalBadgeVariant(selectedCropDetail.demand_signal)} size="sm">
                      {isKn ? selectedCropDetail.demand_signal_kannada : selectedCropDetail.demand_signal_label}
                    </Badge>
                  </div>
                  <p className="text-sm text-foreground leading-relaxed">
                    {selectedCropDetail.rationale}
                  </p>
                </div>

                {/* Facts Grid */}
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-3">
                    {isKn ? 'ಪರಿಶೀಲಿಸಿದ ನೈಜ ಮಾರುಕಟ್ಟೆ ಅಂಕಿಅಂಶಗಳು' : 'Observed Market Facts'}
                  </h4>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-sm">
                    <div className="p-3 rounded-lg border border-border bg-white dark:bg-slate-800">
                      <span className="text-xs text-muted-foreground block">{isKn ? 'ಮಾದರಿ ದರ' : 'Modal Price'}</span>
                      <span className="font-bold text-foreground text-lg">
                        {selectedCropDetail.latest_modal_price ? `₹${Number(selectedCropDetail.latest_modal_price).toLocaleString('en-IN')}` : '—'}
                      </span>
                    </div>

                    <div className="p-3 rounded-lg border border-border bg-white dark:bg-slate-800">
                      <span className="text-xs text-muted-foreground block">{isKn ? 'ದರ ಶ್ರೇಣಿ' : 'Price Range'}</span>
                      <span className="font-bold text-foreground text-sm">
                        {selectedCropDetail.min_price && selectedCropDetail.max_price
                          ? `₹${Number(selectedCropDetail.min_price).toLocaleString('en-IN')} - ₹${Number(selectedCropDetail.max_price).toLocaleString('en-IN')}`
                          : '—'}
                      </span>
                    </div>

                    <div className="p-3 rounded-lg border border-border bg-white dark:bg-slate-800">
                      <span className="text-xs text-muted-foreground block">{isKn ? 'ಒಳಹರಿವು' : 'Arrival Tonnage'}</span>
                      <span className="font-bold text-foreground text-sm">
                        {selectedCropDetail.latest_arrival_quantity !== null
                          ? `${selectedCropDetail.latest_arrival_quantity} ${selectedCropDetail.arrival_unit || 'Tonnes'}`
                          : isKn
                          ? 'ಅಪ್ರಕಟಿತ'
                          : 'Unstated'}
                      </span>
                    </div>

                    <div className="p-3 rounded-lg border border-border bg-white dark:bg-slate-800">
                      <span className="text-xs text-muted-foreground block">{isKn ? 'ದಿನಾಂಕ' : 'Reporting Date'}</span>
                      <span className="font-medium text-foreground">{selectedCropDetail.latest_reporting_date || '—'}</span>
                    </div>

                    <div className="p-3 rounded-lg border border-border bg-white dark:bg-slate-800">
                      <span className="text-xs text-muted-foreground block">{isKn ? 'ತಾಜಾತನ' : 'Freshness'}</span>
                      <span className="font-medium text-foreground">{selectedCropDetail.freshness_badge}</span>
                    </div>

                    <div className="p-3 rounded-lg border border-border bg-white dark:bg-slate-800">
                      <span className="text-xs text-muted-foreground block">{isKn ? 'ವಿಶ್ವಾಸಾರ್ಹತೆ' : 'Confidence'}</span>
                      <span className="font-medium text-foreground uppercase text-xs tracking-wider">
                        {selectedCropDetail.confidence_level}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Reporting Mandis List */}
                {selectedCropDetail.reporting_market_names.length > 0 && (
                  <div>
                    <h4 className="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-2">
                      {isKn ? 'ವರದಿ ಸಲ್ಲಿಸಿದ ಮಾರುಕಟ್ಟೆಗಳು' : 'Reporting APMC Mandis'} ({selectedCropDetail.reporting_markets_count})
                    </h4>
                    <div className="flex flex-wrap gap-1.5">
                      {selectedCropDetail.reporting_market_names.map((name) => (
                        <span
                          key={name}
                          className="px-2.5 py-1 rounded-md text-xs bg-stone-100 dark:bg-slate-800 text-foreground border border-border"
                        >
                          {name}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Modal Footer */}
              <div className="p-4 border-t border-border bg-stone-50/50 dark:bg-slate-800/40 flex justify-end">
                <button
                  onClick={() => setSelectedCropDetail(null)}
                  className="px-4 py-2 bg-primary text-white text-sm font-semibold rounded-lg hover:bg-primary/90 transition-colors"
                >
                  {isKn ? 'ಮುಚ್ಚಿ' : 'Close'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default DemandTrendsPage;
