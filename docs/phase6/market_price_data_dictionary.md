# KrishiMitra MarketLink — Phase 6: Market Price Data Dictionary (Final Approved)

**Table Name:** `market_prices`  
**Database:** PostgreSQL 18  
**Component:** Area 1 — Official Daily Agricultural Market Prices  
**Revision:** Alembic Revision `0004_price_provenance_integrity` (Target Phase 6.1 Migration)  

---

## 1. Complete Column Specification

| Column Name | SQL Type | Nullable | Default | Constraints & Foreign Keys | Description |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `BIGINT` | No | Auto-inc | `PRIMARY KEY` | Unique synthetic identifier for trade session price record. |
| `crop_id` | `INTEGER` | No | None | `FOREIGN KEY (crops.id) ON DELETE RESTRICT`, `INDEX` | Referenced KrishiMitra crop identifier. |
| `crop_name` | `VARCHAR(100)` | No | None | None | Verbatim reported crop title from regulatory source. |
| `variety` | `VARCHAR(100)` | Yes | `NULL` | None | Specific cultivar or variety (e.g. `'Hybrid'`, `'Byadgi Kaddi'`). *[Server default 'General' dropped in Migration 0004]* |
| `grade` | `VARCHAR(50)` | Yes | `NULL` | None | Commercial quality grade (e.g. `'FAQ'`, `'Medium'`, `'Grade-A'`). *[Migration 0004]* |
| `market_id` | `INTEGER` | No | None | `FOREIGN KEY (markets.id) ON DELETE RESTRICT`, `INDEX` | Referenced KrishiMitra market yard identifier. |
| `market_name` | `VARCHAR(150)` | No | None | None | Verbatim reported market/yard title. |
| `district` | `VARCHAR(100)` | No | None | `INDEX` | Karnataka district name where trade occurred. |
| `min_price` | `NUMERIC(10, 2)` | Yes | `NULL` | `CHECK (min_price >= 0)` | Minimum trade price recorded during market session. |
| `max_price` | `NUMERIC(10, 2)` | Yes | `NULL` | `CHECK (max_price >= 0)` | Maximum trade price recorded during market session. |
| `modal_price` | `NUMERIC(10, 2)` | No | None | `CHECK (modal_price > 0)` | Most common/representative trade price of the day. |
| `unit` | `VARCHAR(50)` | No | `'₹/Quintal'` | None | Standard trade pricing unit. |
| `currency` | `VARCHAR(10)` | No | `'INR'` | None | ISO 4217 currency code. *[Migration 0004]* |
| `arrival_volume` | `NUMERIC(12, 2)` | Yes | `NULL` | `CHECK (arrival_volume >= 0)` | Recorded commodity arrival quantity during trade session. *[Migration 0004]* |
| `arrival_unit` | `VARCHAR(30)` | No | `'Tonnes'` | None | Physical measurement unit for arrivals. *[Migration 0004]* |
| `source` | `VARCHAR(100)` | No | None | `INDEX` | Statutory reporting agency (e.g. `'AGMARKNET'`, `'Karnataka ReMS'`). |
| `source_url` | `TEXT` | Yes | `NULL` | None | Direct URL or API resource identifier of source bulletin. *[Migration 0004]* |
| `raw_reference_id` | `VARCHAR(150)` | Yes | `NULL` | None | Upstream regulatory batch or line identifier from source. |
| `reported_date` | `DATE` | No | None | `INDEX` | Official date on which the trade auction session took place. |
| `source_retrieved_at`| `TIMESTAMPTZ` | Yes | `NULL` | None | Precise timestamp when upstream record was fetched. *[Migration 0004]* |
| `ingestion_timestamp`| `TIMESTAMPTZ` | No | `func.now()` | None | Timestamp when record was persisted into KrishiMitra database. |
| `verification_status`| `VARCHAR(50)` | No | `'pending_verification'` | `INDEX` | State of validation (`'pending_verification'`, `'verified'`, `'flagged_anomaly'`, `'rejected'`, `'superseded'`). *[Migration 0004]* |
| `anomaly_reason` | `TEXT` | Yes | `NULL` | None | Contextual rationale if flagged by anomaly screening. *[Migration 0004]* |
| `is_correction` | `BOOLEAN` | No | `False` | None | Flag indicating an errata or revised report from regulatory market. *[Migration 0004]* |
| `replaces_record_id` | `BIGINT` | Yes | `NULL` | `FOREIGN KEY (market_prices.id) ON DELETE SET NULL` | Canonical backward pointer to historical record replaced by this correction. *[Migration 0004]* |
| `superseded_by_id` | `BIGINT` | Yes | `NULL` | `FOREIGN KEY (market_prices.id) ON DELETE SET NULL` | Forward pointer to newer corrective record. *[Migration 0004]* |

---

## 2. Table Constraints & Index Architecture

### 2.1 Uniqueness Invariant (Existing from Migration `0001`)
```sql
CONSTRAINT uq_market_price_daily_source UNIQUE (
    crop_id,
    market_id,
    variety,
    reported_date,
    source
);
```

### 2.2 Partial Unique Index for NULL Variety (Migration `0004`)
```sql
CREATE UNIQUE INDEX uq_market_price_null_variety 
    ON market_prices (crop_id, market_id, reported_date, source) 
    WHERE variety IS NULL;
```

### 2.3 Independent Mathematical Price Check Constraints (Migration `0004`)
```sql
CONSTRAINT ck_market_price_modal_positive 
    CHECK (modal_price > 0);

CONSTRAINT ck_market_price_min_non_negative 
    CHECK (min_price IS NULL OR min_price >= 0);

CONSTRAINT ck_market_price_max_non_negative 
    CHECK (max_price IS NULL OR max_price >= 0);

CONSTRAINT ck_market_price_min_lte_modal 
    CHECK (min_price IS NULL OR min_price <= modal_price);

CONSTRAINT ck_market_price_modal_lte_max 
    CHECK (max_price IS NULL OR modal_price <= max_price);

CONSTRAINT ck_market_price_min_lte_max 
    CHECK ((min_price IS NULL OR max_price IS NULL) OR min_price <= max_price);
```

### 2.4 Self-Referential Correction Safeguards (Migration `0004`)
```sql
CONSTRAINT ck_market_price_no_self_supersede 
    CHECK (superseded_by_id IS NULL OR superseded_by_id != id);

CONSTRAINT ck_market_price_no_self_replace 
    CHECK (replaces_record_id IS NULL OR replaces_record_id != id);
```

### 2.5 Query Acceleration Indexes
- `ix_market_prices_lookup`: `(crop_id, district, reported_date DESC)`
- `ix_market_prices_date_crop`: `(reported_date DESC, crop_id)`
- `ix_market_prices_current_verified`: `(crop_id, market_id, reported_date DESC) WHERE superseded_by_id IS NULL AND verification_status = 'verified'`
- `ix_market_prices_verification_status`: `(verification_status)`
- `ix_market_prices_replaces_record`: `(replaces_record_id)`
