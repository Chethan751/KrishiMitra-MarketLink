import React, { useState, useEffect } from 'react';
import {
  Globe,
  User,
  Check,
  RefreshCw,
  Phone,
  MapPin,
  Leaf,
} from 'lucide-react';
import { Card } from '../components/common/Card';
import { Badge } from '../components/common/Badge';
import { FarmerProfile, UserPreferences, AppLanguage } from '../types';
import { checkBackendHealth, HealthResponse } from '../services';

export const SettingsPage: React.FC = () => {
  const [language, setLanguage] = useState<AppLanguage>('en');

  const [farmerProfile, setFarmerProfile] = useState<FarmerProfile>({
    name: 'Siddagangaiah M.',
    phone: '+91 98450 12345',
    district: 'Mandya',
    taluk: 'Maddur',
    village: 'Shivapura',
    primaryCrops: ['Ragi (ರಾಗಿ)', 'Maize (ಮೆಕ್ಕೆಜೋಳ)', 'Tomato (ಟೊಮೆಟೊ)'],
    preferredMarkets: ['Mandya APMC', 'Bengaluru (Yeshwanthpur APMC)'],
  });

  const [preferences, setPreferences] = useState<UserPreferences>({
    language: 'en',
    largeTextMode: false,
    highContrastMode: false,
    lowBandwidthOptimization: true,
    enableOfflineCache: true,
  });

  const [backendHealth, setBackendHealth] = useState<{
    loading: boolean;
    data: HealthResponse | null;
    error: string | null;
  }>({
    loading: false,
    data: null,
    error: null,
  });

  const [savedSuccess, setSavedSuccess] = useState(false);

  const checkHealth = async () => {
    setBackendHealth({ loading: true, data: null, error: null });
    try {
      const data = await checkBackendHealth();
      setBackendHealth({ loading: false, data, error: null });
    } catch (err: any) {
      setBackendHealth({
        loading: false,
        data: null,
        error: err.message || 'Unable to connect to backend service',
      });
    }
  };

  useEffect(() => {
    checkHealth();
  }, []);

  const handleSaveProfile = (e: React.FormEvent) => {
    e.preventDefault();
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 3000);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Page Header */}
      <div>
        <div className="flex items-center gap-2">
          <h1 className="text-2xl sm:text-3xl font-extrabold text-gray-900 tracking-tight">
            Settings & Preferences
          </h1>
          <span className="text-base font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-md border border-emerald-200">
            ಸಂಯೋಜನೆಗಳು
          </span>
        </div>
        <p className="text-sm text-gray-600 mt-1">
          Farmer profile configuration, Kannada language toggle, and accessibility preferences.
        </p>
      </div>

      {savedSuccess && (
        <div className="p-3 bg-emerald-100 border border-emerald-300 text-emerald-800 rounded-xl text-xs font-semibold flex items-center gap-2">
          <Check className="w-4 h-4" /> Preferences updated successfully (in session memory).
        </div>
      )}

      {/* Language Selector */}
      <Card
        title="Application Language (ಭಾಷೆ ಆಯ್ಕೆ)"
        subtitle="Choose your preferred language for the KrishiMitra interface"
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <button
            type="button"
            onClick={() => {
              setLanguage('en');
              setPreferences({ ...preferences, language: 'en' });
            }}
            className={`p-4 rounded-xl border text-left transition-all flex items-start justify-between ${
              language === 'en'
                ? 'border-emerald-600 bg-emerald-50/60 ring-2 ring-emerald-600/20'
                : 'border-gray-200 hover:border-gray-300 bg-white'
            }`}
          >
            <div>
              <div className="flex items-center gap-2">
                <Globe className="w-4 h-4 text-emerald-700" />
                <span className="font-bold text-gray-900 text-sm">English</span>
              </div>
              <p className="text-xs text-gray-500 mt-1">
                Standard agricultural terminology and numbers
              </p>
            </div>
            {language === 'en' && <Check className="w-5 h-5 text-emerald-700" />}
          </button>

          <button
            type="button"
            onClick={() => {
              setLanguage('kn');
              setPreferences({ ...preferences, language: 'kn' });
            }}
            className={`p-4 rounded-xl border text-left transition-all flex items-start justify-between ${
              language === 'kn'
                ? 'border-emerald-600 bg-emerald-50/60 ring-2 ring-emerald-600/20'
                : 'border-gray-200 hover:border-gray-300 bg-white'
            }`}
          >
            <div>
              <div className="flex items-center gap-2">
                <Globe className="w-4 h-4 text-emerald-700" />
                <span className="font-bold text-gray-900 text-sm">ಕನ್ನಡ (Kannada)</span>
              </div>
              <p className="text-xs text-gray-500 mt-1">
                ಕರ್ನಾಟಕ ರೈತರಿಗೆ ಕನ್ನಡ ಆವೃತ್ತಿ
              </p>
            </div>
            {language === 'kn' && <Check className="w-5 h-5 text-emerald-700" />}
          </button>
        </div>
      </Card>

      {/* Farmer Profile Placeholder */}
      <Card
        title="Farmer Profile (ರೈತರ ವಿವರಗಳು)"
        subtitle="Saved location and preferred crops for tailored recommendations"
      >
        <form onSubmit={handleSaveProfile} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Farmer Full Name
              </label>
              <div className="relative">
                <User className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={farmerProfile.name}
                  onChange={(e) => setFarmerProfile({ ...farmerProfile, name: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Mobile Number
              </label>
              <div className="relative">
                <Phone className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={farmerProfile.phone}
                  onChange={(e) => setFarmerProfile({ ...farmerProfile, phone: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                District (ಜಿಲ್ಲೆ)
              </label>
              <div className="relative">
                <MapPin className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={farmerProfile.district}
                  onChange={(e) => setFarmerProfile({ ...farmerProfile, district: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Taluk (ತಾಲ್ಲೂಕು)
              </label>
              <div className="relative">
                <MapPin className="w-3.5 h-3.5 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={farmerProfile.taluk}
                  onChange={(e) => setFarmerProfile({ ...farmerProfile, taluk: e.target.value })}
                  className="w-full pl-9 pr-3 py-2 text-xs sm:text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-emerald-500 outline-hidden"
                />
              </div>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-gray-700 mb-1">
              Primary Cultivated Crops
            </label>
            <div className="p-2.5 bg-gray-50 border border-gray-200 rounded-lg flex flex-wrap gap-2">
              {farmerProfile.primaryCrops.map((crop) => (
                <span
                  key={crop}
                  className="px-2.5 py-1 bg-white border border-gray-300 rounded-md text-xs font-medium text-gray-800 flex items-center gap-1"
                >
                  <Leaf className="w-3 h-3 text-emerald-600" /> {crop}
                </span>
              ))}
            </div>
          </div>

          <div className="pt-2 flex justify-end">
            <button
              type="submit"
              className="px-4 py-2 bg-emerald-800 hover:bg-emerald-900 text-white font-semibold text-xs rounded-lg transition-colors shadow-xs"
            >
              Save Profile Preferences
            </button>
          </div>
        </form>
      </Card>

      {/* Accessibility & Mobile Connectivity Preferences */}
      <Card
        title="Accessibility & Low-Bandwidth Optimizations"
        subtitle="Designed for reliable operation in rural connectivity conditions"
      >
        <div className="space-y-3">
          <label className="flex items-center justify-between p-3 rounded-lg border border-gray-100 hover:bg-gray-50 cursor-pointer">
            <div>
              <span className="font-semibold text-gray-800 text-xs sm:text-sm block">
                Low-Bandwidth Mode
              </span>
              <span className="text-xs text-gray-500">
                Compresses data payloads and pauses non-essential background fetches.
              </span>
            </div>
            <input
              type="checkbox"
              checked={preferences.lowBandwidthOptimization}
              onChange={(e) =>
                setPreferences({ ...preferences, lowBandwidthOptimization: e.target.checked })
              }
              className="rounded text-emerald-600 focus:ring-emerald-500 w-4 h-4"
            />
          </label>

          <label className="flex items-center justify-between p-3 rounded-lg border border-gray-100 hover:bg-gray-50 cursor-pointer">
            <div>
              <span className="font-semibold text-gray-800 text-xs sm:text-sm block">
                Offline Local Caching
              </span>
              <span className="text-xs text-gray-500">
                Retains recent mandi rates in browser storage when network connection drops.
              </span>
            </div>
            <input
              type="checkbox"
              checked={preferences.enableOfflineCache}
              onChange={(e) =>
                setPreferences({ ...preferences, enableOfflineCache: e.target.checked })
              }
              className="rounded text-emerald-600 focus:ring-emerald-500 w-4 h-4"
            />
          </label>
        </div>
      </Card>

      {/* Application & Backend Connection Status */}
      <Card
        title="Application Information & API Architecture"
        subtitle="Live connection verification with the Phase 1 backend service"
        action={
          <button
            type="button"
            onClick={checkHealth}
            className="p-1.5 text-gray-600 hover:text-emerald-700 rounded-lg transition-colors"
            title="Refresh backend status"
          >
            <RefreshCw className={`w-4 h-4 ${backendHealth.loading ? 'animate-spin' : ''}`} />
          </button>
        }
      >
        <div className="space-y-3 text-xs">
          <div className="p-3.5 bg-gray-50 rounded-xl border border-gray-200 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <span className="font-semibold text-gray-800 block">
                Backend Health Check (`GET /api/v1/health`)
              </span>
              <span className="text-gray-500 font-mono text-[11px]">
                {import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'}/health
              </span>
            </div>

            <div>
              {backendHealth.loading ? (
                <Badge variant="blue" size="sm" dot>
                  Checking...
                </Badge>
              ) : backendHealth.data ? (
                <Badge variant="emerald" size="sm" dot>
                  Service Healthy ({backendHealth.data.service})
                </Badge>
              ) : (
                <Badge variant="amber" size="sm" dot>
                  Dev Offline / Server Standby
                </Badge>
              )}
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2 text-gray-600">
            <div>
              <span className="block text-gray-400">Release Version:</span>
              <span className="font-semibold text-gray-800">v0.2.0 (Phase 2)</span>
            </div>
            <div>
              <span className="block text-gray-400">UI Stack:</span>
              <span className="font-semibold text-gray-800">React 18 + Vite + Tailwind</span>
            </div>
            <div>
              <span className="block text-gray-400">Backend API:</span>
              <span className="font-semibold text-gray-800">FastAPI (Python 3.13)</span>
            </div>
            <div>
              <span className="block text-gray-400">Coverage:</span>
              <span className="font-semibold text-gray-800">Karnataka State Mandis</span>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
};
