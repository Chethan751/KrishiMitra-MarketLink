import datetime
from decimal import Decimal
import os
import pytest

from backend.app.ingestion.mappings import (
    normalize_district,
    normalize_grade,
    normalize_unit,
    normalize_variety,
    resolve_commodity,
    resolve_market,
    AMBIGUOUS_COMMODITIES,
    AMBIGUOUS_MARKETS,
)
from backend.app.ingestion.parser import (
    parse_price_decimal,
    parse_reported_date,
    parse_upstream_record,
)
from backend.app.ingestion.exception_handler import IngestionExceptionHandler


# ==============================================================================
# 1. COMMODITY MAPPING & AMBIGUITY TESTS
# ==============================================================================

def test_commodity_mapping_canonical_crops():
    """Validates that known AGMARKNET titles map accurately to master Crop.codes."""
    test_cases = [
        ("Tomato", "tomato"),
        ("Ragi (Finger Millet)", "ragi"),
        ("Ragi", "ragi"),
        ("Bengal Gram(Gram)(Whole)", "bengal_gram"),
        ("Green Gram (Moong)(Whole)", "green_gram"),
        ("Black Gram (Urd Beans)(Whole)", "black_gram"),
        ("Paddy(Dhan)(Common)", "rice"),
        ("Rice", "rice"),
        ("Jowar(Sorghum)", "jowar"),
        ("Maize", "maize"),
        ("Bajra(Pearl Millet/Cumbu)", "bajra"),
        ("Wheat", "wheat"),
        ("Arhar (Tur/Red Gram)(Whole)", "tur"),
        ("Groundnut", "groundnut"),
        ("Sesamum(Sesame,Gingelly,Til)", "sesamum"),
        ("Sunflower", "sunflower"),
        ("Castor Seed", "castor"),
        ("Soyabean", "soyabean"),
        ("Safflower", "safflower"),
        ("Cotton", "cotton"),
        ("Sugarcane", "sugarcane"),
        ("Tobacco", "tobacco"),
        ("Arecanut(Betelnut/Supari)", "arecanut"),
        ("Black Pepper", "black_pepper"),
        ("Banana", "banana"),
        ("Potato", "potato"),
        ("Ginger(Green)", "ginger"),
        ("Mango", "mango"),
        ("Sapota", "sapota"),
        ("Guava", "guava"),
        ("Coconut", "coconut"),
        ("Lime", "lime_citrus"),
        ("Cashewnuts", "cashew"),
        ("Papaya", "papaya"),
        ("Betel Leaves", "betelvine"),
        ("Drumstick", "drumstick"),
    ]

    for raw_title, expected_code in test_cases:
        code, err = resolve_commodity(raw_title)
        assert err is None, f"Failed resolving {raw_title}: {err}"
        assert code == expected_code


def test_ambiguous_commodities_never_auto_mapped():
    """
    CRITICAL INVARIANT:
    Ambiguous terms like 'Chilli', 'Millets', 'Beans' must NEVER be auto-mapped.
    They must be rejected with an AMBIGUOUS_COMMODITY error.
    """
    ambiguous_inputs = [
        "Chilli",
        "CHILLI",
        "Chillies",
        "Red Chilli",
        "Green Chilli",
        "Pulses",
        "Millets",
        "Beans",
        "Oilseeds",
        "Vegetables",
        "Fruits",
        "Other",
    ]

    for raw in ambiguous_inputs:
        code, err = resolve_commodity(raw)
        assert code is None
        assert err is not None
        assert "AMBIGUOUS_COMMODITY" in err


def test_unknown_commodity_rejection():
    """Unknown commodities outside our 36 master crops must be rejected."""
    code, err = resolve_commodity("Dragon Fruit")
    assert code is None
    assert "UNMAPPED_COMMODITY" in err


# ==============================================================================
# 2. MARKET MAPPING & AMBIGUITY TESTS
# ==============================================================================

