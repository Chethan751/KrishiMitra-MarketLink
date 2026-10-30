# Phase 8.7: Farmer Enquiries & Buyer Responses Specification

## 1. Objective & Farmer Privacy Invariants

The Farmer Enquiry module enables smallholder producers in Karnataka to directly submit commercial purchase enquiries to verified buyers or broadcast supply availability within their district.

### Core Privacy & Security Invariants:
1. **Explicit Telephone Consent**:
   - The farmer's mobile number is confidential by default.
   - Farmers must explicitly check a consent authorization checkbox (`consent_to_share_phone = True`) to share their mobile number with the recipient buyer.
   - If consent is **not** granted (`consent_to_share_phone = False`), the buyer inbox and API mask the phone number as:
     > `"Contact withheld by farmer (consent not granted)"`
2. **Buyer Ownership Verification**:
   - Only the buyer targeted by an enquiry (or an authorized administrative reviewer) can post a commercial price offer or response to that enquiry.
   - Attempting to respond to an enquiry directed at another buyer returns `HTTP 403 Forbidden`.
3. **Canonical Enquiry Code**:
   - Every enquiry receives a tracking identifier:
     $$\text{enquiry\_code} = \text{ENQ}-\text{YYYY}-\text{HEX6}$$

---

## 2. Enquiry Lifecycle & State Machine

```mermaid
stateDiagram-v2
    [*] --> submitted: Farmer Submits Enquiry
    submitted --> viewed: Buyer Opens Enquiry
    viewed --> responded: Buyer Submits Indicative Offer
    submitted --> responded: Direct Buyer Offer
    responded --> accepted: Farmer Accepts Offer
    responded --> declined: Farmer Declines Offer
    submitted --> expired: Passed availability date without response
    viewed --> expired: Passed availability date
    submitted --> cancelled: Farmer Withdraws Enquiry
    viewed --> cancelled: Farmer Withdraws
    responded --> [*]
    accepted --> [*]
    declined --> [*]
    expired --> [*]
    cancelled --> [*]
```

---

## 3. Data Schema & Models

### Farmer Enquiry Entity (`farmer_enquiries`):
- `enquiry_code`: E.g., `ENQ-2026-A1B2C3`.
- `farmer_name`: Name of farmer or farming family representative.
- `farmer_phone`: Mobile phone (protected by consent check).
- `consent_to_share_phone`: Boolean consent flag.
- `crop_id`: Reference to canonical crop.
- `variety`: Variety name or 'Local'.
- `quantity`: Quantity available (Decimal).
- `quantity_unit`: Unit (`Quintals`, `Bags`, `Tonnes`, `Kgs`).
- `expected_price`: Farmer's expected price per unit (optional Decimal).
- `available_from` & `available_until`: Availability date range.
- `district`, `taluk`, `village`: Location of the farm harvest.
- `target_buyer_id`: Specific buyer ID (nullable for broadcast enquiries).
- `status`: Lifecycle state (`submitted`, `viewed`, `responded`, `accepted`, `declined`, `expired`, `cancelled`).

### Buyer Enquiry Response (`buyer_enquiry_responses`):
- `enquiry_id`: Reference to parent enquiry.
- `buyer_id`: Responding buyer.
- `offered_price`: Indicative offer price per unit (Decimal).
- `price_unit`: Pricing unit (e.g. `Per Quintal`).
- `terms`: Delivery, grading, and payment conditions.
- `valid_until`: Offer validity timestamp.
- `notes`: Buyer message to the farmer.

---

## 4. API Endpoints

- `POST /api/v1/enquiries`: Create new farmer enquiry (public, farmer-facing).
- `GET /api/v1/enquiries`: List enquiries (supports phone filtering for farmer view, or buyer filtering for buyer inbox).
- `GET /api/v1/enquiries/{id}`: Detailed enquiry view with responses. Masks phone if unconsented.
- `POST /api/v1/enquiries/{id}/respond`: Buyer submits an indicative offer. Enforces recipient buyer authorization.
- `PATCH /api/v1/enquiries/{id}/status`: Farmer or buyer transitions status (`accepted`, `declined`, `cancelled`).

