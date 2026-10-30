import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  IndianRupee,
  Sparkles,
  Users,
  TrendingUp,
  CalendarCheck,
  Bell,
  Settings,
  Sprout,
  ShieldCheck,
  HelpCircle,
} from 'lucide-react';

export const navigationItems = [
  { name: 'Dashboard', kn: 'ಡ್ಯಾಶ್‌ಬೋರ್ಡ್', path: '/', icon: LayoutDashboard },
  { name: 'Market Prices', kn: 'ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು', path: '/market-prices', icon: IndianRupee },
  { name: 'Smart Sell', kn: 'ಸ್ಮಾರ್ಟ್ ಮಾರಾಟ', path: '/smart-sell', icon: Sparkles },
  { name: 'Buyers', kn: 'ಖರೀದಿದಾರರು', path: '/buyers', icon: Users },
  { name: 'Price Trends', kn: 'ಬೆಲೆ ಪ್ರವೃತ್ತಿಗಳು', path: '/price-trends', icon: TrendingUp },
  { name: 'Sale Planner', kn: 'ಮಾರಾಟ ಯೋಜನೆ', path: '/sale-planner', icon: CalendarCheck },
  { name: 'Alerts', kn: 'ದರ ಎಚ್ಚರಿಕೆಗಳು', path: '/alerts', icon: Bell },
  { name: 'Settings', kn: 'ಸಂಯೋಜನೆಗಳು', path: '/settings', icon: Settings },
];

export const Sidebar: React.FC = () => {
  return (
    <aside className="hidden md:flex md:w-64 flex-col bg-emerald-950 text-white min-h-screen border-r border-emerald-900 shrink-0 select-none">
      {/* Brand Header */}
      <div className="p-5 border-b border-emerald-900/80 flex items-center space-x-3 bg-emerald-950">
        <div className="p-2.5 bg-emerald-800 rounded-xl shadow-inner border border-emerald-700/50">
          <Sprout className="w-6 h-6 text-emerald-300" />
        </div>
        <div>
          <div className="flex items-center gap-1.5">
            <h1 className="text-lg font-extrabold tracking-tight text-white leading-tight">KrishiMitra</h1>
          </div>
          <p className="text-xs font-semibold text-emerald-300 tracking-wider uppercase">MarketLink</p>
          <p className="text-[11px] text-emerald-400 font-medium mt-0.5">ಕರ್ನಾಟಕ ರೈತ ಸಂಪರ್ಕ</p>
        </div>
      </div>

      {/* Navigation Items */}
      <nav className="flex-1 px-3 py-5 space-y-1.5 overflow-y-auto">
        <div className="px-3 pb-2 text-[10px] font-bold tracking-wider uppercase text-emerald-400/70">
          Main Navigation
        </div>
        {navigationItems.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-emerald-800 text-white shadow-sm font-semibold border-l-4 border-emerald-400 pl-3'
                    : 'text-emerald-100 hover:bg-emerald-900/80 hover:text-white'
                }`
              }
            >
              <div className="flex items-center space-x-3 min-w-0">
                <Icon className="w-4 h-4 shrink-0 opacity-90" />
                <span className="truncate">{item.name}</span>
              </div>
              <span className="text-[10px] text-emerald-300/80 ml-2 font-normal hidden lg:inline">
                {item.kn}
              </span>
            </NavLink>
          );
        })}
      </nav>

      {/* Footer Info Box */}
      <div className="p-4 border-t border-emerald-900/80 bg-emerald-950/90 text-xs space-y-2">
        <div className="flex items-center justify-between text-emerald-300">
          <span className="flex items-center gap-1.5 font-semibold">
            <ShieldCheck className="w-4 h-4 text-emerald-400" /> Phase 2 Complete
          </span>
          <span className="text-[10px] px-1.5 py-0.5 bg-emerald-800 rounded text-emerald-200">
            v0.2.0
          </span>
        </div>
        <p className="text-[11px] text-emerald-400/80 leading-relaxed">
          Karnataka APMC Direct Link & Selling Decision Platform
        </p>
        <div className="pt-2 border-t border-emerald-900/50 flex items-center text-[11px] text-emerald-300/70 hover:text-emerald-200 cursor-pointer">
          <HelpCircle className="w-3.5 h-3.5 mr-1" />
          <span>Farmer Helpline: 1800-425-3553</span>
        </div>
      </div>
    </aside>
  );
};

