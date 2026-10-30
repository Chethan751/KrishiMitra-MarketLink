# Phase 8.2 — Buyer Database Design & Entity Architecture
**Project**: KrishiMitra MarketLink\
**Phase**: 8.2 (Buyer Database Design)\
**Migration Revision**: `0006_buyer_discovery_enquiries`\
**Down Revision**: `0005_demand_trends_and_arrivals`\
**Database**: PostgreSQL 18.x (`krishimitra_db`)

---

## 1. Architectural Overview

Phase 8 introduces a normalized, tamper-evident data model for agricultural buyer discovery, statutory KYC verification, market coverage, and privacy-preserving farmer enquiries across Karnataka.

The schema design adheres to four foundational invariants:
1. **Statutory Decoupling**: Registration does not imply verification (`verification_status = 'pending_verification'`, `is_verified = False`).
2. **Contact Privacy**: Farmer telephone numbers are strictly private and released only upon affirmative farmer consent (`consent_status = True`).
3. **Auditable Lineage**: Every registration, document upload, status transition, and administrative review is immutably logged in `buyer_audit_logs`.
4. **Relational Integrity**: Integrates directly with canonical crops (`crops.id`, RESTRICT) and APMC markets (`markets.id`, RESTRICT) without duplicating master entities.

---

## 2. Table Specifications & Relationships

```mermaid
erDiagram
    CROPS ||--o{ BUYER_CROPS : "purchases"
    CROPS ||--o{ FARMER_ENQUIRIES : "enquires for"
    MARKETS ||--o{ BUYER_MARKET_COVERAGE : "operates in"
    BUYERS ||--o{ BUYER_CROPS : "specifies"
    BUYERS ||--o{ BUYER_VERIFICATION_DOCUMENTS : "submits"
    BUYERS ||--o{ BUYER_MARKET_COVERAGE : "covers"
    BUYERS ||--o{ FARMER_ENQUIRIES : "receives"
    BUYERS ||--o{ BUYER_AUDIT_LOGS : "logs actions"
    FARMER_ENQUIRIES ||--o{ BUYER_ENQUIRY_RESPONSES : "responds to"

    BUYERS {
        int id PK
        string buyer_code UK
        string business_name
        string buyer_type
        string registration_number
        string district
        string taluk
        string village
        string public_phone
        string public_email
        string verification_status
        boolean is_verified
        boolean is_active
    }

    BUYER_CROPS {
        int id PK
        int buyer_id FK
        int crop_id FK
        string variety
        decimal minimum_quantity
        decimal maximum_quantity
        string quantity_unit
        string quality_requirements
    }

    BUYER_VERIFICATION_DOCUMENTS {
        int id PK
        int buyer_id FK
        string document_type
        string document_reference
        string review_status
        string reviewed_by
        timestamp reviewed_at
    }

    BUYER_MARKET_COVERAGE {
        int id PK
        int buyer_id FK
        int market_id FK
        string district
        string coverage_type
    }

    FARMER_ENQUIRIES {
        int id PK
        string farmer_reference
        string farmer_name
        string farmer_phone
        int buyer_id FK
        int crop_id FK
        decimal quantity
        string quantity_unit
        decimal expected_price
        boolean consent_status
        string enquiry_status
    }

    BUYER_ENQUIRY_RESPONSES {
        int id PK
        int enquiry_id FK
        int buyer_id FK
        text response_message
        decimal offered_price
        string price_unit
        decimal quantity_available
        string response_status
    }

    BUYER_AUDIT_LOGS {
        int id PK
        int buyer_id FK
        string action
        string previous_status
        string new_status
        string performed_by
        text reason
    }
```

---

## 3. Detailed Entity Definitions