def test_market_mapping_canonical_apmc():
    """Validates that AGMARKNET market yard titles map accurately to Market.codes."""
    test_cases = [
        ("Kolar", "kolar-apmc"),
        ("Yeshwanthpur", "yeshwanthpur-apmc"),
        ("Bangalore", "yeshwanthpur-apmc"),
        ("Binny Mill", "binny-mill-apmc"),
        ("Srinivaspur", "srinivaspur-apmc"),
        ("Chintamani", "chintamani-apmc"),
        ("Chikkaballapur", "chikkaballapur-apmc"),
        ("Tumkur", "tumakuru-apmc"),
        ("Tumakuru", "tumakuru-apmc"),
        ("Tiptur", "tiptur-apmc"),
        ("Mandya", "mandya-apmc"),
        ("Maddur", "maddur-apmc"),
        ("Mysore (Bandipalya)", "bandipalya-apmc"),
        ("Bandipalya", "bandipalya-apmc"),
        ("Nanjangud", "nanjangud-apmc"),
        ("Hassan", "hassan-apmc"),
        ("Arsikere", "arsikere-apmc"),
        ("Shivamogga", "shivamogga-apmc"),
        ("Shimoga", "shivamogga-apmc"),
        ("Sagara", "sagara-apmc"),
        ("Davanagere", "davanagere-apmc"),
        ("Chitradurga", "chitradurga-apmc"),
        ("Challakere", "challakere-apmc"),
        ("Ballari", "ballari-apmc"),
        ("Bellary", "ballari-apmc"),
        ("Hosapete", "hosapete-apmc"),
        ("Hospet", "hosapete-apmc"),
        ("Gangavathi", "gangavathi-apmc"),
        ("Raichur", "raichur-apmc"),
        ("Sindhanur", "sindhanur-apmc"),
        ("Kalaburagi", "kalaburagi-apmc"),
        ("Gulbarga", "kalaburagi-apmc"),
        ("Nehru Gunj", "kalaburagi-apmc"),
        ("Yadgir", "yadgir-apmc"),
        ("Bidar", "bidar-apmc"),
        ("Belagavi", "belagavi-apmc"),
        ("Belgaum", "belagavi-apmc"),
        ("Bailhongal", "bailhongal-apmc"),
        ("Bagalkote", "bagalkote-apmc"),
        ("Bagalkot", "bagalkote-apmc"),
        ("Jamkhandi", "jamkhandi-apmc"),
        ("Vijayapura", "vijayapura-apmc"),
        ("Bijapur", "vijayapura-apmc"),
        ("Hubli (Amaragol)", "amargol-apmc"),
        ("Amargol", "amargol-apmc"),
        ("Gadag", "gadag-apmc"),
        ("Byadgi", "byadgi-apmc"),
        ("Ranebennur", "ranibennur-apmc"),
        ("Sirsi", "sirsi-apmc"),
        ("Udupi", "udupi-apmc"),
        ("Baikampady", "baikampady-apmc"),
        ("Mangalore", "baikampady-apmc"),
        ("Channapatna", "channapatna-apmc"),
        ("Ramanagara Silk", "ramanagara-silk-market"),
        ("Madikeri", "madikeri-apmc"),
        ("Chamarajanagar", "chamarajanagar-apmc"),
    ]

    for raw_title, expected_code in test_cases:
        code, err = resolve_market(raw_title)
        assert err is None, f"Failed resolving {raw_title}: {err}"
        assert code == expected_code


def test_ambiguous_and_unknown_market_rejection():
    """Ambiguous or unverified out-of-scope markets must be rejected."""
    # Ambiguous
    for ambiguous in ["Market", "APMC", "Yard", "Sub Yard"]:
        code, err = resolve_market(ambiguous)
        assert code is None
        assert "AMBIGUOUS_MARKET" in err

    # Out of state or unknown
    for unknown in ["Pune", "Lasalgaon", "Azadpur", "Vashi", "Guntur", "NonExistent APMC"]:
        code, err = resolve_market(unknown)
        assert code is None
        assert "UNMAPPED_MARKET" in err


# ==============================================================================
# 3. DISTRICT NORMALIZATION TESTS
# ==============================================================================

