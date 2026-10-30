# Project Status: KrishiMitra MarketLink

**Current Status:** Phase 8 Completed — Nearby Buyers & Buyer Discovery (Branch: `feature/buyer-discovery`)

---

## Phase 8 Implementation Summary: Nearby Buyers & Buyer Discovery (Subphases 8.1–8.9)

### 1. Module Scope & Governance
- **Branch**: `feature/buyer-discovery`
- **Database Migration**: `database/migrations/versions/0006_buyer_discovery_enquiries.py` applied cleanly on PostgreSQL 18.
- **Verification Invariant**: Strictly zero fabricated buyer identities, contact details, or purchase offers. Self-registered entities default to `pending_verification` (`is_verified = False`).
- **Privacy Enforcement**: Farmer mobile phone privacy consent gate; phone numbers are masked unless explicit consent is granted.
- **Geolocation Honesty**: Haversine distance calculations explicitly labeled as `"Straight-line distance (Haversine)"` with honest district/taluk fallbacks (`distance_km = null`) when GPS is omitted.

### 2. Delivered Components
- **Subphase 8.1 (Source Research)**:
  - `docs/phase8/phase8_1_buyer_source_research.md`
  - `docs/phase8/phase8_1_source_comparison.csv`
  - `docs/phase8/phase8_1_data_availability_matrix.md`
- **Subphase 8.2 (Database Design & Models)**:
  - Models: `Buyer`, `BuyerCrop`, `BuyerVerificationDocument`, `BuyerMarketCoverage`, `BuyerAuditLog`, `FarmerEnquiry`, `BuyerEnquiryResponse`.
  - Migration: `0006_buyer_discovery_enquiries.py`.
  - Documentation: `docs/phase8/phase8_2_database_design.md`.
- **Subphases 8.3–8.7 (Backend Services, Repositories & APIs)**:
  - Schemas: `backend/app/schemas/buyer.py`, `backend/app/schemas/enquiry.py`.
  - Repositories: `backend/app/repositories/buyer_repository.py`, `backend/app/repositories/enquiry_repository.py`.
  - Services: `backend/app/services/buyer_service.py`, `backend/app/services/enquiry_service.py`.
  - Routes: `backend/app/api/routes/buyers.py`, `backend/app/api/routes/enquiries.py`.
- **Subphase 8.8 (Frontend Discovery & Management UI)**:
  - Types: `frontend/src/types/buyer.ts`, `frontend/src/types/enquiry.ts`.
  - Services: `frontend/src/services/buyerService.ts`, `frontend/src/services/enquiryService.ts`.
  - Pages:
    - `frontend/src/pages/BuyersPage.tsx`
    - `frontend/src/pages/BuyerRegistrationPage.tsx`
    - `frontend/src/pages/BuyerVerificationPage.tsx`
    - `frontend/src/pages/FarmerEnquiriesPage.tsx`
    - `frontend/src/pages/BuyerEnquiriesPage.tsx`
  - Navigation: Updated `frontend/src/components/landing/Navbar.tsx` and `frontend/src/App.tsx`.
- **Subphase 8.9 (Testing, Security & Quality Audit)**:
  - Backend pytest: **226/226 passed** (100% across 16 test suites).
  - Frontend vitest: **35/35 passed** (100% across 5 test suites).
  - Frontend build: **Passed** (`tsc -b && vite build` succeeded in 25.62s).
  - Documentation:
    - `docs/phase8/phase8_3_buyer_registration.md`
    - `docs/phase8/phase8_4_buyer_verification.md`
    - `docs/phase8/phase8_5_crop_wise_discovery.md`
    - `docs/phase8/phase8_6_nearby_buyer_search.md`
    - `docs/phase8/phase8_7_farmer_enquiries.md`
    - `docs/phase8/phase8_8_api_frontend_integration.md`
    - `docs/phase8/phase8_9_testing_and_security_audit.md`
    - `docs/phase8/phase8_completion_report.md`

---

## Phase 7 Implementation Summary: Demand Trends Intelligence

- **Database Migration**: `0005_demand_trends_and_arrivals.py` introducing `market_demand_aggregates` and `market_arrivals`.
- **Service & Calculation Layer**: `DemandIntelligenceService` with volume aggregation, modal price calculations, and multi-market comparison.
- **Frontend Intelligence**: `frontend/src/pages/DemandTrendsPage.tsx` with Recharts volume vs. price visualization, district coverage audits, and authentic Karnataka market comparisons.
- **Backend Tests**: 17 tests in `test_demand_intelligence.py` validating data invariants and trend integrity.