### A. `buyers` Table (Enhanced)
Stores commercial and statutory profiles of wholesale buyers, APMC traders, FPOs, and food processors.
- `id` (SERIAL, PK)
- `buyer_code` (VARCHAR(50), UNIQUE, INDEX): Human-readable slug (e.g., `BYR-KA-MND-001`).
- `business_name` (VARCHAR(200), NOT NULL, INDEX).
- `business_type` / `buyer_type` (VARCHAR(100), NOT NULL, INDEX): 'Wholesale Trader', 'FPO Aggregator', 'Food Processor', 'Institutional Buyer', 'Commission Agent'.
- `description` (TEXT, NULLABLE): Processing capacity, infrastructure, cold storage facilities.
- `registration_number` (VARCHAR(100), NULLABLE, INDEX): APMC Trader License #, GSTIN, FSSAI #, MCA CIN, or Cooperative Society Registration #.
- `state` (VARCHAR(100), NOT NULL, DEFAULT 'Karnataka').
- `district` (VARCHAR(100), NOT NULL, INDEX).
- `taluk` (VARCHAR(100), NULLABLE).
- `village` (VARCHAR(100), NULLABLE).
- `address` (TEXT, NULLABLE).
- `latitude` / `longitude` (NUMERIC(9, 6), NULLABLE): Verified GPS coordinates.
- `public_phone` / `public_email` (VARCHAR, NULLABLE): Public-facing contact details authorized by buyer.
- `contact_person` / `contact_phone` / `contact_email` (VARCHAR, NULLABLE): Administrative KYC contact.
- `verification_status` (VARCHAR(50), NOT NULL, DEFAULT 'pending_verification', INDEX):
  - `pending_verification`: Initial status after registration. Excluded from public discovery.
  - `under_review`: Reviewer examination underway or info requested.
  - `verified`: Formally verified against statutory registers.
  - `rejected`: Application denied.
  - `suspended`: Temporarily revoked due to farmer complaints or expired license.
  - `inactive`: Dormant.
- `is_verified` (BOOLEAN, NOT NULL, DEFAULT FALSE, INDEX).
- `verification_badge` (VARCHAR(100), NULLABLE): 'APMC Licensed Trader', 'Verified FPO Aggregator', etc.
- `verification_source` (VARCHAR(200), NULLABLE): Specific authority audit trail (e.g. 'Karnataka ReMS UTL #KA-2024-8891').
- `verification_notes` (TEXT, NULLABLE).
- `verified_at` / `last_verified_at` (TIMESTAMPTZ, NULLABLE).
- `is_active` (BOOLEAN, NOT NULL, DEFAULT TRUE).

### B. `buyer_crops` Table
Represents produce buying mandates and lot requirements for canonical crops.
- `id` (SERIAL, PK)
- `buyer_id` (INTEGER, FK `buyers.id` ON DELETE CASCADE, NOT NULL)
- `crop_id` (INTEGER, FK `crops.id` ON DELETE RESTRICT, NOT NULL)
- `variety` (VARCHAR(100), NULLABLE)
- `minimum_quantity` (NUMERIC(10, 2), NULLABLE, CHECK >= 0)
- `maximum_quantity` (NUMERIC(10, 2), NULLABLE, CHECK >= 0)
- `quantity_unit` (VARCHAR(50), NOT NULL, DEFAULT 'Quintals')
- `quality_requirements` (TEXT, NULLABLE): Moisture %, foreign matter %, size/color specs.
- `purchase_preferences` (TEXT, NULLABLE): Farm-gate pickup vs. APMC delivery.
- `is_active` (BOOLEAN, NOT NULL, DEFAULT TRUE)
- Unique constraint: `(buyer_id, crop_id, variety)`

### C. `buyer_verification_documents` Table
Stores statutory evidence submitted for verification.
- `id` (SERIAL, PK)
- `buyer_id` (INTEGER, FK `buyers.id` ON DELETE CASCADE, NOT NULL)
- `document_type` (VARCHAR(50), NOT NULL): `APMC_LICENSE`, `GST_CERTIFICATE`, `FSSAI_LICENSE`, `FPO_CIN`, `IDENTITY_PROOF`, `OTHER`
- `document_reference` (VARCHAR(150), NULLABLE): License number or document registration code.
- `storage_reference` (TEXT, NULLABLE): Secure storage location reference.
- `review_status` (VARCHAR(50), NOT NULL, DEFAULT 'pending_review')
- `reviewed_by` (VARCHAR(150), NULLABLE)
- `reviewed_at` (TIMESTAMPTZ, NULLABLE)
- `rejection_reason` (TEXT, NULLABLE)

