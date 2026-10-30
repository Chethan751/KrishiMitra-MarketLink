import json
from pathlib import Path
from unittest.mock import MagicMock, patch
import httpx
import pytest

from backend.app.ingestion.client import (
    OgdApiClient,
    OgdAuthenticationError,
    OgdRateLimitError,
    OgdTimeoutError,
    OgdServerError,
    OgdMalformedResponseError,
    OgdApiError,
    OfflinePriceReader,
    redact_secrets,
)
from backend.app.ingestion.exception_handler import IngestionExceptionHandler


# ==============================================================================
# 1. SECRET REDACTION & MASKING TESTS
# ==============================================================================

def test_secret_redaction_in_urls_and_messages():
    """Validates that API keys and query parameters are redacted from text and URLs."""
    raw_key = "a1b2c3d4e5f678901234567890abcdef"
    url = f"https://api.data.gov.in/resource/12345?format=json&api-key={raw_key}&limit=10"

    sanitized = redact_secrets(url, raw_key)
    assert raw_key not in sanitized
    assert "api-key=***REDACTED***" in sanitized

    msg = f"Failed request with key {raw_key} at endpoint."
    sanitized_msg = redact_secrets(msg, raw_key)
    assert raw_key not in sanitized_msg
    assert "***REDACTED***" in sanitized_msg


# ==============================================================================
# 2. OGD API CLIENT TESTS (MOCKED HTTP)
# ==============================================================================

@pytest.fixture
def mock_sleep():
    """Mock sleep function to make backoff retries instantaneous in tests."""
    return MagicMock()


def test_ogd_client_missing_api_key_raises_error():
    """When OGD_API_KEY is None or empty, fetch_records raises OgdAuthenticationError."""
    client = OgdApiClient(api_key="")
    assert client.is_configured() is False

    with pytest.raises(OgdAuthenticationError) as exc_info:
        client.fetch_records(offset=0, limit=10)
    assert "OGD_API_KEY is not configured" in str(exc_info.value)


def test_ogd_client_successful_response(mock_sleep):
    """Tests successful HTTP 200 response returning structured records."""
    sample_payload = {
        "index_name": "test_index",
        "title": "Mandi Prices",
        "total": 2,
        "count": 2,
        "records": [
            {
                "state": "Karnataka",
                "district": "Kolar",
                "market": "Kolar",
                "commodity": "Tomato",
                "variety": "Hybrid",
                "grade": "FAQ",
                "arrival_date": "30/10/2026",
                "min_price": "1200",
                "max_price": "1800",
                "modal_price": "1550",
            },
            {
                "state": "Karnataka",
                "district": "Bengaluru Urban",
                "market": "Yeshwanthpur",
                "commodity": "Ragi",
                "variety": "Local",
                "grade": "FAQ",
                "arrival_date": "30/10/2026",
                "min_price": "2800",
                "max_price": "3400",
                "modal_price": "3100",
            },
        ],
    }

    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = 200
    mock_resp.json.return_value = sample_payload

    with patch.object(httpx.Client, "get", return_value=mock_resp) as mock_get:
        client = OgdApiClient(api_key="valid_dummy_key_12345", sleep_fn=mock_sleep)
        data = client.fetch_records(offset=0, limit=50)

        assert data["total"] == 2
        assert len(data["records"]) == 2
        assert data["records"][0]["commodity"] == "Tomato"

        # Verify query parameters
        mock_get.assert_called_once()
        called_params = mock_get.call_args[1]["params"]
        assert called_params["offset"] == 0
        assert called_params["limit"] == 50
        assert called_params["filters[state]"] == "Karnataka"


