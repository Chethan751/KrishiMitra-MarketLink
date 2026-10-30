# Market Prices Search, Filters & Data Accuracy Audit Report

**Date:** 2026-10-31  
**Project:** KrishiMitra MarketLink  
**Component:** Market Search, Filtering, Provenance, & Verification Engine  
**Branch:** `feature/price-ingestion`  
**Status:** Resolved & Verified  

---

## 1. Executive Summary

This comprehensive audit investigated and resolved reported inaccuracies and functional failures in the KrishiMitra MarketLink Market Prices filtering system. The root causes spanned frontend-to-backend parameter mismatches, client-side pagination truncation, district alias normalization gaps, missing date presets, and lack of HTTP 422 boundary validation.

All 5 reported problem areas:
1. Tumakuru/Tumkur market prices availability
2. Date filter correctness and presets
3. District filter canonicalization & alias handling
4. Crop filter selection and synchronicity
5. Multi-dimensional composable AND filter accuracy

have been thoroughly corrected, verified with isolated automated test suites, and validated against the production database and React UI.

---

## 2. Root Cause Analysis

### Issue 1: Client-Side Pagination Truncation in Frontend Search
- **Root Cause:** In `MarketPricesPage.tsx`, the search query input was filtered *client-side* against only the first page (20 records) retrieved from the backend. When a user searched for a crop, market, or district that fell outside the first 20 records, the table returned zero results even though records existed in the database. Furthermore, the total pagination count showed un-searched records while the table rendered an empty list.
- **Resolution:** Replaced client-side filtering with full server-side querying. The `q` keyword parameter is now passed directly through `priceService.getPrices` to FastAPI and executed in PostgreSQL via parameterized `ILIKE` clauses across crop name, market name, district, and Kannada script fields (`Crop.kannada_name`, `Market.kannada_name`).

### Issue 2: Parameter Naming Discrepancies (`date_from`/`date_to` vs `reported_date_from`/`reported_date_to`)
- **Root Cause:** The backend FastAPI route originally only bound `reported_date_from` and `reported_date_to`. Any client request sending standard `date_from` and `date_to` query parameters had them silently ignored by FastAPI's dependency injection.
- **Resolution:** Updated FastAPI routes, services, and repositories to support both `date_from`/`date_to` and `reported_date_from`/`reported_date_to` as seamless aliases.

### Issue 3: District Filtering Bypassed Canonical Market Association & Regional Aliases
- **Root Cause:** The query in `PriceRepository.list_prices` performed direct string comparison on `MarketPrice.district` (`func.lower(MarketPrice.district) == district.lower()`). This caused two critical bugs:
  1. It bypassed the associated `Market` table's canonical `district` field.
  2. It failed to resolve standard regional aliases (e.g. querying `district=Bellary` returned 0 records because records were stored under `Ballari`; querying `district=Tumkur` failed to match canonical `Tumakuru`; `Bengaluru South` failed to match `Ramanagara`).
- **Resolution:** In `PriceRepository`, district filtering now executes a SQL `JOIN` on `Market` (`MarketPrice.market_id == Market.id`) and evaluates both `Market.district` and `MarketPrice.district` against normalized target sets derived via `normalize_district` (supporting Tumkur $\leftrightarrow$ Tumakuru, Bellary $\leftrightarrow$ Ballari, Bengaluru South $\leftrightarrow$ Ramanagara, etc.).

### Issue 4: Date Filter Range Boundaries & UTC Timezone Shift
- **Root Cause:** 
  1. The UI only provided a single date input, which set both start and end dates to the exact same day, making date range discovery impossible.
  2. JavaScript's `toISOString().split('T')[0]` was used in date calculations, causing UTC date shifts (e.g., in IST UTC+5:30, dates shifted backwards to yesterday before 05:30 AM).
  3. No validation existed for inverted date ranges (`date_from > date_to`).
- **Resolution:**
  1. Implemented full date preset support in `MarketPricesPage`: Today, Yesterday, Last 7 Days, Last 30 Days, Last 3 Months, Last 6 Months, Last 1 Year, and Custom Date Range.
  2. Created `formatLocalDate(d: Date)` which extracts local `getFullYear()`, `getMonth() + 1`, and `getDate()` without UTC distortion.
  3. Enforced HTTP 422 Unprocessable Content validation when `date_from > date_to`.

