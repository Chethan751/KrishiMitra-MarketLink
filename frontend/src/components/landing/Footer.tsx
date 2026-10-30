import React from 'react';
import { Link } from 'react-router-dom';
import { Sprout, Phone, Heart, Shield } from 'lucide-react';

export const Footer: React.FC = () => {
  return (
    <footer className="bg-emerald-950 text-white mt-12 border-t border-emerald-900">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 sm:py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Brand Info */}
          <div className="space-y-3 md:col-span-1">
            <div className="flex items-center space-x-2.5">
              <div className="p-2 bg-emerald-800 rounded-xl">
                <Sprout className="w-5 h-5 text-emerald-300" />
              </div>
              <div>
                <span className="text-lg font-black tracking-tight text-white block leading-none">
                  KrishiMitra
                </span>
                <span className="text-xs font-bold text-emerald-400 tracking-wider">
                  MarketLink
                </span>
              </div>
            </div>
            <p className="text-xs text-emerald-200/80 leading-relaxed">
              Empowering farmers across Karnataka with transparent market prices, nearby buyer connections, and smart sell advisory.
            </p>
            <p className="text-[11px] text-emerald-400 font-medium">
              ಕರ್ನಾಟಕ ರೈತ ಸಂಪರ್ಕ ಹಾಗೂ ಮಾರುಕಟ್ಟೆ ವೇದಿಕೆ
            </p>
          </div>

          {/* Quick Links */}
          <div>
            <h4 className="text-xs font-bold tracking-wider uppercase text-emerald-300 mb-3">
              Platform Features
            </h4>
            <ul className="space-y-2 text-xs text-emerald-100/90">
              <li>
                <Link to="/market-prices" className="hover:text-white transition-colors">
                  Market Prices (ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು)
                </Link>
              </li>
              <li>
                <Link to="/buyers" className="hover:text-white transition-colors">
                  Nearby Markets (ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆಗಳು)
                </Link>
              </li>
              <li>
                <Link to="/smart-sell" className="hover:text-white transition-colors">
                  Smart Sell Advisor (ಮಾರಾಟ ಸಲಹೆ)
                </Link>
              </li>
              <li>
                <Link to="/price-trends" className="hover:text-white transition-colors">
                  Price Trends (ಬೆಲೆ ಪ್ರವೃತ್ತಿಗಳು)
                </Link>
              </li>
              <li>
                <Link to="/sale-planner" className="hover:text-white transition-colors">
                  Sale Planner (ಮಾರಾಟ ಯೋಜನೆ)
                </Link>
              </li>
            </ul>
          </div>

          {/* Districts & Coverage */}
          <div>
            <h4 className="text-xs font-bold tracking-wider uppercase text-emerald-300 mb-3">
              Regional Mandis
            </h4>
            <ul className="space-y-2 text-xs text-emerald-100/90">
              <li>Bengaluru (Yeshwanthpur APMC)</li>
              <li>Kolar Tomato Mandi</li>
              <li>Mandya Jaggery & Produce APMC</li>
              <li>Hubballi-Dharwad Commercial Yard</li>
              <li>Mysuru Bandipalya Market</li>
              <li>Belagavi Vegetable APMC</li>
            </ul>
          </div>

          {/* Farmer Support & Helpline */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold tracking-wider uppercase text-emerald-300 mb-2">
              Farmer Support
            </h4>
            <div className="p-3 bg-emerald-900/60 rounded-xl border border-emerald-800 text-xs text-emerald-200 space-y-1">
              <div className="flex items-center gap-1.5 font-bold text-white">
                <Phone className="w-3.5 h-3.5 text-emerald-400" />
                <span>Kisan Call Centre: 1800-180-1551</span>
              </div>
              <p className="text-[11px] text-emerald-300/80">
                Karnataka State Agriculture Helpline: 1800-425-3553
              </p>
            </div>
            <div className="flex items-center gap-1.5 text-xs text-emerald-300/90">
              <Shield className="w-4 h-4 text-emerald-400" />
              <span>Official Agmarknet & KSAMB Feed Compliant</span>
            </div>
          </div>
        </div>

        <div className="mt-8 pt-6 border-t border-emerald-900 text-xs text-emerald-300/70 flex flex-col sm:flex-row items-center justify-between gap-3">
          <p>© {new Date().getFullYear()} KrishiMitra MarketLink. Built with dedication for Karnataka farmers.</p>
          <p className="flex items-center gap-1">
            <span>Made for Karnataka Agriculture</span>
            <Heart className="w-3.5 h-3.5 text-rose-500 fill-rose-500" />
          </p>
        </div>
      </div>
    </footer>
  );
};

