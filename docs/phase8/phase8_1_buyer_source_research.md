# Phase 8.1 — Karnataka Agricultural Buyer Data Source Research
**Project**: KrishiMitra MarketLink
**Phase**: 8.1 (Buyer Data Source Research)
**Author**: KrishiMitra MarketLink Architecture Team
**Focus Geography**: Karnataka (31 Districts, APMC Mandi Yards, Cooperative Networks, Agro-Processors)

---

## 1. Executive Summary

Empowering Karnataka smallholder and commercial farmers with market linkage requires connecting them to authentic, legally verified buyers. In strict accordance with the KrishiMitra MarketLink core integrity charter:
> **"Never fabricate buyer identities, contact details, business addresses, purchase offers, crop demand, or verification status."**

This research investigates the authentic, statutory, and publicly accessible data sources for agricultural buyers operating in Karnataka. It categorizes buyer types across six major segments:
1. **Regulated Mandi Traders & Commission Agents** (KAPMR Act 1966 / ReMS UMP)
2. **Farmer Producer Organizations & Companies (FPOs / FPCs)** (SFAC Karnataka / NABARD)
3. **Agricultural Cooperatives & Marketing Federations** (HOPCOMS, CAMPCO, TSS, MAMCOS)
4. **Institutional Agro-Processors & Millers** (FSSAI registered dal mills, flour mills, oil mills)
5. **Commodity Board Registered Exporters & Aggregators** (Spices Board Byadgi, Coffee Board)
6. **Self-Registered Commercial Buyers** (Direct platform onboarding subject to strict KYC)

---

## 2. In-Depth Source Investigation

### Source 1: Karnataka Directorate of Agricultural Marketing (KSAMB) & Marata Vahini
- **Official Name**: Karnataka State Agricultural Marketing Board (KSAMB) / Marata Vahini
- **Official URL**: `https://maratavahini.karnataka.gov.in` / `https://agrimarketing.karnataka.gov.in`
- **Geographic Coverage**: Statewide (160+ APMCs across 31 Karnataka districts).
- **Available Buyer Information**: APMC yard name, licensed trader name, trade license number, business category ('A' Class Commission Agent, 'B' Class Trader, Exporter), registered shop number in APMC yard.
- **Crop Categories**: All notified agricultural commodities including cereals, pulses, oilseeds, fruits, and vegetables.
- **Public Contact Availability**: Business shop address and APMC yard office location are public; personal mobile numbers are not published to prevent unsolicited spam.
- **API / Download Availability**: Web tabular reports and periodical PDFs; no real-time public REST API for buyer contact books.
- **Update Frequency**: Annual license renewal cycle (April–May) with rolling monthly updates for new license issuances.
- **Legal Collection & Reuse**: Statutory public register established under the Karnataka Agricultural Produce Marketing (Regulation) Act, 1966. Safe for directory citation with provenance.
- **Verification Possibility**: High. The license number can be validated against the APMC market administration records.
- **Limitations & Data Gaps**: Does not track day-to-day purchasing demand or individual trader cash-flow commitments.

---

### Source 2: Rashtriya e-Market Services (ReMS) / Unified Market Platform (UMP)
- **Official Name**: Rashtriya e-Market Services Private Limited (ReMS)
- **Official URL**: `https://remsl.in` (GoK and NCDEX e-Markets joint venture)
- **Geographic Coverage**: Unified license valid across 160+ APMC markets in Karnataka.
- **Available Buyer Information**: Unified Trader License (UTL) number, registered company name, registered district, authorized trading commodities.
- **Crop Categories**: Commercial crops, cereals (paddy, ragi, maize), pulses (tur, moong, chana), oilseeds (groundnut, sunflower).
- **Public Contact Availability**: Head office corporate details and registered email; individual trader direct phone numbers require platform-mediated consent.
- **API / Download Availability**: Member directory published periodically on portal; no public programmatic API.
- **Update Frequency**: Continuous regulatory maintenance.
- **Legal Collection & Reuse**: Public listing of licensed institutional buyers and traders eligible to bid on e-tenders.
- **Verification Possibility**: Very High. UTL number provides deterministic statutory verification.
- **Limitations & Data Gaps**: Session-based trading prices are recorded, but prospective buying requirements prior to auction are not publicly advertised.

---

### Source 3: SFAC Karnataka & NABARD FPO/FPC Registry
- **Official Name**: Small Farmers' Agri-Business Consortium (SFAC) & National Bank for Agriculture and Rural Development (NABARD) Karnataka Regional Office
- **Official URL**: `https://sfacindia.com` / `https://www.nabard.org`
- **Geographic Coverage**: 350+ FPOs/FPCs spread across Karnataka taluks.
- **Available Buyer Information**: FPO Corporate Identity Number (CIN) or Cooperative Society Registration Number, registered FPO title, registered office address (district, taluk, village), promoting institution (NABARD / SFAC / Horticulture Dept), active crop value chains.
- **Crop Categories**: Value-chain specific:
  - Kalaburagi, Bidar, Yadgir: Tur, Bengal Gram
  - Tumakuru, Mandya, Hassan: Ragi, Coconut, Millets
  - Kolar, Chikkaballapura: Tomato, Mango, Exotic Vegetables
  - Haveri, Dharwad, Gadag: Byadgi Chilli, Onion, Cotton
  - Kodagu, Chikkamagaluru: Coffee, Pepper, Cardamom
