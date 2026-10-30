# Phase 8.6: Nearby Buyer Search & Geolocation Specification

## 1. Objective & Geolocation Invariants

Farmers require discovery of buyers located near their farms, villages, or local APMC mandis to minimize produce transportation costs, transit post-harvest losses, and logistical delays.

### Mandatory Geolocation Invariants:
1. **Haversine Straight-Line Distance**: All calculated distances are geodesic straight-line estimates computed via the spherical Haversine formula.
2. **Explicit Labeling**: The UI and API explicitly label this distance as `"Straight-line distance (Haversine)"` rather than actual road travel distance.
3. **No Coordinate Fabrication**: If a buyer or farmer lacks verified latitude/longitude coordinates, the platform **never** defaults to Bengaluru or arbitrary center coordinates.
4. **Honest Fallback**: When coordinates are absent, the system gracefully falls back to administrative **District and Taluk matching**, displaying:
   > *"District / Taluk match (no GPS coordinates provided)"* with `distance_km = null`.

---

## 2. Haversine Mathematical Model

The straight-line surface distance $d$ between two points $(\phi_1, \lambda_1)$ and $(\phi_2, \lambda_2)$ on a spherical Earth of radius $R = 6371\text{ km}$ is defined by:

$$\Delta\phi = \phi_2 - \phi_1$$
$$\Delta\lambda = \lambda_2 - \lambda_1$$
$$a = \sin^2\left(\frac{\Delta\phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta\lambda}{2}\right)$$
$$c = 2 \cdot \text{atan2}\left(\sqrt{a}, \sqrt{1-a}\right)$$
$$d = R \cdot c$$

In `BuyerService.compute_haversine_distance()`, all angle values are converted from degrees to radians, computed in high precision, and rounded to 1 decimal place (e.g. `14.2 km`).

---

## 3. Nearby Discovery Endpoint (`GET /api/v1/buyers/nearby`)

### Query Parameters:
| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `latitude` | Float / Decimal | Optional | Farmer's current latitude (e.g. `12.52` for Mandya). |
| `longitude` | Float / Decimal | Optional | Farmer's current longitude (e.g. `76.89` for Mandya). |
| `radius_km` | Float | Optional | Maximum straight-line search radius in km (default `50.0`, max `300.0`). |
| `district` | String | Optional | Primary district filter (e.g., `Mandya`). |
| `taluk` | String | Optional | Taluk filter (e.g., `Pandavapura`). |
| `crop_id` | Integer | Optional | Filter to buyers seeking this canonical crop. |
| `crop_code` | String | Optional | Filter by canonical crop slug (e.g. `ragi`). |
| `buyer_type` | String | Optional | Filter by buyer category. |

---

## 4. Distance Calculation & Sorting Matrix

```mermaid
flowchart TD
    A[Nearby Request Received] --> B{Are lat/lng provided?}
    B -- Yes --> C[Fetch active verified buyers]
    C --> D{Does buyer have lat/lng?}
    D -- Yes --> E[Compute Haversine distance]
    E --> F{distance <= radius_km?}
    F -- Yes --> G[Include with distance_km & label 'Straight-line distance (Haversine)']
    F -- No --> H[Exclude from results]
    D -- No --> I{Does buyer match requested district?}
    I -- Yes --> J[Include with distance_km=null & label 'District / Taluk match (no GPS)']
    I -- No --> K[Exclude]
    B -- No --> L[Fallback to standard District/Taluk match with distance_km=null]
    G --> M[Sort: nearest GPS distance first, followed by district matches]
    J --> M
    L --> N[Sort: verified status and business name]
```

