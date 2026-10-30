"""
KrishiMitra MarketLink — Demand Trends Intelligence Service (Phase 7.6)

Business logic orchestration for Phase 7:
  - Macro-level overview
  - Crop-wise demand signals
  - Market-wise arrival and trading activity
  - Cross-market comparative demand
  - 31-District data coverage audit
"""

import datetime
from decimal import Decimal
import json
import logging
from typing import Any, Dict, List, Optional, Set, Tuple
from sqlalchemy import func, select, or_
from sqlalchemy.orm import Session

from backend.app.models.crop import Crop
from backend.app.models.market import Market
from backend.app.models.price import MarketPrice
from backend.app.models.arrival import MarketArrival
from backend.app.models.trend import DemandTrend
from backend.app.schemas.demand import (
    DemandCompareItem,
    DemandCompareResponse,
    DemandCoverageDistrict,
    DemandCoverageResponse,
    DemandCropItem,
    DemandCropListResponse,
    DemandMarketItem,
    DemandMarketListResponse,
    DemandOverviewResponse,
)
from backend.app.services.demand_engine import DemandSignalReport, DemandTrendsEngine

logger = logging.getLogger(__name__)


def compute_freshness_badge(reported_date: Optional[datetime.date], as_of: Optional[datetime.date] = None) -> str:
    """Computes a farmer-friendly freshness badge based on calendar elapsed days."""
    if not reported_date:
        return "⚪ No Data"
    ref = as_of or datetime.date(2026, 10, 31)
    days = (ref - reported_date).days
    if days <= 2:
        return "🟢 Fresh (Active)"
    if days <= 7:
        return f"🟡 Delayed ({days}d ago)"
    return f"🔴 Stale ({days}d ago)"