def test_ogd_client_pagination_traversal(mock_sleep):
    """Tests multi-page traversal stopping when total available records are retrieved."""
    page1 = {
        "total": 3,
        "count": 2,
        "records": [{"commodity": "Tomato", "market": "Kolar"}, {"commodity": "Ragi", "market": "Kolar"}],
    }
    page2 = {
        "total": 3,
        "count": 1,
        "records": [{"commodity": "Potato", "market": "Kolar"}],
    }

    resp1 = MagicMock(spec=httpx.Response, status_code=200)
    resp1.json.return_value = page1
    resp2 = MagicMock(spec=httpx.Response, status_code=200)
    resp2.json.return_value = page2

    with patch.object(httpx.Client, "get", side_effect=[resp1, resp2]):
        client = OgdApiClient(api_key="valid_dummy_key", sleep_fn=mock_sleep)
        all_recs, meta = client.fetch_all_karnataka_records(batch_size=2)

        assert len(all_recs) == 3
        assert meta["total_available"] == 3
        assert meta["total_retrieved"] == 3
        assert meta["pages_fetched"] == 2


def test_ogd_client_empty_valid_response(mock_sleep):
    """A valid response with 0 records must return empty list without error."""
    mock_resp = MagicMock(spec=httpx.Response, status_code=200)
    mock_resp.json.return_value = {"total": 0, "count": 0, "records": []}

    with patch.object(httpx.Client, "get", return_value=mock_resp):
        client = OgdApiClient(api_key="valid_dummy_key", sleep_fn=mock_sleep)
        data = client.fetch_records(offset=0, limit=100)
        assert data["records"] == []
        assert data["total"] == 0


def test_ogd_client_malformed_non_json_response(mock_sleep):
    """Non-JSON response raises OgdMalformedResponseError."""
    mock_resp = MagicMock(spec=httpx.Response, status_code=200)
    mock_resp.text = "<html><body>Gateway Error</body></html>"
    mock_resp.json.side_effect = json.JSONDecodeError("Expecting value", "doc", 0)

    with patch.object(httpx.Client, "get", return_value=mock_resp):
        client = OgdApiClient(api_key="dummy_key", sleep_fn=mock_sleep)
        with pytest.raises(OgdMalformedResponseError) as exc_info:
            client.fetch_records()
        assert "not valid JSON" in str(exc_info.value)


def test_ogd_client_malformed_missing_records_field(mock_sleep):
    """JSON missing 'records' list raises OgdMalformedResponseError."""
    mock_resp = MagicMock(spec=httpx.Response, status_code=200)
    mock_resp.json.return_value = {"status": "ok", "items": []}

    with patch.object(httpx.Client, "get", return_value=mock_resp):
        client = OgdApiClient(api_key="dummy_key", sleep_fn=mock_sleep)
        with pytest.raises(OgdMalformedResponseError) as exc_info:
            client.fetch_records()
        assert "missing mandatory 'records' list" in str(exc_info.value)


def test_ogd_client_authentication_rejected_http_403(mock_sleep):
    """HTTP 403 Forbidden raises OgdAuthenticationError."""
    mock_resp = MagicMock(spec=httpx.Response, status_code=403, text='{"error": "Key not authorised"}')

    with patch.object(httpx.Client, "get", return_value=mock_resp):
        client = OgdApiClient(api_key="invalid_key", sleep_fn=mock_sleep)
        with pytest.raises(OgdAuthenticationError) as exc_info:
            client.fetch_records()
        assert "Key not authorised" in str(exc_info.value)


def test_ogd_client_rate_limit_retry_and_success(mock_sleep):
    """HTTP 429 retries using Retry-After header and succeeds on next attempt."""
    resp_429 = MagicMock(spec=httpx.Response, status_code=429, headers={"retry-after": "2"}, text="Too Many Requests")
    resp_200 = MagicMock(spec=httpx.Response, status_code=200)
    resp_200.json.return_value = {"total": 1, "records": [{"commodity": "Tomato"}]}

    with patch.object(httpx.Client, "get", side_effect=[resp_429, resp_200]):
        client = OgdApiClient(api_key="dummy_key", max_retries=2, sleep_fn=mock_sleep)
        data = client.fetch_records()
        assert len(data["records"]) == 1
        mock_sleep.assert_called_once_with(2.0)