### Issue 5: Crop Filter Missing Dropdown & State Desynchronization
- **Root Cause:** The UI lacked a full crop selection dropdown, offering only 8 hardcoded popular crop pills. Selecting a pill did not synchronize with the search input or update the URL query string consistently.
- **Resolution:** Added a dynamic Crop Dropdown populated directly from `Crop Master API` (`/crops`), listing all 36 canonical Karnataka crops with English and Kannada titles, synchronized with the shortcut pills and URL parameters.

### Issue 6: Tumakuru / Tiptur Coverage Investigation
- **Root Cause:** 
  1. Market Master establishes two distinct APMC yards in Tumakuru district:
     - ID 7: `tumakuru-apmc` (Tumakuru APMC Market Yard, Taluk: Tumakuru)
     - ID 8: `tiptur-apmc` (Tiptur APMC Copra Yard, Taluk: Tiptur)
  2. In the daily snapshot retrieved from data.gov.in AGMARKNET (reporting trade date `2026-10-30`), neither Tumakuru APMC nor Tiptur APMC reported active trade sessions (common on non-trading market days).
  3. When users queried for Tumakuru or Tumkur, the previous implementation failed to return historical data or resolve aliases, presenting an unhelpful empty state.
- **Resolution:** 
  - Verified that `tumakuru-apmc` and `tiptur-apmc` remain strictly separated.
  - Added full alias support: `TUMKUR`, `TUMAKURU`, `TUMKUR APMC`, `TUMAKURU APMC`, `TIPTUR`, `TIPTUR APMC` in `mappings.py`.
  - District queries for `Tumakuru` or `Tumkur` correctly filter across both markets.
  - Empty states now explicitly explain the active filters without fabricating fake data.

---

## 3. Files Modified & Added

| Layer | File Path | Nature of Changes |
| :--- | :--- | :--- |
| **Backend API** | `backend/app/api/routes/prices.py` | Added `date_from`, `date_to`, `q`, `search`, `sort_by`, `sort_order` query parameters. Enforced HTTP 422 on `date_from > date_to`. |
| **Backend Service** | `backend/app/services/price_service.py` | Added date range validation, composable filter normalization, and search parameter passthrough. |
| **Backend Repository** | `backend/app/repositories/price_repository.py` | Added `_resolve_district_targets` using `normalize_district`. Joined `Market` for canonical district filtering. Added SQL `ILIKE` text search across English & Kannada fields. Dynamic sorting. |
| **Backend Tests** | `backend/tests/test_price_filters_accuracy.py` | **NEW:** 15 isolated tests verifying crop-only, district-only, date-only, combined AND filters, alias resolution, market separation, HTTP 422, verified-only, and superseded exclusion. |
| **Frontend Service** | `frontend/src/services/priceService.ts` | Updated `PriceListParams` and `getPrices` to support `date_from`, `date_to`, `q`, `search`, `sort_by`, `sort_order`. |
| **Frontend UI** | `frontend/src/pages/MarketPricesPage.tsx` | Complete refactor: added server-side search input, Crop Master dropdown (36 crops), District Master dropdown (29 districts), 8 Date Presets, Custom Date Range, Apply Filters button, Reset Filters button, Active Filter Chips with click-to-dismiss, loading overlays, and contextual empty state. |
| **Frontend UI** | `frontend/src/pages/PriceTrendsPage.tsx` | Replaced UTC `toISOString()` with local `formatLocalDate` to eliminate timezone date distortion. |
| **Frontend Tests** | `frontend/src/pages/MarketPricesPage.test.tsx` | Expanded from 2 to 7 comprehensive integration tests covering crop pills, district select, combined filters, reset, error handling, and URL synchronization. |

---

## 4. Test Suite Counts & Verification Results

### Backend Automated Test Suite
- **Command:** `pytest backend/tests`
- **Result:** **189 Passed**, 0 Failed (100% Passing)
- **Execution Time:** ~14.8 seconds

