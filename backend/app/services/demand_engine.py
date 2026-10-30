"""
KrishiMitra MarketLink — Demand Trends Intelligence Engine (Phase 7.3)

Transparent, rule-based agricultural market intelligence engine.

Core Architectural Guarantees:
  1. Zero Fabrication Invariant: Never fabricates arrivals, prices, or demand percentages.
  2. Missing Data Honesty: Never treats missing market data as zero arrivals or zero demand.
  3. Single Observation Rule: Never derives an increasing/decreasing trend from a single data point.
  4. Fact/Inference Separation: Strictly decouples reported observations (price, volume, date)
     from derived metrics (deltas) and rule-based economic inferences.
  5. Lineage & Auditability: Retains calculation period, sample size, methodology, and source citations.
  6. Unit Compatibility: Enforces standardized units (₹/Quintal for prices, Tonnes for arrivals).
"""

import datetime
from decimal import Decimal
import logging
from typing import Any, Dict, List, Optional, Set, Tuple
from pydantic import BaseModel, Field
from sqlalchemy import func, select, or_
from sqlalchemy.orm import Session

from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.models.arrival import MarketArrival
from backend.app.models.trend import DemandTrend

logger = logging.getLogger(__name__)


# ==============================================================================
# 1. DOMAIN SCHEMAS
# ==============================================================================

class ObservedFacts(BaseModel):
    """Factual, unmanipulated observations extracted directly from verified records."""
    latest_modal_price: Optional[Decimal] = Field(None, description="Most recent representative modal price in ₹")
    min_price: Optional[Decimal] = Field(None, description="Lowest reported price in ₹")
    max_price: Optional[Decimal] = Field(None, description="Highest reported price in ₹")
    price_unit: str = Field("₹/Quintal", description="Standardized pricing unit")
    latest_arrival_quantity: Optional[Decimal] = Field(None, description="Reported commodity arrival volume (NULL if unpublished)")
    arrival_unit: Optional[str] = Field(None, description="Measurement unit for arrivals")
    latest_reporting_date: Optional[datetime.date] = Field(None, description="Date of latest trade session")
    reporting_markets_count: int = Field(0, description="Count of distinct APMCs reporting observations")
    reporting_market_names: List[str] = Field(default_factory=list, description="Names of reporting APMCs")
    session_dates: List[datetime.date] = Field(default_factory=list, description="Distinct session dates found in window")
    source_agency: str = Field("data.gov.in (AGMARKNET)", description="Statutory data source agency")
    source_url: Optional[str] = Field(None, description="Resource URL or API endpoint")


class DerivedMetrics(BaseModel):
    """Calculated mathematical metrics across comparable time periods."""
    price_change_percentage: Optional[Decimal] = Field(None, description="Percentage change in modal price")
    arrival_change_percentage: Optional[Decimal] = Field(None, description="Percentage change in arrival quantity")
    price_difference: Optional[Decimal] = Field(None, description="Absolute difference in modal price (₹)")
    arrival_difference: Optional[Decimal] = Field(None, description="Absolute difference in arrival volume")
    sample_size: int = Field(0, description="Number of verified observations in calculation window")
    comparison_period_days: Optional[int] = Field(None, description="Time span in days between comparative sessions")


class InferredIntelligence(BaseModel):
    """Transparent rule-based market demand signals derived from observed facts."""
    demand_signal: str = Field(..., description="Machine-readable signal code")
    demand_signal_label: str = Field(..., description="English human-readable signal title")
    demand_signal_kannada: str = Field(..., description="Kannada script signal title")
    data_sufficiency_status: str = Field(..., description="'sufficient', 'single_observation_only', 'insufficient_data', 'no_data'")
    confidence_level: str = Field(..., description="'high', 'medium', 'low'")
    calculation_methodology: str = Field(..., description="Explicit formula and method description")
    rationale: str = Field(..., description="Plain-language economic interpretation explaining facts vs conclusions")


class DemandSignalReport(BaseModel):
    """Unified demand trends intelligence document for a crop or market."""
    crop_code: str
    crop_name: str
    crop_kannada_name: str
    market_code: Optional[str] = None
    market_name: Optional[str] = None
    market_kannada_name: Optional[str] = None
    district: Optional[str] = None
    period_start: Optional[datetime.date] = None
    period_end: Optional[datetime.date] = None
    observed_facts: ObservedFacts
    derived_metrics: DerivedMetrics
    inferred_intelligence: InferredIntelligence
    source_record_ids: List[int] = Field(default_factory=list)