---

## Phase 6.3E Implementation Summary: End-to-End Integration Verification & Master Reconciliation

### 1. Verification Scope & Findings
- **Integration Test Suite ([`backend/tests/test_integration_phase6_3e.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/tests/test_integration_phase6_3e.py))**:
  - Validated end-to-end flow from offline ingestion to public and admin API endpoints.
  - Verified that observations in `pending_verification` strictly yield 0 records across all farmer-facing public endpoints (`/api/v1/prices`, `/api/v1/prices/latest`, `/api/v1/prices/latest/crop/{code}`).
  - Verified that unverified observations are accessible through the internal administrative review queue (`/api/v1/prices/review/queue`).
  - Verified that statistical price anomalies are flagged (`flagged_anomaly`), hidden from public farmer queries, and retained for review with explanatory context.
  - Verified that the freshness engine strictly calculates elapsed days from the reported trade date (`reported_date`), guaranteeing that cached prices retrieved today are never falsely labeled "fresh".
  - Verified that superseded historical observations are strictly excluded from public price listings.

### 2. Authentic Karnataka Master Reconciliation ([`docs/audits/phase6_3e_karnataka_master_reconciliation.csv`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/docs/audits/phase6_3e_karnataka_master_reconciliation.csv))
- Comprehensive line-by-line categorization of all 540 live Karnataka records from data.gov.in:
  - **Rejection Breakdown:** 272 `UNMAPPED_COMMODITY` (50.4%), 245 `UNMAPPED_MARKET` (45.4%), 23 `AMBIGUOUS_COMMODITY` (4.2%).
  - **Identified Existing Master Format Variations:**
    - Commodities: `Paddy(Common)` $\to$ `rice`, `Ragi(Finger Millet)` $\to$ `ragi`, `Green Gram(Moong)(Whole)` $\to$ `green_gram`, `Red gram/Arhar/Tur(whole)` $\to$ `tur`, `Black Gram(Urd Beans)(Whole)` $\to$ `black_gram`, `Sunflower/Sunflower Seed` $\to$ `sunflower`, `Foxtail Millet(Navane)` $\to$ `minor_millet`.
    - Markets: Upstream "APMC" suffix variations on existing master yards: `Davangere APMC`, `Kalaburagi APMC`, `Shimoga APMC`, `APMC Hubballi`, `Ballari APMC`, `Gadag APMC`, `Vijayapura APMC`, `Mandya APMC`, `Ranebennur APMC`, `Bagalkot APMC`, `Chamarajanagar APMC`, `Arasikere APMC`.
  - **Identified Secondary Karnataka APMC Yards for Phase 7 Expansion:** `K.R. Pet APMC` (Mandya), `Bangarpet APMC` (Kolar), `Bagepalli APMC` (Chikkaballapura), `Doddaballapur APMC` (Bengaluru Rural), `Bantwala APMC` (Dakshina Kannada), `Basava Kalayana APMC` (Bidar), `Gundlupet APMC` (Chamarajanagar), `Kumta APMC`, `Siddapur APMC`, `Yellapur APMC` (Uttara Kannada), etc.
  - **Identified Major Commercial Crops for Phase 7 Master Expansion:** `Onion`, `Cauliflower`, `Cabbage`, `Brinjal`, `Ladies Finger`, `Carrot`, `Beetroot`, `Capsicum`.
  - Full report delivered: [`docs/phase6/phase6_3e_integration_verification.md`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/docs/phase6/phase6_3e_integration_verification.md).

### 3. Verification Metrics & Invariants
- Total backend test suite: **171 out of 171 passed (100%)**.
- Database schema drift check (`alembic check`): **0 new upgrade operations detected**.
- PostgreSQL database counts intact: **36 Crops, 43 Markets, 0 Market Prices** (zero fabricated records).
- Ready for Phase 7 authorization.

---

## Phase 6.3D Implementation Summary: Ingestion Orchestrator & CLI

### 1. Ingestion Orchestrator Architecture ([`backend/app/jobs/ingest_prices.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/jobs/ingest_prices.py))
- **`run_ingestion_job()`**:
  - Connects the complete ingestion pipeline in sequence:
    $$\text{Source Client / Offline Reader} \longrightarrow \text{Parser} \longrightarrow \text{Anomaly Screener} \longrightarrow \text{Database Loader} \longrightarrow \text{PostgreSQL}$$
  - **Live Mode (`--mode live`)**:
    - Queries the official data.gov.in AGMARKNET Karnataka commodity resource via `OgdApiClient`.
    - Supports pagination, exponential backoff, HTTP 429 `Retry-After`, and transient HTTP 5xx recovery.
    - Requires authenticated API access; fails clearly when `OGD_API_KEY` is unconfigured.
  - **Offline Mode (`--mode offline --file PATH`)**:
    - Deterministically parses local CSV or JSON seed files via `OfflinePriceReader`.
    - Validates file existence, non-emptiness, and UTF-8 encoding.
    - Avoids double-parsing: directly consumes `valid_records` emitted by the reader.
  - **Date Filtering (`--date YYYY-MM-DD`)**:
    - Granular trade session date filtering in both live and offline modes.
  - **Dry-Run Mode (`--dry-run`)**:
    - Executes end-to-end retrieval, validation, entity resolution, anomaly screening, and duplicate detection.
    - Accurately reports prospective inserts while guaranteeing zero mutations to PostgreSQL.
  - **Error Handling & Observability**:
    - Never masks network, authentication, or parsing failures as empty successful runs.
    - Masks and redacts credentials across all log messages, URLs, and exception text using `redact_secrets()`.
    - Manages database sessions safely (`try ... finally: db.close()`).
