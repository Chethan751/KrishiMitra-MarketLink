# KrishiMitra MarketLink — Phase 6.3: OGD India Mandi Price API Evaluation & Authentication Audit

**Project:** KrishiMitra MarketLink  
**Component:** data.gov.in (OGD India) Mandi Price API Authentication & Source Assessment  
**Evaluation Date:** October 30, 2026  
**Auditor:** Agricultural Data Architecture & Integration Team  
**Resource Evaluated:** `9ef84268-d588-465a-a308-a864a43d0070`  
**Status:** Evaluation Completed — Ingestion Halted Pending Valid `OGD_API_KEY`  

---

## 1. Executive Summary & Verification Safeguards

In strict adherence to the Phase 6.3 directives:
1. **Zero Fake Access Claims:** Automated ingestion cannot be initiated or claimed as live until an authenticated request using a genuine statutory API key returns valid, structured Karnataka records.
2. **Key Security:** `OGD_API_KEY` is loaded strictly from the system environment or `.env`. The key is **never logged, printed, hardcoded, or written to disk**.
3. **Current State:** Because no valid `OGD_API_KEY` is configured in the environment, **live source ingestion is stopped**.

---

## 2. Empirical Gateway Testing Results

The official resource was evaluated against the public gateway using the diagnostic verification tool ([`database/scripts/test_ogd_api.py`](file:///c:/Users/cc524/OneDrive/Desktop/Krishi%20Mitra/database/scripts/test_ogd_api.py)):

### 2.1 Test A: Unauthenticated Call
- **Request:** `GET https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?format=json`
- **HTTP Status:** `400 Bad Request`
- **Response Headers:** `X-Generator: tyk.io`, `Content-Type: application/json`
- **Response Payload:**
  ```json
  {
    "error": "Authorization field missing"
  }
  ```
- **Finding:** The endpoint exists, is active, and is managed by the Tyk API Gateway, which strictly enforces the presence of an `api-key` query parameter.

### 2.2 Test B: Unauthorized / Inactive Key Call
- **Request:** `GET https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?format=json&api-key=<TEST_TOKEN>`
- **HTTP Status:** `403 Forbidden`
- **Response Headers:** `X-Generator: tyk.io`, `Content-Type: application/json`
- **Response Payload:**
  ```json
  {
    "error": "Key not authorised"
  }
  ```
- **Finding:** Keys must be officially generated and assigned to the user account on data.gov.in with active subscriptions to the AGMARKNET dataset. Unregistered keys are immediately rejected.

---

## 3. Authoritative Resource Specification & Schema Metadata

| Attribute | Statutory Value / Specification |
| :--- | :--- |
| **Catalog Title** | Current Daily Price of Various Commodities from various Markets (Mandi) |
| **Publishing Ministry** | Ministry of Agriculture and Farmers Welfare, Govt of India |
| **Data Provider** | Directorate of Marketing & Inspection (DMI) / AGMARKNET |
| **Resource Identifier** | `9ef84268-d588-465a-a308-a864a43d0070` |
| **Endpoint URL** | `https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070` |
| **Format** | JSON (`format=json`) or XML (`format=xml`) |
| **Licensing** | Government Open Data License - India (GODL-India) |
| **Rate Limiting** | Enforced by Tyk gateway (standard quota: 1,000–5,000 requests/day per API key; HTTP 429 on exhaustion) |

### Published Data Fields:
1. `state` (String): Indian State (e.g. `'Karnataka'`)
2. `district` (String): District title (e.g. `'Kolar'`, `'Bangalore'`)
3. `market` (String): APMC mandi name (e.g. `'Kolar'`, `'Yeshwanthpur'`)
4. `commodity` (String): Commodity title (e.g. `'Tomato'`, `'Ragi (Finger Millet)'`)
5. `variety` (String): Cultivar name (often `'Other'`, `'General'`, `'Common'`, or specific)
6. `grade` (String): Commercial grade (e.g. `'FAQ'`, `'Medium'`)
7. `arrival_date` (String): Reporting date in `DD/MM/YYYY` format
8. `min_price` (String/Numeric): Minimum recorded trade price in ₹/Quintal
9. `max_price` (String/Numeric): Maximum recorded trade price in ₹/Quintal
10. `modal_price` (String/Numeric): Representative modal trade price in ₹/Quintal

### Query Parameters & Filtering:
- `api-key`: 32-character hexadecimal developer key
- `format`: `json`
- `offset`: Integer index for pagination (0-based)
- `limit`: Integer records per batch (1 to 100)
- `filters[state]`: Field-level filter for state (e.g. `filters[state]=Karnataka`)
- `filters[commodity]`: Specific commodity filter (e.g. `filters[commodity]=Tomato`)
- `filters[market]`: Specific mandi filter (e.g. `filters[market]=Kolar`)

---

## 4. Required Setup to Enable Live Ingestion

To transition from stopped status to live ingestion:
1. Register for an official developer account at [https://data.gov.in](https://data.gov.in).
2. Log in and navigate to **My Account $\to$ API Key** to generate your statutory key.
3. Search for the resource `9ef84268-d588-465a-a308-a864a43d0070` (*Current Daily Price of Various Commodities from various Markets (Mandi)*) and confirm your API key is enabled for this dataset.
4. Add the key to `.env`:
   ```bash
   OGD_API_KEY=your_32_character_api_key_here
   ```
5. Execute the verification script:
   ```bash
   python database/scripts/test_ogd_api.py
   ```
   Upon successful verification (HTTP 200 with Karnataka records returned), live ingestion can proceed safely.

