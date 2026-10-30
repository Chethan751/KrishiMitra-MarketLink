import React, { useState, useEffect, useRef, useMemo } from 'react';
import { Link, useNavigate, useOutletContext } from 'react-router-dom';
import {
  Search,
  MapPin,
  BarChart3,
  ArrowRight,
  ChevronDown,
  ChevronRight,
  Calculator,
  CloudDownload,
  Sprout,
  Leaf,
  WifiOff,
  CheckCircle2,
  X,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import farmerVideo from '../../assets/farmer-ploughing.mp4';
import heroPoster from '../../assets/hero-farm.jpg';
import imgPrices from '../../assets/card-prices.png';
import imgMarkets from '../../assets/card-markets-clean.png';
import imgSell from '../../assets/card-sell.png';
import imgOffline from '../../assets/card-offline.png';
import { marketService } from '../../services';

const DEFAULT_DISTRICTS = [
  'Karnataka',
  'Bengaluru',
  'Mysuru',
  'Mandya',
  'Kolar',
  'Hassan',
  'Belagavi',
  'Dharwad',
  'Shivamogga',
  'Tumakuru',
];

export const HeroSection: React.FC = () => {
  const navigate = useNavigate();
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en' } | null>();
  const currentLanguage = outletContext?.currentLanguage || 'en';
  const kn = currentLanguage === 'kn';

  const [q, setQ] = useState('');
  const [loc, setLoc] = useState('Karnataka');
  const [offlineModalOpen, setOfflineModalOpen] = useState(false);

  // Dynamic districts from Market Master
  const { data: districtsData } = useQuery({
    queryKey: ['market-districts'],
    queryFn: () => marketService.getDistricts(),
    staleTime: 10 * 60 * 1000,
  });

  const availableDistricts = useMemo(() => {
    if (districtsData?.items && districtsData.items.length > 0) {
      return ['Karnataka', ...districtsData.items.map((i) => i.district)];
    }
    return DEFAULT_DISTRICTS;
  }, [districtsData]);

  // Video Ref for continuous background playback
  const videoRef = useRef<HTMLVideoElement | null>(null);

  // 4 Feature Cards configuration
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

  // Autoplay video on load with graceful rejection handling
  useEffect(() => {
    const video = videoRef.current;
    if (!video) return;

    video.muted = true;
    const playPromise = video.play();
    if (playPromise !== undefined) {
      playPromise.catch(() => {
        // Handled gracefully (e.g. mobile battery-saver restriction)
      });
    }
  }, []);

  const onSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (q.trim()) {
      navigate(`/market-prices?q=${encodeURIComponent(q.trim())}&district=${encodeURIComponent(loc)}`);
    } else {
      navigate('/market-prices');
    }
  };

  return (
    <>
      <section className="relative overflow-hidden select-none">
        {/* Continuous Living Agricultural Scene Video Background */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <video
            ref={videoRef}
            src={farmerVideo}
            poster={heroPoster}
            autoPlay
            loop
            muted
            playsInline
            className="h-full w-full object-cover object-[70%_center]"
            aria-label="Continuous living scene of Karnataka farmer ploughing fertile farmland with oxen"
          />
        </div>

        {/* Hero Fade Gradients for maximum text legibility */}
        <div className="absolute inset-0 pointer-events-none" style={{ background: 'var(--hero-fade)' }} />
        <div className="absolute inset-x-0 bottom-0 h-40 pointer-events-none" style={{ background: 'var(--hero-bottom)' }} />

        {/* Content Container */}
        <div className="relative z-10 mx-auto max-w-[1440px] px-6 pb-8 pt-5 md:px-20">
          {/* Top Row: Headlines, Search Bar & CTAs */}
          <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-6">
            <div className="max-w-xl">
              {/* Badge */}
              <span className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-secondary/80 px-4 py-2 text-sm font-medium backdrop-blur shadow-2xs">
                <Sprout size={18} className="text-primary" />
                <span>Designed for Karnataka Farmers</span>
                <Leaf size={18} className="fill-primary text-primary" />
              </span>

              {/* Kannada Headline */}
              <h1 className="mt-6 max-w-xl text-5xl font-extrabold leading-[1.15] text-primary-deep md:text-[64px] tracking-tight">
                ನಮ್ಮ ರೈತರು
                <br />
                ನಮ್ಮ ಹೆಮ್ಮೆ
              </h1>

              {/* Slogans */}
              <p className="mt-4 max-w-md text-xl font-semibold leading-relaxed text-foreground md:text-2xl">
                ಉತ್ತಮ ಮಾರುಕಟ್ಟೆ, ಉತ್ತಮ ಆದಾಯ, ಶಕ್ತಿಶಾಲಿ ರೈತ ಸಮುದಾಯ
              </p>
              <p className="mt-4 flex flex-wrap gap-x-4 text-lg font-semibold text-foreground">
                Better Markets <span className="text-primary">•</span> Higher Income{' '}
                <span className="text-primary">•</span> Stronger Farmers
              </p>

              {/* Crop Search Bar */}
              <form
                onSubmit={onSearch}
                className="mt-6 flex max-w-[680px] flex-col gap-2 rounded-2xl border border-border bg-card p-2 sm:flex-row sm:items-center shadow-lg"
                style={{ boxShadow: 'var(--shadow-soft)' }}
              >
                <div className="flex flex-1 items-center gap-2 px-3">
                  <Search className="text-muted-foreground shrink-0" size={20} />
                  <input
                    value={q}
                    onChange={(e) => setQ(e.target.value)}
                    placeholder={
                      kn
                        ? 'ಬೆಳೆ ಹುಡುಕಿ (ಉದಾ. ಟೊಮ್ಯಾಟೊ, ಈರುಳ್ಳಿ, ರಾಗಿ...)'
                        : 'Search crop (e.g. Tomato, Onion, Ragi...)'
                    }
                    className="w-full bg-transparent py-2.5 text-sm outline-none text-foreground placeholder:text-muted-foreground font-medium"
                  />
                </div>

                <label className="relative flex items-center gap-2 rounded-xl border border-border px-3 py-2.5 text-sm font-medium cursor-pointer">
                  <MapPin size={16} className="text-primary shrink-0" />
                  <select
                    value={loc}
                    onChange={(e) => setLoc(e.target.value)}
                    className="appearance-none bg-transparent pr-6 outline-none text-foreground font-semibold cursor-pointer"
                  >
                    {availableDistricts.map((d) => (
                      <option key={d} value={d} className="text-foreground bg-card">
                        {d}
                      </option>
                    ))}
                  </select>
                  <ChevronDown size={14} className="pointer-events-none absolute right-3 text-muted-foreground" />
                </label>

                <button
                  type="submit"
                  className="rounded-xl bg-primary-deep px-8 py-3 font-semibold text-primary-foreground transition hover:opacity-90 active:scale-95 cursor-pointer shadow-md"
                >
                  {kn ? 'ಹುಡುಕಿ' : 'Search'}
                </button>
              </form>

              {/* Action Buttons */}
              <div className="mt-6 flex flex-wrap gap-4">
                <Link
                  to="/market-prices"
                  className="inline-flex items-center gap-3 rounded-2xl bg-primary-deep px-7 py-4 text-lg font-semibold text-primary-foreground transition hover:-translate-y-0.5 active:scale-95 shadow-md"
                  style={{ boxShadow: 'var(--shadow-soft)' }}
                >
                  <BarChart3 size={22} />
                  <span>{kn ? 'ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ನೋಡಿ' : 'Explore Market Prices'}</span>
                  <ArrowRight size={20} />
                </Link>
                <Link
                  to="/nearby-markets"
                  className="inline-flex items-center gap-3 rounded-2xl border-2 border-primary/30 bg-card px-7 py-4 text-lg font-semibold text-primary-deep transition hover:-translate-y-0.5 active:scale-95 shadow-xs"
                >
                  <MapPin size={22} className="fill-primary text-card" />
                  <span>{kn ? 'ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆ ಹುಡುಕಿ' : 'Find Nearby Markets'}</span>
                  <ArrowRight size={20} />
                </Link>
              </div>
            </div>
          </div>

          {/* 4 Feature Cards Grid */}
          <div id="explore-farm" className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4 scroll-mt-20">
            {cards.map(({ to, icon: Icon, tone, img, t, s, bg, isOffline }) => (
              <div key={to + t} className="relative">
                <Link
                  to={to}
                  className={`group relative flex min-h-[160px] overflow-hidden rounded-3xl border border-border bg-card p-6 transition duration-300 hover:-translate-y-1 ${bg}`}
                  style={{ boxShadow: 'var(--shadow-soft)' }}
                >
                  <div className="relative z-10 flex max-w-[62%] flex-col">
                    <div className={`grid h-14 w-14 place-items-center rounded-2xl text-primary-foreground shadow-xs ${tone}`}>
                      <Icon size={28} />
                    </div>
                    <p className="mt-4 text-xl font-bold text-card-foreground leading-snug">{t}</p>
                    <p className="mt-1 text-sm text-muted-foreground leading-relaxed">{s}</p>
                  </div>

                  <img
                    src={img}
                    alt={t}
                    loading="lazy"
                    width={816}
                    height={816}
                    className="absolute -right-2 top-2 h-36 w-36 object-contain transition-transform duration-300 group-hover:scale-105"
                  />

                  <span className="absolute bottom-5 right-5 grid h-10 w-10 place-items-center rounded-full bg-card text-foreground shadow transition group-hover:bg-primary group-hover:text-primary-foreground">
                    <ChevronRight size={18} />
                  </span>
                </Link>

                {isOffline && (
                  <button
                    type="button"
                    onClick={() => setOfflineModalOpen(true)}
                    className="absolute top-2 right-2 z-20 text-[10px] bg-secondary/80 hover:bg-secondary text-primary font-bold px-2 py-0.5 rounded-full border border-border cursor-pointer"
                    title="View Offline Cache Details"
                  >
                    Info
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Offline Dialog */}
      {offlineModalOpen && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-black/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-card rounded-3xl max-w-md w-full shadow-2xl border border-border overflow-hidden animate-in fade-in zoom-in-95 duration-150">
            <div className="p-6 bg-gradient-to-r from-violet-900 to-indigo-900 text-white relative">
              <button
                type="button"
                onClick={() => setOfflineModalOpen(false)}
                className="absolute top-4 right-4 p-1.5 rounded-full bg-white/10 hover:bg-white/20 text-white transition-colors cursor-pointer"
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
                className="w-full py-2.5 bg-primary hover:opacity-90 text-primary-foreground font-bold text-xs rounded-xl transition-all shadow-xs cursor-pointer"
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