- **`IngestionJobSummary`**:
  - Pydantic model tracking: `execution_id`, `execution_mode`, `execution_started_at`, `execution_completed_at`, `source_name`, `total_records`, `valid_records`, `resolved_records`, `inserted_records`, `duplicate_records`, `flagged_anomalies`, `rejected_records`, `unresolved_crops`, `unresolved_markets`, `failed_batches`, `dry_run`, `status`, `error_message`.
- **CLI & Scheduler Readiness**:
  - Callable as `python -m backend.app.jobs.ingest_prices` with standard arguments.
  - Formatted ASCII summary table or machine-readable JSON output (`--json-output`).
  - Standard exit codes: 0 (success), 1 (pipeline/network/database failure), 2 (argument error) for Windows Task Scheduler and cron compatibility.

### 2. Automated Test Suite ([`backend/tests/test_ingest_prices_job.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/tests/test_ingest_prices_job.py))
- 15 unit tests covering:
  - Offline CSV execution, entity resolution, and database persistence.
  - Offline JSON execution and persistence.
  - Session date filtering.
  - Live mode missing API key failure handling.
  - Live mode mocked successful retrieval and parsing.
  - Dry-run verification (0 rows added to PostgreSQL).
  - Anomaly detection integration and database flagging.
  - Multi-run duplicate reporting and idempotency.
  - Invalid record rejection and accounting.
  - Database commit failure handling and rollback.
  - Secret redaction across audit summary and logs.
  - CLI argument validation (missing file in offline mode, invalid date format).
  - CLI `--json-output` machine-readable output.
  - ASCII summary table formatter.
- Backend test suite total: **167 out of 167 passed (100%)**.
- Database schema drift check (`alembic check`): **0 new upgrade operations detected**.
- PostgreSQL database counts intact: **36 Crops, 43 Markets, 0 Market Prices** (zero fabricated records).

---

## Phase 6.3C Implementation Summary: Statistical Price Anomaly Detection

### 1. Statistical Screener Architecture ([`backend/app/ingestion/anomaly.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/ingestion/anomaly.py))
- **`PriceAnomalyScreener`**:
  - Implements non-parametric median and Interquartile Range ($\text{IQR} = Q_3 - Q_1$) Tukey's fence outlier screening.
  - Does not assume normal price distributions across commodities.
  - Enforces a configurable spread floor (`min_spread_percentage = 0.10`, 10% of median) to prevent zero-IQR false positives on stable price series while catching genuine price spikes.
  - Configurable historical lookback window (`window_days`, default 30 days) querying verified observations strictly preceding the candidate's reported date.
  - Configurable minimum sample size (`min_sample_size`, default 5).
  - Distinguishes under-sampled historical baselines (`insufficient_history=True`) from confirmed statistical outliers.
  - Enforces crop and APMC market yard isolation so pricing distributions never cross-contaminate.
  - Respects cultivar variety and commercial grade compatibility (`match_variety=True`, `match_grade=True`).
  - Filters out unverified, pending, flagged, and superseded records (`superseded_by_id IS NULL`, `verification_status == 'verified'`).
  - Safely sanitizes non-positive, null, and non-numeric historical entries, preventing division-by-zero.
