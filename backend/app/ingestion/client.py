"""
KrishiMitra MarketLink — Source Client & Offline Seed Reader (Phase 6.3A)

This module provides:
  1. OgdApiClient: A robust, resilient client for the Open Government Data (data.gov.in)
     AGMARKNET Mandi Price API (Resource: 9ef84268-d588-465a-a308-a864a43d0070) with
     configurable pagination, bounded exponential backoff, rate-limit (HTTP 429) Retry-After
     handling, and strict secret redaction.
  2. OfflinePriceReader: A deterministic reader and validator for offline CSV and JSON seed files,
     routing observations through the canonical parser and exception handler without fabricating
     prices or mutating original source dates.
"""

import csv
import json
import logging
import os
from pathlib import Path
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple, Union
import httpx
from pydantic import BaseModel, Field

from backend.app.core.config import settings
from backend.app.ingestion.exception_handler import IngestionExceptionHandler
from backend.app.ingestion.parser import (
    ParsedPriceRecord,
    parse_upstream_record,
)

logger = logging.getLogger(__name__)


# ==============================================================================
# 1. CUSTOM EXCEPTION HIERARCHY
# ==============================================================================

class OgdClientError(Exception):
    """Base exception for all data.gov.in (OGD) client failures."""
    pass


class OgdAuthenticationError(OgdClientError):
    """Raised when OGD_API_KEY is missing, unauthorized, or invalid."""
    pass


class OgdRateLimitError(OgdClientError):
    """Raised when data.gov.in rate limits (HTTP 429) are encountered and retries exhausted."""
    def __init__(self, message: str, retry_after: Optional[int] = None):
        super().__init__(message)
        self.retry_after = retry_after


class OgdTimeoutError(OgdClientError):
    """Raised when network requests exceed timeout boundaries after retries."""
    pass


class OgdServerError(OgdClientError):
    """Raised when data.gov.in responds with HTTP 5xx server errors after retries."""
    def __init__(self, message: str, status_code: int):
        super().__init__(message)
        self.status_code = status_code


class OgdMalformedResponseError(OgdClientError):
    """Raised when API returns non-JSON or JSON missing mandatory schema fields."""
    pass


class OgdApiError(OgdClientError):
    """Raised for generic HTTP 4xx or unexpected gateway responses."""
    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


# ==============================================================================
# 2. SECRET REDACTION UTILITY
# ==============================================================================

def redact_secrets(text: Any, api_key: Optional[str] = None) -> str:
    """
    Sanitizes log messages, URLs, and exception strings so that API keys are never exposed.
    Replaces query parameters matching 'api-key=...' and occurrences of the secret string.
    """
    if text is None:
        return ""
    s = str(text)
    # Redact query parameter in URLs
    s = re.sub(r"([?&]api-key=)[^&]+", r"\1***REDACTED***", s, flags=re.IGNORECASE)
    # Redact verbatim key string if provided
    if api_key and len(api_key.strip()) >= 4:
        s = s.replace(api_key.strip(), "***REDACTED***")
    return s


# ==============================================================================
# 3. OGD API CLIENT
# ==============================================================================

