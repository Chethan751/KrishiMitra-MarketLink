# KrishiMitra MarketLink — Crop Master API Documentation

The **Crop Master API** provides centralized access to agricultural commodity records across Karnataka with authoritative provenance citations, Kannada script terminology, and verification status tracking.

---

## Architecture Flow

All requests flow cleanly through the layered backend architecture:

```
FastAPI Router (`backend/app/api/routes/crops.py`)
       │
       ▼
Business Service (`backend/app/services/crop_service.py`)
       │
       ▼
Data Repository (`backend/app/repositories/crop_repository.py`)
       │
       ▼
PostgreSQL Database (`crops` table)
```

---

## Endpoints Summary

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/crops` | List active crops with pagination, category filter, and text search |
| `GET` | `/api/v1/crops/search?q={query}` | Search crops across English name, Kannada name, and code slug |
| `GET` | `/api/v1/crops/code/{code}` | Retrieve a crop by unique slug (e.g. `ragi`, `rice`) |
| `GET` | `/api/v1/crops/{crop_id}` | Retrieve a crop by integer primary key ID |

---

## Detailed Endpoint Reference

### 1. List Crops
`GET /api/v1/crops`

#### Query Parameters
- `page` *(optional, default: 1)*: Page number (1-indexed).
- `page_size` *(optional, default: 20, min: 1, max: 100)*: Number of items per page.
- `category` *(optional)*: Filter by commodity category (`cereals`, `pulses`, `oilseeds`, `horticulture`, `commercial_crops`).
- `search` *(optional)*: Filter by query term across English name, Kannada name, or code.

#### Example Response
```json
{
  "items": [
    {
      "id": 1,
      "code": "rice",
      "name": "Rice",
      "kannada_name": "ಅಕ್ಕಿ",
      "category": "cereals",
      "is_active": true,
      "source": "Karnataka.pdf - ICAR CAFRI 2024",
      "verification_status": "kannada_name_verified",
      "scientific_name": null,
      "source_page": "Page 6",
      "kannada_source": "Karnataka Legislative Council - Notified agricultural commodities, 2022",
      "created_at": "2026-10-30T13:21:40.123456Z",
      "updated_at": "2026-10-30T18:52:05.654321Z"
    }
  ],
  "pagination": {
    "total": 36,
    "page": 1,
    "page_size": 20,
    "total_pages": 2,
    "has_next": true,
    "has_previous": false
  }
}
```

---

### 2. Search Crops
`GET /api/v1/crops/search?q={query}`

Performs multi-attribute, case-insensitive and Unicode-aware search across:
- English name (e.g., `Tomato`, `Ragi`)
- Crop code slug (e.g., `groundnut`, `rice`)
- Kannada script name (e.g., `ರಾಗಿ`, `ಅಕ್ಕಿ`, `ಶೇಂಗಾ`)

#### Query Parameters
- `q` *(required, 1-100 characters)*: Search keyword.
- `limit` *(optional, default: 50, max: 100)*: Maximum number of results.

#### Example Request
`GET /api/v1/crops/search?q=ರಾಗಿ`

#### Example Response
```json
{
  "query": "ರಾಗಿ",
  "total": 1,
  "items": [
    {
      "id": 3,
      "code": "ragi",
      "name": "Ragi",
      "kannada_name": "ರಾಗಿ",
      "category": "cereals",
      "is_active": true,
      "source": "Karnataka.pdf - ICAR CAFRI 2024",
      "verification_status": "kannada_name_verified",
      "scientific_name": null,
      "source_page": "Page 6",
      "kannada_source": "Karnataka Legislative Council - Notified agricultural commodities, 2022",
      "created_at": "2026-10-30T13:21:40.123456Z",
      "updated_at": "2026-10-30T18:52:05.654321Z"
    }
  ]
}
```

---

### 3. Retrieve Crop by Code
`GET /api/v1/crops/code/{code}`

Fetches full crop record by unique alphanumeric slug (e.g., `ragi`, `groundnut`, `tur`).
Returns `404 Not Found` if the crop code does not exist.

---

### 4. Retrieve Crop by ID
`GET /api/v1/crops/{crop_id}`

Fetches full crop record by integer ID.
Returns `404 Not Found` if the ID does not exist.

---

## Kannada Verification Status Explanation

The KrishiMitra dataset maintains strict linguistic provenance and avoids inventing or fabricating agricultural terms:

1. **`kannada_name_verified` (6 crops)**:
   - **Crops**: Rice (`ಅಕ್ಕಿ`), Jowar (`ಜೋಳ`), Ragi (`ರಾಗಿ`), Maize (`ಮೆಕ್ಕೆಜೋಳ`), Bajra (`ಸಜ್ಜೆ`), Wheat (`ಗೋಧಿ`).
   - **Legal Provenance**: Verified against the statutory official gazette: *Karnataka Legislative Council — Notified agricultural commodities (2022)*.
2. **`kannada_name_user_approved_pending_source_verification` (30 crops)**:
   - **Crops**: Pulses (tur, bengal gram, horse gram, etc.), oilseeds, commercial crops, and horticulture commodities.
   - **Status**: The vernacular names are approved for farmer interface display and user recognition, while authoritative statutory gazette citations remain pending. Unverified names are never marked as verified.

---

## How to Run the Crop Seeder

The seeder synchronizes records from `database/seed/crops/crop_master.csv` into the PostgreSQL database idempotently:

```powershell
$env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\python database/scripts/seed_crops.py
```

### Seeder Capabilities:
- Validates all CSV headers and non-empty mandatory fields.
- Checks for duplicate crop codes.
- Asserts exactly 36 records in the dataset.
- Operates inside an atomic database transaction with automatic rollback on error.
- Preserves existing crop IDs and manually edited Kannada values.
- Synchronizes provenance fields (`source`, `verification_status`, `scientific_name`, `source_page`, `kannada_source`).

---

## How to Run Automated Tests

Run backend pytest suite:
```powershell
$env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\pytest backend/tests -v
```

Run specific crop test suite:
```powershell
$env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\pytest backend/tests/test_crops.py -v
```

