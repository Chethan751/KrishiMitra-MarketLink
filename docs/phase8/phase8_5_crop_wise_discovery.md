# Phase 8.5: Crop-Wise Buyer Discovery Specification

## 1. Objective

Smallholder farmers producing specific crops (e.g., Ragi in Mandya, Coconut in Tumakuru, Coffee in Chikkamagaluru, Onion in Hubballi) require direct discovery of commercial procurers actively seeking those commodities, without wading through general directory listings.

---

## 2. Crop Matching Logic & Canonical Integrity

KrishiMitra matches buyers to crops strictly through canonical relationships:
1. Every buyer-crop association references the canonical `crops` table (`buyer_crops.crop_id -> crops.id`).
2. Crop filtering can be performed by either integer `crop_id` or canonical slug `crop_code` (e.g. `ragi`, `tomato`, `onion`, `copra`).
3. Variety Handling:
   - If a buyer specifies a particular variety (e.g., `Hybrid`, `Local`, `Bangalore Rose`), they match enquiries for that variety.
   - If a buyer lists `All Varieties` (or `None`), they match any variety of that crop.
4. Grade Handling:
   - If a buyer specifies `Grade A`, they match premium lots.
   - If a buyer lists `All Grades` (or `None`), they match any lot grade.

---

## 3. Procurement Specification Display

For each matched buyer, the discovery API and UI expose:
- `crop_name` & `variety`
- `minimum_quantity` & `maximum_quantity` with unit (`Quintals`, `Bags`, `Tonnes`)
- `price_basis`: E.g., `At Mandi Stall`, `Farmgate / Spot Pickup`, `Delivered to Factory`
- Payment terms: E.g., `Immediate RTGS/UPI on weighment`, `APMC Standard (within 24 hours)`, `Cash at yard`

---

## 4. Query Architecture & Filtering Matrix

The endpoint `GET /api/v1/buyers` supports composable crop-specific query parameters:

| Parameter | Type | Behavior |
| :--- | :--- | :--- |
| `crop_id` | Integer | Filters buyers who actively procure this specific canonical crop. |
| `crop_code` | String | Resolves crop code to `crop_id` and filters active buyers. |
| `district` | String | Restricts crop search to buyers operating in this district. |
| `buyer_type` | String | Restricts to specific buyer categories (e.g., `Wholesaler`, `FPO / Cooperative`). |
| `is_verified` | Boolean | Defaults to `true` for farmer-facing views; set to `false` or omitted in admin views. |
| `variety` | String | Optional filter for matching variety preferences. |

---

## 5. Honest Zero-Match Handling

If no verified buyer currently procures the selected crop in the chosen district:
- The system **never** synthesizes hypothetical buyers or displays unverified entities as verified.
- The UI renders an informative empty state:
  > *"No verified buyers found procuring [Crop Name] in [District]. Try expanding your search to all districts, or submit an open farmer enquiry to registered buyers in Karnataka."*

