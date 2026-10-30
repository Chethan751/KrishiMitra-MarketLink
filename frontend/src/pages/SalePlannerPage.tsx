import React, { useState } from 'react';
import {
  CalendarCheck,
  Plus,
  Scale,
  Calendar,
  MapPin,
  Trash2,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { StatusNotice } from '../components/common/StatusNotice';
import { SalePlanItem } from '../types';
import { formatQuantity, formatDate } from '../utils/formatters';

export const SalePlannerPage: React.FC = () => {
  // UI-only in-memory state
  const [plans, setPlans] = useState<SalePlanItem[]>([
    {
      id: 'demo-1',
      cropName: 'Tomato (ಟೊಮೆಟೊ)',
      quantityQuintals: 40,
      expectedHarvestDate: '2026-11-15',
      plannedSaleDate: '2026-11-17',
      targetMarket: 'Kolar APMC',
      expectedMinPrice: 2200,
      status: 'Planned',
      notes: 'First harvest lot, grade A quality',
    },
  ]);

  const [formData, setFormData] = useState({
    cropName: 'Ragi (ರಾಗಿ)',
    quantityQuintals: 30,
    expectedHarvestDate: '',
    plannedSaleDate: '',
    targetMarket: 'Bengaluru APMC',
    expectedMinPrice: 2800,
    notes: '',
  });

  const handleAddPlan = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.cropName || !formData.quantityQuintals) return;

    const newPlan: SalePlanItem = {
      id: `plan-${Date.now()}`,
      cropName: formData.cropName,
      quantityQuintals: Number(formData.quantityQuintals),
      expectedHarvestDate: formData.expectedHarvestDate || new Date().toISOString().split('T')[0],
      plannedSaleDate: formData.plannedSaleDate || new Date().toISOString().split('T')[0],
      targetMarket: formData.targetMarket,
      expectedMinPrice: Number(formData.expectedMinPrice) || 0,
      status: 'Planned',
      notes: formData.notes,
    };

    setPlans([newPlan, ...plans]);
    setFormData({
      cropName: 'Ragi (ರಾಗಿ)',
      quantityQuintals: 20,
      expectedHarvestDate: '',
      plannedSaleDate: '',
      targetMarket: 'Bengaluru APMC',
      expectedMinPrice: 2500,
      notes: '',
    });
  };

  const handleDeletePlan = (id: string) => {
    setPlans(plans.filter((p) => p.id !== id));
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Page Header */}
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
            Sale Planner
          </h1>
          <span className="text-base font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-md border border-emerald-200">
            ಮಾರಾಟ ಯೋಜನೆ
          </span>
        </div>
        <p className="text-sm text-gray-600 mt-1">
          Organize upcoming crop harvest consignments, target selling dates, and destination APMC yards.
        </p>
      </div>

      {/* Honest Status Notice */}
      <StatusNotice
        type="placeholder"
        title="UI Preview Mode (No Database Persistence Yet)"
      >
        Sale plans created on this screen are held temporarily in local component memory for UI demonstration.
        Full database persistence with PostgreSQL and consignment tracking will be implemented in Phase 5.
      </StatusNotice>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Form Column */}
        <div className="lg:col-span-5">
          <Card
            title="Create Sale Plan"
            subtitle="Plan harvest dates and preferred mandi"
          >
            <form onSubmit={handleAddPlan} className="space-y-4">
              {/* Crop selection */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Crop / Commodity (ಬೆಳೆ)
                </label>
                <select
                  value={formData.cropName}
                  onChange={(e) => setFormData({ ...formData, cropName: e.target.value })}
                  className="w-full px-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden bg-white"
                  required
                >
                  <option value="Ragi (ರಾಗಿ)">Ragi (ರಾಗಿ)</option>
                  <option value="Maize (ಮೆಕ್ಕೆಜೋಳ)">Maize (ಮೆಕ್ಕೆಜೋಳ)</option>
                  <option value="Tomato (ಟೊಮೆಟೊ)">Tomato (ಟೊಮೆಟೊ)</option>
                  <option value="Onion (ಈರುಳ್ಳಿ)">Onion (ಈರುಳ್ಳಿ)</option>
                  <option value="Groundnut (ಕಡಲೆಕಾಯಿ)">Groundnut (ಕಡಲೆಕಾಯಿ)</option>
                  <option value="Bengal Gram (ಕಡಲೆ)">Bengal Gram (ಕಡಲೆ)</option>
                </select>
              </div>

              {/* Quantity */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Produce Quantity (ಪ್ರಮಾಣ)
                </label>
                <div className="relative">
                  <Scale className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="number"
                    min="1"
                    placeholder="Quantity in Quintals"
                    value={formData.quantityQuintals}
                    onChange={(e) => setFormData({ ...formData, quantityQuintals: Number(e.target.value) })}
                    className="w-full pl-9 pr-16 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                    required
                  />
                  <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-gray-500 font-medium">
                    Quintals
                  </span>
                </div>
              </div>

              {/* Dates */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">
                    Expected Harvest Date
                  </label>
                  <div className="relative">
                    <Calendar className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="date"
                      value={formData.expectedHarvestDate}
                      onChange={(e) => setFormData({ ...formData, expectedHarvestDate: e.target.value })}
                      className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                      required
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">
                    Planned Selling Date
                  </label>
                  <div className="relative">
                    <Calendar className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="date"
                      value={formData.plannedSaleDate}
                      onChange={(e) => setFormData({ ...formData, plannedSaleDate: e.target.value })}
                      className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                      required
                    />
                  </div>
                </div>
              </div>

              {/* Preferred Market */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Preferred Mandi / Market
                </label>
                <div className="relative">
                  <MapPin className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <select
                    value={formData.targetMarket}
                    onChange={(e) => setFormData({ ...formData, targetMarket: e.target.value })}
                    className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden bg-white"
                  >
                    <option value="Bengaluru APMC">Bengaluru (Yeshwanthpur APMC)</option>
                    <option value="Kolar APMC">Kolar APMC</option>
                    <option value="Mandya APMC">Mandya APMC</option>
                    <option value="Hubballi APMC">Hubballi APMC</option>
                    <option value="Mysuru APMC">Mysuru (Bandipalya APMC)</option>
                    <option value="Davanagere APMC">Davanagere APMC</option>
                  </select>
                </div>
              </div>

              {/* Notes */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Consignment Notes (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. Needs truck with tarpaulin, 50kg bags"
                  value={formData.notes}
                  onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                  className="w-full px-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                />
              </div>

              <button
                type="submit"
                className="w-full py-2.5 px-4 bg-emerald-800 hover:bg-emerald-900 text-white font-semibold text-xs sm:text-sm rounded-xl transition-colors shadow-xs flex items-center justify-center gap-2"
              >
                <Plus className="w-4 h-4" />
                <span>Save Draft Plan (UI State)</span>
              </button>
            </form>
          </Card>
        </div>

        {/* Consignments List Column */}
        <div className="lg:col-span-7 space-y-4">
          <Card
            title="Scheduled Produce Lots"
            subtitle={`${plans.length} active draft plan(s) in local session`}
          >
            {plans.length === 0 ? (
              <div className="p-8 text-center text-gray-500 bg-gray-50 rounded-xl border border-dashed border-gray-200">
                <CalendarCheck className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                <p className="text-xs">No sale plans created yet. Use the form on the left to add one.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {plans.map((plan) => (
                  <div
                    key={plan.id}
                    className="p-4 rounded-xl border border-gray-200 bg-white hover:border-emerald-500 transition-colors shadow-2xs"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="font-bold text-gray-900 text-sm sm:text-base">
                            {plan.cropName}
                          </h4>
                          <Badge variant="emerald" size="sm" dot>
                            {plan.status}
                          </Badge>
                        </div>
                        <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                          <MapPin className="w-3.5 h-3.5 text-gray-400" /> Target: {plan.targetMarket}
                        </p>
                      </div>

                      <button
                        type="button"
                        onClick={() => handleDeletePlan(plan.id)}
                        className="p-1.5 text-gray-400 hover:text-rose-600 rounded-lg transition-colors"
                        title="Remove plan"
                        aria-label="Delete plan"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mt-3 pt-3 border-t border-gray-100 text-xs">
                      <div>
                        <span className="text-gray-500 block">Lot Quantity</span>
                        <span className="font-semibold text-gray-800">
                          {formatQuantity(plan.quantityQuintals)}
                        </span>
                      </div>
                      <div>
                        <span className="text-gray-500 block">Harvest Date</span>
                        <span className="font-medium text-gray-800">
                          {formatDate(plan.expectedHarvestDate)}
                        </span>
                      </div>
                      <div>
                        <span className="text-gray-500 block">Planned Sale</span>
                        <span className="font-medium text-emerald-800">
                          {formatDate(plan.plannedSaleDate)}
                        </span>
                      </div>
                    </div>

                    {plan.notes && (
                      <p className="mt-2 text-[11px] text-gray-500 italic bg-gray-50 p-2 rounded-md">
                        Note: {plan.notes}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};
