# Project Status: KrishiMitra MarketLink

**Current Status:** Phase 6.3 In Progress — Source Authentication Evaluated & Controlled Master Mapping Validated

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
