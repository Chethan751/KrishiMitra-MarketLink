"""
KrishiMitra MarketLink — Statistical Price Anomaly Screening (Phase 6.3C)

This module provides statistical screening for incoming agricultural market-price observations.
It screens candidate prices against historical verified price distributions for the same
commodity and market, respecting cultivar variety and commercial grade compatibility.

Statistical Foundations:
  1. Non-Parametric Distribution: Employs median and Interquartile Range (IQR = Q3 - Q1)
     to establish Tukey's outlier fences without assuming Gaussian price normality.
  2. Stable Series Spread Floor: Protects against division-by-zero or overly narrow fences
     when historical prices are static (IQR = 0) by enforcing a minimum spread percentage floor.
  3. Verified Historical Baseline: Strictly filters for verified, non-superseded observations
     within a configurable rolling lookback window (default: 30 days).
  4. Minimum Sample Threshold: Distinguishes insufficient baseline history from confirmed
     statistical anomalies, preserving 'pending_verification' for under-sampled pairs.
  5. Explainable Diagnostics: Produces descriptive, auditable anomaly reasons recording
     the exact bounds, sample size, and statistical parameters.
  6. Verification Safety: Normal observations are NEVER automatically promoted to 'verified';
     they remain 'pending_verification' unless authorized by trusted verification policy.
"""

import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import logging
import statistics
from typing import Any, Dict, List, Optional, Tuple, Union
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models.price import MarketPrice
from backend.app.ingestion.parser import ParsedPriceRecord

logger = logging.getLogger(__name__)


class AnomalyScreeningResult(BaseModel):
    """Evaluation result returned by PriceAnomalyScreener."""

    is_anomaly: bool = Field(False, description="True if observation breaches statistical outlier boundaries")
    anomaly_type: Optional[str] = Field(None, description="'high_price', 'low_price', or None if normal")
    anomaly_reason: Optional[str] = Field(None, description="Detailed explanatory text for audit/review rationale")
    insufficient_history: bool = Field(False, description="True if historical sample size was below minimum threshold")
    sample_size: int = Field(0, description="Number of verified historical observations in baseline")
    median_price: Optional[Decimal] = Field(None, description="Median historical modal price in ₹")
    q1_price: Optional[Decimal] = Field(None, description="25th percentile (Q1) historical modal price in ₹")
    q3_price: Optional[Decimal] = Field(None, description="75th percentile (Q3) historical modal price in ₹")
    iqr: Optional[Decimal] = Field(None, description="Raw interquartile range (Q3 - Q1) in ₹")
    effective_iqr: Optional[Decimal] = Field(None, description="Effective spread used for boundary calculation")
    lower_threshold: Optional[Decimal] = Field(None, description="Lower statistical boundary in ₹")
    upper_threshold: Optional[Decimal] = Field(None, description="Upper statistical boundary in ₹")
    window_days: int = Field(30, description="Historical lookback window in calendar days")
    recommended_status: str = Field("pending_verification", description="Recommended verification lifecycle status")
    audit_note: Optional[str] = Field(None, description="Diagnostic note regarding sample sizing or baseline parameters")


