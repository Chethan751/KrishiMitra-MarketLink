# KrishiMitra MarketLink — Official Market Source Register

This source register documents the official government directories and portals referenced for compiling and authenticating agricultural market records across Karnataka.

---

## 1. Upstream Regulatory Sources

| Source Code | Regulatory Agency / Portal | Official URL | Authority Level | Description & Coverage |
|---|---|---|---|---|
| `SRC-DAM-01` | Karnataka Directorate of Agricultural Marketing | `https://krishimaratavahini.kar.nic.in` | State Statutory Directorate | Official state portal for regulated agricultural markets, notified APMC principal yards, sub-yards, and daily arrivals. |
| `SRC-REMS-02` | Rashtriya e-Market Services Private Limited (ReMS) | `https://remsl.in` | Joint Venture (Govt of Karnataka & NCDEX) | Electronic auction platform linking notified APMC mandis across Karnataka with unified market codes. |
| `SRC-ENAM-03` | National Agriculture Market (e-NAM) Karnataka Directory | `https://enam.gov.in` | Ministry of Agriculture & Farmers Welfare, GoI | National unified electronic trading portal reflecting officially integrated Karnataka APMC mandis. |
| `SRC-KSAMB-04` | Karnataka State Agricultural Marketing Board (KSAMB) | `https://agrimarketing.karnataka.gov.in` | State Marketing Board | Statutory board governing APMC infrastructure, yard gazettes, and trader licensing. |

---

## 2. Ingestion & Verification Methodology

1. **Source Identification**: Every imported market record must reference at least one entry from the table above in its `source` and `source_url` fields.
2. **Retrieval Timestamp**: The exact date/time when records were extracted from upstream portals is preserved in `source_retrieved_at`.
3. **Verification Timestamp**: The timestamp when a researcher or automated verification routine validated the record against gazetted notices is preserved in `last_verified_at`.
4. **Duplicate Safeguard**: Upstream identifiers (`source_market_id`) are indexed to detect cross-source overlap without destructive auto-merging.

