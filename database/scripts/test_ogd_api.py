"""
KrishiMitra MarketLink — data.gov.in (OGD India) Source Authentication & Verification Tool

Official Resource:
  Title: Current Daily Price of Various Commodities from various Markets (Mandi)
  Resource ID: 9ef84268-d588-465a-a308-a864a43d0070
  Publisher: Directorate of Marketing & Inspection (DMI), Ministry of Agriculture

Security Guidelines:
  - OGD_API_KEY is read strictly from environment or .env file.
  - The API key is NEVER logged, printed to console, or written to disk.
  - Authenticated calls must yield HTTP 200 with genuine records before claiming success.
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional, Tuple
from dotenv import load_dotenv

load_dotenv()

RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
BASE_URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"


def get_masked_key(key: Optional[str]) -> str:
    """Returns a safely masked representation of an API key for diagnostic logging."""
    if not key:
        return "<NOT_SET>"
    clean = key.strip()
    if len(clean) <= 6:
        return "***"
    return f"***{clean[-4:]}"


def test_ogd_authentication(api_key: Optional[str]) -> Tuple[bool, int, Dict[str, Any], str]:
    """
    Executes an empirical connectivity and authentication test against data.gov.in.
    Returns (success: bool, status_code: int, response_data: dict, diagnostic_message: str).
    """
    if not api_key:
        # Test endpoint reachability without key to inspect gateway headers and error response
        req_url = f"{BASE_URL}?format=json"
        req = urllib.request.Request(
            req_url,
            headers={"User-Agent": "KrishiMitra-MarketLink/1.0 (Agriculture Data Integration)"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return False, resp.status, data, "Gateway unexpectedly allowed unauthenticated access."
        except urllib.error.HTTPError as err:
            err_body = err.read().decode("utf-8", errors="replace")
            try:
                data = json.loads(err_body)
            except Exception:
                data = {"raw_error": err_body}
            msg = (
                f"Gateway enforced authentication as expected (HTTP {err.code}: {err.reason}). "
                f"Server response: {json.dumps(data)}"
            )
            return False, err.code, data, msg
        except Exception as exc:
            return False, 0, {}, f"Network reachability failure: {str(exc)}"

    # When key is present, execute authenticated test for Karnataka mandi prices
    params = {
        "api-key": api_key.strip(),
        "format": "json",
        "filters[state]": "Karnataka",
        "offset": 0,
        "limit": 5,
    }
    encoded_url = f"{BASE_URL}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        encoded_url,
        headers={"User-Agent": "KrishiMitra-MarketLink/1.0 (Agriculture Data Integration)"},
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw_body = resp.read().decode("utf-8")
            data = json.loads(raw_body)
            total = data.get("total", 0)
            count = data.get("count", len(data.get("records", [])))
            msg = (
                f"Authenticated successfully (HTTP {resp.status} OK). "
                f"Retrieved {count} records out of {total} total available for Karnataka."
            )
            return True, resp.status, data, msg
    except urllib.error.HTTPError as err:
        err_body = err.read().decode("utf-8", errors="replace")
        try:
            data = json.loads(err_body)
        except Exception:
            data = {"raw_error": err_body}
        
        if err.code == 403:
            msg = (
                f"Authentication failed (HTTP 403 Forbidden). "
                f"The provided API key is invalid, inactive, or unauthorized by Tyk gateway. "
                f"Server message: {json.dumps(data)}"
            )
        elif err.code == 429:
            msg = (
                f"Rate limit exceeded (HTTP 429 Too Many Requests). "
                f"The quota for this API key has been exhausted."
            )
        else:
            msg = f"HTTP Error {err.code}: {err.reason}. Server message: {json.dumps(data)}"
        return False, err.code, data, msg
    except Exception as exc:
        return False, 0, {}, f"Network connection error during authenticated request: {str(exc)}"


def inspect_records_schema(records: list) -> Dict[str, Any]:
    """Inspects response record fields, detected data types, and nullability."""
    if not records:
        return {"total_inspected": 0, "fields": {}}

    field_summary = {}
    for rec in records:
        for k, v in rec.items():
            if k not in field_summary:
                field_summary[k] = {
                    "types_seen": set(),
                    "sample_value": v,
                    "nullable": False,
                }
            field_summary[k]["types_seen"].add(type(v).__name__)
            if v is None or v == "":
                field_summary[k]["nullable"] = True

    # Convert sets to sorted lists for JSON serialization
    serialized = {}
    for k, v in field_summary.items():
        serialized[k] = {
            "types": sorted(list(v["types_seen"])),
            "sample_value": v["sample_value"],
            "nullable": v["nullable"],
        }
    return {"total_inspected": len(records), "fields": serialized}


def main():
    print("=" * 80)
    print("KrishiMitra MarketLink — OGD India Mandi Price API Evaluation (Phase 6.3)")
    print(f"Target Resource ID: {RESOURCE_ID}")
    print(f"Resource URL:       {BASE_URL}")
    print("=" * 80)

    api_key = os.getenv("OGD_API_KEY") or os.getenv("DATA_GOV_IN_API_KEY")
    masked = get_masked_key(api_key)
    print(f"Status of OGD_API_KEY: {'[CONFIGURED]' if api_key else '[NOT CONFIGURED]'}")
    print(f"Masked Key Identifier:  {masked}")
    print("-" * 80)

    success, status_code, data, message = test_ogd_authentication(api_key)

    print(f"HTTP Status: {status_code}")
    print(f"Diagnostic:  {message}")
    print("-" * 80)

    if not success:
        print("[CRITICAL] Authenticated access could NOT be verified.")
        print("In accordance with Phase 6.3 requirements, live automated ingestion is HALTED.")
        print()
        print("REQUIRED SETUP TO ENABLE LIVE OGD INGESTION:")
        print("1. Register for an official developer account at https://data.gov.in")
        print("2. Navigate to 'My Account' -> 'API Key' to generate your unique statutory key.")
        print("3. Ensure subscription to dataset: 'Current Daily Price of Various Commodities from various Markets (Mandi)'.")
        print("4. Add the key to your environment or .env file:")
        print("     OGD_API_KEY=<your_32_character_hex_key>")
        print("5. Re-run this verification script:")
        print("     python database/scripts/test_ogd_api.py")
        print("=" * 80)
        sys.exit(1)

    print("[SUCCESS] Authenticated Karnataka sample retrieved successfully!")
    records = data.get("records", [])
    schema = inspect_records_schema(records)
    print(f"Total Available Records (Karnataka): {data.get('total')}")
    print(f"Sample Records Inspected:           {schema['total_inspected']}")
    print()
    print("Detected Fields & Data Types:")
    for field_name, meta in schema["fields"].items():
        print(f"  - {field_name:15}: types={meta['types']}, nullable={meta['nullable']}, sample='{meta['sample_value']}'")
    print("=" * 80)
    sys.exit(0)


if __name__ == "__main__":
    main()