def test_district_normalization_legacy_spellings():
    """Validates normalization of Anglicized and legacy Karnataka district names."""
    test_cases = [
        ("Bangalore", "Bengaluru Urban"),
        ("Bangalore Urban", "Bengaluru Urban"),
        ("Bangalore Rural", "Bengaluru Rural"),
        ("Belgaum", "Belagavi"),
        ("Bellary", "Ballari"),
        ("Bijapur", "Vijayapura"),
        ("Chikmagalur", "Chikkamagaluru"),
        ("Chickballapur", "Chikkaballapura"),
        ("Gulbarga", "Kalaburagi"),
        ("Mysore", "Mysuru"),
        ("Shimoga", "Shivamogga"),
        ("Tumkur", "Tumakuru"),
        ("North Kanara", "Uttara Kannada"),
        ("South Kanara", "Dakshina Kannada"),
        ("Hospet", "Vijayanagara"),
        ("Yadgiri", "Yadgir"),
        ("Chamarajnagar", "Chamarajanagar"),
        ("Davangere", "Davanagere"),
        ("Bagalkot", "Bagalkote"),
    ]

    for raw, expected in test_cases:
        dist, err = normalize_district(raw)
        assert err is None
        assert dist == expected


def test_unresolved_district_rejection():
    """Districts outside Karnataka or unresolvable strings must fail validation."""
    for invalid in ["Maharashtra", "Nagpur", "UnknownDistrict", ""]:
        dist, err = normalize_district(invalid)
        assert dist is None
        assert err is not None


# ==============================================================================
# 4. VARIETY, GRADE, AND UNIT NORMALIZATION TESTS
# ==============================================================================

def test_variety_nullability_preservation():
    """
    CRITICAL INVARIANT:
    Generic, common, or empty cultivar indicators MUST normalize to None (never defaulted).
    Authentic cultivars must be preserved.
    """
    generic_cases = ["Other", "Others", "General", "Common", "Local", "", None, "N/A", "-"]
    for val in generic_cases:
        assert normalize_variety(val) is None

    specific_cases = [("Hybrid", "Hybrid"), ("Sugar Baby", "Sugar Baby"), ("Cavendish", "Cavendish")]
    for raw, expected in specific_cases:
        assert normalize_variety(raw) == expected


def test_grade_normalization():
    """Standardizes commercial quality grades ('FAQ', 'Medium', 'Large', 'Grade-A')."""
    assert normalize_grade("FAQ") == "FAQ"
    assert normalize_grade("F.A.Q.") == "FAQ"
    assert normalize_grade("Fair Average Quality") == "FAQ"
    assert normalize_grade("Medium") == "Medium"
    assert normalize_grade("Large") == "Large"
    assert normalize_grade("Grade-A") == "Grade-A"
    assert normalize_grade("Other") is None
    assert normalize_grade("") is None
    assert normalize_grade(None) is None


def test_unit_normalization_and_incompatible_rejection():
    """Validates ₹/Quintal and rejects incompatible units requiring conversion."""
    valid_units = ["₹/Quintal", "Rs/Quintal", "Quintal", "RS./QUINTAL"]
    for u in valid_units:
        unit, err = normalize_unit(u)
        assert err is None
        assert unit == "₹/Quintal"

    invalid_units = ["₹/Kg", "₹/Box", "₹/Bale", "Tonnes"]
    for u in invalid_units:
        unit, err = normalize_unit(u)
        assert unit is None
        assert "INCOMPATIBLE_UNIT" in err


# ==============================================================================
# 5. UPSTREAM RECORD PARSER & PRICE CONSTRAINT INTEGRITY TESTS
# ==============================================================================

