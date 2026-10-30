import React, { useState } from 'react';
import {
  TrendingUp,
  Eye,
  Clock,
  ArrowUpRight,
  ArrowDownRight,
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
import { TrendTimeRange } from '../types';

// Template structure data clearly marked as UI layout demonstration
const DEMO_TEMPLATE_TREND = [
  { date: '1 Oct', modalPrice: 2200, minPrice: 2000, maxPrice: 2400 },
  { date: '5 Oct', modalPrice: 2350, minPrice: 2100, maxPrice: 2500 },
  { date: '10 Oct', modalPrice: 2150, minPrice: 1950, maxPrice: 2300 },
  { date: '15 Oct', modalPrice: 2400, minPrice: 2200, maxPrice: 2600 },
  { date: '20 Oct', modalPrice: 2600, minPrice: 2350, maxPrice: 2800 },
  { date: '25 Oct', modalPrice: 2550, minPrice: 2300, maxPrice: 2750 },
  { date: '30 Oct', modalPrice: 2700, minPrice: 2450, maxPrice: 2900 },
];

export const PriceTrendsPage: React.FC = () => {
  const [selectedCrop, setSelectedCrop] = useState('Ragi (ರಾಗಿ)');
  const [selectedMarket, setSelectedMarket] = useState('Bengaluru APMC');
  const [timeRange, setTimeRange] = useState<TrendTimeRange>('1m');
  const [showChartLayoutPreview, setShowChartLayoutPreview] = useState(false);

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
            Historical mandi rates and seasonal trend curves powered by Recharts.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowChartLayoutPreview(!showChartLayoutPreview)}
          className="inline-flex items-center space-x-1.5 px-3 py-2 text-xs font-semibold rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 transition-colors shrink-0"
        >
          <Eye className="w-4 h-4 text-gray-500" />
          <span>{showChartLayoutPreview ? 'Show Empty State' : 'Preview Recharts Layout'}</span>
        </button>
      </div>

      {/* Honest Status Notice */}
      <StatusNotice
        type="placeholder"
        title="Historical Price Series Pending Ingestion (Phase 4)"
      >
        Historical APMC price records for Karnataka crops will be ingested in Phase 4.
        The chart container below showcases the Recharts integration and date-range controls without
        misleading the user with unverified pricing statistics.
      </StatusNotice>

      {/* Controls Bar: Crop, Market & Date Range */}
      <Card noPadding>
        <div className="p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-3">
            <div>
              <label className="block text-[11px] font-bold uppercase text-gray-500 mb-1">
                Commodity (ಬೆಳೆ)
              </label>
              <select
                value={selectedCrop}
                onChange={(e) => setSelectedCrop(e.target.value)}
                className="px-3 py-1.5 text-xs sm:text-sm border border-gray-300 rounded-lg bg-gray-50/60 focus:ring-2 focus:ring-emerald-500 outline-hidden font-medium"
              >
                <option value="Ragi (ರಾಗಿ)">Ragi (ರಾಗಿ)</option>
                <option value="Maize (ಮೆಕ್ಕೆಜೋಳ)">Maize (ಮೆಕ್ಕೆಜೋಳ)</option>
                <option value="Tomato (ಟೊಮೆಟೊ)">Tomato (ಟೊಮೆಟೊ)</option>
                <option value="Onion (ಈರುಳ್ಳಿ)">Onion (ಈರುಳ್ಳಿ)</option>
                <option value="Groundnut (ಕಡಲೆಕಾಯಿ)">Groundnut (ಕಡಲೆಕಾಯಿ)</option>
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-bold uppercase text-gray-500 mb-1">
                APMC Mandi (ಮಾರುಕಟ್ಟೆ)
              </label>
              <select
                value={selectedMarket}
                onChange={(e) => setSelectedMarket(e.target.value)}
                className="px-3 py-1.5 text-xs sm:text-sm border border-gray-300 rounded-lg bg-gray-50/60 focus:ring-2 focus:ring-emerald-500 outline-hidden font-medium"
              >
                <option value="Bengaluru APMC">Bengaluru (Yeshwanthpur APMC)</option>
                <option value="Kolar APMC">Kolar APMC</option>
                <option value="Hubballi APMC">Hubballi APMC</option>
                <option value="Mysuru APMC">Mysuru (Bandipalya APMC)</option>
                <option value="Belagavi APMC">Belagavi APMC</option>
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
                  className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                    timeRange === range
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

      {/* Recharts Chart Layout */}
      {showChartLayoutPreview ? (
        <Card
          title={
            <div className="flex items-center gap-2">
              <span>{selectedCrop} — Price Trajectory</span>
              <Badge variant="amber" size="sm">
                Visual Template Preview
              </Badge>
            </div>
          }
          subtitle={`Market: ${selectedMarket} • Unit: ₹ per Quintal`}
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
                  fill="url(#priceGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between text-xs text-gray-500">
            <span>Chart template powered by Recharts 2.x responsive vector rendering</span>
            <span className="text-amber-800 font-medium">Synthetic values used only for visual layout check</span>
          </div>
        </Card>
      ) : (
        /* Honest Empty State */
        <EmptyState
          icon={<TrendingUp className="w-8 h-8 text-emerald-700" />}
          title="Historical Trend Data Unavailable"
          description="Interactive Recharts graphs will visualize real historical price patterns, weekly modal averages, and seasonal shifts once data series ingestion is set up in Phase 4."
          phaseInfo="Phase 4: Frontend Data Visualization"
          secondaryNote="Click 'Preview Recharts Layout' above to verify the chart component rendering."
        />
      )}

      {/* Summary KPI Placeholders */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Card>
          <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
            30-Day Peak Modal
          </div>
          <div className="text-xl font-bold text-gray-900 mt-2">—</div>
          <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
            <ArrowUpRight className="w-3.5 h-3.5 text-gray-400" /> Awaiting Phase 4 Ingestion
          </p>
        </Card>

        <Card>
          <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
            30-Day Floor Modal
          </div>
          <div className="text-xl font-bold text-gray-900 mt-2">—</div>
          <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
            <ArrowDownRight className="w-3.5 h-3.5 text-gray-400" /> Awaiting Phase 4 Ingestion
          </p>
        </Card>

        <Card>
          <div className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
            Volatility Index
          </div>
          <div className="text-xl font-bold text-gray-900 mt-2">—</div>
          <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
            <Clock className="w-3.5 h-3.5 text-gray-400" /> Statistical model pending
          </p>
        </Card>
      </div>
    </div>
  );
};
