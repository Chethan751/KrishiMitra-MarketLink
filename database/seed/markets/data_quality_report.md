# KrishiMitra MarketLink — Market Data Quality & Limitations Report

This report documents the verification status, coordinate coverage, contact coverage, and known limitations of the Karnataka agricultural market master dataset.

---

## 1. Summary of Market Master Coverage

- **Total Seed Records Prepared**: 43 official agricultural wholesale yards across Karnataka.
- **Geographic Coverage**: Spans all 4 administrative divisions of Karnataka (Bengaluru, Mysuru, Belagavi, Kalaburagi) across 29 districts.
- **Physical Classification**:
  - `principal_market_yard`: 31 main APMC yards.
  - `sub_market_yard`: 11 notified branch yards.
  - `other`: 1 specialized regulated cocoon market (Ramanagara Govt Silk Cocoon Market).
  *(Note on previous reporting discrepancy: In early draft conversational summaries, a clerical error stated 33 principal and 9 sub-yards due to conflating 2 sub-yards that had verified GPS coordinates. The actual database and CSV ground truth has always been 31 principal, 11 sub-market, and 1 specialized yard).*
- **Administrative Status**: 100% of imported records have verified APMC / statutory marketing act registration (`is_apmc_registered = true`).

---

## 2. Field-Level Provenance & Verification Metrics

| Verification Aspect | Verified Count | Unverified / Pending Count | Policy & Treatment |
|---|---|---|---|
| **Market Identity & Registration** | 43 (100%) | 0 | All records verified against official ReMS / Directorate directories. |
| **Kannada Script Names** | 43 (100%) | 0 | Preserves authentic Kannada naming (e.g. `ಯಶವಂತಪುರ ಎಪಿಎಂಸಿ`, `ಬ್ಯಾಡಗಿ ಎಪಿಎಂಸಿ`). Verified UTF-8 Unicode characters. |
| **Geographic Coordinates (Lat/Lon)** | 35 (81.4%) | 8 (18.6%) | Coordinates strictly verified from official yard premises. 8 unverified yards kept strictly `NULL` with `location_verification_status = 'unverified'`. Zero fabricated coordinates. |
| **Official Contact Phone** | 27 (62.8%) | 16 (37.2%) | Only published landline/office phones retained. 16 unverified yards kept strictly `NULL` with `contact_verification_status = 'unverified'`. Zero fabricated phone numbers. *(Reconciled in Phase 5.1 audit from earlier placeholder figure of 22)*. |

---

## 3. District Reference Registry Limitations

1. **Unseeded District Reference Policy**:
   - In accordance with project instructions, the `district_market_coverage` table remains unseeded (0 records) until the actual official Karnataka Revenue Department gazette content establishing the 31-district master is independently retrieved and authenticated in the production pipeline.
   - The API dynamically synthesizes district summaries from the verified `markets` table, explicitly distinguishing verified districts from unresearched areas.
2. **Missing District Representation**:
   - 29 out of 31 districts are represented in the current seed set. Two districts (`Bengaluru Rural` and `Chikkamagaluru`) have no records in the current 43-market seed.
   - The platform never assumes that an absence of records for a given taluk or district implies that no agricultural market exists there.
