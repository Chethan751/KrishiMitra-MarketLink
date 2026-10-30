# KrishiMitra MarketLink — Market Data Dictionary

This data dictionary defines the structure, data types, constraints, and validation rules for the official Karnataka Market Master dataset (`market_master.csv`) and the PostgreSQL `markets` table.

---

## 1. Column Specifications

| Column Name | SQL Type | Nullable | Description & Constraints | Allowed Values / Examples |
|---|---|---|---|---|
| `code` | `VARCHAR(50)` | No | Unique alphanumeric slug identifier. Indexed, unique. | e.g. `yeshwanthpur-apmc`, `byadgi-apmc` |
| `name` | `VARCHAR(150)` | No | Official standard English name of the market yard. | e.g. `Yeshwanthpur APMC`, `Byadgi APMC Yard` |
| `kannada_name` | `VARCHAR(150)` | Yes | Official Kannada script name. | e.g. `ಯಶವಂತಪುರ ಎಪಿಎಂಸಿ`, `ಬ್ಯಾಡಗಿ ಎಪಿಎಂಸಿ` |
| `district` | `VARCHAR(100)` | No | Karnataka revenue district name. | e.g. `Bengaluru Urban`, `Haveri`, `Kolar` |
| `taluk` | `VARCHAR(100)` | Yes | Taluk or sub-district where the facility is located. | e.g. `Bengaluru North`, `Byadgi` |
| `state` | `VARCHAR(100)` | No | State name. Defaults to `'Karnataka'`. | `Karnataka` |
| `latitude` | `NUMERIC(9, 6)` | Yes | Geodetic latitude (-90.0 to 90.0). NULL if unverified. | e.g. `13.023450` or `NULL` |
| `longitude` | `NUMERIC(9, 6)` | Yes | Geodetic longitude (-180.0 to 180.0). NULL if unverified. | e.g. `77.550120` or `NULL` |
| `is_apmc_registered` | `BOOLEAN` | No | Administrative registration under Karnataka APMC Act. Rejects records without evidence. | `true` or `false` (never assumed) |
| `market_type` | `VARCHAR(50)` | Yes | Physical facility classification. Decoupled from registration. Defaults to `NULL`. | `principal_market_yard`, `sub_market_yard`, `other`, or `NULL` |
| `is_active` | `BOOLEAN` | No | Whether the market currently conducts trade sessions. | `true`, `false` |
| `address` | `TEXT` | Yes | Verified physical street address. NULL if unverified. | e.g. `APMC Yard, Yeshwanthpur, Bengaluru - 560022` |
| `phone` | `VARCHAR(50)` | Yes | Official verified office phone. NULL if unverified. | e.g. `+91-80-23371234` or `NULL` |
| `source` | `VARCHAR(200)` | Yes | Official regulatory authority or directory name. | `Karnataka Directorate of Agricultural Marketing (ReMS / KSAMB)` |
| `source_url` | `TEXT` | Yes | Verifiable public URL of the regulatory directory. | `https://krishimaratavahini.kar.nic.in` |
| `source_market_id` | `VARCHAR(100)` | Yes | Upstream source code (e.g., ReMS/AGMARKNET ID). | e.g. `KA001`, `KA024` |
| `source_retrieved_at` | `TIMESTAMP WITH TZ` | Yes | ISO 8601 timestamp when source data was collected. | e.g. `2026-10-30T10:00:00Z` |
| `verification_status` | `VARCHAR(50)` | No | Overall record status. Indexed. | `verified`, `partially_verified`, `pending_verification` |
| `last_verified_at` | `TIMESTAMP WITH TZ` | Yes | ISO 8601 timestamp of last authoritative check. | e.g. `2026-10-30T15:00:00Z` |
| `location_verification_status` | `VARCHAR(50)` | Yes | Coordinate verification level. | `verified`, `approximate`, `unverified` |
| `contact_verification_status` | `VARCHAR(50)` | Yes | Phone contact verification level. | `verified`, `unverified` |

---

## 2. Field-Level Provenance & Zero-Fabrication Rules

1. **Physical vs Administrative**: `market_type` (`principal_market_yard`, `sub_market_yard`, `other`) is strictly decoupled from `is_apmc_registered`.
2. **Missing Coordinates**: If coordinates are not confirmed from official APMC physical site surveys, `latitude` and `longitude` remain `NULL` and `location_verification_status = 'unverified'`.
3. **Missing Contact Information**: If an official telephone number is not confirmed from official directorate directories, `phone` remains `NULL` and `contact_verification_status = 'unverified'`.
4. **Registration Verification**: `is_apmc_registered` must never be guessed. Records with missing registration evidence are rejected during validation.

