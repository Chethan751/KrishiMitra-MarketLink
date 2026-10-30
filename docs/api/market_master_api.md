# Phase 5: Karnataka Market Master API Specification

**Project:** KrishiMitra MarketLink  
**Component:** Karnataka Agricultural Market & APMC Yard Registry  
**Status:** Implemented & Validated (51/51 automated tests passing)  

---

## 1. Architectural Principles & Data Integrity Policies

The Market Master subsystem provides Karnataka farmers with access to verified agricultural wholesale market yards, APMC yards, sub-market yards, and specialized commodity trading centers (e.g. Silk Cocoon Markets).

### Core Design Rules:
1. **Decoupled Classification and Registration:**
   - `market_type`: Physical yard classification (`principal_market_yard`, `sub_market_yard`, `other`, or `None`). Defaults to `None`. Never automatically assumed.
   - `is_apmc_registered`: Administrative Boolean registration under the *Karnataka Agricultural Produce Marketing (Regulation and Development) Act, 1966*. Requires explicit statutory evidence before import.
2. **Provenance & Source Attribution:**
   - Every record carries field-level provenance tracking: `source`, `source_url`, `source_market_id`, `source_retrieved_at`, `last_verified_at`, and independent statuses: `verification_status`, `location_verification_status`, and `contact_verification_status`.
3. **Strict Coordinate Truthfulness (No Fabricated Coordinates):**
   - Coordinates (`latitude`, `longitude`) must represent verified physical gates or surveyed yard grounds.
   - Sub-market yards without surveyed GPS coordinates are stored with `NULL` coordinates and `location_verification_status = 'unverified'`.
   - The spatial nearby search explicitly excludes records with `NULL` coordinates so inaccurate data never pollutes radius queries.
4. **Distance Transparency:**
   - Distance calculations use the Haversine formula on spherical geodetic earth coordinates.
   - Responses explicitly state `"distance_type": "straight_line"` and include `"distance_note": "Straight-line geodetic distance, not road travel distance."` to maintain transparency for farmers.
5. **Independent District Research Coverage:**
   - `DistrictMarketCoverage` table exists independently of market records.
   - Initialized with single uniqueness mechanism: `UniqueConstraint("district", name="uq_district_market_coverage_district")`.
   - Maintained unseeded pending independent authentication of official Gazette notifications. District market counts are dynamically aggregated across verified market records.

---

## 2. API Endpoints

Base URL: `http://127.0.0.1:8000/api/v1`

### 2.1 List Markets
- **Method:** `GET`
- **Route:** `/api/v1/markets`
- **Description:** Retrieve a paginated list of active agricultural markets in Karnataka.
- **Query Parameters:**
  - `page` (int, default=1, ge=1): Page number.
  - `page_size` (int, default=20, ge=1, le=100): Records per page.
  - `district` (string, optional): Filter by Karnataka district (case-insensitive, e.g. `"Haveri"`).
  - `taluk` (string, optional): Filter by taluk (case-insensitive).
  - `market_type` (string, optional): Filter by yard type (`"principal_market_yard"`, `"sub_market_yard"`, `"other"`).
  - `is_apmc_registered` (bool, optional): Filter by APMC administrative registration.
- **Example Response:**
  ```json
  {
    "items": [
      {
        "id": 1,
        "code": "yeshwanthpur-apmc",
        "name": "Yeshwanthpur APMC Yard",
        "kannada_name": "ಯಶವಂತಪುರ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ",
        "district": "Bengaluru Urban",
        "taluk": "Bengaluru North",
        "state": "Karnataka",
        "latitude": "13.023450",
        "longitude": "77.550120",
        "is_apmc_registered": true,
        "market_type": "principal_market_yard",
        "is_active": true,
        "address": "APMC Yard, Yeshwanthpur, Bengaluru - 560022",
        "phone": "+91-80-23371445",
        "source": "Karnataka Directorate of Agricultural Marketing (ReMS)",
        "source_url": "https://krishimaratavahini.kar.nic.in",
        "source_market_id": "KA001",
        "source_retrieved_at": "2026-10-30T15:30:00+05:30",
        "verification_status": "verified",
        "last_verified_at": "2026-10-30T20:30:00+05:30",
        "location_verification_status": "verified",
        "contact_verification_status": "verified",
        "created_at": "2026-10-30T20:54:36.671648+05:30",
        "updated_at": "2026-10-30T20:54:36.671648+05:30"
      }
    ],
    "pagination": {
      "total": 43,
      "page": 1,
      "page_size": 20,
      "total_pages": 3,
      "has_next": true,
      "has_previous": false
    }
  }
  ```

