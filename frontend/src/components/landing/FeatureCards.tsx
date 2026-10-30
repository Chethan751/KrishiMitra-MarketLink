import React, { useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import {
  BarChart3,
  MapPin,
  Calculator,
  CloudDownload,
  ChevronRight,
  WifiOff,
  CheckCircle2,
  X,
} from 'lucide-react';
import imgPrices from '../../assets/card-prices.png';
import imgMarkets from '../../assets/card-markets-clean.png';
import imgSell from '../../assets/card-sell.png';
import imgOffline from '../../assets/card-offline.png';

export const FeatureCards: React.FC = () => {
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en' } | null>();
  const currentLanguage = outletContext?.currentLanguage || 'en';
  const kn = currentLanguage === 'kn';

  const [offlineModalOpen, setOfflineModalOpen] = useState(false);

  const cards = [
    {
      to: '/market-prices',
      icon: BarChart3,
      tone: 'bg-primary',
      img: imgPrices,
      t: kn ? 'ಮಾರುಕಟ್ಟೆ ಬೆಲೆ' : 'Market Prices',
      s: kn
        ? 'ಕರ್ನಾಟಕದ ಮಾರುಕಟ್ಟೆಗಳ ಇತ್ತೀಚಿನ ಬೆಳೆ ಬೆಲೆ ನೋಡಿ.'
        : 'Check latest crop prices across Karnataka markets.',
      bg: 'card-tint-green',
    },
    {
      to: '/nearby-markets',
      icon: MapPin,
      tone: 'bg-info',
      img: imgMarkets,
      t: kn ? 'ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆ' : 'Nearby Markets',
      s: kn
        ? 'ವಿಳಾಸ, ಸಂಪರ್ಕ ಮತ್ತು ದಾರಿಯೊಂದಿಗೆ ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆ.'
        : 'Find closest markets with address, contact and directions.',
      bg: 'card-tint-blue',
    },
    {
      to: '/smart-sell',
      icon: Calculator,
      tone: 'bg-warm',
      img: imgSell,
      t: kn ? 'ಸ್ಮಾರ್ಟ್ ಮಾರಾಟ' : 'Smart Sell',
      s: kn
        ? 'ಮಾರುಕಟ್ಟೆ ಹೋಲಿಸಿ, ಉತ್ತಮ ಮಾರಾಟ ಆಯ್ಕೆ ಪಡೆಯಿರಿ.'
        : 'Compare markets and get best selling option.',
      bg: 'card-tint-warm',
    },
    {
      to: '/profile',
      icon: CloudDownload,
      tone: 'bg-violet',
      img: imgOffline,
      t: kn ? 'ಆಫ್‌ಲೈನ್ ಬಳಕೆ' : 'Offline Access',
      s: kn
        ? 'ಇಂಟರ್ನೆಟ್ ಇಲ್ಲದೆಯೂ ಉಳಿಸಿದ ಮಾಹಿತಿ ಬಳಸಿ.'
        : 'Use saved data even without internet.',
      bg: 'card-tint-violet',
      isOffline: true,
    },
  ];

  return (
    <>
      <section className="relative z-20 mx-auto max-w-[1440px] px-6 py-4 md:px-20">
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {cards.map(({ to, icon: Icon, tone, img, t, s, bg, isOffline }) => (
            <div key={to + t} className="relative">
              <Link
                to={to}
                className={`group relative flex min-h-[175px] overflow-hidden rounded-3xl border border-border bg-card p-6 transition duration-300 hover:-translate-y-1 ${bg}`}
                style={{ boxShadow: 'var(--shadow-soft)' }}
              >
                {/* Content Left */}
                <div className="relative z-10 flex max-w-[62%] flex-col justify-between">
                  <div>
                    <div className={`grid h-14 w-14 place-items-center rounded-2xl text-primary-foreground shadow-xs ${tone}`}>
                      <Icon size={28} />
                    </div>
                    <p className="mt-4 text-xl font-bold text-card-foreground leading-snug">{t}</p>
                    <p className="mt-1 text-xs sm:text-sm text-muted-foreground leading-relaxed">{s}</p>
                  </div>
                </div>

                {/* Graphic Right */}
                <img
                  src={img}
                  alt={t}
                  loading="lazy"
                  width={816}
                  height={816}
                  className="absolute -right-2 top-2 h-36 w-36 object-contain transition-transform duration-300 group-hover:scale-105"
                />

                {/* Arrow Button Bottom Right */}
                <span className="absolute bottom-5 right-5 grid h-10 w-10 place-items-center rounded-full bg-card text-foreground shadow transition group-hover:bg-primary group-hover:text-primary-foreground">
                  <ChevronRight size={18} />
                </span>
              </Link>

              {/* Quick Info Modal Trigger for Offline card */}
              {isOffline && (
                <button
                  type="button"
                  onClick={() => setOfflineModalOpen(true)}
                  className="absolute top-2 right-2 z-20 text-[10px] bg-secondary/80 hover:bg-secondary text-primary font-bold px-2 py-0.5 rounded-full border border-border"
                  title="View Offline Cache Details"
                >
                  Info
                </button>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Offline Access Dialog */}
      {offlineModalOpen && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-card rounded-3xl max-w-md w-full shadow-2xl border border-border overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="p-6 bg-gradient-to-r from-violet-900 to-indigo-900 text-white relative">
              <button
                type="button"
                onClick={() => setOfflineModalOpen(false)}
                className="absolute top-4 right-4 p-1.5 rounded-full bg-white/10 hover:bg-white/20 text-white transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
              <div className="flex items-center space-x-3 mb-2">
                <div className="p-2.5 bg-violet-700/80 rounded-2xl">
                  <WifiOff className="w-6 h-6 text-violet-200" />
                </div>
                <div>
                  <h3 className="font-extrabold text-lg">Offline Cache Mode</h3>
                  <p className="text-xs text-violet-200">ಆಫ್‌ಲೈನ್ ಲಭ್ಯತೆ</p>
                </div>
              </div>
              <p className="text-xs text-violet-100 mt-2">
                Designed for low-bandwidth rural farming areas across Karnataka.
              </p>
            </div>

            <div className="p-6 space-y-4 text-xs sm:text-sm text-card-foreground">
              <div className="p-3.5 bg-secondary rounded-2xl border border-border flex items-start gap-3">
                <CheckCircle2 className="w-5 h-5 text-primary shrink-0 mt-0.5" />
                <div>
                  <span className="font-bold text-foreground block">Offline Storage Active</span>
                  <span className="text-xs text-muted-foreground">
                    Latest APMC market prices and contact cards are cached locally in your device storage.
                  </span>
                </div>
              </div>
              <p className="text-xs text-muted-foreground leading-relaxed">
                When you visit rural farm areas with poor cellular reception, KrishiMitra MarketLink will
                continue displaying the most recent mandi rates with honest freshness timestamps.
              </p>
              <button
                type="button"
                onClick={() => setOfflineModalOpen(false)}
                className="w-full py-2.5 bg-primary hover:opacity-90 text-primary-foreground font-bold text-xs rounded-xl transition-all shadow-xs"
              >
                Got It
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
