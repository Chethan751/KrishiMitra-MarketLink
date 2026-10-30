"""
KrishiMitra MarketLink — Price Ingestion Job & CLI Test Suite (Phase 6.3D)

Comprehensive test coverage verifying:
  1. Offline CSV execution and persistence.
  2. Offline JSON execution and persistence.
  3. Live mode missing API key failure handling.
  4. Live mode mocked successful retrieval and parsing.
  5. Dry-run execution with zero database writes.
  6. Statistical anomaly detection integration and persistence.
  7. Multi-run duplicate reporting and idempotency.
  8. Invalid record rejection and exception reporting.
  9. Database batch failure handling and rollback.
  10. CLI argument parsing and validation.
  11. Accurate, mathematically consistent audit summary fields.
  12. Secret redaction in logs and error summaries.
"""

import datetime
from decimal import Decimal
import io
import json
from pathlib import Path
from unittest.mock import MagicMock
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.core.config import settings
from backend.app.db.base import Base
from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.jobs.ingest_prices import (
    IngestionJobSummary,
    build_parser,
    main,
    print_summary_table,
    run_ingestion_job,
)
from backend.app.ingestion.anomaly import PriceAnomalyScreener
from backend.app.ingestion.client import (
    OgdApiClient,
    OgdAuthenticationError,
    redact_secrets,
)


