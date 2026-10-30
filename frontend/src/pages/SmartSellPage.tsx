import React, { useState } from 'react';
import {
  Sparkles,
  MapPin,
  Truck,
  Scale,
  Calendar,
  AlertTriangle,
  CheckCircle2,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { StatusNotice } from '../components/common/StatusNotice';
import { SmartSellInput, TransportMode } from '../types';

export const SmartSellPage: React.FC = () => {
  const [inputs, setInputs] = useState<SmartSellInput>({
    district: 'Mandya',
    taluk: 'Maddur',
    commodity: 'Tomato (ಟೊಮೆಟೊ)',
    quantityQuintals: 50,
    readyDate: new Date().toISOString().split('T')[0],
    transportPreference: 'self_arranged',
  });

  const [hasSimulated, setHasSimulated] = useState(false);

  const handleSimulate = (e: React.FormEvent) => {
    e.preventDefault();
    setHasSimulated(true);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Page Header */}
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
            Smart Sell Advisor
          </h1>
          <span className="text-base font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-md border border-emerald-200">
            ಸ್ಮಾರ್ಟ್ ಮಾರಾಟ ಸಲಹೆ
          </span>
        </div>
        <p className="text-sm text-gray-600 mt-1">
          Plan produce destination by comparing nearby mandis, estimated transport freight, and net returns.
        </p>
      </div>

      {/* Honest Status Notice */}
      <StatusNotice
        type="placeholder"
        title="Advisory Engine In Design (Phase 5)"
      >
        Algorithmic distance routing (OpenStreetMap) and dynamic freight quotes are scheduled for Phase 5.
        The comparison interface below demonstrates the planned farmer decision-support workflow.
        Estimated values are UI placeholders and do not represent guaranteed transactions.
      </StatusNotice>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Input Form Column */}
        <div className="lg:col-span-5 space-y-4">
          <Card
            title="Produce & Location Inputs"
            subtitle="Enter your harvest lot details"
          >
            <form onSubmit={handleSimulate} className="space-y-4">
              {/* Location */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Farm District & Taluk (ಸ್ಥಳ)
                </label>
                <div className="grid grid-cols-2 gap-2">
                  <div className="relative">
                    <MapPin className="w-3.5 h-3.5 text-gray-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      placeholder="District"
                      value={inputs.district}
                      onChange={(e) => setInputs({ ...inputs, district: e.target.value })}
                      className="w-full pl-8 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                      required
                    />
                  </div>
                  <input
                    type="text"
                    placeholder="Taluk / Village"
                    value={inputs.taluk}
                    onChange={(e) => setInputs({ ...inputs, taluk: e.target.value })}
                    className="w-full px-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                    required
                  />
                </div>
              </div>

              {/* Commodity */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Crop / Commodity (ಬೆಳೆ)
                </label>
                <select
                  value={inputs.commodity}
                  onChange={(e) => setInputs({ ...inputs, commodity: e.target.value })}
                  className="w-full px-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden bg-white"
                >
                  <option value="Tomato (ಟೊಮೆಟೊ)">Tomato (ಟೊಮೆಟೊ)</option>
                  <option value="Ragi (ರಾಗಿ)">Ragi (ರಾಗಿ)</option>
                  <option value="Maize (ಮೆಕ್ಕೆಜೋಳ)">Maize (ಮೆಕ್ಕೆಜೋಳ)</option>
                  <option value="Onion (ಈರುಳ್ಳಿ)">Onion (ಈರುಳ್ಳಿ)</option>
                  <option value="Bengal Gram (ಕಡಲೆ)">Bengal Gram (ಕಡಲೆ)</option>
                  <option value="Groundnut (ಕಡಲೆಕಾಯಿ)">Groundnut (ಕಡಲೆಕಾಯಿ)</option>
                </select>
              </div>

              {/* Quantity */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Estimated Produce Quantity (ಪ್ರಮಾಣ)
                </label>
                <div className="relative">
                  <Scale className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="number"
                    min="1"
                    placeholder="Quantity in Quintals"
                    value={inputs.quantityQuintals}
                    onChange={(e) =>
                      setInputs({ ...inputs, quantityQuintals: Number(e.target.value) || 0 })
                    }
                    className="w-full pl-9 pr-16 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                    required
                  />
                  <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs font-medium text-gray-500">
                    Quintals
                  </span>
                </div>
              </div>

              {/* Harvest Ready Date */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Ready for Harvest / Sale Date (ದಿನಾಂಕ)
                </label>
                <div className="relative">
                  <Calendar className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                  <input
                    type="date"
                    value={inputs.readyDate}
                    onChange={(e) => setInputs({ ...inputs, readyDate: e.target.value })}
                    className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                  />
                </div>
              </div>

              {/* Transport Preference */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Logistics & Transport Preference (ಸಾರಿಗೆ)
                </label>
                <div className="space-y-2">
                  {[
                    { id: 'self_arranged', label: 'Farmer Self-Arranged Vehicle' },
                    { id: 'local_pickup', label: 'Local Mandi Truck Pickup' },
                    { id: 'shared_freight', label: 'Shared Farmer Freight Pooling' },
                  ].map((mode) => (
                    <label
                      key={mode.id}
                      className="flex items-center space-x-2 text-xs text-gray-700 p-2 border rounded-lg hover:bg-gray-50 cursor-pointer"
                    >
                      <input
                        type="radio"
                        name="transport"
                        checked={inputs.transportPreference === mode.id}
                        onChange={() =>
                          setInputs({ ...inputs, transportPreference: mode.id as TransportMode })
                        }
                        className="text-emerald-600 focus:ring-emerald-500"
                      />
                      <span>{mode.label}</span>
                    </label>
                  ))}
                </div>
              </div>

              <button
                type="submit"
                className="w-full py-2.5 px-4 bg-emerald-800 hover:bg-emerald-900 text-white font-semibold text-xs sm:text-sm rounded-xl transition-colors shadow-xs flex items-center justify-center gap-2"
              >
                <Sparkles className="w-4 h-4 text-emerald-200" />
                <span>Simulate Market Net Return</span>
              </button>
            </form>
          </Card>
        </div>

        {/* Market Comparison Interface Column */}
        <div className="lg:col-span-7 space-y-4">
          <Card
            title="Mandi Comparison Interface"
            subtitle="Comparing destination markets with freight & net profit estimates"
            action={
              <Badge variant="amber" size="sm" dot>
                UI Simulation
              </Badge>
            }
          >
            {/* Clear Future Estimate vs Verified Quotation Notice */}
            <div className="mb-4 p-3 bg-amber-50/80 border border-amber-200 rounded-xl text-xs text-amber-900 flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
              <div>
                <span className="font-bold">Estimates vs. Verified Quotations:</span>
                <p className="mt-0.5 text-amber-800 leading-relaxed">
                  All freight fees, handling cess, and net revenues are speculative UI models.
                  In Phase 5, verified transporter rate cards and confirmed buyer quotes will be
                  explicitly marked with a green <CheckCircle2 className="w-3 h-3 inline text-emerald-600" /> verified badge.
                </p>
              </div>
            </div>

            {hasSimulated ? (
              <div className="space-y-4">
                {/* Comparison Card 1: Local Taluk Mandi */}
                <div className="border border-gray-200 rounded-xl p-4 bg-white hover:border-emerald-500 transition-colors">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <h4 className="font-bold text-gray-900">Local Mandi (Maddur APMC)</h4>
                        <Badge variant="emerald" size="sm">
                          Nearest Hub
                        </Badge>
                      </div>
                      <p className="text-xs text-gray-500 mt-0.5">Distance: ~12 km from farm</p>
                    </div>
                    <Badge variant="slate" size="sm">
                      Estimated Model
                    </Badge>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-3 border-t border-gray-100 text-xs">
                    <div>
                      <span className="text-gray-500 block">Est. Modal Price</span>
                      <span className="font-mono font-semibold text-gray-800 text-sm">
                        [Phase 3 Feed]
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500 block">Est. Transport Cost</span>
                      <span className="font-mono font-semibold text-gray-800 text-sm">
                        [Phase 5 Rate]
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500 block">Mandi Cess / Loading</span>
                      <span className="font-mono font-semibold text-gray-800 text-sm">
                        ~1.5%
                      </span>
                    </div>
                    <div>
                      <span className="text-emerald-700 font-semibold block">Est. Net Profit</span>
                      <span className="font-mono font-bold text-emerald-900 text-sm">
                        Awaiting Engine
                      </span>
                    </div>
                  </div>
                </div>

                {/* Comparison Card 2: Regional Major Hub Mandi */}
                <div className="border border-gray-200 rounded-xl p-4 bg-white hover:border-emerald-500 transition-colors">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <h4 className="font-bold text-gray-900">Regional Hub (Bengaluru APMC)</h4>
                        <Badge variant="blue" size="sm">
                          Higher Volume
                        </Badge>
                      </div>
                      <p className="text-xs text-gray-500 mt-0.5">Distance: ~85 km from farm</p>
                    </div>
                    <Badge variant="slate" size="sm">
                      Estimated Model
                    </Badge>
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-3 border-t border-gray-100 text-xs">
                    <div>
                      <span className="text-gray-500 block">Est. Modal Price</span>
                      <span className="font-mono font-semibold text-gray-800 text-sm">
                        [Phase 3 Feed]
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500 block">Est. Transport Cost</span>
                      <span className="font-mono font-semibold text-gray-800 text-sm">
                        [Phase 5 Rate]
                      </span>
                    </div>
                    <div>
                      <span className="text-gray-500 block">Mandi Cess / Loading</span>
                      <span className="font-mono font-semibold text-gray-800 text-sm">
                        ~1.5%
                      </span>
                    </div>
                    <div>
                      <span className="text-emerald-700 font-semibold block">Est. Net Profit</span>
                      <span className="font-mono font-bold text-emerald-900 text-sm">
                        Awaiting Engine
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="p-8 text-center bg-gray-50 border border-dashed border-gray-200 rounded-xl">
                <Truck className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                <h4 className="font-semibold text-gray-800 text-sm">Ready for Produce Parameters</h4>
                <p className="text-xs text-gray-500 mt-1 max-w-sm mx-auto">
                  Select your crop and quantity on the left, then click 'Simulate Market Net Return' to inspect
                  the destination market comparison layout.
                </p>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};