- **`AnomalyScreeningResult`**:
  - Structured Pydantic result containing: `is_anomaly`, `anomaly_type` (`high_price`/`low_price`/`invalid_price`), `anomaly_reason`, `insufficient_history`, `sample_size`, `median_price`, `q1_price`, `q3_price`, `iqr`, `effective_iqr`, `lower_threshold`, `upper_threshold`, `window_days`, `recommended_status`, `audit_note`.
- **Verification Lifecycle Safety**:
  - Observations passing screening **never** auto-promote to `verified`; they retain `pending_verification`.
  - Anomalous observations transition to `flagged_anomaly` with detailed, auditable diagnostic reasons.
  - Pre-existing states (e.g. `rejected`, `superseded`) are preserved.
- **Loader Integration ([`backend/app/ingestion/loader.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/ingestion/loader.py))**:
  - Accepts optional `screener` in constructor or `load_records()`.
  - Retains genuine price spikes in `market_prices` with `verification_status = 'flagged_anomaly'` and `anomaly_reason` populated for administrative review via `PriceRepository.get_review_queue()`. Never silently drops observations.
  - Tracks `flagged_anomalies` in `IngestionLoaderResult`.
  - Supports dry-run evaluation.

### 2. Automated Test Suite ([`backend/tests/test_price_anomaly.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/tests/test_price_anomaly.py))
- 17 unit tests covering:
  - Normal observation screening preserving `pending_verification`.
  - High-price anomaly detection with descriptive explanation.
  - Low-price anomaly detection with descriptive explanation.
  - Insufficient sample handling (minimum 5 required, distinguished from outliers).
  - Zero historical records handling.
  - Crop baseline isolation.
  - APMC market baseline isolation.
  - Variety and commercial grade compatibility (Hybrid vs Local, Super vs FAQ).
  - NULL variety matching (`variety=None`).
  - Exclusion of superseded, pending, and unverified records from baseline.
  - Null, zero, negative, and invalid historical values safety.
  - Candidate non-positive price validation.
  - Stable price series ($\text{IQR} = 0$) spread-floor protection and genuine spike detection.
  - Existing verification state preservation (`rejected` preserved).
  - Genuine price spikes retained in PostgreSQL and queryable via admin review queue.
  - Dry-run screening with `PriceIngestionLoader`.
  - Numerical parameter validation in constructor.
- Backend test suite total: **152 out of 152 passed (100%)**.
- Database schema drift check (`alembic check`): **0 new upgrade operations detected**.
- PostgreSQL database counts intact: **36 Crops, 43 Markets, 0 Market Prices** (zero fabricated records).

---

## Phase 6.3B Implementation Summary: Database Ingestion Loader

### 1. Ingestion Loader Architecture ([`backend/app/ingestion/loader.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/ingestion/loader.py))
- **`PriceIngestionLoader`**:
  - Accepts validated `ParsedPriceRecord` objects from upstream parser or offline reader.
  - Resolves canonical `crop_code` $\to$ active `Crop.id` and `market_code` $\to$ active `Market.id`.
  - Rejects inactive or unmapped master codes, routing them to `IngestionExceptionHandler` as `UNRESOLVED_CROP_CODE` or `UNRESOLVED_MARKET_CODE`.
  - Preserves verbatim source titles, market names, trade dates, units, and original source references.
  - Preserves variety and grade nullability faithfully without injecting synthetic values.
  - New observations default to `verification_status = 'pending_verification'`.
  - Employs savepoints (`db.begin_nested()`) around individual record insertions to cleanly isolate integrity conflicts without corrupting the parent transaction.
  - Executes in configurable transactional batches (default: 100) with automatic rollback on unhandled batch commit failures.
  - Dry-run mode (`dry_run=True`) validates and resolves without modifying database state.
- **`IngestionLoaderResult`**:
  - Structured Pydantic summary providing: `total_records`, `resolved_records`, `inserted_records`, `duplicate_records`, `rejected_records`, `unresolved_crops`, `unresolved_markets`, `failed_batches`, `dry_run`.

### 2. Idempotency & Uniqueness Invariant Enforcement
- Correctly differentiates two distinct database uniqueness constraints:
  1. `uq_market_price_daily_source`: `UNIQUE (crop_id, market_id, variety, reported_date, source)` when variety is present.
  2. `uq_market_price_null_variety`: Partial unique index on `(crop_id, market_id, reported_date, source) WHERE variety IS NULL` when variety is `None`.
- Dual-layer deduplication:
  - In-memory intra-batch deduplication via `seen_keys` set to prevent collisions within a single payload.
  - Pre-insertion database query check (`_is_database_duplicate`) matching exact variety nullability.
  - Secondary savepoint insulation handling unexpected concurrent database collisions.

