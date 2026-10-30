import React from 'react';
import { NavLink } from 'react-router-dom';
import { X, Sprout, ShieldCheck } from 'lucide-react';
import { navigationItems } from './Sidebar';

interface MobileDrawerProps {
  isOpen: boolean;
  onClose: () => void;
}

export const MobileDrawer: React.FC<MobileDrawerProps> = ({ isOpen, onClose }) => {
  if (!isOpen) return null;

  return (
    <div className="md:hidden fixed inset-0 z-50 flex">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/50 backdrop-blur-xs transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Drawer panel */}
      <div className="relative flex-1 flex flex-col max-w-xs w-full bg-emerald-950 text-white shadow-2xl z-10 animate-in slide-in-from-left duration-200">
        <div className="p-4 border-b border-emerald-900 flex items-center justify-between">
          <div className="flex items-center space-x-2.5">
            <div className="p-1.5 bg-emerald-800 rounded-lg">
              <Sprout className="w-5 h-5 text-emerald-300" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white">KrishiMitra</h2>
              <p className="text-[10px] text-emerald-300">ಕೃಷಿಮಿತ್ರ ಮಾರ್ಕೆಟ್‌ಲಿಂಕ್</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-emerald-300 hover:text-white hover:bg-emerald-900 transition-colors"
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navigationItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center justify-between px-3.5 py-3 rounded-xl text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-emerald-800 text-white font-semibold border-l-4 border-emerald-400 pl-3'
                      : 'text-emerald-100 hover:bg-emerald-900 hover:text-white'
                  }`
                }
              >
                <div className="flex items-center space-x-3">
                  <Icon className="w-5 h-5 opacity-80" />
                  <span>{item.name}</span>
                </div>
                <span className="text-xs text-emerald-300">{item.kn}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-emerald-900 bg-emerald-950/80 text-xs">
          <div className="flex items-center space-x-2 text-emerald-300">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>Phase 2: Frontend Design System</span>
          </div>
          <p className="text-[11px] text-emerald-400/80 mt-1">Karnataka State Agricultural Link</p>
        </div>
      </div>
    </div>
  );
};