def test_parse_upstream_record_valid_karnataka_sample():
    """Validates end-to-end parsing of an authentic AGMARKNET / data.gov.in row."""
    raw = {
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
    }
    parsed, exc = parse_upstream_record(raw)
    assert exc is None
    assert parsed is not None
    assert parsed.crop_code == "tomato"
    assert parsed.market_code == "kolar-apmc"
    assert parsed.district == "Kolar"
    assert parsed.variety == "Hybrid"
    assert parsed.grade == "FAQ"
    assert parsed.reported_date == datetime.date(2026, 10, 30)
    assert parsed.min_price == Decimal("1200")
    assert parsed.max_price == Decimal("1800")
    assert parsed.modal_price == Decimal("1550")
    assert parsed.unit == "₹/Quintal"
    assert parsed.currency == "INR"


def test_parse_upstream_record_mathematical_constraints():
    """
    Validates that records violating mathematical check constraints are rejected:
    - modal_price <= 0
    - min_price > modal_price
    - modal_price > max_price
    - min_price > max_price
    """
    base = {
        "district": "Kolar",
        "market": "Kolar",
        "commodity": "Tomato",
        "arrival_date": "30/10/2026",
    }

    # Case 1: Modal <= 0
    raw1 = {**base, "modal_price": "0", "min_price": "0", "max_price": "100"}
    _, exc1 = parse_upstream_record(raw1)
    assert exc1 is not None
    assert exc1.error_code == "INVALID_PRICE_CONSTRAINT"
    assert "strictly positive" in exc1.rejection_reason

    # Case 2: Min > Modal
    raw2 = {**base, "modal_price": "1000", "min_price": "1200", "max_price": "1500"}
    _, exc2 = parse_upstream_record(raw2)
    assert exc2 is not None
    assert exc2.error_code == "INVALID_PRICE_CONSTRAINT"
    assert "exceeds modal_price" in exc2.rejection_reason

    # Case 3: Modal > Max
    raw3 = {**base, "modal_price": "1600", "min_price": "1000", "max_price": "1500"}
    _, exc3 = parse_upstream_record(raw3)
    assert exc3 is not None
    assert exc3.error_code == "INVALID_PRICE_CONSTRAINT"
    assert "exceeds max_price" in exc3.rejection_reason

    # Case 4: Min > Max
    raw4 = {**base, "modal_price": "1000", "min_price": "1200", "max_price": "1100"}
    _, exc4 = parse_upstream_record(raw4)
    assert exc4 is not None
    assert exc4.error_code == "INVALID_PRICE_CONSTRAINT"


def test_parse_upstream_record_date_validation():
    """Unparseable arrival date must generate INVALID_DATE exception."""
    raw = {
        "district": "Kolar",
        "market": "Kolar",
        "commodity": "Tomato",
        "arrival_date": "invalid-date",
        "modal_price": "1500",
    }
    _, exc = parse_upstream_record(raw)
    assert exc is not None
    assert exc.error_code == "INVALID_DATE"


# ==============================================================================
# 6. EXCEPTION HANDLER & CSV AUDIT EXPORT TESTS
# ==============================================================================

def test_ingestion_exception_handler_csv_export(tmp_path):
    """Validates that rejected records are accumulated and exported to CSV audit trail."""
    csv_file = str(tmp_path / "test_exceptions.csv")
    handler = IngestionExceptionHandler(output_csv_path=csv_file)

    # Ingest 3 invalid records
    recs = [
        {"commodity": "Chilli", "market": "Kolar", "district": "Kolar", "arrival_date": "30/10/2026", "modal_price": "1000"},
        {"commodity": "Tomato", "market": "UnknownAPMC", "district": "Kolar", "arrival_date": "30/10/2026", "modal_price": "1000"},
        {"commodity": "Tomato", "market": "Kolar", "district": "Kolar", "arrival_date": "30/10/2026", "modal_price": "-50"},
    ]

    for r in recs:
        parsed, exc = parse_upstream_record(r)
        assert exc is not None
        handler.record_exception(exc)

    summary = handler.get_summary()
    assert summary["AMBIGUOUS_COMMODITY"] == 1
    assert summary["UNMAPPED_MARKET"] == 1
    assert summary["INVALID_PRICE_CONSTRAINT"] == 1

    exported_count = handler.export_to_csv()
    assert exported_count == 3
    assert os.path.exists(csv_file)
    assert os.path.getsize(csv_file) > 0

