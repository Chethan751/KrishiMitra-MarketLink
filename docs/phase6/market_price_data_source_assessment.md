# KrishiMitra MarketLink — Phase 6: Market Price Data Source Assessment (Revised)

**Project:** KrishiMitra MarketLink  
**Component:** External Agricultural Market Price Sources & Ingestion Pipeline  
**Assessment Date:** October 30, 2026  
**Auditor:** Agricultural Data Architecture & Integration Team  
**Status:** Audit & Feasibility Review Only — No Ingestion Executed  

---

## 1. Summary of Empirical Source Connectivity Tests

All external endpoints were subjected to automated network connectivity and protocol inspection from the production development environment on **October 30, 2026**.

| Source Name | Official URL | Protocol / Format | Empirical Test Result | Operational Status |
| :--- | :--- | :--- | :--- | :--- |
| **data.gov.in (OGD India)** | `https://api.data.gov.in` | REST API (JSON/XML) | **HTTP 400 (Authorization Field Missing)** | **INCOMPLETE TEST:** Endpoint exists; live ingestion cannot be confirmed until an authenticated request with an active API key returns valid Karnataka records. |
| **AGMARKNET Portal** | `https://agmarknet.gov.in` | HTTPS Web Portal / HTML | **HTTP 200 (Success)** | **VERIFIED WEB SOURCE:** Web bulletin is live; manual audit reference only. Programmatic scraping not recommended due to ASP.NET viewstate and CAPTCHA. |
| **Krishi Marata Vahini** | `https://krishimaratavahini.kar.nic.in` | ASP.NET Portal | **DNS Failure (getaddrinfo failed)** | **CONFIRMED UNREACHABLE:** Domain fails public DNS resolution. Cannot be used. |
| **ReMS Karnataka (UMP)** | `https://remsl.in` | HTTPS Web Portal | **HTTP 200 (Success)** | **CONFIRMED RESTRICTED:** Homepage responsive; programmatic trading API is private and requires institutional MoU. |

---

## 2. In-Depth Technical Assessment of Evaluated Sources

### 2.1 data.gov.in — AGMARKNET Daily Mandi Price API

- **Publishing Authority:** National Informatics Centre (NIC) & Ministry of Agriculture and Farmers Welfare, Government of India.
- **Resource ID:** `9ef84268-d588-465a-a308-a864a43d0070` (Title: *Current Daily Price of Various Commodities from various Markets (Mandi)*).
- **Endpoint Tested:** `https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?format=json`
- **Empirical Test Log:**
  ```text
  GET https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070?format=json
  HTTP Status: 400 Bad Request
  Response Body: {"error": "Authorization field missing"}
  ```
- **Access Test Evaluation (Critical Correction):**
  - Receiving `HTTP 400: {"error": "Authorization field missing"}` confirms the API gateway exists and requires authentication.
  - **However, this constitutes an incomplete access test.**
  - **Until an authenticated request with a valid API key is executed and actually returns structured Karnataka price rows, programmatic ingestion from data.gov.in remains a PROPOSED capability, not a confirmed live pipeline.**
- **Published Schema Metadata (from OGD India catalog):**
  - `state`: State title (string)
  - `district`: District title (string)
  - `market`: Market yard title (string)
  - `commodity`: Commodity name (string)
  - `variety`: Variety name (string, often empty or generic)
  - `grade`: Grade indicator (string, e.g. `'FAQ'`, `'Medium'`)
  - `arrival_date`: Date in format `DD/MM/YYYY`
  - `min_price`: String or numeric representation in ₹/Quintal
  - `max_price`: String or numeric representation in ₹/Quintal
  - `modal_price`: String or numeric representation in ₹/Quintal
- **Authentication Requirement:** Requires `api-key=<KEY>` parameter issued upon developer account registration at `data.gov.in`.
- **Licensing:** Government Open Data License - India (GODL-India).

---

### 2.2 AGMARKNET Official Web Portal (`agmarknet.gov.in`)

- **Publishing Authority:** Directorate of Marketing & Inspection (DMI), Department of Agriculture & Farmers Welfare, Govt of India.
- **Official URL:** `https://agmarknet.gov.in`
- **Empirical Test Log:**
  ```text
  GET https://agmarknet.gov.in
  HTTP Status: 200 OK (Content-Type: text/html)
  ```