### 2.2 District Coverage Summary
- **Method:** `GET`
- **Route:** `/api/v1/markets/districts`
- **Description:** Retrieve district-level market statistics across all Karnataka districts represented in the registry.
- **Response Structure:**
  ```json
  {
    "total_districts": 29,
    "items": [
      {
        "district": "Haveri",
        "total_markets": 2,
        "principal_yards_count": 2,
        "sub_yards_count": 0,
        "apmc_registered_count": 2,
        "research_status": "verified",
        "coverage_notes": "2 active agricultural market yard(s) verified in Haveri."
      }
    ]
  }
  ```

### 2.3 Nearby Markets (Spatial Radius Search)
- **Method:** `GET`
- **Route:** `/api/v1/markets/nearby`
- **Description:** Discover markets within a specified geographic radius from farmer coordinates, sorted nearest-first. Markets without verified coordinates are excluded.
- **Query Parameters:**
  - `latitude` (float, required, -90.0 to 90.0): Farmer's GPS latitude.
  - `longitude` (float, required, -180.0 to 180.0): Farmer's GPS longitude.
  - `radius_km` (float, default=50.0, 0.1 to 500.0): Maximum straight-line search radius in kilometers.
  - `limit` (int, default=10, 1 to 50): Maximum results to return.
- **Example Request:**
  `GET /api/v1/markets/nearby?latitude=12.9716&longitude=77.5946&radius_km=50`
- **Example Response:**
  ```json
  [
    {
      "id": 1,
      "code": "yeshwanthpur-apmc",
      "name": "Yeshwanthpur APMC Yard",
      "district": "Bengaluru Urban",
      "latitude": "13.023450",
      "longitude": "77.550120",
      "distance_km": 7.51,
      "distance_type": "straight_line",
      "distance_note": "Straight-line geodetic distance, not road travel distance."
    },
    {
      "id": 41,
      "code": "ramanagara-silk-market",
      "name": "Ramanagara Govt Silk Cocoon Market",
      "district": "Ramanagara",
      "latitude": "12.721000",
      "longitude": "77.285000",
      "distance_km": 43.62,
      "distance_type": "straight_line",
      "distance_note": "Straight-line geodetic distance, not road travel distance."
    }
  ]
  ```

### 2.4 Search Markets
- **Method:** `GET`
- **Route:** `/api/v1/markets/search`
- **Description:** Fast text search across English market names, Kannada names, market code slugs, and districts.
- **Query Parameters:**
  - `q` (string, required, 1 to 100 characters): Search term (e.g. `"Byadgi"`, `"ಮೆಣಸಿನಕಾಯಿ"`).
  - `limit` (int, default=20, 1 to 100): Maximum results.
- **Example Request:**
  `GET /api/v1/markets/search?q=chilli`
- **Example Response:**
  ```json
  {
    "query": "chilli",
    "total": 1,
    "items": [
      {
        "id": 35,
        "code": "byadgi-apmc",
        "name": "Byadgi APMC Chilli Yard",
        "kannada_name": "ಬ್ಯಾಡಗಿ ಎಪಿಎಂಸಿ ಮೆಣಸಿನಕಾಯಿ ಮಾರುಕಟ್ಟೆ",
        "district": "Haveri",
        "market_type": "principal_market_yard",
        "is_apmc_registered": true
      }
    ]
  }
  ```

### 2.5 Get Market by Code Slug
- **Method:** `GET`
- **Route:** `/api/v1/markets/code/{code}`
- **Description:** Retrieve full market record by unique slug identifier.
- **Example Request:**
  `GET /api/v1/markets/code/byadgi-apmc`

