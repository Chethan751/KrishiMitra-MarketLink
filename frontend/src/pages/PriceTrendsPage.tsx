import React, { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  TrendingUp,
  Eye,
  ArrowUpRight,
  ArrowDownRight,
  RefreshCw,
  BarChart2,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { EmptyState } from '../components/common/EmptyState';
import { StatusNotice } from '../components/common/StatusNotice';
import { cropService, marketService, priceService } from '../services';
import { TrendTimeRange } from '../types';

// Template preview data clearly marked for UI layout testing
const DEMO_TEMPLATE_TREND = [
  { date: '1 Oct', modalPrice: 2200, minPrice: 2000, maxPrice: 2400 },
  { date: '5 Oct', modalPrice: 2350, minPrice: 2100, maxPrice: 2500 },
  { date: '10 Oct', modalPrice: 2150, minPrice: 1950, maxPrice: 2300 },
  { date: '15 Oct', modalPrice: 2400, minPrice: 2200, maxPrice: 2600 },
  { date: '20 Oct', modalPrice: 2600, minPrice: 2350, maxPrice: 2800 },
  { date: '25 Oct', modalPrice: 2550, minPrice: 2300, maxPrice: 2750 },
  { date: '30 Oct', modalPrice: 2700, minPrice: 2450, maxPrice: 2900 },
];

function formatLocalDate(d: Date): string {
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export const PriceTrendsPage: React.FC = () => {
  const [selectedCropCode, setSelectedCropCode] = useState<string>('ragi');
  const [selectedMarketCode, setSelectedMarketCode] = useState<string>('yeshwanthpur-apmc');
  const [timeRange, setTimeRange] = useState<TrendTimeRange>('1m');
  const [showChartLayoutPreview, setShowChartLayoutPreview] = useState(false);

  // 1. Fetch available crops from Crop Master
  const { data: cropsData, isLoading: isCropsLoading } = useQuery({
    queryKey: ['crops-master-list'],
    queryFn: () => cropService.getCrops({ page_size: 100 }),
    staleTime: 10 * 60 * 1000,
  });

  // 2. Fetch available APMC markets from Market Master
  const { data: marketsData, isLoading: isMarketsLoading } = useQuery({
    queryKey: ['markets-master-list'],
    queryFn: () => marketService.getMarkets({ page_size: 100 }),
    staleTime: 10 * 60 * 1000,
  });

  // Compute date range based on selected time range
  const { dateFrom, dateTo } = useMemo(() => {
    const today = new Date();
    const to = formatLocalDate(today);
    const fromDate = new Date();

    switch (timeRange) {
      case '7d':
        fromDate.setDate(today.getDate() - 7);
        break;
      case '1m':
        fromDate.setMonth(today.getMonth() - 1);
        break;
      case '3m':
        fromDate.setMonth(today.getMonth() - 3);
        break;
      case '6m':
        fromDate.setMonth(today.getMonth() - 6);
        break;
      case '1y':
        fromDate.setFullYear(today.getFullYear() - 1);
        break;
      default:
        fromDate.setMonth(today.getMonth() - 1);
    }

    return {
      dateFrom: formatLocalDate(fromDate),
      dateTo: to,
    };
  }, [timeRange]);

  // 3. Query historical price observations for selected pair
  const {
    data: historyData,
    isLoading: isHistoryLoading,
    refetch: refetchHistory,
    isFetching,
  } = useQuery({
    queryKey: ['price-history', selectedCropCode, selectedMarketCode, dateFrom, dateTo],
    queryFn: () =>
      priceService.getPriceHistory({
        crop_code: selectedCropCode,
        market_code: selectedMarketCode,
        date_from: dateFrom,
        date_to: dateTo,
        include_superseded: false,
      }),
    enabled: Boolean(selectedCropCode && selectedMarketCode),
    retry: 1,
  });

  const crops = cropsData?.items || [];
  const markets = marketsData?.items || [];

  const selectedCrop = crops.find((c) => c.code === selectedCropCode);
  const selectedMarket = markets.find((m) => m.code === selectedMarketCode);

  const cropDisplayName = selectedCrop
    ? `${selectedCrop.name} (${selectedCrop.kannada_name})`
    : selectedCropCode;
  const marketDisplayName = selectedMarket
    ? `${selectedMarket.name} (${selectedMarket.district})`
    : selectedMarketCode;

  const chartData = useMemo(() => {
    if (!historyData || !historyData.items || historyData.items.length === 0) {
      return [];
    }
    return historyData.items.map((item) => ({
      date: item.reported_date,
      modalPrice: Number(item.modal_price),
      minPrice: item.min_price ? Number(item.min_price) : undefined,
      maxPrice: item.max_price ? Number(item.max_price) : undefined,
      volume: item.arrival_volume ? Number(item.arrival_volume) : undefined,
    }));
  }, [historyData]);

  const hasRealHistory = chartData.length > 0;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
              Price Trends & Analytics
            </h1>
            <span className="text-base font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-md border border-emerald-200">
              ಬೆಲೆ ಪ್ರವೃತ್ತಿಗಳು
            </span>
          </div>
          <p className="text-sm text-gray-600 mt-1">
            Historical APMC mandi trade session analytics and trendlines powered by Recharts.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => refetchHistory()}
            disabled={isFetching}
            className="inline-flex items-center space-x-1.5 px-3 py-2 text-xs font-semibold rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 text-gray-500 ${isFetching ? 'animate-spin text-emerald-600' : ''}`} />
            <span>Refresh</span>
          </button>
          <button
            type="button"
            onClick={() => setShowChartLayoutPreview(!showChartLayoutPreview)}
            className="inline-flex items-center space-x-1.5 px-3 py-2 text-xs font-semibold rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 transition-colors shrink-0"
          >
            <Eye className="w-4 h-4 text-gray-500" />
            <span>{showChartLayoutPreview ? 'Show Active State' : 'Preview Recharts Layout'}</span>
          </button>
        </div>
      </div>

      {/* Honest Status Notice */}
      <StatusNotice
        type="placeholder"
        title="Historical Price Series Connection Active"
      >
        Crop and Market dropdowns are populated directly from the Karnataka Master API (36 crops, 43 APMCs).
        Historical observations are queried from the database. When no verified trade sessions have been recorded
        for the chosen date range, we report this honestly without fabricating mock curves.
      </StatusNotice>

      {/* Controls Bar: Crop, Market & Date Range */}
      <Card noPadding>
        <div className="p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-3">
            {/* Commodity Selector */}
            <div>
              <label className="block text-[11px] font-bold uppercase text-gray-500 mb-1">
                Commodity (ಬೆಳೆ)
              </label>
              <select
                value={selectedCropCode}
                onChange={(e) => setSelectedCropCode(e.target.value)}
                disabled={isCropsLoading}
                className="px-3 py-1.5 text-xs sm:text-sm border border-gray-300 rounded-lg bg-gray-50/60 focus:ring-2 focus:ring-emerald-500 outline-hidden font-medium min-w-[200px]"
              >
                {crops.length > 0 ? (
                  crops.map((c) => (
                    <option key={c.code} value={c.code}>
                      {c.name} ({c.kannada_name})
                    </option>
                  ))
                ) : (
                  <option value="ragi">Ragi (ರಾಗಿ)</option>
                )}
              </select>
            </div>

            {/* APMC Mandi Selector */}
            <div>
              <label className="block text-[11px] font-bold uppercase text-gray-500 mb-1">
                APMC Mandi (ಮಾರುಕಟ್ಟೆ)
              </label>
              <select
                value={selectedMarketCode}
                onChange={(e) => setSelectedMarketCode(e.target.value)}
                disabled={isMarketsLoading}
                className="px-3 py-1.5 text-xs sm:text-sm border border-gray-300 rounded-lg bg-gray-50/60 focus:ring-2 focus:ring-emerald-500 outline-hidden font-medium min-w-[240px]"
              >
                {markets.length > 0 ? (
                  markets.map((m) => (
                    <option key={m.code} value={m.code}>
                      {m.name} ({m.district})
                    </option>
                  ))
                ) : (
                  <option value="yeshwanthpur-apmc">Yeshwanthpur APMC (Bengaluru Urban)</option>
                )}
              </select>
            </div>
          </div>

          {/* Date Range Buttons */}
          <div>
            <label className="block text-[11px] font-bold uppercase text-gray-500 mb-1">
              Time Horizon (ಅವಧಿ)
            </label>
            <div className="inline-flex rounded-lg border border-gray-200 bg-gray-50 p-0.5">
              {(['7d', '1m', '3m', '6m', '1y'] as TrendTimeRange[]).map((range) => (
                <button
                  key={range}
                  type="button"
                  onClick={() => setTimeRange(range)}
                  className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${timeRange === range
                    ? 'bg-emerald-800 text-white shadow-xs'
                    : 'text-gray-600 hover:text-gray-900'
                    }`}
                >
                  {range.toUpperCase()}
                </button>
              ))}
            </div>
          </div>
        </div>
      </Card>

      {/* Chart Section */}
      {showChartLayoutPreview ? (
        /* Visual Recharts Layout Preview */
        <Card
          title={
            <div className="flex items-center gap-2">
              <span>{cropDisplayName} — Price Trajectory</span>
              <Badge variant="amber" size="sm">
                Visual Template Preview
              </Badge>
            </div>
          }
          subtitle={`Market: ${marketDisplayName} • Unit: ₹ per Quintal`}
        >
          <div className="mb-4 flex items-center justify-between text-xs text-gray-500">
            <span>Historical modal rate trendline</span>
            <span className="flex items-center gap-1 text-emerald-700 font-semibold">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-600 inline-block" /> Modal Rate (₹/Qtl)
            </span>
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={DEMO_TEMPLATE_TREND} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="demoGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} stroke="#94a3b8" />
                <YAxis
                  tick={{ fontSize: 12 }}
                  stroke="#94a3b8"
                  domain={['dataMin - 200', 'dataMax + 200']}
                  tickFormatter={(val) => `₹${val}`}
                />
                <Tooltip
                  formatter={(value) => [`₹${value}`, 'Modal Rate']}
                  labelFormatter={(label) => `Date: ${label}`}
                  contentStyle={{
                    backgroundColor: '#064e3b',
                    borderRadius: '8px',
                    color: '#fff',
                    border: 'none',
                    fontSize: '12px',
                  }}
                  itemStyle={{ color: '#6ee7b7' }}
                />
                <Area
                  type="monotone"
                  dataKey="modalPrice"
                  stroke="#059669"
                  strokeWidth={2.5}
                  fillOpacity={1}
                  fill="url(#demoGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
            <span>Chart template powered by Recharts 2.x responsive vector rendering</span>
            <span className="text-amber-800 font-medium">Synthetic values used only for visual layout check</span>
          </div>
        </Card>
      ) : isHistoryLoading ? (
        <div className="p-12 text-center bg-white rounded-xl border border-gray-200">
          <RefreshCw className="w-8 h-8 text-emerald-600 animate-spin mx-auto mb-3" />
          <p className="text-sm font-semibold text-gray-700">Loading historical price series...</p>
        </div>
      ) : hasRealHistory ? (
        /* Real Historical Recharts Chart */
        <Card
          title={
            <div className="flex items-center gap-2">
              <span>{cropDisplayName} — Historical Price Trajectory</span>
              <Badge variant="emerald" size="sm">
                Verified Series
              </Badge>
            </div>
          }
          subtitle={`Market: ${marketDisplayName} • Range: ${dateFrom} to ${dateTo} • Unit: ₹ per Quintal`}
        >
          <div className="mb-4 flex items-center justify-between text-xs text-gray-500">
            <span>Daily modal price observations</span>
            <span className="flex items-center gap-1 text-emerald-700 font-semibold">
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-600 inline-block" /> Modal Price (₹/Qtl)
            </span>
          </div>

          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="priceGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#10b981" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#f1f5f9" />
                <XAxis dataKey="date" tick={{ fontSize: 12 }} stroke="#94a3b8" />
                <YAxis
                  tick={{ fontSize: 12 }}
                  stroke="#94a3b8"
                  domain={['dataMin - 100', 'dataMax + 100']}
                  tickFormatter={(val) => `₹${val}`}
                />
                <Tooltip
                  formatter={(value) => [`₹${Number(value).toLocaleString('en-IN')}`, 'Modal Rate']}
                  labelFormatter={(label) => `Trade Date: ${label}`}
                  contentStyle={{
                    backgroundColor: '#064e3b',
                    borderRadius: '8px',
                    color: '#fff',
                    border: 'none',
                    fontSize: '12px',
                  }}
                  itemStyle={{ color: '#6ee7b7' }}
                />
                <Area
                  type="monotone"
                  dataKey="modalPrice"
                  stroke="#059669"
                  strokeWidth={2.5}
                  fillOpacity={1}
                  fill="url(#priceGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
            <span>Source: AGMARKNET verified trade observations</span>
            <span className="text-emerald-700 font-medium">
              {historyData?.total_observations} trade observations recorded
            </span>
          </div>
        </Card>
      ) : (
        /* Honest Empty State when pair has 0 recorded historical observations */
        <EmptyState
          icon={<TrendingUp className="w-8 h-8 text-emerald-700" />}
          title={`No Historical Price Data for ${cropDisplayName}`}
          description={`No verified market price sessions were found for ${cropDisplayName} at ${marketDisplayName} between ${dateFrom} and ${dateTo}. Historical price series will appear once official verified daily market trade bulletins are recorded.`}
          phaseInfo="Phase 6 Ingestion & API Foundation Live"
          secondaryNote="Click 'Preview Recharts Layout' above to verify the vector chart rendering component."
        />
      )}

      {/* Summary KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Card>
          <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
            Peak Modal Price
          </div>
          <div className="text-xl font-bold text-gray-900 mt-2">
            {historyData?.max_recorded_modal
              ? `₹${Number(historyData.max_recorded_modal).toLocaleString('en-IN')}`
              : '—'}
          </div>
          <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
            <ArrowUpRight className="w-3.5 h-3.5 text-gray-400" />
            {historyData?.max_recorded_modal ? 'Highest recorded modal rate' : 'No recorded sessions in period'}
          </p>
        </Card>

        <Card>
          <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
            Floor Modal Price
          </div>
          <div className="text-xl font-bold text-gray-900 mt-2">
            {historyData?.min_recorded_modal
              ? `₹${Number(historyData.min_recorded_modal).toLocaleString('en-IN')}`
              : '—'}
          </div>
          <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
            <ArrowDownRight className="w-3.5 h-3.5 text-gray-400" />
            {historyData?.min_recorded_modal ? 'Lowest recorded modal rate' : 'No recorded sessions in period'}
          </p>
        </Card>

        <Card>
          <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
            Average Modal Price
          </div>
          <div className="text-xl font-bold text-gray-900 mt-2">
            {historyData?.avg_recorded_modal
              ? `₹${Number(historyData.avg_recorded_modal).toLocaleString('en-IN')}`
              : '—'}
          </div>
          <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
            <BarChart2 className="w-3.5 h-3.5 text-gray-400" />
            {historyData?.avg_recorded_modal ? 'Mean modal trade price' : 'No recorded sessions in period'}
          </p>
        </Card>
      </div>
    </div>
  );
};
