# KrishiMitra MarketLink (ಕೃಷಿಮಿತ್ರ ಮಾರ್ಕೆಟ್‌ಲಿಂಕ್)

KrishiMitra MarketLink is a production-grade agricultural market intelligence, decision-support, and buyer discovery platform tailored for farmers across Karnataka. The platform connects farmers with transparent market price intelligence, demand trends, verified local buyers, and commercial market opportunities.

---

## Current Architecture & Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, TanStack React Query v5, Recharts, Lucide Icons
- **Backend**: Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2.0 ORM, Alembic
- **Database**: PostgreSQL 18 with relational integrity constraints and partial indexes
- **Testing**:
  - Backend: `pytest` (226 tests passing, 100%)
  - Frontend: `vitest` + React Testing Library + jsdom (35 tests passing, 100%)
- **Data Governance**: Strict verified-source lineage, AGMARKNET integration, zero fabricated entities, farmer telephone privacy protection, and immutable administrative audit logging.

---

## Core Capabilities & Implemented Modules

### 1. Market Price Intelligence (Phases 3–6.3)
- Canonical Master Records: 36 canonical Karnataka crops and 43 APMC market yards.
- Authentic Source Integration: Direct ingestion from official data.gov.in AGMARKNET Karnataka commodity resource (`9ef84268-d588-465a-a308-a864a43d0070`).
- Statistical Anomaly Detection: Non-parametric median and Interquartile Range (IQR Tukey's fence) outlier screening.
- Price Verification Pipeline: Verification review queue (`pending_verification`, `verified`, `flagged_anomaly`, `superseded`).

### 2. Demand Trends Intelligence (Phase 7)
- Aggregate daily volume arrivals and modal price metrics.
- Visual trend curves (Price vs. Volume), district coverage audit, and market comparison dashboards.
- Authentic data invariants: Never describes single observations as trends or interprets missing data as zero demand.

### 3. Nearby Buyers & Buyer Discovery (Phase 8)
- **Authentic Karnataka Data Research**: Synthesized documentation and sources for KSAMB APMC licensed traders, ReMS UMP participants, SFAC/NABARD FPOs, HOPCOMS, CAMPCO, and FoSCoS FSSAI food processors.
- **Self-Registration with Verification Gateway**: Public registration generates canonical identifiers (`BYR-<DIST3>-<HEX4>`) and defaults strictly to `pending_verification` (`is_verified = False`).
- **Administrative Review Console**: Role-based access control (`admin`, `market_officer`, `apmc_secretary`) to review, verify with badges (`APMC Licensed Trader`, `FPO Direct Procurer`, etc.), or reject with mandatory non-empty reasons.
- **Crop-Wise Matching**: Composable filtering by canonical `crop_id`, `crop_code`, variety, and district.
- **Nearby Geolocation Search**: Haversine straight-line distance calculations explicitly labeled as `"Straight-line distance (Haversine)"` with honest district/taluk fallbacks when GPS is omitted.
- **Farmer Enquiries & Privacy Protection**: Commercial purchase enquiries with explicit telephone privacy consent checkboxes. Phone numbers are masked unless consented.
- **Buyer Inbox & Indicative Offers**: Authenticated buyers can review farmer supply and submit indicative price offers.

---

## Development & Test Execution

### Backend (FastAPI + PostgreSQL)
```powershell
# Activate Python virtual environment
.\.venv\Scripts\Activate.ps1

# Run database migrations
alembic upgrade head

# Run backend tests
.\.venv\Scripts\pytest backend\tests

# Start development server
uvicorn backend.app.main:app --reload --port 8000
```

### Frontend (React + Vite)
```powershell
cd frontend

# Run test suite
npm test

# Build production bundle
npm run build

# Start frontend dev server
npm run dev
```

---

## Project Status & Milestones

- **Phase 1: Project Foundation & Architecture** — Completed
- **Phase 2: Database & Backend Foundation** — Completed
- **Phase 3: Crop Master (36 canonical Karnataka crops)** — Completed
- **Phase 4: Market Master (43 Karnataka APMC markets)** — Completed
- **Phase 5: Market Price Models & APIs** — Completed
- **Phase 6: Price Ingestion Engine & CLI Orchestrator** — Completed
- **Phase 7: Demand Trends Intelligence** — Completed
- **Phase 8: Nearby Buyers & Buyer Discovery (Subphases 8.1–8.9)** — **Completed**