### 3. Automated Test Suite ([`backend/tests/test_ingestion_loader.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/tests/test_ingestion_loader.py))
- 17 unit tests covering:
  - Successful record insertion and field integrity.
  - Initial verification status default (`pending_verification`) and override behavior.
  - Crop master resolution failure and inactive crop rejection.
  - Market master resolution failure and inactive market rejection.
  - Null variety uniqueness invariant and duplicate detection (`uq_market_price_null_variety`).
  - Non-null variety uniqueness and distinct cultivar differentiation.
  - Intra-batch duplicate prevention.
  - Multi-run bulk idempotency across identical payloads.
  - Dry-run validation and duplicate reporting without database mutation.
  - Batch transaction chunking and rollback on commit failure.
  - Invalid batch size parameter validation.
  - Empty payload handling.
  - Verbatim source provenance preservation (units, titles, source URLs, raw reference IDs).
- Backend test suite total: **135 out of 135 passed (100%)**.
- Database schema drift check (`alembic check`): **0 new upgrade operations detected**.
- PostgreSQL database counts intact: **36 Crops, 43 Markets, 0 Market Prices** (zero fabricated records).

---

## Phase 6.3A Implementation Summary: Source Client & Offline Seed Reader

### 1. OGD API Client Implementation ([`backend/app/ingestion/client.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/ingestion/client.py))
- **`OgdApiClient`**:
  - Securely reads `OGD_API_KEY` from application configuration (`backend.app.core.config.settings`).
  - Redacts API keys across all URLs, exception strings, and log messages using `redact_secrets()`.
  - Configurable pagination (`offset`, `limit=100` by default).
  - Bounded exponential backoff with configurable `max_retries` (default: 3) and `backoff_factor` (default: 1.0).
  - Rate limiting handling: parses and respects gateway `Retry-After` header on `HTTP 429`.
  - Transient server error handling: automatically retries on `HTTP 500, 502, 503, 504`.
  - Response validation: enforces JSON format and presence of mandatory `records` list. Never silently converts failed requests into empty datasets.
  - Multi-page traversal: `fetch_all_karnataka_records()` iterates through paginated batches up to total available records.

### 2. Offline Price Reader Implementation ([`backend/app/ingestion/client.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/ingestion/client.py))
- **`OfflinePriceReader`**:
  - Supports both CSV and JSON offline seed formats.
  - Validates file existence, non-emptiness, and UTF-8 encoding.
  - Validates mandatory logical columns (`commodity`, `market`, `district`, `arrival_date`/`reported_date`, `modal_price`).
  - Preserves original trade dates, source references, and reported values.
  - Passes each observation through the canonical `parse_upstream_record()` parser.
  - Routes rejected rows to `IngestionExceptionHandler` and outputs `OfflineReadResult`.
  - Never creates synthetic prices and never treats unverified CSV data as verified automatically.

### 3. Automated Test Suite ([`backend/tests/test_ingestion_client.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/tests/test_ingestion_client.py))
- 20 unit tests covering:
  - Secret redaction in URLs and log messages.
  - Missing API key exception (`OgdAuthenticationError`).
  - Successful HTTP 200 response with Karnataka filters.
  - Pagination traversal and batch termination.
  - Empty valid response handling.
  - Malformed non-JSON and missing `records` exceptions.
  - HTTP 403 forbidden rejection.
  - HTTP 429 rate limit retry with `Retry-After` header and exhaustion.
  - HTTP 500 server error retries and exhaustion (`OgdServerError`).
  - Network timeout retries and exhaustion (`OgdTimeoutError`).
  - Missing file and empty file validation.
  - Missing mandatory CSV headers validation.
  - Successful CSV loading preserving dates, values, and units.
  - Exception routing for invalid dates, price constraint violations, and ambiguous commodities.
  - Valid JSON array and enveloped OGD JSON parsing.
  - Malformed JSON syntax handling.
- Total backend test suite: **118 out of 118 passed (100%)**.

---

## Phase 6.3 Implementation Summary: Market Price Ingestion Architecture

