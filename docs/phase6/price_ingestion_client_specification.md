# KrishiMitra MarketLink — Phase 6.3A: Source Client & Offline Seed Reader Specification

**Project:** KrishiMitra MarketLink  
**Component:** Source Client Layer & Deterministic Offline Seed Reader  
**Branch:** `feature/price-ingestion`  
**Phase:** Phase 6.3A  
**Status:** Completed & Tested (118/118 passing tests)  

---

## 1. Required Environment Variables

The live ingestion client reads configuration securely from application settings (`backend.app.core.config.settings`):

| Variable Name | Required | Default Value | Description |
| :--- | :---: | :--- | :--- |
| `OGD_API_KEY` | Optional (Required for Live Ingestion) | `None` | Official statutory developer API key obtained from `data.gov.in`. Strictly masked/redacted in logs, exceptions, and URLs. |
| `OGD_API_BASE_URL` | Optional | `https://api.data.gov.in/resource` | Base endpoint for the Open Government Data India platform. |
| `OGD_RESOURCE_ID` | Optional | `9ef84268-d588-465a-a308-a864a43d0070` | Resource ID for AGMARKNET Mandi Price daily bulletin. |

In development and CI/CD environments where `OGD_API_KEY` is not present, live source fetching safely halts, and the pipeline uses the `OfflinePriceReader` without fabricating data.

---

## 2. Official Resource Configuration

- **Dataset Title:** Current Daily Price of Various Commodities from various Markets (Mandi)
- **Publisher:** Directorate of Marketing & Inspection (DMI), Ministry of Agriculture & Farmers Welfare, Govt of India
- **Catalog Resource URL:** `https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070`
- **Gateway Architecture:** Tyk API Gateway (`X-Generator: tyk.io`)
- **Query Filter Policy:** Standard queries apply `filters[state]=Karnataka` by default to retrieve only Karnataka state market yards.

---

## 3. API Pagination Behavior

The data.gov.in platform uses 0-based offset pagination:
- `offset`: Record index offset (default: `0`).
- `limit`: Records per page (default: `100`, minimum: `1`).
- The `OgdApiClient.fetch_all_karnataka_records()` method automatically iterates through consecutive pages until:
  1. `offset >= total_available` (as reported in response root metadata), OR
  2. The page returns fewer records than `batch_size`, OR
  3. `max_pages` limit is reached.
- Failed page requests are **never silently converted to empty arrays**; exceptions propagate immediately.

---

## 4. Resilient Retry Policy & Backoff

`OgdApiClient` implements bounded exponential backoff with request-level retry budgets:

- **Maximum Retries:** `max_retries = 3` (total attempts: 4).
- **Backoff Formula:** $\text{delay} = \text{backoff\_factor} \times 2^{\text{attempt}}$ (e.g. 1s, 2s, 4s).
- **HTTP 429 (Rate Limit):**
  - Parses gateway `Retry-After` header.
  - If present and numeric, sleeps for the specified number of seconds before retrying.
  - If header is absent, applies exponential backoff.
  - If retries are exhausted, raises `OgdRateLimitError` containing `retry_after`.
- **HTTP 5xx (Server Errors):**
  - Automatically retries on status codes `500`, `502`, `503`, and `504`.
  - If retries are exhausted, raises `OgdServerError(status_code)`.
- **Network Timeouts:**
  - Configurable timeout (default: `15.0s`, connect timeout: `5.0s`).
  - Retries on transient timeouts; raises `OgdTimeoutError` upon exhaustion.

---

## 5. Offline File Format (CSV & JSON)

The `OfflinePriceReader` validates and extracts observations from offline seed files.

### 5.1 Mandatory Logical Fields (CSV Headers)
Case-insensitive matching supports standard AGMARKNET and KrishiMitra column headers:
1. **Commodity:** `commodity`, `crop_name`, or `crop`
2. **Market:** `market` or `market_name`
3. **District:** `district`
4. **Reported Date:** `arrival_date`, `reported_date`, or `date` (formats: `DD/MM/YYYY`, `YYYY-MM-DD`, `DD-MM-YYYY`)
5. **Modal Price:** `modal_price` or `modal` (must be numeric $> 0$)

*Optional Fields:* `min_price`, `max_price`, `variety`, `grade`, `unit`, `arrival_volume`.

### 5.2 JSON Seed Format
Accepts either:
- A flat array of record objects:
  ```json
  [
    {
      "commodity": "Tomato",
      "market": "Kolar",
      "district": "Kolar",
      "arrival_date": "30/10/2026",
      "modal_price": "1550",
      "min_price": "1200",
      "max_price": "1800",
      "variety": "Hybrid",
      "grade": "FAQ"
    }
  ]
  ```
- Or the official data.gov.in envelope containing a `"records"` array:
  ```json
  {
    "title": "Mandi Prices",
    "records": [ ... ]
  }
  ```

---

## 6. Error Handling & Ingestion Auditing

- **Zero Silent Data Discards:** Rejected records are never ignored; they pass through `IngestionExceptionHandler` and are recorded in [`database/seed/prices/ingestion_exceptions.csv`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/database/seed/prices/ingestion_exceptions.csv).
- **Categorical Error Codes:**
  - `AMBIGUOUS_COMMODITY`: Generic terms (e.g. `Chilli`, `Millets`, `Beans`) prevented from auto-mapping.
  - `UNMAPPED_COMMODITY`: Unrecognized commodity title.
  - `AMBIGUOUS_MARKET`: Generic placeholders (e.g. `Market`, `APMC`).
  - `UNMAPPED_MARKET`: Market outside the 43 verified Karnataka APMC yards.
  - `UNRESOLVED_DISTRICT`: Non-Karnataka district.
  - `INVALID_DATE`: Unparseable date format.
  - `INVALID_PRICE_CONSTRAINT`: Violations of check constraints ($modal \le 0$, $min > modal$, $modal > max$).
  - `INCOMPATIBLE_UNIT`: Units other than `₹/Quintal`.

---

## 7. Verification & Test Commands

To run all client and offline reader unit tests:
```bash
.\.venv\Scripts\python.exe -m pytest backend/tests/test_ingestion_client.py -v
```

To run the complete backend test suite:
```bash
.\.venv\Scripts\python.exe -m pytest backend/tests -v
```

To test live endpoint access with configured credentials:
```bash
.\.venv\Scripts\python.exe database/scripts/test_ogd_api.py
```

