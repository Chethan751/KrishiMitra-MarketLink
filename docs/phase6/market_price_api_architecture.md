# KrishiMitra MarketLink — Phase 6: Market Price API Architecture Specification (Final Approved)

**Project:** KrishiMitra MarketLink  
**Component:** Area 1 — Karnataka Agricultural Market Price Subsystem  
**Phase:** Phase 6 Architecture Specification  
**Status:** Architecture Approved with Final Safeguards  

---

## 1. Existing System State & Schema Compatibility Review

### 1.1 Existing Database Model (`backend/app/models/price.py`)
The `MarketPrice` SQLAlchemy model was created during the Phase 3 foundation and defines:
```python
class MarketPrice(Base):
    __tablename__ = "market_prices"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    crop_id: Mapped[int] = mapped_column(Integer, ForeignKey("crops.id", ondelete="RESTRICT"), nullable=False, index=True)
    crop_name: Mapped[str] = mapped_column(String(100), nullable=False)
    variety: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="General")
    
    market_id: Mapped[int] = mapped_column(Integer, ForeignKey("markets.id", ondelete="RESTRICT"), nullable=False, index=True)
    market_name: Mapped[str] = mapped_column(String(150), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    min_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    max_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    modal_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), default="₹/Quintal", nullable=False)

    source: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    raw_reference_id: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)

    reported_date: Mapped[datetime.date] = mapped_column(Date, nullable=False, index=True)
    ingestion_timestamp: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
```

### 1.2 Inspection of Existing Schema Compatibility & The "Variety" Default Defect
- **Preservation of Foreign Keys:** `crop_id` and `market_id` are strictly preserved with `ondelete="RESTRICT"`, preventing accidental deletion of Crop or Market master entities while price records exist.
- **The Variety Default Defect (`server_default="General"`):**
  - In `backend/app/models/price.py` and migration `0001`, `variety` has `server_default="General"`.
  - **Architectural Conflict:** Certain agricultural commodities have an official regulatory variety explicitly named `'General'` or `'Common'`. Coercing unstated varieties to `'General'` makes it impossible to distinguish between an explicit `'General'` variety and an unspecified variety.
  - **Resolution in Migration `0004`:** Drop `server_default="General"`. Make `variety` nullable without an artificial default. When an upstream record does not provide a variety, it is stored as `NULL`.
- **Partial Unique Index for NULL Variety:**
  - Standard SQL unique constraints treat `NULL` as distinct from other `NULL` values. To prevent duplicate observations when variety is unstated, Migration `0004` defines a partial unique index:
    ```sql
    CREATE UNIQUE INDEX uq_market_price_null_variety 
        ON market_prices (crop_id, market_id, reported_date, source) 
        WHERE variety IS NULL;
    ```
  - Before creating this index, the migration verifies that no duplicate NULL-variety records exist.

---

## 2. Independent Price Check Constraints

To guarantee robust database-level data integrity and generate precise PostgreSQL constraint violation diagnostics, mathematical price rules are enforced via **six independent check constraints**:

| Constraint Name | Target Columns | SQL Expression | Rationale |
| :--- | :--- | :--- | :--- |
| `ck_market_price_modal_positive` | `modal_price` | `CHECK (modal_price > 0)` | Rejects zero, negative, or dummy placeholder prices. |
| `ck_market_price_min_non_negative` | `min_price` | `CHECK (min_price IS NULL OR min_price >= 0)` | Prevents negative minimum prices while permitting `NULL`. |
| `ck_market_price_max_non_negative` | `max_price` | `CHECK (max_price IS NULL OR max_price >= 0)` | Prevents negative maximum prices while permitting `NULL`. |
| `ck_market_price_min_lte_modal` | `min_price`, `modal_price` | `CHECK (min_price IS NULL OR min_price <= modal_price)` | Guarantees minimum price does not exceed modal price. |
| `ck_market_price_modal_lte_max` | `modal_price`, `max_price` | `CHECK (max_price IS NULL OR modal_price <= max_price)` | Guarantees modal price does not exceed maximum price. |
| `ck_market_price_min_lte_max` | `min_price`, `max_price` | `CHECK ((min_price IS NULL OR max_price IS NULL) OR min_price <= max_price)` | Guarantees minimum price does not exceed maximum price when both bounds are present. |

---

## 3. Farmer-Facing Visibility & Verification Lifecycle

### 3.1 Strict Farmer-Facing Visibility Policy
- **Rule:** **ONLY verified observations (`verification_status = 'verified'`) appear in normal farmer-facing price results.**
- `pending_verification` observations remain in the database for automated anomaly checks and administrative screening, but are **not** returned to farmers as actionable current prices.
- `flagged_anomaly`, `rejected`, and `superseded` observations must never be returned in normal current price queries.
- Historical queries support audit and research workflows through explicit administrative parameters.

### 3.2 Explicit Verification States

| Verification State | Public Farmer UI Visibility | Exact Assignment Criteria |
| :--- | :---: | :--- |
| `pending_verification` *(Default)* | **No** (Internal Queue) | Newly ingested observation. Syntactically valid; awaiting statistical anomaly screening and statutory bulletin cross-check. |
| `verified` | **Yes (Exclusive)** | Passed anomaly screening, format checks, and confirmed against official published APMC trade records. |
| `flagged_anomaly` | **No** (Quarantined) | Statistical or logical anomaly flagged for human review. Quarantined from farmer-facing endpoints. |
| `rejected` | **No** (Quarantined) | Confirmed erroneous, corrupt, or duplicate upstream data. Retained for audit; excluded from public endpoints. |
| `superseded` | Historical queries only | Previously valid record replaced by a verified official correction/errata. |

