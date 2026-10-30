import React from 'react';
import { useOutletContext } from 'react-router-dom';
import { Sprout, ShieldCheck, Heart, Users } from 'lucide-react';

export const AboutPage: React.FC = () => {
  const outletContext = useOutletContext<{ currentLanguage?: 'kn' | 'en' } | null>();
  const currentLanguage = outletContext?.currentLanguage || 'en';
  const kn = currentLanguage === 'kn';

  return (
    <div className="mx-auto max-w-[1440px] px-6 py-10 md:px-20 space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold text-foreground md:text-4xl">
          {kn ? 'ನಮ್ಮ ಬಗ್ಗೆ' : 'About KrishiMitra MarketLink'}
        </h1>
        <p className="mt-1 text-muted-foreground">
          Better Markets • Higher Income • Stronger Farmers
        </p>
        <p className="text-sm text-primary font-medium mt-1">ನಮ್ಮ ರೈತರು, ನಮ್ಮ ಹೆಮ್ಮೆ</p>
      </div>

      <div
        className="rounded-3xl border border-border bg-card p-8 shadow-md space-y-6"
        style={{ boxShadow: 'var(--shadow-soft)' }}
      >
        <div className="flex items-center gap-3">
          <div className="grid h-14 w-14 place-items-center rounded-2xl bg-secondary text-primary">
            <Sprout size={32} />
          </div>
          <div>
            <h2 className="text-xl font-bold text-foreground">Mission & Vision</h2>
            <p className="text-sm text-muted-foreground">Karnataka Farmer-First Digital Mandi Ecosystem</p>
          </div>
        </div>

        <p className="text-base text-foreground/90 leading-relaxed">
          KrishiMitra MarketLink is an agricultural technology platform built specifically for Karnataka farmers.
          Our mission is to eliminate middlemen exploitation, reduce post-harvest distress selling, and empower
          cultivators with reliable, daily mandi prices, nearby market intelligence, and smart selling tools in
          both Kannada and English.
        </p>

        <div className="grid gap-6 sm:grid-cols-3 pt-4">
          <div className="rounded-2xl bg-secondary p-5">
            <ShieldCheck className="text-primary mb-2" size={24} />
            <h3 className="font-bold text-foreground">100% Traceable Data</h3>
            <p className="text-xs text-muted-foreground mt-1">
              Every crop rate and market figure is traceable to official AGMARKNET and Karnataka ReMS feeds.
            </p>
          </div>
          <div className="rounded-2xl bg-secondary p-5">
            <Users className="text-primary mb-2" size={24} />
            <h3 className="font-bold text-foreground">Farmer-First Design</h3>
            <p className="text-xs text-muted-foreground mt-1">
              Intuitive high-contrast layouts tailored for rural mobile displays and regional Kannada speakers.
            </p>
          </div>
          <div className="rounded-2xl bg-secondary p-5">
            <Heart className="text-primary mb-2" size={24} />
            <h3 className="font-bold text-foreground">Zero Middlemen Markup</h3>
            <p className="text-xs text-muted-foreground mt-1">
              Direct connection between producers and licensed buyers across 150+ APMC yards in Karnataka.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

