# KrishiMitra MarketLink

KrishiMitra MarketLink is an agricultural market linkage and decision-support platform tailored for farmers across Karnataka. The platform connects farmers with transparent market price intelligence, demand trends, verified local buyers, and transportation options, empowering them to make optimal selling decisions based on produce quantity and harvest timing.

## Project Scope
1. **Market Prices**: Timely, transparent APMC and local market mandi price tracking across Karnataka.
2. **Demand Trends**: Visual analysis of crop demand patterns and price movements to assist in timing sales.
3. **Nearby Buyers**: Connecting farmers with verified local and regional buyers, traders, and aggregators.
4. **Transportation**: Logistics and transport coordination options to streamline produce delivery from farm gate to market.
5. **Farmer Decision Support (Smart Sell Advisor)**: Farmer-entered produce quantity and selling timing to provide personalized sale planning and recommendations.

## Future Vision & Key Features
- **Karnataka-Wide Expansion**: Multilingual support in Kannada (ಕನ್ನಡ) and English.
- **Mobile-First & Low-Bandwidth Operation**: Optimized for rural network conditions with offline cached data and freshness indicators.
- **Smart Sell Advisor & Buyer Offers**: Actionable recommendations, price comparison, and direct buyer offer matching.
- **Consent-Based SMS Notifications**: Integrated updates via MSG91 for price alerts, advisory tips, and offers with strict consent management and opt-out support.

## Planned Technology Stack
- **Frontend**: React, TypeScript, Vite, Tailwind CSS
- **Data Visualization**: Recharts
- **Maps & Logistics**: OpenStreetMap-compatible mapping and routing services
- **Backend**: Python, FastAPI, SQLAlchemy, Alembic
- **Database**: PostgreSQL
- **SMS & Alerts**: MSG91 (consent-based, approved templates, delivery logs, opt-out support)
- **Testing**: Vitest & React Testing Library (Frontend), pytest (Backend)

## Development Roadmap
- **Phase 1: Project Initialization & Architecture Design** (Current)
  - Directory structure setup and foundational placeholder configurations.
- **Phase 2: Backend Core & Database Setup**
  - Database schema definitions (PostgreSQL + SQLAlchemy + Alembic), API design, and core services.
- **Phase 3: Market Data Ingestion & Pricing Engine**
  - Data ingestion pipelines for market prices and trend analysis.
- **Phase 4: Frontend Application & Mobile-First UI**
  - Bilingual interface (Kannada & English), offline caching, dashboard, and visualization with Recharts.
- **Phase 5: Logistics, Buyer Marketplace & Smart Sell Advisor**
  - Buyer directory, OpenStreetMap integration for transport routing, and decision advisory algorithms.
- **Phase 6: SMS Notifications & Integrations**
  - MSG91 integration with consent validation and delivery audit logs.
- **Phase 7: Testing, Hardening & Deployment**
  - Comprehensive unit/integration testing (pytest, Vitest) and production deployment setup.
