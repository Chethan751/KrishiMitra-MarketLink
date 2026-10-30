import React, { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { Bell, Globe, Menu, Shield } from 'lucide-react';
import { NotificationModal } from './NotificationModal';
import { FreshnessIndicator } from '../common/FreshnessIndicator';

interface TopHeaderProps {
  onOpenMobileMenu: () => void;
}

const pageTitles: Record<string, { title: string; kn: string; desc: string }> = {
  '/': {
    title: 'Farmer Dashboard',
    kn: 'ರೈತರ ಡ್ಯಾಶ್‌ಬೋರ್ಡ್',
    desc: 'Overview of market prices, active tracking, and sell advisory',
  },
  '/market-prices': {
    title: 'Market Prices',
    kn: 'ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು',
    desc: 'Karnataka APMC and mandi rate comparisons',
  },
  '/smart-sell': {
    title: 'Smart Sell Advisor',
    kn: 'ಸ್ಮಾರ್ಟ್ ಮಾರಾಟ ಸಲಹೆ',
    desc: 'Produce net profit and logistics estimation',
  },
  '/buyers': {
    title: 'Buyer Directory',
    kn: 'ಖರೀದಿದಾರರ ಡೈರೆಕ್ಟರಿ',
    desc: 'Verified local traders, aggregators and processors',
  },
  '/price-trends': {
    title: 'Price Trends & Analysis',
    kn: 'ಬೆಲೆ ಪ್ರವೃತ್ತಿಗಳು',
    desc: 'Historical price curves and seasonal market variations',
  },
  '/sale-planner': {
    title: 'Sale Planner',
    kn: 'ಮಾರಾಟ ಯೋಜನೆ',
    desc: 'Harvest lot planning and transport consignment tracking',
  },
  '/alerts': {
    title: 'Price Alerts & SMS',
    kn: 'ದರ ಎಚ್ಚರಿಕೆಗಳು',
    desc: 'Threshold alerts and MSG91 SMS updates',
  },
  '/settings': {
    title: 'Preferences & Settings',
    kn: 'ಸಂಯೋಜನೆಗಳು',
    desc: 'Language, accessibility, and platform settings',
  },
};

export const TopHeader: React.FC<TopHeaderProps> = ({ onOpenMobileMenu }) => {
  const location = useLocation();
  const [notificationOpen, setNotificationOpen] = useState(false);
  const [activeLang, setActiveLang] = useState<'EN' | 'KN'>('EN');

  const pageInfo = pageTitles[location.pathname] || {
    title: 'KrishiMitra MarketLink',
    kn: 'ಕೃಷಿಮಿತ್ರ ಮಾರ್ಕೆಟ್‌ಲಿಂಕ್',
    desc: 'Karnataka Agricultural Market Linkage Platform',
  };

  return (
    <>
      <header className="bg-white border-b border-gray-200/80 sticky top-0 z-30 shadow-xs">
        <div className="px-4 sm:px-6 md:px-8 py-3.5 flex items-center justify-between gap-4">
          {/* Mobile Menu Button + Title */}
          <div className="flex items-center space-x-3">
            <button
              type="button"
              onClick={onOpenMobileMenu}
              className="md:hidden p-2 text-gray-700 hover:bg-gray-100 rounded-lg transition-colors focus:outline-hidden"
              aria-label="Open mobile navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg sm:text-xl font-bold text-gray-900 leading-tight">
                  {pageInfo.title}
                </h2>
                <span className="hidden sm:inline-block text-xs font-semibold px-2 py-0.5 rounded-sm bg-emerald-50 text-emerald-800 border border-emerald-200/70">
                  {pageInfo.kn}
                </span>
              </div>
              <p className="text-xs text-gray-500 hidden md:block mt-0.5">{pageInfo.desc}</p>
            </div>
          </div>

          {/* Right Header Actions */}
          <div className="flex items-center space-x-2 sm:space-x-3">
            {/* Data Freshness Indicator */}
            <div className="hidden lg:block">
              <FreshnessIndicator
                status="awaiting_ingestion"
                source="Karnataka APMC / e-NAM"
                compact
              />
            </div>

            {/* Language Switcher */}
            <button
              type="button"
              onClick={() => setActiveLang(activeLang === 'EN' ? 'KN' : 'EN')}
              className="inline-flex items-center space-x-1.5 px-2.5 py-1.5 text-xs font-semibold rounded-lg border border-gray-200 hover:border-emerald-600 bg-gray-50 text-gray-800 hover:bg-emerald-50 transition-colors"
              title="Toggle Kannada / English"
            >
              <Globe className="w-3.5 h-3.5 text-emerald-700" />
              <span>{activeLang === 'EN' ? 'ಕನ್ನಡ' : 'English'}</span>
            </button>

            {/* Notification Bell */}
            <button
              type="button"
              onClick={() => setNotificationOpen(true)}
              className="relative p-2 text-gray-600 hover:text-emerald-800 hover:bg-emerald-50 rounded-lg transition-colors"
              aria-label="View system alerts"
            >
              <Bell className="w-5 h-5" />
              <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-emerald-600 rounded-full ring-2 ring-white animate-pulse" />
            </button>

            {/* Phase Badge */}
            <div className="hidden sm:flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200 text-xs font-medium">
              <Shield className="w-3.5 h-3.5" />
              <span>Phase 2 Active</span>
            </div>
          </div>
        </div>
      </header>

      {/* Notification Modal */}
      <NotificationModal
        isOpen={notificationOpen}
        onClose={() => setNotificationOpen(false)}
      />
    </>
  );
};

