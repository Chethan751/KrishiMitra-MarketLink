import React, { useState } from 'react';
import {
  Users,
  Search,
  MapPin,
  Building2,
  Eye,
  Info,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { EmptyState } from '../components/common/EmptyState';
import { StatusNotice } from '../components/common/StatusNotice';
import { BuyerFilterState } from '../types';

export const BuyersPage: React.FC = () => {
  const [filters, setFilters] = useState<BuyerFilterState>({
    searchQuery: '',
    district: 'All Districts',
    businessType: 'All Types',
    verifiedOnly: false,
  });

  const [previewProfileCard, setPreviewProfileCard] = useState(false);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
              Nearby Buyers
            </h1>
            <span className="text-base font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-md border border-emerald-200">
              ಖರೀದಿದಾರರು
            </span>
          </div>
          <p className="text-sm text-gray-600 mt-1">
            Directory of verified wholesalers, food processing units, and FPO aggregators across Karnataka.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setPreviewProfileCard(!previewProfileCard)}
          className="inline-flex items-center space-x-1.5 px-3 py-2 text-xs font-semibold rounded-lg border border-gray-300 bg-white text-gray-700 hover:bg-gray-50 transition-colors shrink-0"
        >
          <Eye className="w-4 h-4 text-gray-500" />
          <span>{previewProfileCard ? 'Hide Profile Template' : 'Preview Profile Layout'}</span>
        </button>
      </div>

      {/* Honest Status Notice */}
      <StatusNotice
        type="placeholder"
        title="Buyer Directory Not Yet Connected (Phase 5)"
      >
        Verified buyer onboarding, trade license validation (GST / APMC Trader License), and contact inquiry
        pipelines are scheduled for Phase 5. In compliance with data integrity policies, no fabricated buyer
        companies or fake phone numbers are displayed.
      </StatusNotice>

      {/* Search & Filter Interface */}
      <Card noPadding>
        <div className="p-4 sm:p-5 space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
            {/* Search Query */}
            <div className="md:col-span-5 relative">
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Commodity or Buyer Category
              </label>
              <div className="relative">
                <Search className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="e.g. Tomato bulk buyer, Maize aggregator..."
                  value={filters.searchQuery}
                  onChange={(e) => setFilters({ ...filters, searchQuery: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden bg-gray-50/50"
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
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden bg-gray-50/50"
                >
                  <option value="All Districts">All Districts (ಎಲ್ಲ ಜಿಲ್ಲೆಗಳು)</option>
                  <option value="Kolar">Kolar</option>
                  <option value="Mandya">Mandya</option>
                  <option value="Bengaluru Urban">Bengaluru Urban</option>
                  <option value="Belagavi">Belagavi</option>
                  <option value="Dharwad">Dharwad</option>
                  <option value="Shivamogga">Shivamogga</option>
                </select>
              </div>
            </div>

            {/* Buyer Type Filter */}
            <div className="md:col-span-3 relative">
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Entity Type
              </label>
              <div className="relative">
                <Building2 className="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <select
                  value={filters.businessType}
                  onChange={(e) => setFilters({ ...filters, businessType: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden bg-gray-50/50"
                >
                  <option value="All Types">All Entities</option>
                  <option value="Wholesale Trader">APMC Wholesale Trader</option>
                  <option value="FPO Aggregator">FPO Aggregator</option>
                  <option value="Food Processor">Food Processor</option>
                  <option value="Institutional Buyer">Institutional Buyer</option>
                </select>
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between pt-2 border-t border-gray-100 text-xs">
            <label className="flex items-center space-x-2 text-gray-700 cursor-pointer">
              <input
                type="checkbox"
                checked={filters.verifiedOnly}
                onChange={(e) => setFilters({ ...filters, verifiedOnly: e.target.checked })}
                className="rounded text-emerald-600 focus:ring-emerald-500"
              />
              <span>Verified buyers only (KYC & Mandi License checked)</span>
            </label>
            <span className="text-gray-400 italic">0 registered buyers in offline state</span>
          </div>
        </div>
      </Card>

      {/* Profile Card Layout Preview (demonstrates layout without fabricated data) */}
      {previewProfileCard ? (
        <div className="space-y-4">
          <div className="p-3 bg-emerald-50/60 border border-emerald-200 rounded-xl flex items-center justify-between text-xs text-emerald-900">
            <div className="flex items-center gap-2 font-medium">
              <Info className="w-4 h-4 text-emerald-700" />
              <span>Buyer Profile Layout Specification — Visualizing Phase 5 Directory Component</span>
            </div>
            <Badge variant="emerald" size="sm">
              Layout Template
            </Badge>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Template Profile 1 */}
            <Card className="border border-dashed border-gray-300">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <h4 className="font-bold text-gray-800 text-sm">[Buyer Organization Name]</h4>
                    <Badge variant="slate" size="sm">
                      Template
                    </Badge>
                  </div>
                  <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-gray-400" /> [District / Taluk Location]
                  </p>
                </div>
                <Badge variant="blue" size="sm">
                  FPO Aggregator
                </Badge>
              </div>

              <div className="mt-4 pt-3 border-t border-gray-100 space-y-2 text-xs">
                <div className="flex justify-between text-gray-600">
                  <span>Interested Produce:</span>
                  <span className="font-medium text-gray-800">Ragi, Maize, Groundnut</span>
                </div>
                <div className="flex justify-between text-gray-600">
                  <span>Minimum Lot:</span>
                  <span className="font-medium text-gray-800">20 Quintals</span>
                </div>
                <div className="flex justify-between text-gray-600">
                  <span>Payment Settlement:</span>
                  <span className="font-medium text-gray-800">Immediate Bank Transfer (NEFT/RTGS)</span>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between">
                <span className="text-[11px] text-gray-400">Direct Inquiries: Active in Phase 5</span>
                <button
                  type="button"
                  disabled
                  className="px-3 py-1.5 rounded-lg bg-gray-100 text-gray-400 text-xs font-semibold cursor-not-allowed"
                >
                  Contact Buyer
                </button>
              </div>
            </Card>

            {/* Template Profile 2 */}
            <Card className="border border-dashed border-gray-300">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <h4 className="font-bold text-gray-800 text-sm">[Processing Mill / Trader Name]</h4>
                    <Badge variant="slate" size="sm">
                      Template
                    </Badge>
                  </div>
                  <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-gray-400" /> [APMC Yard Location]
                  </p>
                </div>
                <Badge variant="purple" size="sm">
                  Food Processor
                </Badge>
              </div>

              <div className="mt-4 pt-3 border-t border-gray-100 space-y-2 text-xs">
                <div className="flex justify-between text-gray-600">
                  <span>Interested Produce:</span>
                  <span className="font-medium text-gray-800">Tomato, Chili, Onion</span>
                </div>
                <div className="flex justify-between text-gray-600">
                  <span>Minimum Lot:</span>
                  <span className="font-medium text-gray-800">50 Quintals</span>
                </div>
                <div className="flex justify-between text-gray-600">
                  <span>Payment Settlement:</span>
                  <span className="font-medium text-gray-800">Same-Day Mandi Clearing</span>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-gray-100 flex items-center justify-between">
                <span className="text-[11px] text-gray-400">Direct Inquiries: Active in Phase 5</span>
                <button
                  type="button"
                  disabled
                  className="px-3 py-1.5 rounded-lg bg-gray-100 text-gray-400 text-xs font-semibold cursor-not-allowed"
                >
                  Contact Buyer
                </button>
              </div>
            </Card>
          </div>
        </div>
      ) : (
        /* Honest Empty State */
        <EmptyState
          icon={<Users className="w-8 h-8 text-emerald-700" />}
          title="No Buyers Registered Yet"
          description="Verified buyers, bulk purchasers, and FPOs across Karnataka will be onboarded in Phase 5. Farmers will be able to discover nearby buyers and initiate direct sales inquiries."
          phaseInfo="Phase 5: Buyer Directory & Verification"
          secondaryNote="We display zero fake buyers or fabricated phone numbers."
        />
      )}
    </div>
  );
};