#### Breakdown of New Filter Accuracy Tests (`test_price_filters_accuracy.py`):
1. `test_filter_crop_only`: Verified only matching crop observations return.
2. `test_filter_district_only_canonical`: Verified canonical `Tumakuru` returns both Tumakuru and Tiptur yards.
3. `test_filter_district_alias_tumkur`: Verified `Tumkur` alias normalizes to `Tumakuru` and returns matching records.
4. `test_filter_district_alias_bellary`: Verified `Bellary` alias normalizes to `Ballari`.
5. `test_tiptur_and_tumakuru_market_separation`: Verified Tumakuru APMC and Tiptur APMC can be queried independently.
6. `test_filter_date_only_range`: Verified inclusive boundaries (`reported_date >= date_from` and `<= date_to`).
7. `test_filter_market_only`: Verified single market isolation.
8. `test_filter_crop_and_district`: Verified logical AND conjunction.
9. `test_filter_crop_and_date`: Verified logical AND conjunction.
10. `test_filter_district_and_date`: Verified logical AND conjunction.
11. `test_filter_crop_district_and_date`: Verified triple filter composition.
12. `test_filter_all_filters_together`: Verified composability across crop, market, district, and date.
13. `test_invalid_date_range_422`: Verified HTTP 422 response when `date_from > date_to`.
14. `test_verified_only_visibility`: Verified unverified (`pending_verification`) records are hidden from public.
15. `test_superseded_record_exclusion`: Verified superseded corrections are hidden by default.

### Frontend Automated Test Suite
- **Command:** `npm test -- --run` (Vitest)
- **Result:** **21 Passed**, 0 Failed (100% Passing across 3 test files)
- **Execution Time:** ~15.6 seconds

### Frontend Production Build
- **Command:** `npm run build` (`tsc -b && vite build`)
- **Result:** **Zero TypeScript or rollup errors**. Distribution bundle created successfully in `dist/`.

---

## 5. Verified API Examples

### 1. Composable AND Filter (Crop + District + Date Range)
```http
GET /api/v1/prices?crop_code=ragi&district=Davanagere&date_from=2026-10-01&date_to=2026-10-31
```
**Response (HTTP 200 OK):**
```json
{
  "items": [
    {
      "id": 124,
      "crop_name": "Ragi",
      "market_name": "Davanagere APMC",
      "district": "Davanagere",
      "modal_price": 3585.00,
      "unit": "₹/Quintal",
      "reported_date": "2026-10-30",
      "verification_status": "verified",
      "crop": { "id": 3, "code": "ragi", "name": "Ragi", "kannada_name": "ರಾಗಿ" },
      "market": { "id": 10, "code": "davangere-apmc", "name": "Davanagere APMC Market Yard", "district": "Davanagere" }
    }
  ],
  "pagination": { "total": 1, "page": 1, "page_size": 20, "total_pages": 1, "has_next": false, "has_previous": false }
}
```

### 2. District Regional Alias Resolution
```http
GET /api/v1/prices?district=Bellary
```
**Response (HTTP 200 OK):**  
Resolves `Bellary` $\rightarrow$ `Ballari`, returning all 9 verified observations for Ballari APMC.

### 3. Invalid Date Range Boundary Rejection
```http
GET /api/v1/prices?date_from=2026-10-31&date_to=2026-10-01
```
**Response (HTTP 422 Unprocessable Content):**
```json
{
  "detail": "Invalid date range: date_from must be on or before date_to"
}
```

### 4. Text Search Across Kannada and English Fields
```http
GET /api/v1/prices?q=ರಾಗಿ
```
**Response (HTTP 200 OK):**  
Returns verified Ragi observations matched via Kannada Unicode name in Crop Master.

---

## 6. Tumakuru Coverage Status & Remaining Limitations

1. **Current State:**
   - Both `tumakuru-apmc` and `tiptur-apmc` are documented and registered in Market Master with correct taluks and coordinates.
   - Upstream AGMARKNET daily feeds fluctuate depending on mandi trading session schedules. On days where mandis do not publish bulletin data (such as `2026-10-30`), KrishiMitra MarketLink honestly displays an explanatory empty state explaining that no sessions were reported on that date, rather than inventing false prices.
   - Any query for `Tumakuru` or `Tumkur` is now properly supported and will immediately surface verified observations as subsequent daily feeds are ingested.
2. **Remaining Limitations:**
   - Single-day snapshot feeds from AGMARKNET only reflect mandis that held auctions and uploaded trade returns on that specific calendar date.
   - Commodities outside the 36 Phase 6 canonical crops (e.g., cabbage, cauliflower, apple) remain safely segregated in ingestion exception logs until Phase 7 expansion.