@pytest.fixture
def test_db():
    """
    Creates an isolated in-memory SQLite database populated with active test crops and markets.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()

    c_tomato = Crop(
        code="tomato",
        name="Tomato",
        kannada_name="ಟೊಮ್ಯಾಟೊ",
        category="Vegetables",
        is_active=True,
        source="Karnataka State Horticulture Department",
        verification_status="verified",
    )
    c_ragi = Crop(
        code="ragi",
        name="Finger Millet (Ragi)",
        kannada_name="ರಾಗಿ",
        category="Cereals",
        is_active=True,
        source="Karnataka State Department of Agriculture",
        verification_status="verified",
    )
    session.add_all([c_tomato, c_ragi])

    m_kolar = Market(
        code="kolar-apmc",
        name="Kolar APMC Market",
        kannada_name="ಕೋಲಾರ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ",
        district="Kolar",
        taluk="Kolar",
        state="Karnataka",
        latitude=Decimal("13.1362"),
        longitude=Decimal("78.1292"),
        is_apmc_registered=True,
        market_type="principal_market_yard",
        is_active=True,
        verification_status="verified",
    )
    m_yesh = Market(
        code="yeshwanthpur-apmc",
        name="Yeshwanthpur APMC Market",
        kannada_name="ಯಶವಂತಪುರ ಎಪಿಎಂಸಿ ಮಾರುಕಟ್ಟೆ",
        district="Bengaluru Urban",
        taluk="Bengaluru North",
        state="Karnataka",
        latitude=Decimal("13.0238"),
        longitude=Decimal("77.5505"),
        is_apmc_registered=True,
        market_type="principal_market_yard",
        is_active=True,
        verification_status="verified",
    )
    session.add_all([m_kolar, m_yesh])
    session.commit()

    yield session

    session.close()


@pytest.fixture
def sample_csv(tmp_path: Path) -> Path:
    """Creates a valid sample CSV price file."""
    csv_file = tmp_path / "sample_prices.csv"
    csv_file.write_text(
        "State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_Price,Max_Price,Modal_Price\n"
        "Karnataka,Kolar,Kolar,Tomato,Hybrid,FAQ,20/10/2026,1400,1600,1500\n"
        "Karnataka,Bengaluru Urban,Yeshwanthpur,Tomato,Local,FAQ,20/10/2026,1100,1300,1200\n",
        encoding="utf-8",
    )
    return csv_file


@pytest.fixture
def sample_json(tmp_path: Path) -> Path:
    """Creates a valid sample JSON price file."""
    json_file = tmp_path / "sample_prices.json"
    data = {
        "records": [
            {
                "state": "Karnataka",
                "district": "Kolar",
                "market": "Kolar",
                "commodity": "Tomato",
                "variety": "Hybrid",
                "grade": "FAQ",
                "arrival_date": "20/10/2026",
                "min_price": "1400",
                "max_price": "1600",
                "modal_price": "1500",
            },
            {
                "state": "Karnataka",
                "district": "Bengaluru Urban",
                "market": "Yeshwanthpur",
                "commodity": "Tomato",
                "variety": "Local",
                "grade": "FAQ",
                "arrival_date": "20/10/2026",
                "min_price": "1100",
                "max_price": "1300",
                "modal_price": "1200",
            },
        ]
    }
    json_file.write_text(json.dumps(data), encoding="utf-8")
    return json_file


# ==============================================================================
# 1. Offline Mode Execution (CSV & JSON)
# ==============================================================================

def test_offline_csv_execution(test_db, sample_csv):
    """Verifies that an offline CSV file is processed, parsed, and persisted."""
    summary = run_ingestion_job(
        mode="offline",
        file_path=sample_csv,
        db_session=test_db,
    )

    assert summary.status == "success"
    assert summary.execution_mode == "offline"
    assert summary.total_records == 2
    assert summary.valid_records == 2
    assert summary.resolved_records == 2
    assert summary.inserted_records == 2
    assert summary.duplicate_records == 0
    assert summary.rejected_records == 0
    assert summary.failed_batches == 0
    assert summary.dry_run is False

    # Check database persistence
    rows = test_db.scalars(select(MarketPrice)).all()
    assert len(rows) == 2
    for r in rows:
        assert r.verification_status == "pending_verification"
        assert r.crop_name == "Tomato"


def test_offline_json_execution(test_db, sample_json):
    """Verifies that an offline JSON file is processed, parsed, and persisted."""
    summary = run_ingestion_job(
        mode="offline",
        file_path=sample_json,
        db_session=test_db,
    )

    assert summary.status == "success"
    assert summary.total_records == 2
    assert summary.valid_records == 2
    assert summary.inserted_records == 2
    assert len(test_db.scalars(select(MarketPrice)).all()) == 2


def test_offline_date_filter(test_db, tmp_path):
    """Verifies that target_date filters observations accurately in offline mode."""
    csv_file = tmp_path / "multi_date.csv"
    csv_file.write_text(
        "State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_Price,Max_Price,Modal_Price\n"
        "Karnataka,Kolar,Kolar,Tomato,Hybrid,FAQ,20/10/2026,1400,1600,1500\n"
        "Karnataka,Kolar,Kolar,Tomato,Hybrid,FAQ,21/10/2026,1450,1650,1550\n",
        encoding="utf-8",
    )

    summary = run_ingestion_job(
        mode="offline",
        file_path=csv_file,
        target_date="2026-10-20",
        db_session=test_db,
    )

    assert summary.status == "success"
    assert summary.valid_records == 1
    assert summary.inserted_records == 1
    rows = test_db.scalars(select(MarketPrice)).all()
    assert len(rows) == 1
    assert rows[0].reported_date == datetime.date(2026, 10, 20)


# ==============================================================================
# 2. Live Mode Execution
# ==============================================================================

def test_live_mode_missing_api_key(test_db, monkeypatch):
    """Live mode must fail cleanly with descriptive error if OGD_API_KEY is not configured."""
    monkeypatch.setattr(settings, "OGD_API_KEY", "")

    summary = run_ingestion_job(
        mode="live",
        db_session=test_db,
    )

    assert summary.status == "failed"
    assert summary.error_message is not None
    assert "OGD_API_KEY" in summary.error_message
    assert summary.inserted_records == 0


def test_live_mode_successful_mocked_response(test_db):
    """Live mode succeeds when source client returns authentic Karnataka records."""
    mock_client = MagicMock(spec=OgdApiClient)
    mock_client.endpoint_url = "https://api.data.gov.in/resource/test"
    mock_client.fetch_all_karnataka_records.return_value = (
        [
            {
                "state": "Karnataka",
                "district": "Kolar",
                "market": "Kolar",
                "commodity": "Tomato",
                "variety": "Hybrid",
                "grade": "FAQ",
                "arrival_date": "20/10/2026",
                "min_price": "1400",
                "max_price": "1600",
                "modal_price": "1500",
            }
        ],
        {"total": 1},
    )

    summary = run_ingestion_job(
        mode="live",
        source_client=mock_client,
        db_session=test_db,
    )

    assert summary.status == "success"
    assert summary.total_records == 1
    assert summary.valid_records == 1
    assert summary.inserted_records == 1
    assert len(test_db.scalars(select(MarketPrice)).all()) == 1


# ==============================================================================
# 3. Dry-Run Execution
# ==============================================================================

def test_dry_run_performs_no_database_writes(test_db, sample_csv):
    """
    Dry-run mode resolves entities, detects prospective insertions,
    and returns accurate counts without modifying PostgreSQL.
    """
    summary = run_ingestion_job(
        mode="offline",
        file_path=sample_csv,
        dry_run=True,
        db_session=test_db,
    )

    assert summary.dry_run is True
    assert summary.status == "success"
    assert summary.total_records == 2
    assert summary.inserted_records == 2

    # Database must remain completely pristine
    assert len(test_db.scalars(select(MarketPrice)).all()) == 0


# ==============================================================================
# 4. Anomaly Screening Integration
# ==============================================================================

def test_anomaly_screening_integration(test_db, tmp_path):
    """
    Orchestrator routes records through PriceAnomalyScreener; price spikes
    are persisted as 'flagged_anomaly' with populated reason.
    """
    # Seed 10 baseline records (~1500)
    for day in range(1, 11):
        mp = MarketPrice(
            crop_id=1,
            crop_name="Tomato",
            market_id=1,
            market_name="Kolar APMC Market",
            district="Kolar",
            variety="Hybrid",
            grade="FAQ",
            modal_price=Decimal("1500.00"),
            min_price=Decimal("1400.00"),
            max_price=Decimal("1600.00"),
            unit="₹/Quintal",
            currency="INR",
            source="data.gov.in (AGMARKNET)",
            reported_date=datetime.date(2026, 10, day),
            verification_status="verified",
        )
        test_db.add(mp)
    test_db.commit()

    # Create CSV with 1 normal record (1520) and 1 extreme spike (4500)
    csv_file = tmp_path / "anomaly_test.csv"
    csv_file.write_text(
        "State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_Price,Max_Price,Modal_Price\n"
        "Karnataka,Kolar,Kolar,Tomato,Hybrid,FAQ,20/10/2026,1420,1620,1520\n"
        "Karnataka,Kolar,Kolar,Tomato,Hybrid,FAQ,21/10/2026,4000,5000,4500\n",
        encoding="utf-8",
    )

    screener = PriceAnomalyScreener(window_days=30, min_sample_size=5)
    summary = run_ingestion_job(
        mode="offline",
        file_path=csv_file,
        db_session=test_db,
        screener=screener,
    )

    assert summary.total_records == 2
    assert summary.inserted_records == 2
    assert summary.flagged_anomalies == 1

    # Check database rows
    spike_row = test_db.scalars(
        select(MarketPrice).where(MarketPrice.reported_date == datetime.date(2026, 10, 21))
    ).first()
    assert spike_row.verification_status == "flagged_anomaly"
    assert spike_row.anomaly_reason is not None
    assert "High-price anomaly" in spike_row.anomaly_reason


# ==============================================================================
# 5. Idempotency & Duplicate Reporting
# ==============================================================================

def test_multi_run_duplicate_reporting(test_db, sample_csv):
    """Running identical ingestion job twice inserts on run 1 and skips all as duplicates on run 2."""
    res1 = run_ingestion_job(mode="offline", file_path=sample_csv, db_session=test_db)
    assert res1.inserted_records == 2
    assert res1.duplicate_records == 0

    res2 = run_ingestion_job(mode="offline", file_path=sample_csv, db_session=test_db)
    assert res2.inserted_records == 0
    assert res2.duplicate_records == 2
    assert len(test_db.scalars(select(MarketPrice)).all()) == 2


# ==============================================================================
# 6. Invalid Record Rejection
# ==============================================================================

def test_invalid_record_reporting(test_db, tmp_path):
    """Invalid rows (unmapped commodity, negative price) are counted in rejected_records."""
    csv_file = tmp_path / "invalid_records.csv"
    csv_file.write_text(
        "State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_Price,Max_Price,Modal_Price\n"
        "Karnataka,Kolar,Kolar,Tomato,Hybrid,FAQ,20/10/2026,1400,1600,1500\n"
        "Karnataka,Kolar,Kolar,Dragonfruit,Hybrid,FAQ,20/10/2026,1400,1600,1500\n"  # Unmapped
        "Karnataka,Kolar,Kolar,Tomato,Hybrid,FAQ,20/10/2026,1400,1600,-500\n",       # Negative modal
        encoding="utf-8",
    )

    summary = run_ingestion_job(
        mode="offline",
        file_path=csv_file,
        db_session=test_db,
    )

    assert summary.total_records == 3
    assert summary.valid_records == 1
    assert summary.rejected_records == 2
    assert summary.inserted_records == 1


# ==============================================================================
# 7. Database Batch Failure Handling
# ==============================================================================

def test_database_batch_failure_handling(test_db, sample_csv, monkeypatch):
    """Database commit errors are tracked under failed_batches and status becomes 'partial'."""
    def mock_commit():
        raise RuntimeError("Simulated transient PostgreSQL commit lock")

    monkeypatch.setattr(test_db, "commit", mock_commit)

    summary = run_ingestion_job(
        mode="offline",
        file_path=sample_csv,
        db_session=test_db,
    )

    assert summary.status == "partial"
    assert summary.failed_batches == 1
    assert summary.inserted_records == 0


# ==============================================================================
# 8. Secret Redaction in Error Messages
# ==============================================================================

def test_secret_redaction_in_summary(test_db):
    """API secrets in exceptions are scrubbed from summary.error_message and logs."""
    mock_client = MagicMock(spec=OgdApiClient)
    mock_client.endpoint_url = "https://api.data.gov.in/resource/test"
    mock_client.fetch_all_karnataka_records.side_effect = RuntimeError(
        "Gateway failure with key: secret_live_api_key_xyz987"
    )

    summary = run_ingestion_job(
        mode="live",
        api_key="secret_live_api_key_xyz987",
        source_client=mock_client,
        db_session=test_db,
    )

    assert summary.status == "failed"
    assert "secret_live_api_key_xyz987" not in summary.error_message
    assert "REDACTED" in summary.error_message


# ==============================================================================
# 9. CLI Argument Validation & Execution
# ==============================================================================

def test_cli_missing_file_in_offline_mode(capsys):
    """Calling CLI in offline mode without --file returns exit code 2."""
    code = main(["--mode", "offline"])
    assert code == 2
    captured = capsys.readouterr()
    assert "--file argument is required" in captured.err


def test_cli_invalid_date_format(capsys):
    """Passing malformed --date returns exit code 2."""
    code = main(["--mode", "offline", "--file", "dummy.csv", "--date", "20/10/2026"])
    assert code == 2
    captured = capsys.readouterr()
    assert "Invalid date format" in captured.err


def test_cli_dry_run_json_output(sample_csv, capsys, monkeypatch):
    """CLI with --json-output outputs valid JSON conforming to IngestionJobSummary."""
    # Mock run_ingestion_job to isolate CLI runner from real DB connection
    mock_summary = IngestionJobSummary(
        execution_id="exec_test_001",
        execution_mode="offline",
        execution_started_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        execution_completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        source_name=str(sample_csv),
        total_records=2,
        valid_records=2,
        inserted_records=2,
        dry_run=True,
        status="success",
    )

    monkeypatch.setattr(
        "backend.app.jobs.ingest_prices.run_ingestion_job",
        lambda **kwargs: mock_summary,
    )

    code = main(["--mode", "offline", "--file", str(sample_csv), "--dry-run", "--json-output"])
    assert code == 0

    captured = capsys.readouterr()
    parsed_json = json.loads(captured.out)
    assert parsed_json["execution_id"] == "exec_test_001"
    assert parsed_json["dry_run"] is True
    assert parsed_json["inserted_records"] == 2


def test_summary_table_formatter():
    """print_summary_table outputs formatted ASCII report with all metrics."""
    summary = IngestionJobSummary(
        execution_id="exec_test_table_123",
        execution_mode="offline",
        execution_started_at="2026-10-31T00:00:00Z",
        execution_completed_at="2026-10-31T00:00:01Z",
        source_name="Offline Test",
        total_records=10,
        valid_records=9,
        resolved_records=9,
        inserted_records=8,
        duplicate_records=1,
        flagged_anomalies=1,
        rejected_records=1,
        failed_batches=0,
        unresolved_crops=["unknown-crop"],
        unresolved_markets=[],
        dry_run=False,
        status="success",
    )

    buf = io.StringIO()
    print_summary_table(summary, stream=buf)
    output = buf.getvalue()

    assert "exec_test_table_123" in output
    assert "Total Raw Records:   10" in output
    assert "Flagged Anomalies:   1" in output
    assert "unknown-crop" in output