### 1. Step 1: Source Authentication & Empirical Testing
- **Target Resource:** data.gov.in (OGD India) Resource `9ef84268-d588-465a-a308-a864a43d0070` (*Current Daily Price of Various Commodities from various Markets (Mandi)*).
- **Security Invariant:** `OGD_API_KEY` is read strictly from environment variables or `.env`. The key is never logged, printed, or committed to version control.
- **Empirical Access Test Results:**
  - Evaluated via [`database/scripts/test_ogd_api.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/database/scripts/test_ogd_api.py).
  - Unauthenticated request: Gateway returns `HTTP 400 Bad Request` with `{"error": "Authorization field missing"}` (`X-Generator: tyk.io`).
  - Unauthorized test key: Gateway returns `HTTP 403 Forbidden` with `{"error": "Key not authorised"}`.
  - **Zero-Claim Safeguard:** In accordance with instructions, because no valid statutory API key is configured, **live automated ingestion is halted** pending official developer key registration at data.gov.in.
  - **Documentation Delivered:** [`docs/phase6/ogd_api_source_evaluation.md`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/docs/phase6/ogd_api_source_evaluation.md).

### 2. Step 2: Source-to-Master Controlled Mapping & Ingestion Exception Pipeline
- **Controlled Alias Dictionaries** ([`backend/app/ingestion/mappings.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/ingestion/mappings.py)):
  - Upstream commodity names mapped to canonical 36 `Crop.code` identifiers.
  - Explicit ambiguous commodity rejection: generic terms (`Chilli`, `Millets`, `Beans`, `Pulses`, `Oilseeds`, `Vegetables`, `Fruits`) are strictly rejected and never auto-mapped.
  - Upstream market yard titles mapped to canonical 43 `Market.code` identifiers. Generic terms (`Market`, `APMC`, `Yard`) and out-of-scope mandis are rejected.
  - Upstream district names normalized to Karnataka's canonical 31 districts.
  - Variety nullability preserved: generic cultivar tokens (`Other`, `General`, `Common`, `Local`, empty) normalize to `None`.
  - Commercial grade normalization (`FAQ`, `Medium`, `Large`, `Small`, `Grade-A`).
  - Unit normalization: strictly enforces `₹/Quintal`.
- **Parsing & Constraint Validation Pipeline** ([`backend/app/ingestion/parser.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/ingestion/parser.py)):
  - Validates all 6 independent mathematical price check constraints (`modal > 0`, `min >= 0`, `max >= 0`, `min <= modal`, `modal <= max`, `min <= max`).
  - Parses trade arrival dates supporting `DD/MM/YYYY` and `YYYY-MM-DD`.
- **Ingestion Exception System** ([`backend/app/ingestion/exception_handler.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/ingestion/exception_handler.py)):
  - Tracks unmapped, ambiguous, and invalid observations without silent drops.
  - Exports structured diagnostic logs to [`database/seed/prices/ingestion_exceptions.csv`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/database/seed/prices/ingestion_exceptions.csv).
  - Reference dictionary: [`database/seed/prices/price_data_dictionary.md`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/database/seed/prices/price_data_dictionary.md).
- **Automated Test Suite** ([`backend/tests/test_ingestion_mappings.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/tests/test_ingestion_mappings.py)):
  - 14 comprehensive tests for mapping accuracy, ambiguity prevention, constraint enforcement, and exception logging.
  - Backend test suite total: **98 out of 98 tests passed (100%)**.

---

## Phase 6.2 Implementation Summary: Market Price API

### 1. Architectural Components Delivered
- **Pydantic Schemas** ([`backend/app/schemas/price.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/schemas/price.py)):
  - `MarketPriceBase`, `MarketPriceResponse`, `PriceListResponse`, `PricePaginationMetadata`
  - `PriceCropBrief`, `PriceMarketBrief`
  - `PriceFreshnessResponse` (with dynamic status, badge, Kannada label, and elapsed days)
  - `PriceComparisonItem`, `PriceComparisonResponse`
  - `PriceHistoricalItem`, `PriceHistoricalResponse`
- **Repository Layer** ([`backend/app/repositories/price_repository.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/repositories/price_repository.py)):
  - Parameterized multi-dimensional filtering, eager loading of crop and market relationships to eliminate N+1 queries.
  - ANSI SQL window function `ROW_NUMBER() OVER (PARTITION BY crop_id, market_id ORDER BY reported_date DESC, id DESC)` for cross-database compatibility (PostgreSQL 18 and SQLite).
  - Traversal cycle detection (`detect_lineage_cycle`) to guard multi-hop replacement chains.
- **Service Layer** ([`backend/app/services/price_service.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/services/price_service.py)):
  - Dynamic calendar-days freshness evaluation ($\le 1$ day fresh, $2\text{--}4$ days delayed, $> 4$ days stale).
  - Cross-mandi price realization comparison with commodity unit and currency compatibility invariants.
  - Historical time-series trend calculation (`min_recorded_modal`, `max_recorded_modal`, `avg_recorded_modal`).
  - Strict farmer-facing exclusion policy: quarantine `pending_verification`, `flagged_anomaly`, `rejected`, and `superseded` observations.
  - Internal review queue for market specialists.
