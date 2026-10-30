import React, { useState } from 'react';
import {
  Bell,
  Plus,
  MessageSquare,
  IndianRupee,
  MapPin,
  Trash2,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { StatusNotice } from '../components/common/StatusNotice';
import { PriceAlertItem, AlertCondition, AlertFrequency } from '../types';

export const AlertsPage: React.FC = () => {
  const [alerts, setAlerts] = useState<PriceAlertItem[]>([
    {
      id: 'alert-1',
      commodity: 'Tomato (ಟೊಮೆಟೊ)',
      targetMarket: 'Kolar APMC',
      triggerPrice: 2500,
      condition: 'above',
      frequency: 'instant',
      smsEnabled: true,
      phoneNumber: '+91 98765 43210',
      createdAt: '2026-10-25',
      isActive: true,
    },
  ]);

  const [formData, setFormData] = useState({
    commodity: 'Ragi (ರಾಗಿ)',
    targetMarket: 'Bengaluru APMC',
    triggerPrice: 2800,
    condition: 'above' as AlertCondition,
    frequency: 'daily_summary' as AlertFrequency,
    smsEnabled: true,
    phoneNumber: '',
    dltConsent: false,
  });

  const handleCreateAlert = (e: React.FormEvent) => {
    e.preventDefault();
    const newAlert: PriceAlertItem = {
      id: `alert-${Date.now()}`,
      commodity: formData.commodity,
      targetMarket: formData.targetMarket,
      triggerPrice: Number(formData.triggerPrice),
      condition: formData.condition,
      frequency: formData.frequency,
      smsEnabled: formData.smsEnabled,
      phoneNumber: formData.phoneNumber,
      createdAt: new Date().toISOString().split('T')[0],
      isActive: true,
    };
    setAlerts([newAlert, ...alerts]);
    setFormData({
      ...formData,
      triggerPrice: 2000,
      dltConsent: false,
    });
  };

  const handleDeleteAlert = (id: string) => {
    setAlerts(alerts.filter((a) => a.id !== id));
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Page Header */}
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
            Price Alerts & SMS Settings
          </h1>
          <span className="text-base font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-md border border-emerald-200">
            ದರ ಎಚ್ಚರಿಕೆಗಳು
          </span>
        </div>
        <p className="text-sm text-gray-600 mt-1">
          Stay notified when mandi prices cross your chosen threshold via dashboard and MSG91 SMS.
        </p>
      </div>

      {/* Honest Status Notice */}
      <StatusNotice
        type="placeholder"
        title="SMS Gateway Inactive (Scheduled for Phase 6)"
      >
        MSG91 integration with TRAI/DLT-approved Kannada and English templates and verified delivery logs
        will be connected in Phase 6. In Phase 2, alerts configured below are simulated UI placeholders.
        No actual SMS messages are dispatched.
      </StatusNotice>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Form Column */}
        <div className="lg:col-span-5 space-y-4">
          <Card
            title="Configure Price Alert"
            subtitle="Set your crop, target mandi and trigger price"
          >
            <form onSubmit={handleCreateAlert} className="space-y-4">
              {/* Crop selection */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Crop / Commodity (ಬೆಳೆ)
                </label>
                <select
                  value={formData.commodity}
                  onChange={(e) => setFormData({ ...formData, commodity: e.target.value })}
                  className="w-full px-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden bg-white"
                >
                  <option value="Ragi (ರಾಗಿ)">Ragi (ರಾಗಿ)</option>
                  <option value="Maize (ಮೆಕ್ಕೆಜೋಳ)">Maize (ಮೆಕ್ಕೆಜೋಳ)</option>
                  <option value="Tomato (ಟೊಮೆಟೊ)">Tomato (ಟೊಮೆಟೊ)</option>
                  <option value="Onion (ಈರುಳ್ಳಿ)">Onion (ಈರುಳ್ಳಿ)</option>
                  <option value="Bengal Gram (ಕಡಲೆ)">Bengal Gram (ಕಡಲೆ)</option>
                </select>
              </div>

              {/* Target Market */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Target APMC Mandi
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
                  </select>
                </div>
              </div>

              {/* Condition & Trigger Price */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">
                    Condition
                  </label>
                  <select
                    value={formData.condition}
                    onChange={(e) =>
                      setFormData({ ...formData, condition: e.target.value as AlertCondition })
                    }
                    className="w-full px-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden bg-white"
                  >
                    <option value="above">Price rises above (≥)</option>
                    <option value="below">Price drops below (≤)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">
                    Trigger Rate (₹/Qtl)
                  </label>
                  <div className="relative">
                    <IndianRupee className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                    <input
                      type="number"
                      placeholder="e.g. 2500"
                      value={formData.triggerPrice}
                      onChange={(e) => setFormData({ ...formData, triggerPrice: Number(e.target.value) })}
                      className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                      required
                    />
                  </div>
                </div>
              </div>

              {/* SMS Notification Settings Layout */}
              <div className="p-3.5 bg-gray-50 rounded-xl border border-gray-200/80 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-gray-800 flex items-center gap-1.5">
                    <MessageSquare className="w-4 h-4 text-emerald-700" /> MSG91 SMS Dispatch
                  </span>
                  <Badge variant="slate" size="sm">
                    Phase 6 Spec
                  </Badge>
                </div>

                <div>
                  <label className="block text-[11px] font-medium text-gray-600 mb-1">
                    Farmer Mobile Number
                  </label>
                  <input
                    type="tel"
                    placeholder="+91 9XXXX XXXXX"
                    value={formData.phoneNumber}
                    onChange={(e) => setFormData({ ...formData, phoneNumber: e.target.value })}
                    className="w-full px-3 py-1.5 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden bg-white"
                  />
                </div>

                <label className="flex items-start space-x-2 text-[11px] text-gray-600 cursor-pointer pt-1">
                  <input
                    type="checkbox"
                    checked={formData.dltConsent}
                    onChange={(e) => setFormData({ ...formData, dltConsent: e.target.checked })}
                    className="mt-0.5 rounded text-emerald-600 focus:ring-emerald-500"
                  />
                  <span>
                    I consent to receive transactional agricultural price notifications under TRAI DLT regulations.
                    (Opt-out supported at any time).
                  </span>
                </label>
              </div>

              <button
                type="submit"
                className="w-full py-2.5 px-4 bg-emerald-800 hover:bg-emerald-900 text-white font-semibold text-xs sm:text-sm rounded-xl transition-colors shadow-xs flex items-center justify-center gap-2"
              >
                <Plus className="w-4 h-4" />
                <span>Save Alert Rule (UI State)</span>
              </button>
            </form>
          </Card>
        </div>

        {/* Active Alerts List Column */}
        <div className="lg:col-span-7 space-y-4">
          <Card
            title="Configured Price Watch Rules"
            subtitle={`${alerts.length} active rule(s)`}
          >
            {alerts.length === 0 ? (
              <div className="p-8 text-center text-gray-500 bg-gray-50 rounded-xl border border-dashed border-gray-200">
                <Bell className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                <p className="text-xs">No price alerts active. Create one using the form on the left.</p>
              </div>
            ) : (
              <div className="space-y-3">
                {alerts.map((alert) => (
                  <div
                    key={alert.id}
                    className="p-4 rounded-xl border border-gray-200 bg-white hover:border-emerald-500 transition-colors shadow-2xs"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="font-bold text-gray-900 text-sm sm:text-base">
                            {alert.commodity}
                          </h4>
                          <Badge variant="emerald" size="sm" dot>
                            {alert.condition === 'above' ? '≥ Target' : '≤ Target'}
                          </Badge>
                        </div>
                        <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                          <MapPin className="w-3.5 h-3.5 text-gray-400" /> Mandi: {alert.targetMarket}
                        </p>
                      </div>

                      <button
                        type="button"
                        onClick={() => handleDeleteAlert(alert.id)}
                        className="p-1.5 text-gray-400 hover:text-rose-600 rounded-lg transition-colors"
                        title="Delete alert"
                        aria-label="Delete alert"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>

                    <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mt-3 pt-3 border-t border-gray-100 text-xs">
                      <div>
                        <span className="text-gray-500 block">Trigger Price</span>
                        <span className="font-bold text-gray-900">₹{alert.triggerPrice} / Qtl</span>
                      </div>
                      <div>
                        <span className="text-gray-500 block">SMS Notification</span>
                        <span className="font-medium text-emerald-800">
                          {alert.smsEnabled ? 'Opted-In (Phase 6)' : 'Dashboard Only'}
                        </span>
                      </div>
                      <div>
                        <span className="text-gray-500 block">Created</span>
                        <span className="text-gray-600">{alert.createdAt}</span>
                      </div>
                    </div>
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
