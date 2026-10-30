# Phase 8.3: Buyer Registration Specification & Workflow

## 1. Overview & Core Invariants

KrishiMitra MarketLink allows agricultural buyers, commission agents, institutional procurers, food processing units, and Farmer Producer Organizations (FPOs) operating within Karnataka to self-register on the platform.

### Mandatory Verification Boundary
1. **Self-Reported by Default**: Every self-registered buyer has `is_self_reported = True`.
2. **Pending Verification by Default**: Registration **never** grants verified status automatically. Every new registration receives:
   - `is_verified = False`
   - `verification_status = 'pending_verification'`
   - `verification_badge = None`
3. **No Automatic Exposure**: Unverified self-reported buyers are excluded from standard public verified discovery lists unless an administrative reviewer explicitly approves them.
4. **Audit Trail**: Every registration creates an immutable entry in `buyer_audit_logs`.

---

## 2. Buyer Code Generation Specification

To ensure persistent, human-readable, and collision-free identification across physical APMC mandi chits, SMS updates, and farmer interfaces, KrishiMitra generates a canonical `buyer_code`:

$$\text{buyer\_code} = \text{BYR}-\text{DIST3}-\text{HEX4}$$

### Algorithm & Formatting Rules:
- `BYR`: Static prefix identifying buyer entities.
- `DIST3`: Exactly 3 uppercase alphabetic characters extracted from the buyer's operating district (e.g., `MYS` for Mysuru, `MAN` for Mandya, `TUM` for Tumakuru, `BLR` for Bengaluru Urban). If district name contains non-alphabetic characters or is short, fallback cleanses and zero-pads.
- `HEX4`: 4 uppercase hexadecimal characters derived from cryptographic randomness (`uuid4().hex[:4].upper()`).
- **Collision Resistance**: The service queries `buyer_repository.get_by_code()` and retries up to 10 iterations if an improbable collision occurs.

---

## 3. Data Schema & Field Requirements

### Mandatory Fields (Entity Identity & Location):
- `business_name` (str, 2–200 chars): Legally recognized entity or trading name.
- `buyer_type` (str, enum): One of `Trader / Commission Agent`, `Wholesaler`, `Processor`, `Exporter`, `FPO / Cooperative`, `Retail Chain / Institutional`.
- `district` (str, 2–100 chars): Karnataka district where the primary trading premises reside.
- `state` (str): Defaults to `Karnataka`.
- `public_phone` (str, 10–15 digits): Primary operational phone number.

### Optional Verification Identifiers & Contact:
- `taluk` (str, optional)
- `postal_address` (str, optional)
- `pincode` (str, 6 digits, optional)
- `latitude` & `longitude` (Decimal, authentic GPS coordinates, optional)
- `contact_person` (str, optional)
- `email` (EmailStr, optional)
- `website` (str, optional)
- `gstin` (str, 15-character GST format, optional)
- `pan` (str, 10-character PAN format, optional)
- `trade_license_no` (str, optional)
- `apmc_license_no` (str, optional)
- `fssai_license_no` (str, 14 digits, optional)
- `description` (str, optional)
- `operating_hours` (str, optional)
- `procurement_terms` (str, optional)
- `payment_terms` (str, optional)

---

## 4. Duplicate Detection & Uniqueness Rules

Before persisting a new buyer, `BuyerService.register_buyer()` screens for duplicate registrations against active records:

| Field | Match Type | Conflict Resolution / Error Response |
| :--- | :--- | :--- |
| `gstin` | Case-insensitive exact match | `409 Conflict`: "A buyer with this GSTIN is already registered." |
| `pan` | Case-insensitive exact match | `409 Conflict`: "A buyer with this PAN is already registered." |
| `apmc_license_no` | Case-insensitive exact match | `409 Conflict`: "A buyer with this APMC license number is already registered." |
| `public_phone` | Cleaned digit match | `409 Conflict`: "A buyer with this phone number is already registered." |
| `email` | Lowercase exact match | `409 Conflict`: "A buyer with this email address is already registered." |

---

## 5. Associated Commodities & Market Coverage

Registrants can declare interest in specific canonical crops from KrishiMitra's Crop Master:
- `crop_id`: Valid foreign key referencing `crops.id`.
- `variety`: Canonical variety or 'All Varieties'.
- `grade`: Specification grade or 'All Grades'.
- `minimum_quantity`: Decimal threshold (e.g., 10.0).
- `maximum_quantity`: Decimal ceiling (e.g., 500.0).
- `quantity_unit`: Standard unit (`Quintals`, `Kilograms`, `Metric Tonnes`, `Bags`).
- `price_basis`: Terms (`At Mandi`, `Farmgate / Pickup`, `Ex-Warehouse`).

Optional APMC market coverage can link the buyer to physical APMC markets (`markets.id`) where they operate a licensed trading shop or commission stall.

---

## 6. Registration Lifecycle Transition

```mermaid
flowchart TD
    A[Public Registration Submission] --> B{Duplicate Screening}
    B -- Conflict Found --> C[HTTP 409 Conflict Error]
    B -- No Conflict --> D[Generate Canonical Code: BYR-XXX-XXXX]
    D --> E[Insert into buyers table: is_verified=False, pending_verification]
    E --> F[Associate buyer_crops & documents]
    F --> G[Write audit log: action=REGISTER, status_to=pending_verification]
    G --> H[Return HTTP 201 Created with Registration Reference]
```