class PriceAnomalyScreener:
    """
    Statistical screener for Karnataka agricultural commodity market prices.

    Evaluates candidate prices against historical verified price distributions for the
    identical crop and market yard, with cultivar variety and commercial grade isolation.
    """

    def __init__(
        self,
        window_days: int = 30,
        min_sample_size: int = 5,
        iqr_multiplier: Decimal = Decimal("1.5"),
        min_spread_percentage: Decimal = Decimal("0.10"),
        match_variety: bool = True,
        match_grade: bool = True,
    ):
        """
        Initializes the price anomaly screener.

        Parameters:
          - window_days: Number of calendar days before observation to query baseline (default: 30).
          - min_sample_size: Minimum number of verified observations required to screen (default: 5).
          - iqr_multiplier: Tukey's fence multiplier (default: 1.5).
          - min_spread_percentage: Minimum spread floor as % of median to handle stable series (default: 10%).
          - match_variety: If True, restricts baseline to matching cultivar variety (default: True).
          - match_grade: If True, restricts baseline to matching commercial grade (default: True).
        """
        if window_days < 1:
            raise ValueError(f"window_days must be >= 1, got {window_days}")
        if min_sample_size < 1:
            raise ValueError(f"min_sample_size must be >= 1, got {min_sample_size}")
        if iqr_multiplier <= Decimal("0"):
            raise ValueError(f"iqr_multiplier must be > 0, got {iqr_multiplier}")
        if min_spread_percentage < Decimal("0"):
            raise ValueError(f"min_spread_percentage must be >= 0, got {min_spread_percentage}")

        self.window_days = window_days
        self.min_sample_size = min_sample_size
        self.iqr_multiplier = iqr_multiplier
        self.min_spread_percentage = min_spread_percentage
        self.match_variety = match_variety
        self.match_grade = match_grade

    def get_historical_baseline(
        self,
        db: Session,
        crop_id: int,
        market_id: int,
        reference_date: datetime.date,
        variety: Optional[str] = None,
        grade: Optional[str] = None,
    ) -> List[Decimal]:
        """
        Retrieves verified historical modal prices strictly preceding reference_date.

        Invariants:
          - Verification status must be 'verified'.
          - Must not be superseded (superseded_by_id IS NULL).
          - Date range: [reference_date - window_days, reference_date).
          - Excludes NULL, zero, and negative modal prices.
          - Respects variety and grade compatibility if enabled.
        """
        start_date = reference_date - datetime.timedelta(days=self.window_days)

        stmt = select(MarketPrice.modal_price).where(
            MarketPrice.crop_id == crop_id,
            MarketPrice.market_id == market_id,
            MarketPrice.verification_status == "verified",
            MarketPrice.superseded_by_id.is_(None),
            MarketPrice.reported_date >= start_date,
            MarketPrice.reported_date < reference_date,
            MarketPrice.modal_price.isnot(None),
            MarketPrice.modal_price > 0,
        )

        if self.match_variety:
            if variety:
                stmt = stmt.where(func.lower(MarketPrice.variety) == variety.strip().lower())
            else:
                stmt = stmt.where(MarketPrice.variety.is_(None))

        if self.match_grade:
            if grade:
                stmt = stmt.where(func.lower(MarketPrice.grade) == grade.strip().lower())
            else:
                stmt = stmt.where(MarketPrice.grade.is_(None))

        stmt = stmt.order_by(MarketPrice.reported_date.asc())

        raw_prices = db.scalars(stmt).all()

        # Sanitize and convert to Decimals safely
        sanitized: List[Decimal] = []
        for p in raw_prices:
            if p is not None:
                try:
                    d = Decimal(str(p))
                    if d > 0:
                        sanitized.append(d)
                except (InvalidOperation, TypeError, ValueError):
                    continue

        return sanitized

    def evaluate_price(
        self,
        candidate_price: Decimal,
        historical_prices: List[Decimal],
        reference_date: Optional[datetime.date] = None,
        initial_status: str = "pending_verification",
        crop_name: Optional[str] = None,
        market_name: Optional[str] = None,
    ) -> AnomalyScreeningResult:
        """
        Pure statistical evaluation of a candidate price against historical observations.

        Parameters:
          - candidate_price: Modal price to screen.
          - historical_prices: List of verified historical modal prices.
          - reference_date: Optional trade date for contextual diagnostics.
          - initial_status: Default verification status to preserve if not anomalous.
          - crop_name: Optional verbatim crop title for explanations.
          - market_name: Optional verbatim market title for explanations.

        Returns:
          AnomalyScreeningResult with complete statistical context and recommended status.
        """
        # Validate candidate price sanity
        if candidate_price is None or candidate_price <= 0:
            return AnomalyScreeningResult(
                is_anomaly=True,
                anomaly_type="invalid_price",
                anomaly_reason=f"Modal price '{candidate_price}' is non-positive or invalid.",
                window_days=self.window_days,
                recommended_status="flagged_anomaly",
            )

        # Sanitize and sort historical distribution
        valid_prices: List[Decimal] = []
        for p in historical_prices:
            if p is not None:
                try:
                    d = Decimal(str(p))
                    if d > 0:
                        valid_prices.append(d)
                except (InvalidOperation, TypeError, ValueError):
                    continue

        valid_prices.sort()
        sample_size = len(valid_prices)

        # Baseline Sample Size Check
        if sample_size < self.min_sample_size:
            audit_note = (
                f"Insufficient historical observations: found {sample_size} verified observation(s), "
                f"minimum {self.min_sample_size} required within {self.window_days}-day window."
            )
            # Insufficient history is NOT an anomaly; observation remains pending_verification
            return AnomalyScreeningResult(
                is_anomaly=False,
                insufficient_history=True,
                sample_size=sample_size,
                window_days=self.window_days,
                recommended_status=initial_status,
                anomaly_reason=None,
                audit_note=audit_note,
            )

        # Compute Quartiles and Median
        med_val = statistics.median(valid_prices)
        med_decimal = Decimal(str(med_val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # Compute quartiles using inclusive method for robustness with small sample sets
        quantiles = statistics.quantiles(valid_prices, n=4, method="inclusive")
        q1_decimal = Decimal(str(quantiles[0])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        q3_decimal = Decimal(str(quantiles[2])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        raw_iqr = (q3_decimal - q1_decimal).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # Enforce Spread Floor for Stable Price Series (prevents IQR=0 division/false positives)
        spread_floor = (med_decimal * self.min_spread_percentage).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        effective_iqr = max(raw_iqr, spread_floor)

        # Calculate Outlier Boundaries
        buffer = (effective_iqr * self.iqr_multiplier).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        lower_threshold = max(Decimal("0.00"), q1_decimal - buffer)
        upper_threshold = q3_decimal + buffer

        candidate_quantized = candidate_price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # Check for High-Price Anomaly
        if candidate_quantized > upper_threshold:
            entity_label = f" for {crop_name}" if crop_name else ""
            if market_name:
                entity_label += f" at {market_name}"
            reason = (
                f"High-price anomaly{entity_label}: modal price ₹{candidate_quantized:.2f} exceeds "
                f"upper threshold ₹{upper_threshold:.2f} (median=₹{med_decimal:.2f}, Q1=₹{q1_decimal:.2f}, "
                f"Q3=₹{q3_decimal:.2f}, IQR=₹{raw_iqr:.2f}, window={self.window_days}d, samples={sample_size})."
            )
            return AnomalyScreeningResult(
                is_anomaly=True,
                anomaly_type="high_price",
                anomaly_reason=reason,
                insufficient_history=False,
                sample_size=sample_size,
                median_price=med_decimal,
                q1_price=q1_decimal,
                q3_price=q3_decimal,
                iqr=raw_iqr,
                effective_iqr=effective_iqr,
                lower_threshold=lower_threshold,
                upper_threshold=upper_threshold,
                window_days=self.window_days,
                recommended_status="flagged_anomaly",
                audit_note=f"Exceeded upper fence by ₹{(candidate_quantized - upper_threshold):.2f}",
            )

        # Check for Low-Price Anomaly
        if candidate_quantized < lower_threshold:
            entity_label = f" for {crop_name}" if crop_name else ""
            if market_name:
                entity_label += f" at {market_name}"
            reason = (
                f"Low-price anomaly{entity_label}: modal price ₹{candidate_quantized:.2f} falls below "
                f"lower threshold ₹{lower_threshold:.2f} (median=₹{med_decimal:.2f}, Q1=₹{q1_decimal:.2f}, "
                f"Q3=₹{q3_decimal:.2f}, IQR=₹{raw_iqr:.2f}, window={self.window_days}d, samples={sample_size})."
            )
            return AnomalyScreeningResult(
                is_anomaly=True,
                anomaly_type="low_price",
                anomaly_reason=reason,
                insufficient_history=False,
                sample_size=sample_size,
                median_price=med_decimal,
                q1_price=q1_decimal,
                q3_price=q3_decimal,
                iqr=raw_iqr,
                effective_iqr=effective_iqr,
                lower_threshold=lower_threshold,
                upper_threshold=upper_threshold,
                window_days=self.window_days,
                recommended_status="flagged_anomaly",
                audit_note=f"Below lower fence by ₹{(lower_threshold - candidate_quantized):.2f}",
            )

        # Observation is Statistically Normal:
        # Crucial Rule: Preserves initial status (default 'pending_verification'); NEVER auto-promotes to 'verified'
        return AnomalyScreeningResult(
            is_anomaly=False,
            anomaly_type=None,
            anomaly_reason=None,
            insufficient_history=False,
            sample_size=sample_size,
            median_price=med_decimal,
            q1_price=q1_decimal,
            q3_price=q3_decimal,
            iqr=raw_iqr,
            effective_iqr=effective_iqr,
            lower_threshold=lower_threshold,
            upper_threshold=upper_threshold,
            window_days=self.window_days,
            recommended_status=initial_status,
            audit_note=f"Statistically normal: ₹{candidate_quantized:.2f} within [₹{lower_threshold:.2f}, ₹{upper_threshold:.2f}].",
        )

    def screen_record(
        self,
        db: Session,
        crop_id: int,
        market_id: int,
        candidate: Union[ParsedPriceRecord, MarketPrice],
        initial_status: str = "pending_verification",
    ) -> AnomalyScreeningResult:
        """
        Screens an individual candidate price observation against historical database baseline.

        Parameters:
          - db: Active SQLAlchemy database session.
          - crop_id: Master Crop entity identifier.
          - market_id: Master Market entity identifier.
          - candidate: ParsedPriceRecord or MarketPrice candidate.
          - initial_status: Initial verification status (default: 'pending_verification').

        Returns:
          AnomalyScreeningResult
        """
        candidate_price = candidate.modal_price
        reference_date = candidate.reported_date
        variety = candidate.variety
        grade = candidate.grade
        crop_name = getattr(candidate, "crop_name", None)
        market_name = getattr(candidate, "market_name", None)

        historical_prices = self.get_historical_baseline(
            db=db,
            crop_id=crop_id,
            market_id=market_id,
            reference_date=reference_date,
            variety=variety,
            grade=grade,
        )

        return self.evaluate_price(
            candidate_price=candidate_price,
            historical_prices=historical_prices,
            reference_date=reference_date,
            initial_status=initial_status,
            crop_name=crop_name,
            market_name=market_name,
        )