---

## 4. Anomaly Screening as a Review Signal

Statistical thresholds are **screening signals**, not automatic proof of invalid data:
- Agricultural commodities experience genuine, sudden price volatility due to unseasonal weather, transport strikes, post-harvest gluts, or festival demand spikes (e.g., Kolar Tomato price tripling within 48 hours).
- **Non-Destructive Anomaly Workflow:**
  1. If an observation exceeds statistical screening thresholds (e.g. $> 2.5\sigma$ deviation from 30-day regional median, or day-on-day modal change $> 150\%$), the ingestion pipeline marks it as `verification_status = 'flagged_anomaly'` with detailed notes in `anomaly_reason`.
  2. The record is **never** silently discarded or altered.
  3. Market data specialists review flagged records against local mandi news and physical arrival volume context.
  4. If confirmed genuine, the status is updated to `'verified'`. If confirmed erroneous (e.g. decimal point shift or inverted trade code), it is marked `'rejected'`.

---

## 5. Canonical Correction Lineage & Conflict Resolution

### 5.1 Canonical Correction Lineage
To maintain crystal-clear data provenance without ambiguity:
1. **Canonical Direction:** The backward pointer **`replaces_record_id`** is the canonical correction attribute. When corrective record $B$ is created, it immutably defines:
   `B.replaces_record_id = A.id` and `B.is_correction = True`.
2. **Consistency Enforcement:** The forward pointer `A.superseded_by_id = B.id` is maintained for performant querying (`WHERE superseded_by_id IS NULL`). The service layer enforces strict bidirectional consistency inside an atomic transaction:
   $$B.\text{replaces\_record\_id} = A.\text{id} \iff A.\text{superseded\_by\_id} = B.\text{id}$$
3. **Explicit Cycle Detection:**
   - Self-referencing constraint:
     ```sql
     CONSTRAINT ck_market_price_no_self_supersede CHECK (superseded_by_id IS NULL OR superseded_by_id != id);
     CONSTRAINT ck_market_price_no_self_replace CHECK (replaces_record_id IS NULL OR replaces_record_id != id);
     ```
   - Multi-Hop Cycle Detection Algorithm: Before linking records, a recursive traversal inspects the lineage chain:
     $$\text{Lineage}(X) = \{ X, \text{parent}(X), \text{parent}(\text{parent}(X)), \dots \}$$
     If $B \in \text{Lineage}(A)$, the operation is aborted with a `CircularCorrectionError`. The system does **not** rely exclusively on increasing IDs to prevent cycles.

### 5.2 Source Conflict Resolution
Multiple sources (e.g. ReMS, AGMARKNET) reporting on the same day are retained simultaneously via `uq_market_price_daily_source`.
When querying current prices:
1. **Never Override Newer with Older:** An older reporting date can **never** silently override a newer verified observation, regardless of source authority.
2. **Configurable Authority Priority:** When two sources report for the exact same date and commodity:
   $$\text{Authority Priority: } \text{ReMS (State Primary)} > \text{AGMARKNET (Central OGD)} > \text{Secondary}$$
3. **Verification Priority:** A `verified` observation from any source always takes precedence over a `pending_verification` observation.
4. **Data Completeness:** Observations with complete `min_price`, `max_price`, and `arrival_volume` rank above modal-only records.

---

## 6. Freshness Engine Specification

1. **No Uniform Sunday Assumption:** Evaluates market-specific operating calendars only when statutory gazette evidence exists.
2. **Calendar Day Standard:** In the absence of an authenticated operating calendar, freshness is calculated strictly as:
   $$\Delta = \text{Current Date} - \text{reported\_date}$$
   - `fresh`: $\Delta \le 1$ day ($\le 36$ hours).
   - `delayed`: $2 \le \Delta \le 4$ calendar days.
   - `stale`: $5 \le \Delta \le 30$ calendar days.
   - `unavailable`: $\Delta > 30$ calendar days.
3. **Date Immutability:** `reported_date` is permanently preserved. Stale prices maintain their genuine trade dates and are never artificially refreshed.

---

## 7. Migration Plan for Revision `0004`

- **Revision Identifier:** `0004_price_provenance_integrity` (31 chars $\le 32$).
- **Down Revision:** `0003_market_district_coverage`.
- **Operations:**
  1. Drop `server_default` on `variety`.
  2. Add columns: `grade`, `currency`, `arrival_volume`, `arrival_unit`, `source_url`, `source_retrieved_at`, `verification_status` (default `'pending_verification'`), `is_correction`, `superseded_by_id`, `replaces_record_id`, `anomaly_reason`.
  3. Add foreign keys: `fk_market_prices_superseded_by`, `fk_market_prices_replaces_record`.
  4. Add independent check constraints: `ck_market_price_modal_positive`, `ck_market_price_min_non_negative`, `ck_market_price_max_non_negative`, `ck_market_price_min_lte_modal`, `ck_market_price_modal_lte_max`, `ck_market_price_min_lte_max`, `ck_market_price_no_self_supersede`, `ck_market_price_no_self_replace`.
  5. Add partial unique index: `uq_market_price_null_variety` on `(crop_id, market_id, reported_date, source) WHERE variety IS NULL`.
  6. Add composite index: `ix_market_prices_current_verified` on `(crop_id, market_id, reported_date DESC) WHERE superseded_by_id IS NULL AND verification_status = 'verified'`.
