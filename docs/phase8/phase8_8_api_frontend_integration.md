# Phase 8.8: API Architecture & Frontend Integration Specification

## 1. Backend REST Endpoints Architecture

KrishiMitra MarketLink exposes RESTful endpoints under `/api/v1` for buyer discovery, registration, verification, and farmer enquiries.

### Buyer Endpoints (`/api/v1/buyers`)

| Method | Endpoint | Description | Access / Roles |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/buyers` | Search and filter verified buyers with pagination. | Public / All |
| `GET` | `/api/v1/buyers/nearby` | Haversine distance-based nearby buyer discovery. | Public / All |
| `GET` | `/api/v1/buyers/{id}` | Detailed buyer profile including crops and documents. | Public / All |
| `POST` | `/api/v1/buyers` | Self-registration of agricultural buyers. | Public |
| `GET` | `/api/v1/buyers/admin/queue` | Administrative review queue for buyer applications. | Admin, Market Officer, APMC Secretary |
| `POST` | `/api/v1/buyers/{id}/verify` | Approve buyer and assign verification badge. | Admin, Market Officer, APMC Secretary |
| `POST` | `/api/v1/buyers/{id}/reject` | Reject buyer application (requires non-empty reason). | Admin, Market Officer, APMC Secretary |
| `POST` | `/api/v1/buyers/{id}/request-info` | Request additional information from applicant. | Admin, Market Officer, APMC Secretary |
| `POST` | `/api/v1/buyers/{id}/suspend` | Suspend active buyer due to dispute or violation. | Admin, Market Officer, APMC Secretary |
| `GET` | `/api/v1/buyers/{id}/audit-logs` | Retrieve immutable audit log history for a buyer. | Admin, Market Officer, APMC Secretary |

### Enquiry Endpoints (`/api/v1/enquiries`)

| Method | Endpoint | Description | Access / Roles |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/enquiries` | Submit farmer supply availability / purchase enquiry. | Public / Farmer |
| `GET` | `/api/v1/enquiries` | List farmer enquiries (filterable by phone or buyer ID). | Public / Authenticated |
| `GET` | `/api/v1/enquiries/{id}` | Retrieve enquiry details with privacy masking. | Public / Targeted Buyer |
| `POST` | `/api/v1/enquiries/{id}/respond` | Buyer posts indicative price offer and terms. | Target Buyer ID check |
| `PATCH` | `/api/v1/enquiries/{id}/status` | Update status (accepted, declined, cancelled). | Farmer / Target Buyer |

---

## 2. Frontend Client Services

Located in `frontend/src/services/`:
- `buyerService.ts`:
  - `listBuyers(params)`
  - `getNearbyBuyers(params)`
  - `getBuyer(id)`
  - `registerBuyer(payload)`
  - `getVerificationQueue(params)`
  - `verifyBuyer(id, payload)`
  - `rejectBuyer(id, payload)`
  - `requestBuyerInfo(id, payload)`
  - `suspendBuyer(id, payload)`
  - `getBuyerAuditLogs(id)`
- `enquiryService.ts`:
  - `createEnquiry(payload)`
  - `listEnquiries(params)`
  - `getEnquiry(id, viewerBuyerId)`
  - `respondToEnquiry(id, payload)`
  - `updateEnquiryStatus(id, payload)`

---

## 3. Frontend Pages & User Journeys

### 1. `BuyersPage.tsx` (`/buyers`)
- **Header**: Kannada title *"ಹತ್ತಿರದ ಖರೀದಿದಾರರು"* (Nearby Buyers & Aggregators) and honest verification badge explanation banner.
- **Filters**: Composable District selector (with all 31 Karnataka districts), Taluk filter, Crop filter (with all canonical crops), Buyer Type selector, and GPS Geolocation toggle (`Use My Current Location`).
- **Buyer Cards**: Display business name, canonical badge (`APMC Licensed Trader`, `FPO Direct Procurer`, etc.), commodities purchased, minimum quantities, straight-line distance (or honest fallback label), contact details, and actions.
- **Compare Modal**: Side-by-side comparison of up to 3 selected buyers (procurement crops, terms, minimum lot size, license badge).
- **Enquiry Modal**: In-place farmer enquiry dialog pre-populated with the target buyer's identity.

### 2. `BuyerRegistrationPage.tsx` (`/buyers/register`)
- Comprehensive self-registration form for Karnataka agricultural buyers.
- Supports entity details, GSTIN, PAN, APMC license, FoSCoS FSSAI license, operating hours, terms, and multi-commodity procurement specifications.
- Clear disclosure notice that submission enters `pending_verification` status.

### 3. `BuyerVerificationPage.tsx` (`/buyers/verify`)
- Administrative verification console for APMC secretaries and market officers.
- Real-time status counts (`Pending`, `In Review`, `Verified`, `Rejected`).
- Detailed application inspector with document references, license checks, and action triggers (`Verify & Issue Badge`, `Reject with Reason`, `Request Info`, `Suspend`).
- Embedded audit log timeline viewer showing chronological reviewer actions.

### 4. `FarmerEnquiriesPage.tsx` (`/farmer/enquiries`)
- Farmer enquiry tracker allowing farmers to lookup enquiries by phone number.
- State timeline (`Submitted` → `Viewed` → `Responded` → `Accepted`).
- Displays indicative commercial offers submitted by buyers with terms and expiry dates.

### 5. `BuyerEnquiriesPage.tsx` (`/buyer/enquiries`)
- Commercial inbox for registered buyers.
- Enforces farmer privacy protection: masks farmer telephone number unless explicit consent was granted.
- In-place response dialog allowing buyers to enter indicative price offers (₹/Quintal), delivery terms, and valid dates.

---

## 4. Navigation & Routing Updates

In `frontend/src/App.tsx`:
- `/buyers` → `<BuyersPage />`
- `/buyers/register` → `<BuyerRegistrationPage />`
- `/buyers/verify` → `<BuyerVerificationPage />`
- `/farmer/enquiries` → `<FarmerEnquiriesPage />`
- `/buyer/enquiries` → `<BuyerEnquiriesPage />`

In `frontend/src/components/landing/Navbar.tsx`:
- Added `"Nearby Buyers"` desktop link and mobile navigation pill.

