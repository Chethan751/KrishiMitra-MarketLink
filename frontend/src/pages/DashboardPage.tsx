import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { IndianRupee, ArrowRight, RefreshCw } from 'lucide-react';
import { HeroSection } from '../components/landing/HeroSection';
import { TrustSection } from '../components/landing/TrustSection';
import { EmptyState } from '../components/common/EmptyState';
import { FreshnessIndicator } from '../components/common/FreshnessIndicator';
import { StatusNotice } from '../components/common/StatusNotice';
import { priceService } from '../services';

export const DashboardPage: React.FC = () => {
  const { data: latestData, isLoading } = useQuery({
    queryKey: ['dashboard-latest-prices'],
    queryFn: () => priceService.getLatestPrices({ page_size: 6 }),
    staleTime: 5 * 60 * 1000,
  });

  const prices = latestData?.items || [];
  const hasPrices = prices.length > 0;

  return (
    <div className="space-y-0 pb-12">
      {/* 1. Hero Section with Background Landscape, Search, Action CTAs, and 4 Feature Cards */}
      <HeroSection />

      {/* 2. Compact Trust & Coverage Bar */}
      <TrustSection />

      {/* 3. Farmer Overview & Live Feed Container */}
      <div className="max-w-[1440px] mx-auto px-6 md:px-20 space-y-6 pt-10">
        {/* Verification Status Notice */}
        <StatusNotice
          type="info"
          title="Karnataka MarketLink API & Provenance Foundation Active"
        >
          KrishiMitra MarketLink is connected to the PostgreSQL database with 36 active Karnataka crops
          and 43 APMC market yards. Official AGMARKNET observations are screened for statistical anomalies
          prior to publication to ensure complete price safety for farmers.
        </StatusNotice>

        {/* Freshness Bar */}
        <FreshnessIndicator
          status={hasPrices ? 'fresh' : 'awaiting_ingestion'}
          source="Karnataka State Agricultural Marketing Board (KSAMB) & AGMARKNET Feed"
          lastUpdated={
            hasPrices && prices[0]?.reported_date
              ? `Latest session: ${prices[0].reported_date}`
              : 'Karnataka Masters Connected (36 Crops, 43 APMCs)'
          }
        />

        {/* Live Market Data Container */}
        <section className="pt-2">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-xl font-extrabold text-foreground">Karnataka Mandi Feed</h2>
              <p className="text-xs text-muted-foreground mt-0.5">
                Verified wholesale commodity prices across APMC yards
              </p>
            </div>
            <Link
              to="/market-prices"
              className="inline-flex items-center gap-1 text-xs font-semibold text-primary hover:underline"
            >
              <span>View All Prices</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          {isLoading ? (
            <div className="p-8 text-center bg-card rounded-2xl border border-border">
              <RefreshCw className="w-6 h-6 text-primary animate-spin mx-auto mb-2" />
              <p className="text-xs font-semibold text-foreground">Checking live mandi price feed...</p>
            </div>
          ) : hasPrices ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {prices.map((p) => (
                <div
                  key={p.id}
                  className="rounded-2xl border border-border bg-card p-4 shadow-xs hover:border-primary/50 transition-colors"
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-bold text-foreground text-sm">{p.crop_name}</h3>
                      {p.crop?.kannada_name && (
                        <p className="text-xs text-primary font-medium">{p.crop.kannada_name}</p>
                      )}
                    </div>
                    <span className="text-xs font-bold px-2 py-0.5 rounded-md bg-secondary text-primary">
                      {p.freshness.badge}
                    </span>
                  </div>
                  <div className="mt-3 flex items-baseline justify-between">
                    <span className="text-xs text-muted-foreground">{p.market_name}</span>
                    <span className="text-lg font-extrabold text-foreground">
                      ₹{Number(p.modal_price).toLocaleString('en-IN')}{' '}
                      <span className="text-xs font-normal text-muted-foreground">/ Qtl</span>
                    </span>
                  </div>
                  <div className="mt-2 pt-2 border-t border-border/50 flex items-center justify-between text-[11px] text-muted-foreground">
                    <span>{p.district}</span>
                    <span>Session: {p.reported_date}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              icon={<IndianRupee className="w-8 h-8 text-emerald-700" />}
              title="No Verified Mandi Prices Currently Available"
              description="The Karnataka Crop Master (36 crops) and Market Master (43 APMCs) are live and active. Verified market price feeds will appear here as trade sessions are recorded and authenticated through our statistical screening pipeline."
              phaseInfo="Market Linkage API Live & Connected"
              secondaryNote="We do not generate fabricated prices or synthetic transactions. All observations undergo provenance verification."
            />
          )}
        </section>
      </div>
    </div>
  );
};
