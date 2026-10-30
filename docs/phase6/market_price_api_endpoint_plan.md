# KrishiMitra MarketLink — Phase 6: Market Price API Endpoint Plan (Final Approved)

**Project:** KrishiMitra MarketLink  
**Component:** Farmer-Facing Price Discovery API & Internal Review Subsystem  
**Base URL:** `http://127.0.0.1:8000/api/v1`  
**Phase:** Phase 6 Architecture Plan  
**Status:** Approved Endpoint Plan — Implementation Staged  

---

## 1. Endpoint Visibility & Role Segregation

| HTTP Method | Route | Target Audience | Verification Status Filter | Notes |
| :--- | :--- | :---: | :--- | :--- |
| `GET` | `/api/v1/prices/latest` | Farmers & Public | Strictly `verified` | Only authoritative verified current prices returned. |
| `GET` | `/api/v1/prices/latest/crop/{crop_code}` | Farmers & Public | Strictly `verified` | Cross-mandi pricing for single crop. |
| `GET` | `/api/v1/prices/latest/market/{market_code}` | Farmers & Public | Strictly `verified` | Mandi commodity bulletin. |
| `GET` | `/api/v1/prices/compare` | Farmers & Public | Strictly `verified` | Multi-market comparison with straight-line distance. |
| `GET` | `/api/v1/prices/history` | Farmers & Analysts | Strictly `verified` (default) | Historical time-series. Optional `include_superseded=true` for audit. |
| `GET` | `/api/v1/prices/search` | Farmers & Public | Strictly `verified` | Multi-field search. |
| `GET` | `/api/v1/prices/summary` | Farmers & Public | Strictly `verified` | Statewide averages and top price opportunities. |
| `GET` | `/api/v1/prices/review/queue` | Market Specialists / Admin | `pending_verification`, `flagged_anomaly` | Internal screening queue for anomaly review and verification. |

---

## 2. Core Endpoint Invariants

### 2.1 Farmer-Facing Current Price Query Invariant
All public farmer-facing queries strictly apply the predicate:
```sql
WHERE market_prices.superseded_by_id IS NULL 
  AND market_prices.verification_status = 'verified'
```
- Observations with `pending_verification` are excluded from standard farmer results to prevent premature or erroneous decisions based on unvetted data.
- Observations with `flagged_anomaly` or `rejected` are permanently quarantined from public views.

### 2.2 Configurable Source Conflict Resolution
When multiple sources report for the same crop, market, and date:
- An older observation can **never** silently override a newer verified observation.
- Default priority weighting: ReMS (State Primary, weight 100) > AGMARKNET (Central OGD, weight 80) > Secondary (weight 50).
- When a crop-market query is executed, the response provides the primary highest-ranking observation and embeds alternate source records in an `alternate_observations` array for full transparency.

---

## 3. Response Structure Example (`GET /api/v1/prices/latest`)

```json
{
  "items": [
    {
      "id": 1042,
      "crop": {
        "id": 1,
        "code": "tomato",
        "name": "Tomato",
        "kannada_name": "ಟೊಮ್ಯಾಟೊ",
        "category": "Vegetables"
      },
      "market": {
        "id": 3,
        "code": "kolar-apmc",
        "name": "Kolar APMC Market",
        "kannada_name": "ಕೋಲಾರ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ",
        "district": "Kolar"
      },
      "variety": "Hybrid",
      "grade": "FAQ",
      "min_price": "1200.00",
      "max_price": "1800.00",
      "modal_price": "1550.00",
      "price_spread": "600.00",
      "unit": "₹/Quintal",
      "currency": "INR",
      "arrival_volume": 450.5,
      "arrival_unit": "Tonnes",
      "reported_date": "2026-10-30",
      "freshness": {
        "status": "fresh",
        "badge": "🟢 Fresh",
        "kannada_label": "ಇಂದಿನ ದರ",
        "calculation_method": "calendar_days",
        "calendar_days_elapsed": 0,
        "market_specific_calendar_applied": false,
        "as_of_trade_date": "2026-10-30"
      },
      "source": {
        "name": "AGMARKNET (data.gov.in)",
        "source_url": "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
        "raw_reference_id": "KA-KOL-20261030-01",
        "retrieved_at": "2026-10-30T16:00:00+05:30",
        "verification_status": "verified"
      },
      "lineage": {
        "is_correction": false,
        "superseded_by_id": null,
        "replaces_record_id": null
      }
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