- **API Routes** ([`backend/app/api/routes/prices.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/api/routes/prices.py)):
  - `GET /api/v1/prices`: Paginated price listing with multi-field filtering.
  - `GET /api/v1/prices/latest`: Latest verified observation per (crop, market) pair.
  - `GET /api/v1/prices/latest/crop/{crop_code}`: Cross-mandi pricing for a specific crop, sorted by modal price descending.
  - `GET /api/v1/prices/latest/market/{market_code}`: Market commodity bulletin, sorted alphabetically.
  - `GET /api/v1/prices/compare`: Cross-mandi price comparison with `is_best_price` flagging and unit mismatch validation.
  - `GET /api/v1/prices/history`: Chronological historical trends with summary statistics and date-range validation.
  - `GET /api/v1/prices/review/queue`: Administrative review queue for anomalies and pending records.
  - `GET /api/v1/prices/{price_id}`: Single observation retrieval with full provenance and relationships.
- **Automated Test Suite** ([`backend/tests/test_prices.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/tests/test_prices.py)):
  - 21 comprehensive test cases covering empty state, public exclusion invariant, windowed partitions, cross-mandi comparison, unit incompatibility errors, date range aggregations, review queue filtering, and lineage cycle detection.
  - Total test suite: **84 out of 84 passed (100%)**.

---

## Phase 6.1 Implementation Summary: Market Price Schema Foundation