class OgdApiClient:
    """
    Official HTTP client for Open Government Data (data.gov.in) commodity market prices.
    Resource: 9ef84268-d588-465a-a308-a864a43d0070 (AGMARKNET Daily Mandi Prices).

    Key Characteristics:
      - Reads API key securely from settings (settings.OGD_API_KEY).
      - Strict secret redaction across all logs, URLs, and errors.
      - Configurable pagination (default limit=100).
      - Bounded exponential backoff on transient errors (timeouts, 5xx, 429).
      - Respects gateway 'Retry-After' header on HTTP 429.
      - Never silently converts failed requests into empty successful datasets.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        resource_id: Optional[str] = None,
        timeout_seconds: float = 15.0,
        max_retries: int = 3,
        backoff_factor: float = 1.0,
        sleep_fn: Optional[Callable[[float], None]] = None,
    ):
        raw_key = api_key if api_key is not None else settings.OGD_API_KEY
        self.api_key = raw_key.strip() if raw_key else None
        self.base_url = (base_url or settings.OGD_API_BASE_URL).rstrip("/")
        self.resource_id = resource_id or settings.OGD_RESOURCE_ID
        self.endpoint_url = f"{self.base_url}/{self.resource_id}"
        self.timeout = timeout_seconds
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self.sleep = sleep_fn if sleep_fn is not None else time.sleep

    def is_configured(self) -> bool:
        """Returns True if a non-empty API key is configured."""
        return bool(self.api_key)

    def _sanitize(self, val: Any) -> str:
        """Internal helper to redact secrets from text."""
        return redact_secrets(val, self.api_key)

    def fetch_records(
        self,
        offset: int = 0,
        limit: int = 100,
        state: str = "Karnataka",
        extra_filters: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Fetches a single page of commodity price observations from data.gov.in.

        Parameters:
          - offset: Pagination offset (0-indexed).
          - limit: Items per page (default: 100).
          - state: Target state filter (default: 'Karnataka').
          - extra_filters: Optional dict of field filters (e.g. {'commodity': 'Tomato'}).

        Returns:
          Dict containing 'records' (List[Dict]), 'total' (int), and 'count' (int).

        Raises:
          - OgdAuthenticationError: If API key is missing or rejected by gateway.
          - OgdRateLimitError: If HTTP 429 is received and retries exhausted.
          - OgdTimeoutError: If request times out and retries exhausted.
          - OgdServerError: If HTTP 5xx is returned and retries exhausted.
          - OgdMalformedResponseError: If response is non-JSON or missing records.
          - OgdApiError: On unexpected 4xx errors.
        """
        if not self.is_configured():
            raise OgdAuthenticationError(
                "OGD_API_KEY is not configured in application settings. "
                "Live API ingestion requires a valid statutory API key registered at data.gov.in."
            )

        if limit < 1:
            raise ValueError(f"limit must be >= 1, received {limit}")
        if offset < 0:
            raise ValueError(f"offset must be >= 0, received {offset}")

        params: Dict[str, Any] = {
            "api-key": self.api_key,
            "format": "json",
            "offset": offset,
            "limit": limit,
            "filters[state]": state,
        }
        if extra_filters:
            for k, v in extra_filters.items():
                params[f"filters[{k}]"] = str(v)

        headers = {
            "User-Agent": "KrishiMitra-MarketLink/1.0 (Agricultural Price Ingestion Engine; contact@krishimitra.org)",
            "Accept": "application/json",
        }

        # Bounded exponential backoff loop
        last_exception: Optional[Exception] = None

        with httpx.Client(timeout=httpx.Timeout(self.timeout, connect=5.0)) as client:
            for attempt in range(self.max_retries + 1):
                try:
                    resp = client.get(self.endpoint_url, params=params, headers=headers)
                except httpx.TimeoutException as exc:
                    last_exception = exc
                    if attempt < self.max_retries:
                        delay = self.backoff_factor * (2 ** attempt)
                        logger.warning(f"data.gov.in request timed out (attempt {attempt + 1}/{self.max_retries + 1}). Retrying in {delay}s...")
                        self.sleep(delay)
                        continue
                    raise OgdTimeoutError(
                        f"data.gov.in request timed out after {self.timeout}s and {self.max_retries} retries."
                    ) from exc
                except httpx.RequestError as exc:
                    last_exception = exc
                    if attempt < self.max_retries:
                        delay = self.backoff_factor * (2 ** attempt)
                        logger.warning(f"data.gov.in network error: {self._sanitize(exc)}. Retrying in {delay}s...")
                        self.sleep(delay)
                        continue
                    raise OgdApiError(
                        f"data.gov.in connection failed: {self._sanitize(exc)}"
                    ) from exc

                # Handle HTTP Status Codes
                status = resp.status_code

                if status == 200:
                    try:
                        data = resp.json()
                    except json.JSONDecodeError as json_err:
                        raise OgdMalformedResponseError(
                            f"data.gov.in returned HTTP 200 but response body is not valid JSON: {self._sanitize(resp.text[:200])}"
                        ) from json_err

                    if not isinstance(data, dict):
                        raise OgdMalformedResponseError(
                            f"data.gov.in JSON root is not an object (received {type(data).__name__})."
                        )

                    if "records" not in data or not isinstance(data.get("records"), list):
                        raise OgdMalformedResponseError(
                            "data.gov.in JSON response is missing mandatory 'records' list field."
                        )

                    return data

                # Authentication Failures (HTTP 400 or 403)
                if status == 400:
                    body_lower = resp.text.lower()
                    if "authorization" in body_lower or "api-key" in body_lower:
                        raise OgdAuthenticationError(
                            f"data.gov.in gateway rejected request: Authorization field missing or invalid. Server: {self._sanitize(resp.text)}"
                        )
                    raise OgdApiError(
                        f"data.gov.in returned HTTP 400 Bad Request: {self._sanitize(resp.text)}",
                        status_code=400,
                    )

                if status == 403:
                    raise OgdAuthenticationError(
                        f"data.gov.in gateway rejected API key (HTTP 403 Forbidden): {self._sanitize(resp.text)}"
                    )

                # Rate Limiting (HTTP 429)
                if status == 429:
                    retry_after_hdr = resp.headers.get("retry-after")
                    retry_after_val: Optional[int] = None
                    if retry_after_hdr and retry_after_hdr.strip().isdigit():
                        retry_after_val = int(retry_after_hdr.strip())

                    if attempt < self.max_retries:
                        delay = float(retry_after_val) if retry_after_val is not None else (self.backoff_factor * (2 ** attempt))
                        logger.warning(f"data.gov.in rate limit encountered (HTTP 429). Retrying in {delay}s (attempt {attempt + 1}/{self.max_retries + 1})...")
                        self.sleep(delay)
                        continue

                    raise OgdRateLimitError(
                        f"data.gov.in rate limit exceeded (HTTP 429). Retries exhausted after {self.max_retries} attempts.",
                        retry_after=retry_after_val,
                    )

                # Server Errors (HTTP 5xx)
                if status in (500, 502, 503, 504):
                    if attempt < self.max_retries:
                        delay = self.backoff_factor * (2 ** attempt)
                        logger.warning(f"data.gov.in server error HTTP {status}. Retrying in {delay}s (attempt {attempt + 1}/{self.max_retries + 1})...")
                        self.sleep(delay)
                        continue

                    raise OgdServerError(
                        f"data.gov.in server error HTTP {status}. Retries exhausted after {self.max_retries} attempts: {self._sanitize(resp.text[:200])}",
                        status_code=status,
                    )

                # Unhandled HTTP 4xx
                raise OgdApiError(
                    f"data.gov.in returned unexpected HTTP {status}: {self._sanitize(resp.text[:200])}",
                    status_code=status,
                )

        # Fallback if loop terminates abnormally
        raise OgdApiError(f"Request terminated unexpectedly: {self._sanitize(last_exception)}")

    def fetch_all_karnataka_records(
        self,
        batch_size: int = 100,
        max_pages: Optional[int] = None,
        extra_filters: Optional[Dict[str, str]] = None,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Traverses all paginated records for Karnataka from data.gov.in.

        Returns:
          (records, metadata) where records is the accumulated List of row dicts.
        """
        all_records: List[Dict[str, Any]] = []
        offset = 0
        pages_fetched = 0
        total_available: Optional[int] = None

        while True:
            if max_pages is not None and pages_fetched >= max_pages:
                break

            data = self.fetch_records(
                offset=offset,
                limit=batch_size,
                state="Karnataka",
                extra_filters=extra_filters,
            )
            records = data.get("records", [])
            total_available = data.get("total", total_available)

            if not records:
                break

            all_records.extend(records)
            pages_fetched += 1
            offset += len(records)

            if total_available is not None and offset >= total_available:
                break

            if len(records) < batch_size:
                break

        return all_records, {
            "total_available": total_available,
            "total_retrieved": len(all_records),
            "pages_fetched": pages_fetched,
            "batch_size": batch_size,
        }


# ==============================================================================
# 4. OFFLINE PRICE READER (CSV & JSON)
# ==============================================================================

class OfflineReadResult(BaseModel):
    """Encapsulates the audit output of an offline CSV/JSON seed ingestion run."""
    file_path: str = Field(..., description="Absolute or relative path of read file")
    total_rows: int = Field(..., ge=0, description="Total rows/records inspected")
    valid_count: int = Field(..., ge=0, description="Count of successfully parsed records")
    rejected_count: int = Field(..., ge=0, description="Count of rejected/exception records")
    valid_records: List[ParsedPriceRecord] = Field(default_factory=list, description="Validated parsed records")
    exception_summary: Dict[str, int] = Field(default_factory=dict, description="Rejections grouped by error code")


class OfflinePriceReader:
    """
    Deterministic reader for offline CSV and JSON price seed files.

    Integrity Guarantees:
      - Validates file existence, non-emptiness, and UTF-8 encoding.
      - Enforces presence of mandatory logical columns (commodity, market, district, date, modal).
      - Preserves original source dates without alteration.
      - Never creates synthetic or extrapolated prices.
      - Never marks unverified CSV data as verified automatically.
      - Routes every invalid or unmapped observation to the IngestionExceptionHandler.
    """

    MANDATORY_LOGICAL_COLUMNS = {
        "commodity": ["commodity", "crop_name", "crop"],
        "market": ["market", "market_name"],
        "district": ["district"],
        "reported_date": ["arrival_date", "reported_date", "date"],
        "modal_price": ["modal_price", "modal"],
    }

    def __init__(self, default_exception_handler: Optional[IngestionExceptionHandler] = None):
        self.default_exception_handler = default_exception_handler or IngestionExceptionHandler()

    def _validate_file_path(self, file_path: Union[str, Path]) -> Path:
        """Validates file existence and non-zero size."""
        p = Path(file_path)
        if not p.exists():
            raise FileNotFoundError(f"Offline price file not found: {p.resolve()}")
        if not p.is_file():
            raise ValueError(f"Path is not a regular file: {p.resolve()}")
        if p.stat().st_size == 0:
            raise ValueError(f"Offline price file is empty (0 bytes): {p.resolve()}")
        return p

    def _find_column(self, headers: List[str], logical_name: str) -> Optional[str]:
        """Matches logical field name against header variants case-insensitively."""
        candidates = self.MANDATORY_LOGICAL_COLUMNS[logical_name]
        header_map = {h.strip().lower(): h for h in headers if h}
        for c in candidates:
            if c.lower() in header_map:
                return header_map[c.lower()]
        return None

    def read_csv(
        self,
        file_path: Union[str, Path],
        exception_handler: Optional[IngestionExceptionHandler] = None,
        source_agency: str = "Offline CSV Seed",
    ) -> OfflineReadResult:
        """
        Reads and parses an offline CSV price seed file.
        Preserves original values, validates headers, and routes rejected rows to exception handler.
        """
        path = self._validate_file_path(file_path)
        handler = exception_handler or self.default_exception_handler

        try:
            with open(path, mode="r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                headers = reader.fieldnames or []

                # Validate mandatory column presence
                missing_fields = []
                for logical in self.MANDATORY_LOGICAL_COLUMNS:
                    if not self._find_column(headers, logical):
                        missing_fields.append(logical)

                if missing_fields:
                    raise ValueError(
                        f"Missing required CSV column(s): {sorted(missing_fields)}. "
                        f"Found headers: {headers}"
                    )

                valid_records: List[ParsedPriceRecord] = []
                total_rows = 0
                rejected_count = 0

                for row in reader:
                    total_rows += 1
                    # Clean whitespace in keys and values
                    clean_row = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
                    parsed, exc = parse_upstream_record(clean_row, source_agency=source_agency)

                    if parsed:
                        valid_records.append(parsed)
                    elif exc:
                        handler.record_exception(exc)
                        rejected_count += 1

        except UnicodeDecodeError as err:
            raise ValueError(f"Invalid file encoding for {path.name}. UTF-8 encoding required.") from err

        return OfflineReadResult(
            file_path=str(path.resolve()),
            total_rows=total_rows,
            valid_count=len(valid_records),
            rejected_count=rejected_count,
            valid_records=valid_records,
            exception_summary=handler.get_summary(),
        )

    def read_json(
        self,
        file_path: Union[str, Path],
        exception_handler: Optional[IngestionExceptionHandler] = None,
        source_agency: str = "Offline JSON Seed",
    ) -> OfflineReadResult:
        """
        Reads and parses an offline JSON price seed file.
        Accepts either a List of record objects or a Dict containing a 'records' List.
        """
        path = self._validate_file_path(file_path)
        handler = exception_handler or self.default_exception_handler

        try:
            with open(path, mode="r", encoding="utf-8-sig") as f:
                content = json.load(f)
        except UnicodeDecodeError as err:
            raise ValueError(f"Invalid file encoding for {path.name}. UTF-8 encoding required.") from err
        except json.JSONDecodeError as err:
            raise ValueError(f"Invalid JSON syntax in {path.name}: {err}") from err

        # Extract record list
        if isinstance(content, list):
            raw_records = content
        elif isinstance(content, dict) and "records" in content and isinstance(content["records"], list):
            raw_records = content["records"]
        else:
            raise ValueError(
                f"JSON root in {path.name} must be an array of records or an object containing a 'records' array."
            )

        valid_records: List[ParsedPriceRecord] = []
        total_rows = len(raw_records)
        rejected_count = 0

        for idx, rec in enumerate(raw_records):
            if not isinstance(rec, dict):
                raise ValueError(f"Record at index {idx} in {path.name} is not an object (found {type(rec).__name__}).")

            parsed, exc = parse_upstream_record(rec, source_agency=source_agency)
            if parsed:
                valid_records.append(parsed)
            elif exc:
                handler.record_exception(exc)
                rejected_count += 1

        return OfflineReadResult(
            file_path=str(path.resolve()),
            total_rows=total_rows,
            valid_count=len(valid_records),
            rejected_count=rejected_count,
            valid_records=valid_records,
            exception_summary=handler.get_summary(),
        )

    def read_file(
        self,
        file_path: Union[str, Path],
        exception_handler: Optional[IngestionExceptionHandler] = None,
        source_agency: Optional[str] = None,
    ) -> OfflineReadResult:
        """Convenience method that routes to read_csv or read_json based on file extension."""
        path = Path(file_path)
        ext = path.suffix.lower()
        if ext == ".csv":
            return self.read_csv(path, exception_handler, source_agency or "Offline CSV Seed")
        elif ext == ".json":
            return self.read_json(path, exception_handler, source_agency or "Offline JSON Seed")
        else:
            raise ValueError(f"Unsupported file format '{ext}' for {path.name}. Supported: .csv, .json")