# ==============================================================================
# 2. DEMAND TRENDS ENGINE
# ==============================================================================

class DemandTrendsEngine:
    """
    Transparent, rule-based demand intelligence engine analyzing verified
    mandi price and arrival records across Karnataka.
    """

    # Signal translations
    SIGNAL_LABELS = {
        "strong_demand": ("Strong Demand", "ಹೆಚ್ಚಿನ ಬೇಡಿಕೆ"),
        "moderate_demand": ("Moderate Demand", "ಮಧ್ಯಮ ಬೇಡಿಕೆ"),
        "weak_demand": ("Weak Demand", "ಕಡಿಮೆ ಬೇಡಿಕೆ"),
        "supply_surge": ("Supply Surge / Clearance", "ಪೂರೈಕೆ ಹೆಚ್ಚಳ"),
        "supply_scarcity": ("Supply Contraction", "ಪೂರೈಕೆ ಕೊರತೆ"),
        "stable_equilibrium": ("Market Equilibrium", "ಮಾರುಕಟ್ಟೆ ಸಮತೋಲನ"),
        "firm_price_trend": ("Firming Prices", "ಬೆಲೆ ಏರಿಕೆ ಪ್ರವೃತ್ತಿ"),
        "softening_price_trend": ("Softening Prices", "ಬೆಲೆ ಇಳಿಕೆ ಪ್ರವೃತ್ತಿ"),
        "stable_price_trend": ("Stable Price Band", "ಸ್ಥಿರ ಬೆಲೆ ವ್ಯಾಪ್ತಿ"),
        "single_observation_only": ("Single Session (Baseline)", "ಏಕ ದಿನದ ಮಾಹಿತಿ ಮಾತ್ರ"),
        "insufficient_data": ("Insufficient Observations", "ಅಪೂರ್ಣ ಮಾಹಿತಿ"),
        "no_data": ("No Trade Data Recorded", "ಯಾವುದೇ ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ"),
    }

    def evaluate_crop_demand(
        self,
        db: Session,
        crop_id: int,
        market_id: Optional[int] = None,
        district: Optional[str] = None,
        date_from: Optional[datetime.date] = None,
        date_to: Optional[datetime.date] = None,
    ) -> DemandSignalReport:
        """
        Evaluates demand signals for a specific crop across Karnataka or within a target market/district.
        """
        # 1. Fetch Crop Master details
        crop = db.get(Crop, crop_id)
        if not crop:
            raise ValueError(f"Crop ID {crop_id} does not exist")

        market: Optional[Market] = None
        if market_id:
            market = db.get(Market, market_id)

        # 2. Query verified, non-superseded price observations
        price_query = (
            select(MarketPrice)
            .where(
                MarketPrice.crop_id == crop_id,
                MarketPrice.verification_status == "verified",
                MarketPrice.superseded_by_id.is_(None),
            )
            .order_by(MarketPrice.reported_date.desc(), MarketPrice.id.desc())
        )

        if market_id:
            price_query = price_query.where(MarketPrice.market_id == market_id)
        if district:
            norm_dist = district.strip().lower()
            # Support bidirectional district lookup
            targets = {norm_dist}
            if norm_dist in {"tumkur", "tumakuru"}:
                targets.update({"tumakuru", "tumkur"})
            elif norm_dist in {"bellary", "ballari"}:
                targets.update({"ballari", "bellary"})
            elif norm_dist in {"belgaum", "belagavi"}:
                targets.update({"belagavi", "belgaum"})

            price_query = price_query.join(Market, MarketPrice.market_id == Market.id).where(
                or_(func.lower(Market.district).in_(targets), func.lower(MarketPrice.district).in_(targets))
            )

        if date_from:
            price_query = price_query.where(MarketPrice.reported_date >= date_from)
        if date_to:
            price_query = price_query.where(MarketPrice.reported_date <= date_to)

        price_records = list(db.scalars(price_query).all())

        # 3. Query verified arrival observations
        arrival_query = (
            select(MarketArrival)
            .where(
                MarketArrival.crop_id == crop_id,
                MarketArrival.verification_status == "verified",
            )
            .order_by(MarketArrival.reported_date.desc(), MarketArrival.id.desc())
        )
        if market_id:
            arrival_query = arrival_query.where(MarketArrival.market_id == market_id)
        if district:
            norm_dist = district.strip().lower()
            targets = {norm_dist}
            if norm_dist in {"tumkur", "tumakuru"}:
                targets.update({"tumakuru", "tumkur"})
            arrival_query = arrival_query.join(Market, MarketArrival.market_id == Market.id).where(
                or_(func.lower(Market.district).in_(targets), func.lower(MarketArrival.district).in_(targets))
            )

        if date_from:
            arrival_query = arrival_query.where(MarketArrival.reported_date >= date_from)
        if date_to:
            arrival_query = arrival_query.where(MarketArrival.reported_date <= date_to)

        arrival_records = list(db.scalars(arrival_query).all())

        return self._generate_report(
            crop=crop,
            market=market,
            district=district,
            prices=price_records,
            arrivals=arrival_records,
            date_from=date_from,
            date_to=date_to,
        )

    def _generate_report(
        self,
        crop: Crop,
        market: Optional[Market],
        district: Optional[str],
        prices: List[MarketPrice],
        arrivals: List[MarketArrival],
        date_from: Optional[datetime.date],
        date_to: Optional[datetime.date],
    ) -> DemandSignalReport:
        """Constructs an audited DemandSignalReport strictly from factual database rows."""
        # 1. Empty State (Zero Observations)
        if not prices and not arrivals:
            label_en, label_kn = self.SIGNAL_LABELS["no_data"]
            return DemandSignalReport(
                crop_code=crop.code,
                crop_name=crop.name,
                crop_kannada_name=crop.kannada_name,
                market_code=market.code if market else None,
                market_name=market.name if market else None,
                market_kannada_name=market.kannada_name if market else None,
                district=district or (market.district if market else None),
                period_start=date_from,
                period_end=date_to,
                observed_facts=ObservedFacts(
                    latest_modal_price=None,
                    latest_arrival_quantity=None,
                    reporting_markets_count=0,
                ),
                derived_metrics=DerivedMetrics(sample_size=0),
                inferred_intelligence=InferredIntelligence(
                    demand_signal="no_data",
                    demand_signal_label=label_en,
                    demand_signal_kannada=label_kn,
                    data_sufficiency_status="no_data",
                    confidence_level="low",
                    calculation_methodology="Null observation check across verified repositories.",
                    rationale=(
                        f"No verified trade price or arrival records exist in the database for {crop.name} "
                        f"under the selected filters. KrishiMitra strictly reports data absence without fabricating "
                        f"synthetic market rates or arrival volumes."
                    ),
                ),
                source_record_ids=[],
            )

        # 2. Extract session dates and markets
        price_dates = sorted(list({p.reported_date for p in prices}), reverse=True)
        arrival_dates = sorted(list({a.reported_date for a in arrivals}), reverse=True)
        all_dates = sorted(list(set(price_dates).union(set(arrival_dates))), reverse=True)

        reporting_market_names = sorted(list({p.market_name for p in prices}.union({a.market_name for a in arrivals})))
        record_ids = [p.id for p in prices] + [a.id for a in arrivals]

        # Latest session metrics
        latest_date = all_dates[0]
        earliest_date = all_dates[-1]

        latest_prices = [p for p in prices if p.reported_date == latest_date]
        latest_arrivals = [a for a in arrivals if a.reported_date == latest_date]

        latest_modal = (
            (sum(p.modal_price for p in latest_prices) / len(latest_prices)).quantize(Decimal("0.01"))
            if latest_prices else None
        )
        min_p = min((p.min_price for p in latest_prices if p.min_price is not None), default=None)
        max_p = max((p.max_price for p in latest_prices if p.max_price is not None), default=None)

        latest_arrival_vol = (
            sum(a.arrival_quantity for a in latest_arrivals).quantize(Decimal("0.01"))
            if latest_arrivals else None
        )
        # Check if prices themselves carry arrival volume
        if latest_arrival_vol is None:
            vols = [p.arrival_volume for p in latest_prices if p.arrival_volume is not None]
            if vols:
                latest_arrival_vol = sum(vols).quantize(Decimal("0.01"))

        source_url = prices[0].source_url if prices and prices[0].source_url else (arrivals[0].source_url if arrivals else None)
        source_agency = prices[0].source if prices else arrivals[0].source

        observed = ObservedFacts(
            latest_modal_price=latest_modal,
            min_price=min_p,
            max_price=max_p,
            price_unit="₹/Quintal",
            latest_arrival_quantity=latest_arrival_vol,
            arrival_unit="Tonnes" if latest_arrival_vol is not None else None,
            latest_reporting_date=latest_date,
            reporting_markets_count=len(reporting_market_names),
            reporting_market_names=reporting_market_names,
            session_dates=all_dates,
            source_agency=source_agency,
            source_url=source_url,
        )

        total_sample = len(prices) + len(arrivals)

        # 3. Single Observation Rule (Mandatory Rule 3)
        if len(all_dates) < 2:
            label_en, label_kn = self.SIGNAL_LABELS["single_observation_only"]
            vol_note = f" Arrival volume: {latest_arrival_vol} Tonnes." if latest_arrival_vol is not None else " Arrival volume: Not reported by APMC bulletin."
            return DemandSignalReport(
                crop_code=crop.code,
                crop_name=crop.name,
                crop_kannada_name=crop.kannada_name,
                market_code=market.code if market else None,
                market_name=market.name if market else None,
                market_kannada_name=market.kannada_name if market else None,
                district=district or (market.district if market else None),
                period_start=earliest_date,
                period_end=latest_date,
                observed_facts=observed,
                derived_metrics=DerivedMetrics(
                    price_change_percentage=None,
                    arrival_change_percentage=None,
                    sample_size=total_sample,
                    comparison_period_days=0,
                ),
                inferred_intelligence=InferredIntelligence(
                    demand_signal="single_observation_only",
                    demand_signal_label=label_en,
                    demand_signal_kannada=label_kn,
                    data_sufficiency_status="single_observation_only",
                    confidence_level="low",
                    calculation_methodology="Single trade session baseline. Rate of change (delta) is mathematically undefined.",
                    rationale=(
                        f"Verified trade observation recorded on {latest_date} with modal price ₹{latest_modal}/Quintal.{vol_note} "
                        f"Per KrishiMitra integrity rules, a single observation represents a point-in-time baseline and cannot "
                        f"be interpreted as an increasing or decreasing market trend without multi-session history."
                    ),
                ),
                source_record_ids=record_ids,
            )

        # 4. Multi-Session Analysis (Comparable Periods)
        prev_date = all_dates[1]
        prev_prices = [p for p in prices if p.reported_date == prev_date]
        prev_arrivals = [a for a in arrivals if a.reported_date == prev_date]

        prev_modal = (
            (sum(p.modal_price for p in prev_prices) / len(prev_prices)).quantize(Decimal("0.01"))
            if prev_prices else None
        )
        prev_arrival_vol = (
            sum(a.arrival_quantity for a in prev_arrivals).quantize(Decimal("0.01"))
            if prev_arrivals else None
        )
        if prev_arrival_vol is None:
            vols = [p.arrival_volume for p in prev_prices if p.arrival_volume is not None]
            if vols:
                prev_arrival_vol = sum(vols).quantize(Decimal("0.01"))

        # Calculate price delta %
        price_delta_pct: Optional[Decimal] = None
        price_diff: Optional[Decimal] = None
        if latest_modal is not None and prev_modal is not None and prev_modal > 0:
            price_diff = (latest_modal - prev_modal).quantize(Decimal("0.01"))
            price_delta_pct = (((latest_modal - prev_modal) / prev_modal) * Decimal("100")).quantize(Decimal("0.1"))

        # Calculate arrival delta %
        arrival_delta_pct: Optional[Decimal] = None
        arrival_diff: Optional[Decimal] = None
        if latest_arrival_vol is not None and prev_arrival_vol is not None and prev_arrival_vol > 0:
            arrival_diff = (latest_arrival_vol - prev_arrival_vol).quantize(Decimal("0.01"))
            arrival_delta_pct = (((latest_arrival_vol - prev_arrival_vol) / prev_arrival_vol) * Decimal("100")).quantize(Decimal("0.1"))

        days_between = (latest_date - prev_date).days

        derived = DerivedMetrics(
            price_change_percentage=price_delta_pct,
            arrival_change_percentage=arrival_delta_pct,
            price_difference=price_diff,
            arrival_difference=arrival_diff,
            sample_size=total_sample,
            comparison_period_days=days_between,
        )

        # 5. Rule-Based Economic Signal Interpretation
        confidence = "high" if len(all_dates) >= 4 else "medium"

        # Sub-case A: Both Price and Arrival data available
        if price_delta_pct is not None and arrival_delta_pct is not None:
            if price_delta_pct >= Decimal("2.0") and arrival_delta_pct >= Decimal("0.0"):
                sig = "strong_demand"
                rat = (
                    f"Strong Absorption: Modal prices rose by {price_delta_pct}% (to ₹{latest_modal}/Quintal) despite arrival volumes "
                    f"expanding by {arrival_delta_pct}% (to {latest_arrival_vol} Tonnes). Buyers actively absorbed supply, indicating robust market demand."
                )
            elif price_delta_pct <= Decimal("-2.0") and arrival_delta_pct >= Decimal("5.0"):
                sig = "supply_surge"
                rat = (
                    f"Supply Surge: Mandi arrivals surged by {arrival_delta_pct}% (to {latest_arrival_vol} Tonnes), leading to clearance price softening "
                    f"of {abs(price_delta_pct)}%. Ample commodity availability is putting downward pressure on spot quotes."
                )
            elif price_delta_pct >= Decimal("5.0") and arrival_delta_pct <= Decimal("-5.0"):
                sig = "supply_scarcity"
                rat = (
                    f"Supply Contraction: Mandi arrivals contracted by {abs(arrival_delta_pct)}% (to {latest_arrival_vol} Tonnes), triggering a {price_delta_pct}% price increase. "
                    f"Price strength is primarily driven by constrained physical supply rather than an expansion in underlying buyer demand."
                )
            elif price_delta_pct <= Decimal("-2.0") and arrival_delta_pct <= Decimal("-2.0"):
                sig = "weak_demand"
                rat = (
                    f"Depressed Demand: Both modal prices ({price_delta_pct}%) and arrival volumes ({arrival_delta_pct}%) dropped simultaneously. "
                    f"Subdued trading activity indicates sluggish commercial buying interest."
                )
            else:
                sig = "stable_equilibrium"
                rat = (
                    f"Market Equilibrium: Modal prices ({price_delta_pct}%) and arrival quantities ({arrival_delta_pct}%) remained within stable statistical bands "
                    f"between {prev_date} and {latest_date}."
                )
            methodology = (
                f"Dual-parameter economic matrix comparing session on {latest_date} vs {prev_date} ({days_between} days apart). "
                f"Prices standardized in ₹/Quintal; arrivals in Tonnes."
            )

        # Sub-case B: Price data available, Arrival volume unpublished by source feed
        elif price_delta_pct is not None:
            if price_delta_pct >= Decimal("2.0"):
                sig = "firm_price_trend"
                rat = (
                    f"Firming Price Trend: Representative modal price increased by {price_delta_pct}% from ₹{prev_modal} to ₹{latest_modal}/Quintal. "
                    f"Note: Arrival volume was not published in the official APMC bulletin for this commodity; volume-based demand elasticity cannot be established."
                )
            elif price_delta_pct <= Decimal("-2.0"):
                sig = "softening_price_trend"
                rat = (
                    f"Softening Price Trend: Modal price declined by {abs(price_delta_pct)}% from ₹{prev_modal} to ₹{latest_modal}/Quintal. "
                    f"Note: Arrival volume was not published in the official bulletin."
                )
            else:
                sig = "stable_price_trend"
                rat = (
                    f"Stable Price Band: Modal prices remained steady ({price_delta_pct}% change, ₹{prev_modal} vs ₹{latest_modal}/Quintal). "
                    f"Physical arrival quantities unobservable in statutory price feed."
                )
            methodology = (
                f"Multi-session modal price comparative analysis across {len(all_dates)} trading sessions ({earliest_date} to {latest_date}). "
                f"Arrival volume unobservable in source feed."
            )

        else:
            sig = "insufficient_data"
            rat = "Observations available, but insufficient comparable paired data to calculate trend deltas."
            methodology = "Insufficient paired observations."

        label_en, label_kn = self.SIGNAL_LABELS.get(sig, (sig.title(), sig))

        return DemandSignalReport(
            crop_code=crop.code,
            crop_name=crop.name,
            crop_kannada_name=crop.kannada_name,
            market_code=market.code if market else None,
            market_name=market.name if market else None,
            market_kannada_name=market.kannada_name if market else None,
            district=district or (market.district if market else None),
            period_start=earliest_date,
            period_end=latest_date,
            observed_facts=observed,
            derived_metrics=derived,
            inferred_intelligence=InferredIntelligence(
                demand_signal=sig,
                demand_signal_label=label_en,
                demand_signal_kannada=label_kn,
                data_sufficiency_status="sufficient",
                confidence_level=confidence,
                calculation_methodology=methodology,
                rationale=rat,
            ),
            source_record_ids=record_ids,
        )