### 1. Database Schema Upgrade & Provenance Extensions
The `MarketPrice` SQLAlchemy model ([`backend/app/models/price.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/backend/app/models/price.py)) has been upgraded with field-level provenance, commercial grading, arrival volumes, and bidirectional correction lineage:
- `variety`: Safely removed implicit `server_default="General"`. Unstated cultivars are now strictly `NULL` without confusing them with commodities that explicitly report a `'General'` or `'Common'` cultivar.
- `grade`: Commercial quality grade (`VARCHAR(50)`, nullable: `'FAQ'`, `'Medium'`, `'Grade-A'`).
- `currency`: ISO 4217 currency code (`VARCHAR(10)`, default `'INR'`).
- `arrival_volume`: Recorded physical commodity arrival quantity (`NUMERIC(12, 2)`, nullable).
- `arrival_unit`: Physical arrival measurement unit (`VARCHAR(30)`, default `'Tonnes'`).
- `source_url`: Direct URL or API resource identifier of source bulletin (`TEXT`, nullable).
- `source_retrieved_at`: Timestamp when source data was collected (`TIMESTAMPTZ`, nullable).
- `verification_status`: Record verification state (`VARCHAR(50)`, default `'pending_verification'`).
- `anomaly_reason`: Screening rationale if flagged by anomaly screening (`TEXT`, nullable).
- `is_correction`: Boolean flag indicating official errata (`BOOLEAN`, default `False`).
- `replaces_record_id`: Canonical backward pointer to historical record replaced by this correction (`BIGINT`, FK self-reference `ON DELETE SET NULL`).
- `superseded_by_id`: Forward pointer to newer corrective record (`BIGINT`, FK self-reference `ON DELETE SET NULL`).

### 2. Independent Mathematical Price Check Constraints
Enforced 6 independent check constraints in PostgreSQL:
1. `ck_market_price_modal_positive`: `CHECK (modal_price > 0)`
2. `ck_market_price_min_non_negative`: `CHECK (min_price IS NULL OR min_price >= 0)`
3. `ck_market_price_max_non_negative`: `CHECK (max_price IS NULL OR max_price >= 0)`
4. `ck_market_price_min_lte_modal`: `CHECK (min_price IS NULL OR min_price <= modal_price)`
5. `ck_market_price_modal_lte_max`: `CHECK (max_price IS NULL OR modal_price <= max_price)`
6. `ck_market_price_min_lte_max`: `CHECK ((min_price IS NULL OR max_price IS NULL) OR min_price <= max_price)`

### 3. Correction Lineage Cycle Safeguards
- Self-referencing check constraints:
  - `ck_market_price_no_self_supersede`: `CHECK (superseded_by_id IS NULL OR superseded_by_id != id)`
  - `ck_market_price_no_self_replace`: `CHECK (replaces_record_id IS NULL OR replaces_record_id != id)`
- Strict bidirectional consistency between `replaces_record_id` and `superseded_by_id`.

### 4. Indexing & Partial Unique Constraints
- `uq_market_price_null_variety`: Partial unique index on `(crop_id, market_id, reported_date, source) WHERE variety IS NULL` to enforce daily uniqueness when variety is unstated.
- `ix_market_prices_current_verified`: Query acceleration index on `(crop_id, market_id, reported_date DESC) WHERE superseded_by_id IS NULL AND verification_status = 'verified'`.
- `ix_market_prices_verification_status` and `ix_market_prices_replaces_record_id`.

### 5. Alembic Migration (`0004_price_provenance_integrity`)
- Migration revision: `0004_price_provenance_integrity` (31 characters $\le 32$).
- Down revision: `0003_market_district_coverage`.
- Applied cleanly via `alembic upgrade head`.
- `alembic check` confirmed model metadata and PostgreSQL schema are in 100% complete synchronization (`No new upgrade operations detected`).
- Pre-migration backup verified at: `database/krishimitra_phase6_1_backup.dump` (70,803 bytes).
- Preserved all 36 crop records, 43 market records, and all foreign key relationships with zero regressions.

### 6. Automated Test Suite
- Total tests passing: **63 out of 63 passed (100%)**
  - `backend/tests/test_price_migration_0004.py` (12 tests): Upgraded columns, variety nullability, all 6 independent mathematical price check constraints, self-supersession safeguards, partial unique index on NULL variety, canonical correction lineage, and crop/market relationships.
  - `backend/tests/test_markets.py` (25 tests)
  - `backend/tests/test_crops.py` (16 tests)
  - `backend/tests/test_database.py` (8 tests)
  - `backend/tests/test_health.py` (2 tests)

---

## Phase 5.1 Audit Summary: Market Data Integrity Audit

- **Audit Report:** [`docs/audits/phase5_market_data_audit.md`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/docs/audits/phase5_market_data_audit.md)
- **Exception Matrix:** [`docs/audits/phase5_market_data_exceptions.csv`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/docs/audits/phase5_market_data_exceptions.csv)
- **Reconciled Classifications:** 31 Principal Market Yards, 11 Sub-Market Yards, 1 Specialized Silk Cocoon Market Yard (Total: 43). Conflation of the 8 NULL coordinate sub-yards in earlier summaries resolved.
- **Reconciled Contact Numbers:** 27 verified published landline numbers matching district STD codes; 16 NULL phone numbers.
- **Kannada Script Encoding:** Binary codepoint inspection confirmed 100% authentic UTF-8 Kannada characters in PostgreSQL and CSV; console glitches identified as PowerShell CP1252 artifact.

---

## Phase 5 Implementation Summary: Karnataka Market Master API

### 1. Database Schema Extension & Provenance Fields
The `Market` SQLAlchemy model (`backend/app/models/market.py`) supports field-level provenance, decoupled classification, and strict coordinate controls:
- `market_type`: Physical yard classification (`principal_market_yard`, `sub_market_yard`, `other`, or `None`). Nullable with default `None`.
- `is_apmc_registered`: Administrative Boolean registration under the Karnataka APMC Act, 1966.
- `latitude` / `longitude`: Exact surveyed GPS coordinates. Sub-market yards without surveyed GPS coordinates are stored with `NULL` coordinates and `location_verification_status = 'unverified'`.
- `address`, `phone`: Contact information with `contact_verification_status` (`'verified'` vs `'unverified'`).
- `source`, `source_url`, `source_market_id`: Attribution to official statutory portals.
- `source_retrieved_at` & `last_verified_at`: Timestamps for collection and latest audit.

### 2. Independent District Research Coverage Model (`DistrictMarketCoverage`)
A dedicated table `district_market_coverage` tracks state-wide research progress independently of market counts:
- `id`: Integer primary key.
- `district`: Karnataka district name with single `UniqueConstraint("district", name="uq_district_market_coverage_district")`.
- `research_status`: Research state (`verified`, `pending_verification`, `not_yet_researched`, `researched_no_markets_found`).
- Maintained unseeded pending independent authentication of official Gazette notifications.

---

## Phase 4 Implementation Summary: Crop Master API

### 1. Database Schema Extension & Provenance Fields
The `Crop` SQLAlchemy model (`backend/app/models/crop.py`) supports authoritative provenance attribution and legal Kannada verification statuses (`kannada_name_verified` vs `kannada_name_user_approved_pending_source_verification`).

### 2. Alembic Migration (`0002_add_crop_provenance_fields`)
- Applied cleanly via `alembic upgrade head`. All 36 crop records preserved intact.