def test_ogd_client_rate_limit_exhaustion(mock_sleep):
    """Exhausting retries on HTTP 429 raises OgdRateLimitError with retry_after."""
    resp_429 = MagicMock(spec=httpx.Response, status_code=429, headers={"retry-after": "5"}, text="Rate Limit Exceeded")

    with patch.object(httpx.Client, "get", return_value=resp_429):
        client = OgdApiClient(api_key="dummy_key", max_retries=2, sleep_fn=mock_sleep)
        with pytest.raises(OgdRateLimitError) as exc_info:
            client.fetch_records()
        assert exc_info.value.retry_after == 5
        assert mock_sleep.call_count == 2


def test_ogd_client_server_error_500_retry_and_exhaustion(mock_sleep):
    """HTTP 500 retries max_retries times and then raises OgdServerError."""
    resp_500 = MagicMock(spec=httpx.Response, status_code=500, text="Internal Server Error")

    with patch.object(httpx.Client, "get", return_value=resp_500):
        client = OgdApiClient(api_key="dummy_key", max_retries=2, sleep_fn=mock_sleep)
        with pytest.raises(OgdServerError) as exc_info:
            client.fetch_records()
        assert exc_info.value.status_code == 500
        assert mock_sleep.call_count == 2


def test_ogd_client_timeout_retry_and_exhaustion(mock_sleep):
    """Timeout exceptions retry max_retries times and then raise OgdTimeoutError."""
    with patch.object(httpx.Client, "get", side_effect=httpx.TimeoutException("Timed out")):
        client = OgdApiClient(api_key="dummy_key", max_retries=2, sleep_fn=mock_sleep)
        with pytest.raises(OgdTimeoutError) as exc_info:
            client.fetch_records()
        assert "timed out after" in str(exc_info.value)
        assert mock_sleep.call_count == 2


# ==============================================================================
# 3. OFFLINE PRICE READER TESTS (CSV & JSON)
# ==============================================================================

def test_offline_reader_missing_file():
    """Attempting to read a non-existent file raises FileNotFoundError."""
    reader = OfflinePriceReader()
    with pytest.raises(FileNotFoundError):
        reader.read_file("non_existent_file.csv")


def test_offline_reader_empty_file(tmp_path):
    """Reading an empty 0-byte file raises ValueError."""
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("", encoding="utf-8")
    reader = OfflinePriceReader()

    with pytest.raises(ValueError) as exc_info:
        reader.read_csv(empty_csv)
    assert "is empty" in str(exc_info.value)


def test_offline_reader_csv_missing_mandatory_headers(tmp_path):
    """CSV missing required logical columns (e.g. modal_price) raises ValueError."""
    bad_csv = tmp_path / "bad_headers.csv"
    bad_csv.write_text("commodity,market,district,arrival_date\nTomato,Kolar,Kolar,30/10/2026\n", encoding="utf-8")
    reader = OfflinePriceReader()

    with pytest.raises(ValueError) as exc_info:
        reader.read_csv(bad_csv)
    assert "Missing required CSV column" in str(exc_info.value)
    assert "modal_price" in str(exc_info.value)


def test_offline_reader_csv_successful_loading(tmp_path):
    """Valid CSV seed file parses correctly preserving dates, values, and units."""
    valid_csv = tmp_path / "valid_seed.csv"
    content = (
        "commodity,market,district,arrival_date,min_price,max_price,modal_price,variety,grade,unit\n"
        "Tomato,Kolar,Kolar,30/10/2026,1200,1800,1550,Hybrid,FAQ,₹/Quintal\n"
        "Ragi,Yeshwanthpur,Bengaluru Urban,29/10/2026,2900,3500,3200,Local,FAQ,₹/Quintal\n"
    )
    valid_csv.write_text(content, encoding="utf-8")

    reader = OfflinePriceReader()
    result = reader.read_csv(valid_csv)

    assert result.total_rows == 2
    assert result.valid_count == 2
    assert result.rejected_count == 0
    assert len(result.valid_records) == 2

    r1 = result.valid_records[0]
    assert r1.crop_code == "tomato"
    assert r1.market_code == "kolar-apmc"
    assert r1.modal_price == 1550
    assert r1.reported_date.isoformat() == "2026-10-30"