- **Functionality Status:** **CONFIRMED ACTIVE (Web Portal Only)**.
- **Access Method & Limitations:** Built on legacy ASP.NET WebForms. Daily bulletin downloads utilize dynamic postbacks, viewstate sessions, and CAPTCHA verification.
- **Usage Recommendation:** Serves as an authoritative secondary audit source for manual cross-verification of disputed prices, but is fragile for headless production automation.

---

### 2.3 Krishi Marata Vahini / Karnataka DAM (`krishimaratavahini.kar.nic.in`)

- **Publishing Authority:** Directorate of Agricultural Marketing (DAM), Government of Karnataka.
- **Official URL:** `https://krishimaratavahini.kar.nic.in` (and alias `maratavahini.karnataka.gov.in`).
- **Empirical Test Log:**
  ```text
  GET https://krishimaratavahini.kar.nic.in
  Result: URLError - [Errno 11001] getaddrinfo failed (DNS lookup failure)
  GET https://maratavahini.karnataka.gov.in
  Result: URLError - [Errno 11001] getaddrinfo failed (DNS lookup failure)
  ```
- **Functionality Status:** **CONFIRMED UNREACHABLE**.
- **Limitation:** The legacy state NIC server is unresolvable on public DNS. No automated integration can be built against this domain until the state infrastructure is restored.

---

### 2.4 Rashtriya e-Market Services — Unified Market Platform (`remsl.in`)

- **Publishing Authority:** Rashtriya e-Market Services Private Limited (ReMS) — Joint venture between Government of Karnataka and NCDEX e-Markets Limited (NeML).
- **Official URL:** `https://remsl.in`
- **Empirical Test Log:**
  ```text
  GET https://remsl.in
  HTTP Status: 200 OK (Content-Type: text/html; charset=utf-8)
  ```
- **Functionality Status:** **CONFIRMED RESTRICTED INSTITUTIONAL**.
- **Limitation:** While the public website is live, automated lot-level auction data is not exposed via an open public REST API. Programmatic integration requires an institutional enterprise partnership and official data-sharing MoU with ReMS Karnataka.

---

## 3. Realistic Market and Commodity Coverage Boundaries

### 3.1 Rejection of "Complete 36 Crops × 43 Markets" Coverage Assumption
- **Critical Architectural Reality:** It is mathematically and agriculturally invalid to assume that daily prices will exist for all 36 crops across all 43 market yards ($36 \times 43 = 1,548\text{ pairs/day}$).
  - **Specialized Mandis:** Byadgi APMC primarily trades Red Chillies; Tiptur and Arsikere APMC specialize in Copra/Coconut; Maddur specializes in Tender Coconut; Ramanagara Silk Cocoon Market trades exclusively silk cocoons. They do not conduct trade in Wheat, Ragi, or Cotton.
  - **Sub-Market Yards:** Many sub-market yards (e.g. Binny Mill Cotton Market, Challakere Oilseeds Yard) operate seasonally or only when local farmer lot arrivals warrant an auction session.
  - **Localized Crop Production:** Apples and Cashews are not traded in North Karnataka cereal mandis (e.g. Sindhanur, Gangavathi).
- **Strict Ingestion Rule:** The ingestion engine must **only ingest observations actually returned by the authoritative source**. It must never insert empty, zero, or extrapolated rows for crop-market combinations that did not trade.

---

## 4. Confirmed vs Proposed Implementation Roadmap

| Capability Component | Confirmed Functional Reality | Proposed Implementation Roadmap |
| :--- | :--- | :--- |
| **AGMARKNET Portal Reachability** | Confirmed reachable (`HTTP 200`). | Used as a reference manual check. |
| **data.gov.in API Ingestion** | Confirmed authorization enforcement (`HTTP 400`). | Requires developer registration, `OGD_API_KEY` configuration, and testing authenticated response payload before production activation. |
| **Benchmark Seed Dataset** | `market_prices` table exists with 0 rows. | Prepare verified historical seed batch (`database/seed/prices/price_master.csv`) derived strictly from authenticated trade session records. |
| **State ReMS Integration** | Web portal reachable (`HTTP 200`). | Institutional partnership path for Phase 7. |
