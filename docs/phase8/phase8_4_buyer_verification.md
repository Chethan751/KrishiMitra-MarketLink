# Phase 8.4: Buyer Verification Specification & Governance

## 1. Governance Principles & Agricultural Trust

In agricultural marketing platforms, unverified buyer listings expose smallholder farmers to severe counterparty risks, delayed payments, distress sales, and illicit intermediary brokerage. 

KrishiMitra MarketLink implements a strict administrative verification protocol before any buyer can display verified badges or appear in trusted public discovery lists.

### Verification States

```mermaid
stateDiagram-v2
    [*] --> pending_verification: Self-Registration
    pending_verification --> in_review: Reviewer assigns / opens case
    pending_verification --> verified: Direct Approval by Admin
    in_review --> verified: Verified credentials & licenses
    in_review --> rejected: Invalid/fraudulent documents
    in_review --> info_requested: Missing or unclear proof
    info_requested --> pending_verification: Buyer resubmits docs
    verified --> suspended: Breach of terms / farmer dispute
    suspended --> verified: Dispute resolved & clearance granted
    rejected --> [*]
```

| Verification Status | Meaning | Public Discovery Exposure |
| :--- | :--- | :--- |
| `pending_verification` | Freshly registered entity awaiting verification. | Filterable in Admin Queue; hidden from verified-only farmer view. |
| `in_review` | Verification officer is validating physical records or portal licenses. | Internal review only. |
| `verified` | Credentials, physical mandi shop, or trade license formally confirmed. | **Exposed in public search** with verified badge. |
| `rejected` | Fraudulent, inactive, duplicate, or unverified entity. | **Blocked** from public view and enquiry receipt. |
| `info_requested` | Reviewer requires updated GST, trade license, or mandi shop chit. | Pending clarification. |
| `suspended` | Administrative lock due to farmer dispute or non-payment. | **Delisted** immediately. |

---

## 2. Verification Badges & Qualifying Credentials

When approved, the administrative reviewer assigns a specific `verification_badge` based on the verified documentation:

| Verification Badge | Qualifying Documentation / Source |
| :--- | :--- |
| **APMC Licensed Trader** | Valid KSAMB / APMC Market Committee trader or commission agent license. |
| **FPO Direct Procurer** | Registered FPO certificate (NABARD / SFAC / State Horticulture Dept). |
| **Institutional Buyer** | Valid corporate GSTIN, CIN, and direct procurement permit. |
| **FSSAI Certified Processor** | Active 14-digit FoSCoS FSSAI manufacturing/processing license. |
| **Verified Local Buyer** | Gram Panchayat / Taluk Trade License and physical premises verification. |

---

## 3. Administrative Review API & Verification Enforcement

### Rejection Invariant
Any administrative rejection **must** provide a detailed, non-empty `rejection_reason`. Attempting to reject a buyer with a blank or whitespace-only reason triggers an immediate `HTTP 422 Unprocessable Content` response.

### Role-Based Access Control (RBAC)
Only authenticated users with one of the following roles can perform verification transitions:
- `admin`
- `market_officer`
- `apmc_secretary`
- `system`

Unauthenticated or unauthorized callers receive `HTTP 403 Forbidden`.

### Review Actions & Endpoints:

- `POST /api/v1/buyers/{id}/verify`:
  - Body: `{ verification_badge, notes }`
  - Sets: `is_verified = True`, `verification_status = 'verified'`, `verification_badge = badge`, `verified_at = now()`, `verified_by = reviewer`.
- `POST /api/v1/buyers/{id}/reject`:
  - Body: `{ rejection_reason, notes }`
  - Sets: `is_verified = False`, `verification_status = 'rejected'`, `rejection_reason = reason`.
- `POST /api/v1/buyers/{id}/request-info`:
  - Body: `{ required_information, notes }`
  - Sets: `verification_status = 'info_requested'`.
- `POST /api/v1/buyers/{id}/suspend`:
  - Body: `{ suspension_reason, notes }`
  - Sets: `is_verified = False`, `verification_status = 'suspended'`, `is_active = False`.

---

## 4. Immutable Audit Trail

Every verification lifecycle change generates an immutable record in the `buyer_audit_logs` table containing:
- `buyer_id`: Target buyer entity.
- `action`: `REGISTER`, `START_REVIEW`, `VERIFY`, `REJECT`, `REQUEST_INFO`, `SUSPEND`, `REACTIVATE`.
- `performed_by`: Reviewer user ID or role identifier.
- `status_from` & `status_to`: Exact status transition.
- `notes`: Administrative comments, license cross-reference links, or reasons.
- `ip_address`: Submitter IP address.
- `created_at`: Microsecond UTC timestamp.

