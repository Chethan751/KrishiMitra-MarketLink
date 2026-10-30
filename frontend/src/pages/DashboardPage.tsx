import React from 'react';
import { HeroSection } from '../components/landing/HeroSection';
import { TrustSection } from '../components/landing/TrustSection';
import { EmptyState } from '../components/common/EmptyState';
import { FreshnessIndicator } from '../components/common/FreshnessIndicator';
import { StatusNotice } from '../components/common/StatusNotice';

export const DashboardPage: React.FC = () => {
  return (
    <div className="space-y-0 pb-12">
      {/* 1. Hero Section with Background Landscape, Search, Action CTAs, and 4 Feature Cards */}
      <HeroSection />

      {/* 2. Compact Trust & Coverage Bar */}
      <TrustSection />

      {/* 3. Farmer Overview & Honest Phase Status Container */}
      <div className="max-w-[1440px] mx-auto px-6 md:px-20 space-y-6 pt-10">
        {/* Status Notice */}
        <StatusNotice
          type="placeholder"
          title="Public-Facing Platform Architecture Active"
        >
          KrishiMitra MarketLink landing page is rendered with verified Karnataka agricultural photography.
          Live mandi rates and verified buyer directory will be linked directly to Agmarknet and official
          APMC feeds in subsequent phases without artificial placeholders.
        </StatusNotice>

        {/* Freshness Bar */}
        <FreshnessIndicator
          status="awaiting_ingestion"
          source="Karnataka State Agricultural Marketing Board (KSAMB) & AGMARKNET Feed"
        />

        {/* Honest Live Market Data Container */}
        <section className="pt-2">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-xl font-extrabold text-foreground">Karnataka Mandi Feed</h2>
            <span className="text-xs text-muted-foreground">Real-Time Ingestion</span>
          </div>
          <EmptyState
            title="No Live Mandi Price Movements Available"
            description="Real-time Karnataka mandi arrivals, traded quantities, and modal prices will appear here once the official data ingestion pipeline is connected in Phase 3."
            phaseInfo="Awaiting Phase 3 Market Data Ingestion"
            secondaryNote="We do not generate fabricated prices or synthetic transactions."
          />
        </section>
      </div>
    </div>
  );
};
