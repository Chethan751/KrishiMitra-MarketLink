import React, { useState } from 'react';
import { useOutletContext } from 'react-router-dom';

const tabs = ['Farming Tips', 'Market News', 'Government Schemes', 'Crop Guides', 'Success Stories'];
const articles = [
  { t: 'Best Practices for Tomato Farming', s: 'Learn modern techniques to increase yield and quality in Karnataka soils.', tab: 'Farming Tips', e: '🍅', m: 5 },
  { t: 'Karnataka Government Schemes for Farmers', s: 'Know about state subsidies, drip irrigation grants, and support programs.', tab: 'Government Schemes', e: '🏛️', m: 7 },
  { t: 'How to Reduce Post-Harvest Loss', s: 'Storage and transportation tips to keep your produce fresh and earn more at the mandi.', tab: 'Farming Tips', e: '📦', m: 4 },
  { t: 'Onion Prices Rise Across APMCs', s: 'Weekly market price trends and arrival volume analysis for Karnataka.', tab: 'Market News', e: '📈', m: 3 },
  { t: 'Complete Guide to Ragi Cultivation', s: 'From soil preparation and seed treatment to harvesting step by step.', tab: 'Crop Guides', e: '🌾', m: 9 },
  { t: 'How Lakshmi Doubled Her Farm Income', s: 'A Kolar tomato farmer’s journey to direct APMC selling and quality sorting.', tab: 'Success Stories', e: '👩‍🌾', m: 6 },
];

export const KnowledgeHubPage: React.FC = () => {
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en' } | null>();
  const currentLanguage = outletContext?.currentLanguage || 'en';
  const kn = currentLanguage === 'kn';

  const [tab, setTab] = useState(tabs[0]);

  return (
    <div className="mx-auto max-w-[1440px] px-6 py-10 md:px-20">
      <div>
        <h1 className="text-3xl font-extrabold text-foreground md:text-4xl">
          {kn ? 'ಜ್ಞಾನ ಕೇಂದ್ರ' : 'Knowledge Hub'}
        </h1>
        <p className="mt-1 text-muted-foreground">
          {kn
            ? 'ಕಲಿಯಿರಿ, ಬೆಳೆಯಿರಿ ಮತ್ತು ಇತ್ತೀಚಿನ ಕೃಷಿ ಮಾಹಿತಿ ಪಡೆಯಿರಿ'
            : 'Learn, grow and get verified farming information across Karnataka'}
        </p>
        <p className="text-sm text-primary font-medium mt-1">ಕೃಷಿ ತಂತ್ರಜ್ಞಾನ ಮತ್ತು ಮಾಹಿತಿ ಡೈರೆಕ್ಟರಿ</p>
      </div>

      <div className="mt-8 flex flex-wrap gap-2">
        {tabs.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`rounded-full px-5 py-2.5 text-sm font-semibold transition-all cursor-pointer ${
              tab === t
                ? 'bg-primary text-primary-foreground shadow-md'
                : 'bg-secondary text-secondary-foreground hover:bg-secondary/80'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {articles
          .filter((a) => a.tab === tab)
          .map((a) => (
            <div
              key={a.t}
              className="rounded-3xl border border-border bg-card overflow-hidden shadow-md transition-transform hover:-translate-y-1 flex flex-col justify-between"
              style={{ boxShadow: 'var(--shadow-soft)' }}
            >
              <div className="grid h-44 place-items-center bg-secondary text-6xl">
                {a.e}
              </div>
              <div className="p-6">
                <p className="font-bold text-foreground text-lg">{a.t}</p>
                <p className="mt-2 text-sm text-muted-foreground leading-relaxed">{a.s}</p>
                <div className="mt-4 flex items-center justify-between pt-3 border-t border-border">
                  <span className="text-xs font-semibold text-primary">{a.m} min read</span>
                  <span className="text-xs text-muted-foreground font-medium">Karnataka Krishi Vigyan</span>
                </div>
              </div>
            </div>
          ))}
      </div>
    </div>
  );
};