### D. `buyer_market_coverage` Table
Maps buyers to specific APMC mandis and procurement centers.
- `id` (SERIAL, PK)
- `buyer_id` (INTEGER, FK `buyers.id` ON DELETE CASCADE, NOT NULL)
- `market_id` (INTEGER, FK `markets.id` ON DELETE RESTRICT, NOT NULL)
- `district` (VARCHAR(100), NOT NULL)
- `coverage_type` (VARCHAR(50), NOT NULL, DEFAULT 'primary_yard')
- Unique constraint: `(buyer_id, market_id)`

### E. `farmer_enquiries` Table
Structured communication channel between farmers and buyers.
- `id` (SERIAL, PK)
- `farmer_reference` (VARCHAR(100), NOT NULL, INDEX): Farmer pseudonym / identifier.
- `farmer_name` (VARCHAR(150), NOT NULL)
- `farmer_phone` (VARCHAR(20), NULLABLE): **Private** by default; shared only with buyer when `consent_status = TRUE`.
- `farmer_location` (VARCHAR(150), NULLABLE): Taluk / District.
- `buyer_id` (INTEGER, FK `buyers.id` ON DELETE CASCADE, NOT NULL)
- `crop_id` (INTEGER, FK `crops.id` ON DELETE RESTRICT, NOT NULL)
- `variety` (VARCHAR(100), NULLABLE)
- `quantity` (NUMERIC(10, 2), NOT NULL, CHECK > 0)
- `quantity_unit` (VARCHAR(50), NOT NULL, DEFAULT 'Quintals')
- `expected_price` (NUMERIC(10, 2), NULLABLE): ₹/Unit.
- `harvest_date` (DATE, NULLABLE)
- `message` (TEXT, NULLABLE)
- `consent_status` (BOOLEAN, NOT NULL, DEFAULT FALSE)
- `enquiry_status` (VARCHAR(50), NOT NULL, DEFAULT 'submitted', INDEX):
  `submitted` $\to$ `received` $\to$ `viewed` $\to$ `responded` $\to$ `accepted` / `declined` / `closed` / `withdrawn`.

### F. `buyer_enquiry_responses` Table
Buyer feedback and indicative pricing.
- `id` (SERIAL, PK)
- `enquiry_id` (INTEGER, FK `farmer_enquiries.id` ON DELETE CASCADE, NOT NULL)
- `buyer_id` (INTEGER, FK `buyers.id` ON DELETE CASCADE, NOT NULL)
- `response_message` (TEXT, NOT NULL)
- `offered_price` (NUMERIC(10, 2), NULLABLE): Indicative offer price.
- `price_unit` (VARCHAR(50), NOT NULL, DEFAULT '₹/Quintal')
- `quantity_available` (NUMERIC(10, 2), NULLABLE): Purchase lot capacity.
- `response_status` (VARCHAR(50), NOT NULL, DEFAULT 'responded'): `responded`, `accepted`, `declined`, `closed`.

### G. `buyer_audit_logs` Table
Immutable operational audit trail.
- `id` (SERIAL, PK)
- `buyer_id` (INTEGER, FK `buyers.id` ON DELETE CASCADE, NOT NULL)
- `action` (VARCHAR(100), NOT NULL, INDEX): `registered`, `profile_updated`, `document_uploaded`, `status_changed`, `verified`, `rejected`, `suspended`.
- `previous_status` / `new_status` (VARCHAR(50), NULLABLE)
- `performed_by` (VARCHAR(150), NOT NULL)
- `reason` (TEXT, NULLABLE)
- `created_at` (TIMESTAMPTZ, NOT NULL, DEFAULT now())

---

## 4. Verification Check
- Alembic migration `0006_buyer_discovery_enquiries` applied cleanly.
- Existing Phase 1–7 tables and records (36 crops, 43 markets, verified prices, arrivals, trends) remain completely unaltered.
