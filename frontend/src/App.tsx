import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { RootLayout } from './layouts/RootLayout';
import { DashboardPage } from './pages/DashboardPage';
import { MarketPricesPage } from './pages/MarketPricesPage';
import { SmartSellPage } from './pages/SmartSellPage';
import { BuyersPage } from './pages/BuyersPage';
import { NearbyMarketsPage } from './pages/NearbyMarketsPage';
import { KnowledgeHubPage } from './pages/KnowledgeHubPage';
import { PriceTrendsPage } from './pages/PriceTrendsPage';
import { DemandTrendsPage } from './pages/DemandTrendsPage';
import { SalePlannerPage } from './pages/SalePlannerPage';
import { AlertsPage } from './pages/AlertsPage';
import { SettingsPage } from './pages/SettingsPage';
import { ProfilePage } from './pages/ProfilePage';
import { AboutPage } from './pages/AboutPage';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<RootLayout />}>
            <Route index element={<DashboardPage />} />
            <Route path="market-prices" element={<MarketPricesPage />} />
            <Route path="smart-sell" element={<SmartSellPage />} />
            <Route path="nearby-markets" element={<NearbyMarketsPage />} />
            <Route path="buyers" element={<BuyersPage />} />
            <Route path="knowledge-hub" element={<KnowledgeHubPage />} />
            <Route path="price-trends" element={<PriceTrendsPage />} />
            <Route path="demand-trends" element={<DemandTrendsPage />} />
            <Route path="demand" element={<DemandTrendsPage />} />
            <Route path="sale-planner" element={<SalePlannerPage />} />
            <Route path="alerts" element={<AlertsPage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="profile" element={<ProfilePage />} />
            <Route path="about" element={<AboutPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
};

export default App;
