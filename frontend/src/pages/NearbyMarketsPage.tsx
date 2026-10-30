import React, { useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { Search, MapPin, Clock } from 'lucide-react';

const markets = [
  { n: 'K.R. Market', p: 'Bengaluru', d: 8.2, open: true, x: 52, y: 55 },
  { n: 'Yeshwanthpur APMC', p: 'Bengaluru', d: 12.4, open: true, x: 40, y: 35 },
  { n: 'Nelamangala Market', p: 'Nelamangala', d: 28.6, open: true, x: 18, y: 40 },
  { n: 'Devanahalli Market', p: 'Devanahalli', d: 36.1, open: false, x: 70, y: 15 },
  { n: 'Hoskote APMC', p: 'Hoskote', d: 30.2, open: true, x: 82, y: 50 },
];

export const NearbyMarketsPage: React.FC = () => {
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en' } | null>();
  const currentLanguage = outletContext?.currentLanguage || 'en';
  const kn = currentLanguage === 'kn';

  const [sel, setSel] = useState(0);

  return (
    <div className="mx-auto max-w-[1440px] px-6 py-10 md:px-20">
      <div>
        <h1 className="text-3xl font-extrabold text-foreground md:text-4xl">
          {kn ? 'ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆಗಳು' : 'Nearby Markets'}
        </h1>
        <p className="mt-1 text-muted-foreground">
          {kn
            ? 'ವಿಳಾಸ, ಸಂಪರ್ಕ ಮತ್ತು ದಾರಿಯೊಂದಿಗೆ ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆ ಹುಡುಕಿ'
            : 'Find the closest markets to sell your produce'}
        </p>
        <p className="text-sm text-primary font-medium mt-1">ನಿಮ್ಮ ಹತ್ತಿರದ ಮಾರುಕಟ್ಟೆಗಳನ್ನು ಹುಡುಕಿ</p>
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-5">
        <div className="space-y-3 lg:col-span-2">
          <div className="flex gap-2 rounded-2xl border border-border bg-card p-2 shadow-sm">
            <Search className="ml-2 mt-2 text-muted-foreground" size={20} />
            <input
              defaultValue="Bengaluru, Karnataka"
              placeholder={kn ? 'ಸ್ಥಳ ಹುಡುಕಿ...' : 'Search location...'}
              className="flex-1 bg-transparent outline-none text-foreground text-sm py-2 px-1"
            />
            <select className="rounded-xl bg-secondary px-3 text-sm text-foreground font-semibold outline-none">
              <option>50 km</option>
              <option>25 km</option>
              <option>100 km</option>
            </select>
            <button className="rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground hover:opacity-90 transition-opacity">
              {kn ? 'ಹುಡುಕಿ' : 'Search'}
            </button>
          </div>

          <div className="space-y-3 pt-2">
            {markets.map((m, i) => (
              <button
                key={m.n}
                onClick={() => setSel(i)}
                className={`w-full rounded-2xl border bg-card p-4 text-left transition-all cursor-pointer ${
                  sel === i
                    ? 'border-primary ring-2 ring-primary/30 shadow-md'
                    : 'border-border hover:border-primary/50'
                }`}
                style={{ boxShadow: 'var(--shadow-soft)' }}
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-foreground text-base">{m.n}</span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                      m.open
                        ? 'bg-secondary text-primary'
                        : 'bg-destructive/10 text-destructive'
                    }`}
                  >
                    {m.open ? (kn ? 'ತೆರೆದಿದೆ' : 'Open') : kn ? 'ಮುಚ್ಚಲಾಗಿದೆ' : 'Closed'}
                  </span>
                </div>
                <p className="text-sm text-muted-foreground mt-1">
                  {m.p} · {m.d} km
                </p>
                <p className="mt-2 flex items-center gap-1.5 text-xs text-muted-foreground">
                  <Clock size={13} className="text-primary" /> 5:00 AM – 6:00 PM
                </p>
              </button>
            ))}
          </div>
        </div>

        {/* Interactive Map Canvas */}
        <div
          className="relative min-h-[480px] overflow-hidden rounded-3xl border border-border bg-secondary p-0 lg:col-span-3 shadow-md"
          style={{ boxShadow: 'var(--shadow-soft)' }}
        >
          <svg className="absolute inset-0 h-full w-full" preserveAspectRatio="none" viewBox="0 0 100 100">
            <path d="M0 60 Q30 50 50 55 T100 45" className="stroke-border" strokeWidth="1.5" fill="none" />
            <path d="M45 0 Q50 40 55 100" className="stroke-border" strokeWidth="1.5" fill="none" />
            <path d="M0 20 L100 80" className="stroke-border" strokeWidth="1" fill="none" />
          </svg>
          <p className="absolute left-[46%] top-[62%] text-xl font-extrabold text-foreground/70 pointer-events-none">
            Bengaluru
          </p>
          {markets.map((m, i) => (
            <button
              key={m.n}
              onClick={() => setSel(i)}
              className="absolute -translate-x-1/2 -translate-y-full transition-transform hover:scale-110 cursor-pointer"
              style={{ left: `${m.x}%`, top: `${m.y}%` }}
              title={m.n}
            >
              <MapPin
                size={sel === i ? 42 : 32}
                className={
                  sel === i
                    ? 'fill-amber-500 text-amber-950 drop-shadow-md'
                    : m.open
                    ? 'fill-primary text-primary-foreground drop-shadow-sm'
                    : 'fill-destructive text-primary-foreground drop-shadow-sm'
                }
              />
            </button>
          ))}
          <div className="absolute right-5 top-5 rounded-2xl border border-border bg-card p-4 shadow-xl">
            <b className="text-foreground text-base block">{markets[sel].n}</b>
            <p className="text-sm text-muted-foreground mt-0.5">{markets[sel].d} km away</p>
            <span className="mt-2 inline-block text-xs font-semibold text-primary">
              Directions Available in Phase 4
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