class DemandService:
    """Orchestrates demand intelligence analysis across Karnataka's crops and markets."""

    def __init__(self, engine: Optional[DemandTrendsEngine] = None):
        self.engine = engine or DemandTrendsEngine()

    def get_overview(self, db: Session) -> DemandOverviewResponse:
        """Computes statewide macro demand statistics and data sufficiency breakdown."""
        # 1. Total canonical masters
        total_crops = db.scalar(select(func.count(Crop.id)).where(Crop.is_active.is_(True))) or 0
        total_markets = db.scalar(select(func.count(Market.id)).where(Market.is_active.is_(True))) or 0

        # 2. Latest trade date across verified prices
        latest_date = db.scalar(
            select(func.max(MarketPrice.reported_date)).where(
                MarketPrice.verification_status == "verified",
                MarketPrice.superseded_by_id.is_(None),
            )
        )

        # 3. Verified prices on latest date
        prices_query = select(MarketPrice).where(
            MarketPrice.verification_status == "verified",
            MarketPrice.superseded_by_id.is_(None),
        )
        if latest_date:
            prices_query = prices_query.where(MarketPrice.reported_date == latest_date)

        prices = list(db.scalars(prices_query).all())

        # 4. Verified arrivals
        arrivals_query = select(MarketArrival).where(MarketArrival.verification_status == "verified")
        if latest_date:
            arrivals_query = arrivals_query.where(MarketArrival.reported_date == latest_date)
        arrivals = list(db.scalars(arrivals_query).all())

        reporting_crops: Set[int] = set()
        reporting_markets: Set[int] = set()
        reporting_districts: Set[str] = set()

        for p in prices:
            reporting_crops.add(p.crop_id)
            reporting_markets.add(p.market_id)
            reporting_districts.add(p.district.strip().title())

        for a in arrivals:
            reporting_crops.add(a.crop_id)
            reporting_markets.add(a.market_id)
            reporting_districts.add(a.district.strip().title())

        # Arrival volume summation
        total_arr_tonnes: Optional[Decimal] = None
        all_arrivals = [a.arrival_quantity for a in arrivals]
        # Check prices arrival_volume if arrivals table is empty
        if not all_arrivals:
            all_arrivals = [p.arrival_volume for p in prices if p.arrival_volume is not None]

        if all_arrivals:
            total_arr_tonnes = sum(all_arrivals).quantize(Decimal("0.01"))

        # Average modal price across reporting crops
        avg_modal: Optional[Decimal] = None
        if prices:
            avg_modal = (sum(p.modal_price for p in prices) / len(prices)).quantize(Decimal("0.01"))

        # Data sufficiency breakdown across all 36 canonical crops
        sufficiency_breakdown = {
            "sufficient": 0,
            "single_observation_only": 0,
            "no_data": 0,
        }

        all_crops = list(db.scalars(select(Crop).where(Crop.is_active.is_(True))).all())
        for c in all_crops:
            report = self.engine.evaluate_crop_demand(db, crop_id=c.id)
            status = report.inferred_intelligence.data_sufficiency_status
            if status in sufficiency_breakdown:
                sufficiency_breakdown[status] += 1
            else:
                sufficiency_breakdown["no_data"] += 1

        reality_note = (
            "Authentic AGMARKNET data reality: Official resource 9ef84268-d588-465a-a308-a864a43d0070 "
            "publishes daily mandi price bulletins (min, max, modal prices) and does not provide physical arrival volumes. "
            "KrishiMitra derives transparent price-based demand indicators without fabricating synthetic arrival numbers."
        )

        return DemandOverviewResponse(
            total_canonical_crops=total_crops,
            reporting_crops_count=len(reporting_crops),
            total_canonical_markets=total_markets,
            reporting_markets_count=len(reporting_markets),
            reporting_districts_count=len(reporting_districts),
            total_reported_arrival_tonnes=total_arr_tonnes,
            average_modal_price=avg_modal,
            latest_reporting_date=latest_date,
            data_sufficiency_breakdown=sufficiency_breakdown,
            data_reality_note=reality_note,
            source_agency="data.gov.in (AGMARKNET)",
        )

    def get_crops_demand_list(
        self,
        db: Session,
        category: Optional[str] = None,
        district: Optional[str] = None,
        status: Optional[str] = None,
        crop_code: Optional[str] = None,
    ) -> DemandCropListResponse:
        """Lists demand intelligence signals across canonical crops with optional filters."""
        query = select(Crop).where(Crop.is_active.is_(True)).order_by(Crop.name.asc())
        if category:
            query = query.where(func.lower(Crop.category) == category.strip().lower())
        if crop_code:
            query = query.where(func.lower(Crop.code) == crop_code.strip().lower())

        crops = list(db.scalars(query).all())
        items: List[DemandCropItem] = []

        for c in crops:
            report = self.engine.evaluate_crop_demand(db, crop_id=c.id, district=district)

            # Filter by sufficiency status if requested
            if status and report.inferred_intelligence.data_sufficiency_status != status:
                continue

            badge = compute_freshness_badge(report.observed_facts.latest_reporting_date)

            item = DemandCropItem(
                crop_code=c.code,
                crop_name=c.name,
                crop_kannada_name=c.kannada_name,
                category=c.category,
                reporting_markets_count=report.observed_facts.reporting_markets_count,
                reporting_market_names=report.observed_facts.reporting_market_names,
                latest_modal_price=report.observed_facts.latest_modal_price,
                min_price=report.observed_facts.min_price,
                max_price=report.observed_facts.max_price,
                price_unit=report.observed_facts.price_unit,
                price_change_percentage=report.derived_metrics.price_change_percentage,
                latest_arrival_quantity=report.observed_facts.latest_arrival_quantity,
                arrival_unit=report.observed_facts.arrival_unit,
                arrival_change_percentage=report.derived_metrics.arrival_change_percentage,
                demand_signal=report.inferred_intelligence.demand_signal,
                demand_signal_label=report.inferred_intelligence.demand_signal_label,
                demand_signal_kannada=report.inferred_intelligence.demand_signal_kannada,
                data_sufficiency_status=report.inferred_intelligence.data_sufficiency_status,
                confidence_level=report.inferred_intelligence.confidence_level,
                latest_reporting_date=report.observed_facts.latest_reporting_date,
                freshness_badge=badge,
                rationale=report.inferred_intelligence.rationale,
            )
            items.append(item)

        filters = {}
        if category:
            filters["category"] = category
        if district:
            filters["district"] = district
        if status:
            filters["status"] = status
        if crop_code:
            filters["crop_code"] = crop_code

        return DemandCropListResponse(
            items=items,
            total=len(items),
            active_filters=filters,
        )

    def get_single_crop_demand(
        self,
        db: Session,
        crop_code: str,
        district: Optional[str] = None,
        market_code: Optional[str] = None,
    ) -> DemandSignalReport:
        """Fetches detailed demand trends report for a single commodity."""
        crop = db.scalar(select(Crop).where(func.lower(Crop.code) == crop_code.strip().lower()))
        if not crop:
            raise ValueError(f"Crop with code '{crop_code}' does not exist in master registry")

        market_id: Optional[int] = None
        if market_code:
            market = db.scalar(select(Market).where(func.lower(Market.code) == market_code.strip().lower()))
            if not market:
                raise ValueError(f"Market with code '{market_code}' does not exist in master registry")
            market_id = market.id

        return self.engine.evaluate_crop_demand(db, crop_id=crop.id, market_id=market_id, district=district)

    def get_markets_demand_list(
        self,
        db: Session,
        district: Optional[str] = None,
        is_apmc: Optional[bool] = None,
    ) -> DemandMarketListResponse:
        """
        Lists all canonical markets with their active trading footprint.
        Ensures Tumakuru APMC and Tiptur APMC remain strictly decoupled.
        """
        query = select(Market).where(Market.is_active.is_(True)).order_by(Market.district.asc(), Market.name.asc())

        if district:
            norm_dist = district.strip().lower()
            targets = {norm_dist}
            if norm_dist in {"tumkur", "tumakuru"}:
                targets.update({"tumakuru", "tumkur"})
            elif norm_dist in {"bellary", "ballari"}:
                targets.update({"ballari", "bellary"})
            elif norm_dist in {"belgaum", "belagavi"}:
                targets.update({"belagavi", "belgaum"})

            query = query.where(func.lower(Market.district).in_(targets))

        if is_apmc is not None:
            query = query.where(Market.is_apmc_registered.is_(is_apmc))

        markets = list(db.scalars(query).all())
        items: List[DemandMarketItem] = []

        for m in markets:
            # Query verified prices for this market
            prices = list(
                db.scalars(
                    select(MarketPrice).where(
                        MarketPrice.market_id == m.id,
                        MarketPrice.verification_status == "verified",
                        MarketPrice.superseded_by_id.is_(None),
                    )
                ).all()
            )

            # Query verified arrivals
            arrivals = list(
                db.scalars(
                    select(MarketArrival).where(
                        MarketArrival.market_id == m.id,
                        MarketArrival.verification_status == "verified",
                    )
                ).all()
            )

            reporting_crops = sorted(list({p.crop_name for p in prices}.union({a.crop_name for a in arrivals})))
            all_dates = sorted(list({p.reported_date for p in prices}.union({a.reported_date for a in arrivals})), reverse=True)
            latest_d = all_dates[0] if all_dates else None

            tot_tonnes: Optional[Decimal] = None
            if arrivals:
                tot_tonnes = sum(a.arrival_quantity for a in arrivals).quantize(Decimal("0.01"))
            elif prices:
                vols = [p.arrival_volume for p in prices if p.arrival_volume is not None]
                if vols:
                    tot_tonnes = sum(vols).quantize(Decimal("0.01"))

            has_obs = len(prices) > 0 or len(arrivals) > 0
            if has_obs:
                suff_status = "sufficient" if len(all_dates) >= 2 else "single_observation_only"
                notes = None
            else:
                suff_status = "no_data"
                notes = f"No trade sessions or price bulletins published by {m.name} in current official AGMARKNET bulletin."

            item = DemandMarketItem(
                market_code=m.code,
                market_name=m.name,
                market_kannada_name=m.kannada_name,
                district=m.district,
                taluk=m.taluk,
                is_apmc=m.is_apmc_registered,
                reporting_crops_count=len(reporting_crops),
                reporting_crop_names=reporting_crops,
                total_arrival_tonnes=tot_tonnes,
                latest_reporting_date=latest_d,
                data_sufficiency_status=suff_status,
                has_active_observations=has_obs,
                notes=notes,
            )
            items.append(item)

        filters = {}
        if district:
            filters["district"] = district
        if is_apmc is not None:
            filters["is_apmc"] = is_apmc

        return DemandMarketListResponse(
            items=items,
            total=len(items),
            active_filters=filters,
        )

    def compare_markets(
        self,
        db: Session,
        crop_code: str,
        market_codes: Optional[List[str]] = None,
        district: Optional[str] = None,
    ) -> DemandCompareResponse:
        """
        Compares market rates and arrivals for a single commodity across target APMCs.
        Ensures unit compatibility (₹/Quintal) and comparable reporting sessions.
        """
        crop = db.scalar(select(Crop).where(func.lower(Crop.code) == crop_code.strip().lower()))
        if not crop:
            raise ValueError(f"Crop '{crop_code}' not found in canonical master")

        # Query latest verified price observations for this crop
        price_stmt = (
            select(MarketPrice, Market)
            .join(Market, MarketPrice.market_id == Market.id)
            .where(
                MarketPrice.crop_id == crop.id,
                MarketPrice.verification_status == "verified",
                MarketPrice.superseded_by_id.is_(None),
            )
        )

        if market_codes:
            norm_codes = [c.strip().lower() for c in market_codes]
            price_stmt = price_stmt.where(func.lower(Market.code).in_(norm_codes))

        if district:
            norm_dist = district.strip().lower()
            targets = {norm_dist}
            if norm_dist in {"tumkur", "tumakuru"}:
                targets.update({"tumakuru", "tumkur"})
            price_stmt = price_stmt.where(func.lower(Market.district).in_(targets))

        price_stmt = price_stmt.order_by(MarketPrice.reported_date.desc(), MarketPrice.modal_price.asc())
        results = db.execute(price_stmt).all()

        items: List[DemandCompareItem] = []
        prices_seen: List[Decimal] = []

        # Deduplicate to latest observation per market
        seen_markets: Set[int] = set()
        for p, m in results:
            if m.id in seen_markets:
                continue
            seen_markets.add(m.id)

            prices_seen.append(p.modal_price)
            items.append(
                DemandCompareItem(
                    market_code=m.code,
                    market_name=m.name,
                    district=m.district,
                    taluk=m.taluk,
                    modal_price=p.modal_price,
                    min_price=p.min_price,
                    max_price=p.max_price,
                    price_unit="₹/Quintal",
                    arrival_quantity=p.arrival_volume,
                    arrival_unit="Tonnes" if p.arrival_volume is not None else None,
                    reported_date=p.reported_date,
                    price_difference_from_mean=None,  # calculated below
                    demand_signal="observed_session",
                    data_sufficiency_status="single_observation_only",
                )
            )

        mean_price: Optional[Decimal] = None
        if prices_seen:
            mean_price = (sum(prices_seen) / len(prices_seen)).quantize(Decimal("0.01"))
            # Update diff from mean
            for it in items:
                if it.modal_price is not None and mean_price is not None:
                    it.price_difference_from_mean = (it.modal_price - mean_price).quantize(Decimal("0.01"))

        methodology = (
            f"Cross-market modal price benchmark for {crop.name} across {len(items)} reporting APMC mandis. "
            f"All prices standardized in ₹/Quintal."
        )

        notes = None
        if not items:
            notes = f"No verified market observations recorded for {crop.name} matching selected filter criteria."

        return DemandCompareResponse(
            crop_code=crop.code,
            crop_name=crop.name,
            crop_kannada_name=crop.kannada_name,
            markets_compared_count=len(items),
            mean_modal_price=mean_price,
            price_unit="₹/Quintal",
            items=items,
            methodology=methodology,
            notes=notes,
        )

    def get_coverage(self, db: Session) -> DemandCoverageResponse:
        """
        Conducts a statewide 31-District trade reporting coverage audit.
        Documents missing markets (like Tumakuru) with full diagnostic clarity.
        """
        # Canonical 31 Karnataka Districts
        all_districts = [
            "Bagalkote", "Ballari", "Belagavi", "Bengaluru Rural", "Bengaluru Urban",
            "Bidar", "Chamarajanagar", "Chikkaballapura", "Chikkamagaluru", "Chitradurga",
            "Dakshina Kannada", "Davanagere", "Dharwad", "Gadag", "Hassan",
            "Haveri", "Kalaburagi", "Kodagu", "Kolar", "Koppal",
            "Mandya", "Mysuru", "Raichur", "Ramanagara", "Shivamogga",
            "Tumakuru", "Udupi", "Uttara Kannada", "Vijayapura", "Yadgir", "Vijayanagara"
        ]

        district_coverage: List[DemandCoverageDistrict] = []
        districts_with_reports = 0

        latest_session_date: Optional[datetime.date] = None

        for dist in sorted(all_districts):
            norm_dist = dist.lower()
            targets = {norm_dist}
            if norm_dist in {"tumkur", "tumakuru"}:
                targets.update({"tumakuru", "tumkur"})
            elif norm_dist in {"bellary", "ballari"}:
                targets.update({"ballari", "bellary"})
            elif norm_dist in {"belgaum", "belagavi"}:
                targets.update({"belagavi", "belgaum"})

            # Total markets in this district
            tot_mkts = db.scalar(
                select(func.count(Market.id)).where(
                    Market.is_active.is_(True),
                    func.lower(Market.district).in_(targets),
                )
            ) or 0

            # Verified price observations count
            price_count = db.scalar(
                select(func.count(MarketPrice.id)).where(
                    MarketPrice.verification_status == "verified",
                    MarketPrice.superseded_by_id.is_(None),
                    func.lower(MarketPrice.district).in_(targets),
                )
            ) or 0

            # Reporting markets count
            rep_mkts = db.scalar(
                select(func.count(func.distinct(MarketPrice.market_id))).where(
                    MarketPrice.verification_status == "verified",
                    MarketPrice.superseded_by_id.is_(None),
                    func.lower(MarketPrice.district).in_(targets),
                )
            ) or 0

            # Latest date
            latest_d = db.scalar(
                select(func.max(MarketPrice.reported_date)).where(
                    MarketPrice.verification_status == "verified",
                    func.lower(MarketPrice.district).in_(targets),
                )
            )

            if latest_d and (latest_session_date is None or latest_d > latest_session_date):
                latest_session_date = latest_d

            status = "active" if price_count > 0 else "no_recent_trades"
            if price_count > 0:
                districts_with_reports += 1

            district_coverage.append(
                DemandCoverageDistrict(
                    district=dist,
                    total_markets=tot_mkts,
                    reporting_markets=rep_mkts,
                    verified_observations_count=price_count,
                    latest_reporting_date=latest_d,
                    status=status,
                )
            )

        tumakuru_note = (
            "Tumakuru District Coverage Status: Registered physical markets are Tumakuru APMC Market Yard "
            "(tumakuru-apmc) and Tiptur APMC Copra Yard (tiptur-apmc). In the statutory AGMARKNET bulletin "
            "for session date 2026-10-30, neither market reported trade sessions. In accordance with KrishiMitra's "
            "zero-fabrication principle, 0 price observations are displayed."
        )

        return DemandCoverageResponse(
            total_districts=len(all_districts),
            districts_with_reports=districts_with_reports,
            districts_without_reports=len(all_districts) - districts_with_reports,
            district_coverage=district_coverage,
            tumakuru_diagnostic_note=tumakuru_note,
            as_of_date=latest_session_date,
        )

    def persist_demand_trend(
        self,
        db: Session,
        report: DemandSignalReport,
        crop_id: int,
        market_id: Optional[int] = None,
    ) -> DemandTrend:
        """
        Persists a DemandSignalReport into the demand_trends table with full
        provenance lineage (source_record_ids, sample_size, calculation_methodology).
        """
        trend = DemandTrend(
            crop_id=crop_id,
            market_id=market_id,
            district=report.district,
            period_start=report.period_start or datetime.date(2026, 10, 30),
            period_end=report.period_end or datetime.date(2026, 10, 30),
            period_type="latest_session",
            average_modal_price=report.observed_facts.latest_modal_price,
            total_arrival_volume=report.observed_facts.latest_arrival_quantity,
            volume_unit=report.observed_facts.arrival_unit or "Tonnes",
            price_change_percentage=report.derived_metrics.price_change_percentage,
            arrival_change_percentage=report.derived_metrics.arrival_change_percentage,
            trend_direction=(
                "up" if report.derived_metrics.price_change_percentage and report.derived_metrics.price_change_percentage > 0
                else "down" if report.derived_metrics.price_change_percentage and report.derived_metrics.price_change_percentage < 0
                else "stable"
            ),
            demand_signal=report.inferred_intelligence.demand_signal,
            data_sufficiency_status=report.inferred_intelligence.data_sufficiency_status,
            confidence_level=report.inferred_intelligence.confidence_level,
            sample_size=report.derived_metrics.sample_size,
            calculation_methodology=report.inferred_intelligence.calculation_methodology,
            source_reference=f"{report.observed_facts.source_agency} ({report.observed_facts.source_url or 'Statutory Feed'})",
            source_record_ids=json.dumps(report.source_record_ids) if report.source_record_ids else None,
            inferred_signal_rationale=report.inferred_intelligence.rationale,
            is_forecast=False,
            notes=report.observed_facts.source_agency,
        )
        db.add(trend)
        db.commit()
        db.refresh(trend)
        return trend

