# Phase 8.1 — Karnataka Buyer Data Availability Matrix
**Project**: KrishiMitra MarketLink\
**Phase**: 8.1 (Buyer Data Source Research)\

This matrix details the field-by-field availability of buyer information across authentic Karnataka agricultural registries.

| Field Name | KSAMB APMC Traders | ReMS UMP | SFAC / NABARD FPOs | HOPCOMS | CAMPCO | FSSAI Processors | Platform Onboarding |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Business Legal Name** | Available | Available | Available | Available | Available | Available | Required |
| **Buyer Type / Category** | Available | Available | Available | Available | Available | Available | Required |
| **Statutory Registration #** | Available (APMC #) | Available (UTL #) | Available (CIN / Co-op) | Available | Available | Available (FSSAI #) | Required |
| **State** | Karnataka | Karnataka | Karnataka | Karnataka | Karnataka | Karnataka | Fixed (Karnataka) |
| **District** | Available | Available | Available | Available | Available | Available | Required |
| **Taluk** | Partial | Partial | Available | Available | Available | Available | Required |
| **Village / Town** | Partial | Partial | Available | Available | Available | Available | Optional |
| **Physical Address** | Available (Yard shop) | Available | Available | Available | Available | Available | Required |
| **Geo-Coordinates (Lat/Lng)** | Unavailable (Yard level only) | Unavailable | Unavailable | Available (Depot) | Available (Branch) | Unavailable | Optional (Explicit) |
| **Public Business Phone** | Partial (Landlines) | Restricted | Available (Office) | Available | Available | Masked | Consent-Required |
| **Public Business Email** | Partial | Available | Available | Available | Available | Masked | Consent-Required |
| **Purchased Crops** | Available (Notified) | Available | Available (Value chain) | Available | Specific | Available (Licensed) | Required |
| **Cultivar Varieties** | Unavailable | Unavailable | Partial | Partial | Available (Grades) | Unavailable | Optional |
| **Minimum Purchase Qty** | Unavailable | Unavailable | Seasonal | By Lot | By Bag | Industrial lot | Optional |
| **Maximum Capacity** | Unavailable | Unavailable | Warehouse Cap | Depot Cap | Godown Cap | Milling Cap | Optional |
| **Quantity Unit** | Quintals | Quintals | Quintals/MT | Kgs/Crates | Kgs/Bags | Metric Tonnes | Standardized |
| **Quality Requirements** | APMC FAQ | Fair Average | Value chain spec | Grade A/B | Chali/Bette/Koka | Industrial FAQ | Optional |
| **Payment Terms** | ReMS clearing | Instant Bank | Account Transfer | Immediate/Cheque | Immediate Bank | Commercial Terms | Required |
| **Live Dynamic Bids** | Session Only | Session Only | Offline | Published Daily | Published Weekly | Offline | Optional |
| **Verification Evidence** | APMC License | UTL Certificate | MCA Certificate | Statutory Act | Society Audit | FSSAI License | Document Upload |

---

## Key Synthesis & Design Implications for Phase 8.2

1. **No Automatic Verification**:
   No single automated statewide API exists that exposes live, authenticated buyer procurement books for all 31 districts. Therefore, platform buyers must either:
   - Be ingested from official statutory registries (KSAMB, SFAC FPO, HOPCOMS, CAMPCO) with verifiable statutory IDs, or
   - Self-register with uploaded documentary proof (APMC License, FSSAI, GSTIN, FPO Registration).
   In all cases, an authorized administrator must verify the credentials before the buyer appears in public discovery.

2. **Contact Protection**:
   Public business phone numbers and emails must be distinguished from private verification documents. Only contact details marked for public publication or shared under explicit consent are visible to farmers.

3. **Honest Empty State Requirement**:
   Because real buyers are being onboarded incrementally district-by-district, searches in districts or crops with 0 verified buyers must show an honest empty state with a clear call-to-action for local traders/FPOs to register.
