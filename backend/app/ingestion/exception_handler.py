"""
KrishiMitra MarketLink — Ingestion Exception Logger & Audit Trail

Captures rejected upstream observations and writes structured diagnostic logs
to CSV and markdown audit registers for manual review by agricultural data specialists.
"""

import csv
import os
from typing import Dict, List, Optional
from backend.app.ingestion.parser import IngestionExceptionRecord


class IngestionExceptionHandler:
    """
    Manages collection, categorical grouping, and CSV export of rejected upstream records.
    Ensures zero silent data discards.
    """

    def __init__(self, output_csv_path: Optional[str] = None):
        if output_csv_path is None:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../database/seed/prices"))
            os.makedirs(base_dir, exist_ok=True)
            output_csv_path = os.path.join(base_dir, "ingestion_exceptions.csv")

        self.csv_path = output_csv_path
        self.exceptions: List[IngestionExceptionRecord] = []

    def record_exception(self, exc: IngestionExceptionRecord) -> None:
        """Appends an exception to the in-memory collector."""
        self.exceptions.append(exc)

    def export_to_csv(self) -> int:
        """
        Exports collected exceptions to the target CSV file.
        Returns the number of exported records.
        """
        if not self.exceptions:
            return 0

        file_exists = os.path.exists(self.csv_path) and os.path.getsize(self.csv_path) > 0

        with open(self.csv_path, mode="a", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, quoting=csv.QUOTE_ALL)
            if not file_exists:
                writer.writerow([
                    "timestamp_utc",
                    "error_code",
                    "rejection_reason",
                    "raw_commodity",
                    "raw_market",
                    "raw_district",
                    "raw_arrival_date",
                    "raw_modal_price",
                    "raw_min_price",
                    "raw_max_price",
                    "raw_unit",
                ])

            for exc in self.exceptions:
                r = exc.raw_record
                writer.writerow([
                    exc.occurred_at.isoformat(),
                    exc.error_code,
                    exc.rejection_reason,
                    r.get("commodity") or r.get("Commodity") or "",
                    r.get("market") or r.get("Market") or "",
                    r.get("district") or r.get("District") or "",
                    r.get("arrival_date") or r.get("Arrival_Date") or r.get("reported_date") or "",
                    r.get("modal_price") or r.get("Modal_Price") or "",
                    r.get("min_price") or r.get("Min_Price") or "",
                    r.get("max_price") or r.get("Max_Price") or "",
                    r.get("unit") or r.get("Unit") or "",
                ])

        return len(self.exceptions)

    def get_summary(self) -> Dict[str, int]:
        """Returns counts of exceptions grouped by error category."""
        summary: Dict[str, int] = {}
        for exc in self.exceptions:
            summary[exc.error_code] = summary.get(exc.error_code, 0) + 1
        return summary