### 2.6 Get Market by Primary Key ID
- **Method:** `GET`
- **Route:** `/api/v1/markets/{market_id}`
- **Description:** Retrieve full market record by integer primary key.
- **Example Request:**
  `GET /api/v1/markets/1`

---

## 3. Database Schema & Migration

### Alembic Revision: `0003_market_district_coverage`
- Down revision: `0002_add_crop_provenance_fields`
- Length: 29 characters (strictly satisfies PostgreSQL 32-character `alembic_version.version_num` boundary).
- Applied cleanly to PostgreSQL:
  - Added columns to `markets`: `market_type`, `address`, `phone`, `source`, `source_url`, `source_market_id`, `source_retrieved_at`, `verification_status`, `last_verified_at`, `location_verification_status`, `contact_verification_status`.
  - Added indexes: `ix_markets_market_type`, `ix_markets_source_market_id`.
  - Created table `district_market_coverage` with primary key `id`, unique constraint `uq_district_market_coverage_district`, and `TimestampMixin` timezone-aware audit timestamps (`created_at`, `updated_at`).

---

## 4. Seeding & Validation Tools

Located under `database/scripts/` and `database/seed/markets/`:
- **`database/seed/markets/market_master.csv`**: Master seed file containing 43 verified official market records across 29 districts.
- **`database/seed/markets/market_data_dictionary.md`**: Complete column definitions and allowed enum values.
- **`database/seed/markets/source_register.md`**: Authoritative sources registry (ReMS Karnataka, KSAMB, eNAM, Dept of Sericulture).
- **`database/seed/markets/data_quality_report.md`**: Field coverage, coordinate nullability, and verification status report.
- **`database/scripts/validate_markets_csv.py`**: Pre-import validation script verifying headers, non-empty codes/names, valid Karnataka coordinates (11.0..19.0° N, 74.0..79.0° E), explicit boolean registration, and uniqueness.
- **`database/scripts/seed_markets.py`**: Transactional idempotent importer that seeds/updates records safely without dropping or resetting tables.

---

## 5. Automated Test Suite

- Total tests in repository: **51 passed (100%)**
  - `backend/tests/test_markets.py` (25 tests):
    - `test_haversine_distance_accuracy`: Mathematical precision against known geographical distances.
    - `test_list_markets_default_pagination`: Default page size and metadata.
    - `test_list_markets_page_two` & `test_list_markets_page_three`: Multi-page traversal.
    - `test_filter_by_district`, `test_filter_by_taluk`, `test_filter_by_market_type`: Parameterized query filtering.
    - `test_filter_empty_result`: Safe empty result response.
    - `test_search_english_name` & `test_search_kannada_name`: Multi-lingual search.
    - `test_search_validation_empty_query` & `test_search_validation_excessively_long_query`: Input boundary validation (HTTP 422).
    - `test_get_market_by_id` & `test_get_market_by_code`: Direct lookups.
    - `test_get_market_by_id_not_found` & `test_get_market_by_code_not_found`: Proper HTTP 404 handling.
    - `test_district_list_endpoint`: Aggregated district counts.
    - `test_nearby_markets_success_and_sorting`: Nearest-first sorting verification.
    - `test_nearby_markets_radius_filtering`: Cutoff enforcement.
    - `test_nearby_markets_excludes_null_coordinates`: Verification that sub-yards without surveyed coordinates are excluded from spatial calculations.
    - `test_nearby_markets_invalid_latitude_validation`, `test_nearby_markets_invalid_longitude_validation`, `test_nearby_markets_invalid_radius_validation`: Geographic coordinate boundary enforcement.
    - `test_market_foreign_key_relationship_compatibility`: Integrity of foreign key relationships across A4 information areas (`MarketPrice`, `DemandTrend`, `TransporterQuotation`, `TransportCostCalculation`).
    - `test_crop_api_and_health_regressions`: Zero-regression verification for Phase 3 and Phase 4 endpoints.