def test_offline_reader_csv_routes_invalid_rows_to_exception_handler(tmp_path):
    """
    CSV with invalid dates, mathematical constraint violations, and ambiguous
    commodities correctly routes bad rows to IngestionExceptionHandler without crashing.
    """
    mixed_csv = tmp_path / "mixed.csv"
    content = (
        "commodity,market,district,arrival_date,min_price,max_price,modal_price,variety,grade,unit\n"
        "Tomato,Kolar,Kolar,30/10/2026,1200,1800,1550,Hybrid,FAQ,₹/Quintal\n"
        "Chilli,Kolar,Kolar,30/10/2026,1000,2000,1500,Local,FAQ,₹/Quintal\n"
        "Tomato,Kolar,Kolar,invalid-date,1200,1800,1550,Hybrid,FAQ,₹/Quintal\n"
        "Tomato,Kolar,Kolar,30/10/2026,2000,1800,1500,Hybrid,FAQ,₹/Quintal\n"
    )
    mixed_csv.write_text(content, encoding="utf-8")

    exc_csv = str(tmp_path / "audit_exceptions.csv")
    handler = IngestionExceptionHandler(output_csv_path=exc_csv)
    reader = OfflinePriceReader(default_exception_handler=handler)

    result = reader.read_csv(mixed_csv)

    assert result.total_rows == 4
    assert result.valid_count == 1
    assert result.rejected_count == 3
    assert result.exception_summary["AMBIGUOUS_COMMODITY"] == 1
    assert result.exception_summary["INVALID_DATE"] == 1
    assert result.exception_summary["INVALID_PRICE_CONSTRAINT"] == 1


def test_offline_reader_json_array_successful_loading(tmp_path):
    """Valid JSON array of records parses correctly."""
    valid_json = tmp_path / "valid.json"
    records = [
        {
            "commodity": "Tomato",
            "market": "Kolar",
            "district": "Kolar",
            "arrival_date": "30/10/2026",
            "modal_price": "1550",
            "min_price": "1200",
            "max_price": "1800",
        },
        {
            "commodity": "Finger Millet",
            "market": "Kolar",
            "district": "Kolar",
            "arrival_date": "30/10/2026",
            "modal_price": "3100",
        },
    ]
    valid_json.write_text(json.dumps(records), encoding="utf-8")

    reader = OfflinePriceReader()
    result = reader.read_json(valid_json)

    assert result.total_rows == 2
    assert result.valid_count == 2
    assert result.rejected_count == 0


def test_offline_reader_json_ogd_enveloped_structure(tmp_path):
    """JSON object containing 'records' key (OGD format) parses correctly."""
    ogd_json = tmp_path / "ogd_sample.json"
    data = {
        "title": "Mandi Prices",
        "records": [
            {
                "commodity": "Bengal Gram",
                "market": "Kalaburagi",
                "district": "Kalaburagi",
                "arrival_date": "30/10/2026",
                "modal_price": "5400",
            }
        ],
    }
    ogd_json.write_text(json.dumps(data), encoding="utf-8")

    reader = OfflinePriceReader()
    result = reader.read_json(ogd_json)

    assert result.valid_count == 1
    assert result.valid_records[0].crop_code == "bengal_gram"
    assert result.valid_records[0].market_code == "kalaburagi-apmc"


def test_offline_reader_invalid_json_syntax(tmp_path):
    """Malformed JSON syntax raises ValueError."""
    bad_json = tmp_path / "syntax_error.json"
    bad_json.write_text("{ unclosed json ", encoding="utf-8")

    reader = OfflinePriceReader()
    with pytest.raises(ValueError) as exc_info:
        reader.read_json(bad_json)
    assert "Invalid JSON syntax" in str(exc_info.value)