- **Public Contact Availability**: Official FPO email, CEO/Manager mobile number, and registered office address are published in official directories for market linkage.
- **API / Download Availability**: Structured downloadable Excel/CSV national directories with periodic state updates.
- **Update Frequency**: Quarterly / Annual review.
- **Legal Collection & Reuse**: Public statutory information intended explicitly for farmer and buyer market linkages.
- **Verification Possibility**: Very High. Can be verified via Ministry of Corporate Affairs (MCA) ROC portal or state cooperative registrar.
- **Limitations & Data Gaps**: Procurement seasons coincide with peak harvesting; FPOs may lack capital during non-procurement months.

---

### Source 4: Horticultural Producers' Co-operative Marketing and Processing Society (HOPCOMS)
- **Official Name**: HOPCOMS Karnataka
- **Official URL**: `https://hopcoms.karnataka.gov.in`
- **Geographic Coverage**: South Karnataka (Bengaluru Urban, Bengaluru Rural, Kolar, Chikkaballapura, Ramanagara, Mandya, Mysuru).
- **Available Buyer Information**: Procurement center names, taluk locations, central depot (Lalbagh, Bengaluru), grading standards, daily purchase guidelines.
- **Crop Categories**: Fresh vegetables (tomatoes, greens, onions, potatoes, beans) and fruits (mango, banana, papaya, grapes).
- **Public Contact Availability**: Procurement depot landlines and central administration contacts are public.
- **API / Download Availability**: Web published daily procurement prices and guidelines; no open REST API.
- **Update Frequency**: Daily procurement schedules.
- **Legal Collection & Reuse**: Government cooperative public guidelines.
- **Verification Possibility**: High. State-sponsored cooperative with permanent facilities.
- **Limitations & Data Gaps**: Only purchases produce conforming strictly to Grade A/B visual and sorting standards; rejects produce with pest blemish.

---

### Source 5: Specialized Commodity Federations & Cooperatives
- **Organizations**:
  - **CAMPCO Ltd** (`https://campco.org`): Arecanut, Cocoa, Rubber (Dakshina Kannada, Udupi, Shivamogga, Uttara Kannada).
  - **TSS Ltd (Totgars' Cooperative Sale Society)** (`https://tsssirsikar.com`): Arecanut, Spices (Sirsi, Uttara Kannada).
  - **MAMCOS (Malnad Areca Marketing Co-operative Society)**: Shivamogga, Chikkamagaluru.
  - **KMF (Karnataka Milk Federation / Cattle Feed Units)** (`https://kmfnandini.coop`): Maize, Soya, Fodder procurement.
- **Available Information**: Procurement branches, grading specifications, branch manager landlines, buying schedules.
- **Public Contact Availability**: Highly accessible public branch directories.
- **Update Frequency**: Weekly / Daily during marketing season.
- **Verification Possibility**: High. Established cooperative entities.

---

### Source 6: FSSAI Food Processors & Agro-Processing Registries
- **Official Name**: Food Safety and Standards Authority of India (FSSAI) — FoSCoS Karnataka
- **Official URL**: `https://foscos.fssai.gov.in`
- **Geographic Coverage**: All Karnataka industrial zones and agro-processing clusters (e.g. Kalaburagi Dal Mills Cluster, Channarayapatna Coir Cluster, Shivamogga Rice Mills).
- **Available Buyer Information**: FSSAI License/Registration number, Business Legal Name, Premises Address, District, Taluk, Product Category Code.
- **Crop Categories**: Grains, pulses, spices, oilseeds, fruits, vegetables.
- **Public Contact Availability**: Registered premises address; phone and email are masked in public registry without captcha verification.
- **Legal Collection & Reuse**: Regulatory transparency register; licensed status is verifiable via 14-digit FSSAI number.
- **Verification Possibility**: High via FoSCoS license validation.
- **Limitations & Data Gaps**: Captures industrial processing capacity, but does not provide dynamic purchase quantities or live buying tenders.

---

## 3. Data Integration & Verification Rules for KrishiMitra

To maintain absolute data integrity and farmer safety:

1. **Deterministic Verification Standard**:
   A buyer profile is marked `verified` (`verification_status = 'verified'`) **only** when supported by:
   - APMC Trader License Number (KSAMB)
   - Unified Trader License Number (ReMS)
   - FPC / FPO Corporate Identity Number (MCA / SFAC)
   - Cooperative Registration Number (RCS Karnataka)
   - FSSAI License Number (FoSCoS)
   - Verified physical address in Karnataka

2. **Strict Privacy Standards**:
   - Registered buyers can explicitly opt-in to display public business phone/email.
   - Farmer phone numbers are **never** published publicly or given to buyers without explicit enquiry consent.

3. **Status Distinction**:
   - `pending_verification`: Self-registered buyer awaiting administrative KYC check. Excluded from public discovery.
   - `under_review`: Reviewer requested additional documentation or license renewal.
   - `verified`: Formally verified against government statutory registers. Displayed in public discovery.
   - `rejected` / `suspended`: Failed verification, expired license, or fraudulent behavior. Barred from platform.
