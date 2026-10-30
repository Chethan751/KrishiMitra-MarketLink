"""
KrishiMitra MarketLink — Controlled Upstream Price Mapping Dictionaries

This module establishes controlled alias dictionaries and normalization rules for
mapping raw upstream commodity price data (e.g. from data.gov.in / AGMARKNET) to the
canonical KrishiMitra master entities:
  - Upstream commodity string -> Crop.code (36 verified crops)
  - Upstream market yard string -> Market.code (43 verified APMC markets)
  - Upstream district string -> Canonical 31 Karnataka district names
  - Upstream cultivar string -> Variety normalization (preserving variety nullability)
  - Upstream grade string -> Commercial grade normalization ('FAQ', 'Medium', etc.)
  - Price unit validation & normalization ('₹/Quintal')

CRITICAL INTEGRITY INVARIANTS:
  1. Ambiguous commodities (e.g. 'Chilli', 'Millets', 'Beans', 'Oilseeds') MUST NEVER
     be mapped automatically.
  2. Unknown or ambiguous markets MUST NEVER be guessed.
  3. All unresolvable or ambiguous records MUST be routed to an IngestionException.
"""

from typing import Dict, Optional, Set, Tuple

# ==============================================================================
# 1. CONTROLLED COMMODITY ALIAS DICTIONARY (Maps upstream titles -> Crop.code)
# ==============================================================================

COMMODITY_ALIASES: Dict[str, str] = {
    # Cereals
    "RICE": "rice",
    "PADDY": "rice",
    "PADDY(COMMON)": "rice",
    "PADDY (COMMON)": "rice",
    "PADDY(DHAN)(COMMON)": "rice",
    "PADDY(DHAN)(BASMATI)": "rice",
    "DHAN": "rice",
    "RICE(RAW)": "rice",
    "RICE(BOILED)": "rice",
    "JOWAR": "jowar",
    "JOWAR(SORGHUM)": "jowar",
    "SORGHUM": "jowar",
    "JOWAR (WHITE)": "jowar",
    "JOWAR (YELLOW)": "jowar",
    "RAGI": "ragi",
    "RAGI(FINGER MILLET)": "ragi",
    "RAGI (FINGER MILLET)": "ragi",
    "FINGER MILLET": "ragi",
    "MAIZE": "maize",
    "MAKKA": "maize",
    "CORN": "maize",
    "BAJRA": "bajra",
    "BAJRA(PEARL MILLET/CUMBU)": "bajra",
    "PEARL MILLET": "bajra",
    "CUMBU": "bajra",
    "WHEAT": "wheat",
    "GEHUN": "wheat",
    "WHEAT(HUSKED)": "wheat",
    "MINOR MILLETS": "minor_millet",
    "FOXTAIL MILLET": "minor_millet",
    "FOXTAIL MILLET(NAVANE)": "minor_millet",
    "FOXTAIL MILLET (NAVANE)": "minor_millet",
    "NAVANE": "minor_millet",
    "LITTLE MILLET": "minor_millet",
    "KODO MILLET": "minor_millet",
    "BARNYARD MILLET": "minor_millet",
    "PROSO MILLET": "minor_millet",

    # Pulses
    "ARHAR (TUR/RED GRAM)(WHOLE)": "tur",
    "TUR (ARHAR)(WHOLE)": "tur",
    "RED GRAM/ARHAR/TUR(WHOLE)": "tur",
    "RED GRAM/ARHAR/TUR (WHOLE)": "tur",
    "TUR": "tur",
    "ARHAR": "tur",
    "RED GRAM": "tur",
    "TUVER": "tur",
    "BENGAL GRAM(GRAM)(WHOLE)": "bengal_gram",
    "BENGAL GRAM": "bengal_gram",
    "GRAM(CHANA)": "bengal_gram",
    "CHANA": "bengal_gram",
    "CHICKPEAS": "bengal_gram",
    "HORSE GRAM(KULTHI)": "horse_gram",
    "HORSE GRAM": "horse_gram",
    "KULTHI(HORSE GRAM)": "horse_gram",
    "KULTHI (HORSE GRAM)": "horse_gram",
    "KULTHI": "horse_gram",
    "HURALI": "horse_gram",
    "BLACK GRAM (URD BEANS)(WHOLE)": "black_gram",
    "BLACK GRAM(URD BEANS)(WHOLE)": "black_gram",
    "BLACK GRAM": "black_gram",
    "URAD": "black_gram",
    "URD BEANS": "black_gram",
    "GREEN GRAM (MOONG)(WHOLE)": "green_gram",
    "GREEN GRAM(MOONG)(WHOLE)": "green_gram",
    "GREEN GRAM": "green_gram",
    "MOONG": "green_gram",
    "MUNG BEAN": "green_gram",
    "COWPEA (LOBIA/KARAMANI)": "cowpea",
    "COWPEA": "cowpea",
    "LOBIA": "cowpea",
    "KARAMANI": "cowpea",
    "ALASANDE": "cowpea",

    # Oilseeds
    "GROUNDNUT": "groundnut",
    "GROUND NUT SEED": "groundnut",
    "PEANUT": "groundnut",
    "GROUNDNUT (SPLIT)": "groundnut",
    "GROUNDNUT PODS": "groundnut",
    "SESAMUM(SESAME,GINGELLY,TIL)": "sesamum",
    "SESAMUM": "sesamum",
    "SESAME": "sesamum",
    "TIL": "sesamum",
    "GINGELLY": "sesamum",
    "ELLU": "sesamum",
    "SUNFLOWER": "sunflower",
    "SUNFLOWER/SUNFLOWER SEED": "sunflower",
    "SURYAKANTHI": "sunflower",
    "CASTOR SEED": "castor",
    "CASTOR": "castor",
    "HARALU": "castor",
    "SOYABEAN": "soyabean",
    "SOYBEAN": "soyabean",
    "SOYA": "soyabean",
    "SAFFLOWER": "safflower",
    "KARDI": "safflower",
    "KUSUBE": "safflower",

    # Commercial Crops
    "COTTON": "cotton",
    "KAPAS": "cotton",
    "COTTON (UNHUSKED)": "cotton",
    "COTTON (LINT)": "cotton",
    "COTTON(LINT)": "cotton",
    "LINT": "cotton",
    "HATTI": "cotton",
    "SUGARCANE": "sugarcane",
    "KABBU": "sugarcane",
    "TOBACCO": "tobacco",
    "TAMBAKU": "tobacco",

    # Horticulture & Spices
    "ARECANUT(BETELNUT/SUPARI)": "arecanut",
    "ARECANUT": "arecanut",
    "BETELNUT": "arecanut",
    "SUPARI": "arecanut",
    "ADIKE": "arecanut",
    "CHALI": "arecanut",
    "RASHI": "arecanut",
    "BLACK PEPPER": "black_pepper",
    "PEPPER": "black_pepper",
    "KALI MIRCH": "black_pepper",
    "KARIMENASU": "black_pepper",
    "BANANA": "banana",
    "BANANA - GREEN": "banana",
    "BANANA - RIPE": "banana",
    "BALE": "banana",
    "POTATO": "potato",
    "ALOO": "potato",
    "ALUGADDE": "potato",
    "GINGER(GREEN)": "ginger",
    "GINGER": "ginger",
    "GINGER(DRY)": "ginger",
    "ADRAK": "ginger",
    "SHUNTI": "ginger",
    "MANGO": "mango",
    "MANGO (RAW-RIPE)": "mango",
    "AAM": "mango",
    "MAVU": "mango",
    "SAPOTA": "sapota",
    "CHIKOO": "sapota",
    "CHIKU": "sapota",
    "GUAVA": "guava",
    "AMRUD": "guava",
    "SEEBEHANNU": "guava",
    "COCONUT": "coconut",
    "COPRA": "coconut",
    "COCONUT SEED": "coconut",
    "THENGA": "coconut",
    "TENDER COCONUT": "coconut",
    "LIME": "lime_citrus",
    "LEMON": "lime_citrus",
    "CITRUS": "lime_citrus",
    "NIMBE": "lime_citrus",
    "NIMBU": "lime_citrus",
    "CASHEWNUTS": "cashew",
    "CASHEW": "cashew",
    "KAJU": "cashew",
    "GODAMBI": "cashew",
    "PAPAYA": "papaya",
    "PAPITA": "papaya",
    "PAPPAYI": "papaya",
    "BETEL LEAVES": "betelvine",
    "BETELVINE": "betelvine",
    "PAAN": "betelvine",
    "VEELYADELE": "betelvine",
    "DRUMSTICK": "drumstick",
    "MORINGA": "drumstick",
    "NUGGEKAYI": "drumstick",
    "TOMATO": "tomato",
}

# Explicitly Ambiguous Commodities (NEVER auto-mapped)
AMBIGUOUS_COMMODITIES: Set[str] = {
    "CHILLI",
    "CHILLIES",
    "RED CHILLI",
    "GREEN CHILLI",
    "PULSES",
    "MILLETS",
    "BEANS",
    "OILSEEDS",
    "VEGETABLES",
    "FRUITS",
    "SPICES",
    "GRAINS",
    "OTHER",
    "OTHERS",
    "MIXED",
}


# ==============================================================================
# 2. CONTROLLED MARKET ALIAS DICTIONARY (Maps upstream market -> Market.code)
# ==============================================================================

MARKET_ALIASES: Dict[str, str] = {
    # Bengaluru Urban
    "YESHWANTHPUR": "yeshwanthpur-apmc",
    "YESHWANTPUR": "yeshwanthpur-apmc",
    "BANGALORE": "yeshwanthpur-apmc",
    "BENGALURU": "yeshwanthpur-apmc",
    "YESHWANTHPURA": "yeshwanthpur-apmc",
    "YESHWANTHPUR APMC": "yeshwanthpur-apmc",
    "YESHWANTPUR APMC": "yeshwanthpur-apmc",
    "BANGALORE (YESHWANTHPUR)": "yeshwanthpur-apmc",
    "BINNY MILL": "binny-mill-apmc",
    "BINNY MILLS": "binny-mill-apmc",
    "COTTONPET": "binny-mill-apmc",
    "BINNY MILL COTTON MARKET": "binny-mill-apmc",
    "BINNY MILL APMC": "binny-mill-apmc",

    # Kolar & Chikkaballapura
    "KOLAR": "kolar-apmc",
    "KOLAR APMC": "kolar-apmc",
    "SRINIVASPUR": "srinivaspur-apmc",
    "SRINIVASPURA": "srinivaspur-apmc",
    "SRINIVASPUR APMC": "srinivaspur-apmc",
    "SRINIVASPURA APMC": "srinivaspur-apmc",
    "CHINTAMANI": "chintamani-apmc",
    "CHINTHAMANI": "chintamani-apmc",
    "CHINTAMANI APMC": "chintamani-apmc",
    "CHIKKABALLAPUR": "chikkaballapur-apmc",
    "CHIKKABALLAPURA": "chikkaballapur-apmc",
    "CHICKBALLAPUR": "chikkaballapur-apmc",
    "CHIKKABALLAPUR APMC": "chikkaballapur-apmc",
    "CHIKKABALLAPURA APMC": "chikkaballapur-apmc",

    # Tumakuru
    "TUMAKURU": "tumakuru-apmc",
    "TUMKUR": "tumakuru-apmc",
    "TUMAKURU APMC": "tumakuru-apmc",
    "TUMKUR APMC": "tumakuru-apmc",
    "TIPTUR": "tiptur-apmc",
    "THIPTUR": "tiptur-apmc",
    "TIPTUR APMC": "tiptur-apmc",

    # Mandya
    "MANDYA": "mandya-apmc",
    "MANDYA APMC": "mandya-apmc",
    "MADDUR": "maddur-apmc",
    "MADDURU": "maddur-apmc",
    "MADDUR APMC": "maddur-apmc",

    # Mysuru
    "BANDIPALYA": "bandipalya-apmc",
    "MYSORE": "bandipalya-apmc",
    "MYSURU": "bandipalya-apmc",
    "MYSORE (BANDIPALYA)": "bandipalya-apmc",
    "MYSURU (BANDIPALYA)": "bandipalya-apmc",
    "BANDIPALYA APMC": "bandipalya-apmc",
    "MYSORE APMC": "bandipalya-apmc",
    "MYSURU APMC": "bandipalya-apmc",
    "NANJANGUD": "nanjangud-apmc",
    "NANJANAGUDU": "nanjangud-apmc",
    "NANJANGUD APMC": "nanjangud-apmc",

    # Hassan
    "HASSAN": "hassan-apmc",
    "HASSAN APMC": "hassan-apmc",
    "ARSIKERE": "arsikere-apmc",
    "ARASIKERE": "arsikere-apmc",
    "ARSIKERE APMC": "arsikere-apmc",
    "ARASIKERE APMC": "arsikere-apmc",

    # Shivamogga
    "SHIVAMOGGA": "shivamogga-apmc",
    "SHIMOGA": "shivamogga-apmc",
    "SHIVAMOGGA APMC": "shivamogga-apmc",
    "SHIMOGA APMC": "shivamogga-apmc",
    "SAGARA": "sagara-apmc",
    "SAGAR": "sagara-apmc",
    "SAGARA APMC": "sagara-apmc",
    "SAGAR APMC": "sagara-apmc",

    # Davanagere & Chitradurga
    "DAVANAGERE": "davanagere-apmc",
    "DAVANGERE": "davanagere-apmc",
    "DAVANAGERE APMC": "davanagere-apmc",
    "DAVANGERE APMC": "davanagere-apmc",
    "CHITRADURGA": "chitradurga-apmc",
    "CHITRADURG": "chitradurga-apmc",
    "CHITRADURGA APMC": "chitradurga-apmc",
    "CHALLAKERE": "challakere-apmc",
    "CHALLAKERE APMC": "challakere-apmc",

    # Ballari & Vijayanagara
    "BALLARI": "ballari-apmc",
    "BELLARY": "ballari-apmc",
    "BALLARI APMC": "ballari-apmc",
    "BELLARY APMC": "ballari-apmc",
    "HOSAPETE": "hosapete-apmc",
    "HOSPET": "hosapete-apmc",
    "HOSAPETE APMC": "hosapete-apmc",
    "HOSPET APMC": "hosapete-apmc",

    # Koppal & Raichur
    "GANGAVATHI": "gangavathi-apmc",
    "GANGAVATI": "gangavathi-apmc",
    "GANGAVATHI APMC": "gangavathi-apmc",
    "RAICHUR": "raichur-apmc",
    "RAICHUR APMC": "raichur-apmc",
    "SINDHANUR": "sindhanur-apmc",
    "SINDHANUR APMC": "sindhanur-apmc",

    # Kalaburagi, Yadgir, Bidar
    "KALABURAGI": "kalaburagi-apmc",
    "GULBARGA": "kalaburagi-apmc",
    "NEHRU GUNJ": "kalaburagi-apmc",
    "KALABURAGI (NEHRU GUNJ)": "kalaburagi-apmc",
    "KALABURAGI APMC": "kalaburagi-apmc",
    "GULBARGA APMC": "kalaburagi-apmc",
    "YADGIR": "yadgir-apmc",
    "YADGIRI": "yadgir-apmc",
    "YADGIR APMC": "yadgir-apmc",
    "BIDAR": "bidar-apmc",
    "BIDAR APMC": "bidar-apmc",

    # Belagavi & Bagalkote
    "BELAGAVI": "belagavi-apmc",
    "BELGAUM": "belagavi-apmc",
    "BELAGAVI APMC": "belagavi-apmc",
    "BELGAUM APMC": "belagavi-apmc",
    "BAILHONGAL": "bailhongal-apmc",
    "BAILAHONGALA": "bailhongal-apmc",
    "BAILHONGAL APMC": "bailhongal-apmc",
    "BAGALKOTE": "bagalkote-apmc",
    "BAGALKOT": "bagalkote-apmc",
    "BAGALKOTE APMC": "bagalkote-apmc",
    "BAGALKOT APMC": "bagalkote-apmc",
    "JAMKHANDI": "jamkhandi-apmc",
    "JAMKHANDI APMC": "jamkhandi-apmc",

    # Vijayapura, Dharwad, Gadag, Haveri
    "VIJAYAPURA": "vijayapura-apmc",
    "BIJAPUR": "vijayapura-apmc",
    "VIJAYAPURA APMC": "vijayapura-apmc",
    "BIJAPUR APMC": "vijayapura-apmc",
    "AMARGOL": "amargol-apmc",
    "HUBLI": "amargol-apmc",
    "HUBBALLI": "amargol-apmc",
    "HUBLI (AMARAGOL)": "amargol-apmc",
    "HUBBALLI (AMARGOL)": "amargol-apmc",
    "AMARGOL APMC": "amargol-apmc",
    "HUBLI APMC": "amargol-apmc",
    "HUBBALLI APMC": "amargol-apmc",
    "APMC HUBBALLI": "amargol-apmc",
    "GADAG": "gadag-apmc",
    "GADAG APMC": "gadag-apmc",
    "BYADGI": "byadgi-apmc",
    "BYADAGI": "byadgi-apmc",
    "BYADGI APMC": "byadgi-apmc",
    "RANEBENNUR": "ranibennur-apmc",
    "RANIBENNUR": "ranibennur-apmc",
    "RANEBENNUR APMC": "ranibennur-apmc",
    "RANIBENNUR APMC": "ranibennur-apmc",

    # Coastal & Malnad
    "SIRSI": "sirsi-apmc",
    "SIRSI APMC": "sirsi-apmc",
    "UDUPI": "udupi-apmc",
    "UDUPI APMC": "udupi-apmc",
    "BAIKAMPADY": "baikampady-apmc",
    "MANGALORE": "baikampady-apmc",
    "MANGALURU": "baikampady-apmc",
    "BAIKAMPADY (MANGALORE)": "baikampady-apmc",
    "BAIKAMPADY APMC": "baikampady-apmc",
    "MANGALORE APMC": "baikampady-apmc",
    "MANGALURU APMC": "baikampady-apmc",
    "MADIKERI": "madikeri-apmc",
    "MERCARA": "madikeri-apmc",
    "MADIKERI APMC": "madikeri-apmc",

    # Ramanagara & Chamarajanagar
    "CHANNAPATNA": "channapatna-apmc",
    "CHANNAPATANA": "channapatna-apmc",
    "CHANNAPATNA APMC": "channapatna-apmc",
    "RAMANAGARA SILK": "ramanagara-silk-market",
    "RAMANAGARA SILK COCOON": "ramanagara-silk-market",
    "RAMANAGARA": "ramanagara-silk-market",
    "RAMANAGARA APMC": "ramanagara-silk-market",
    "CHAMARAJANAGAR": "chamarajanagar-apmc",
    "CHAMARAJANAGARA": "chamarajanagar-apmc",
    "CHAMARAJANAGAR APMC": "chamarajanagar-apmc",
    "CHAMARAJANAGARA APMC": "chamarajanagar-apmc",
}

# Explicitly Ambiguous or Generic Market Placeholders (NEVER auto-mapped)
AMBIGUOUS_MARKETS: Set[str] = {
    "MARKET",
    "APMC",
    "YARD",
    "SUB YARD",
    "MAIN YARD",
    "CENTRAL MARKET",
    "WHOLESALE MARKET",
    "OTHER",
}


# ==============================================================================
# 3. CONTROLLED DISTRICT NORMALIZATION DICTIONARY
# ==============================================================================

DISTRICT_ALIASES: Dict[str, str] = {
    "BANGALORE": "Bengaluru Urban",
    "BANGALORE URBAN": "Bengaluru Urban",
    "BENGALURU URBAN": "Bengaluru Urban",
    "BANGALORE RURAL": "Bengaluru Rural",
    "BENGALURU RURAL": "Bengaluru Rural",
    "BELGAUM": "Belagavi",
    "BELAGAVI": "Belagavi",
    "BELLARY": "Ballari",
    "BALLARI": "Ballari",
    "BIJAPUR": "Vijayapura",
    "VIJAYAPURA": "Vijayapura",
    "CHIKMAGALUR": "Chikkamagaluru",
    "CHIKKAMAGALUR": "Chikkamagaluru",
    "CHIKKAMAGALURU": "Chikkamagaluru",
    "CHICKBALLAPUR": "Chikkaballapura",
    "CHIKKABALLAPUR": "Chikkaballapura",
    "CHIKKABALLAPURA": "Chikkaballapura",
    "GULBARGA": "Kalaburagi",
    "KALABURAGI": "Kalaburagi",
    "MYSORE": "Mysuru",
    "MYSURU": "Mysuru",
    "SHIMOGA": "Shivamogga",
    "SHIVAMOGGA": "Shivamogga",
    "TUMKUR": "Tumakuru",
    "TUMAKURU": "Tumakuru",
    "NORTH KANARA": "Uttara Kannada",
    "UTTAR KANNAD": "Uttara Kannada",
    "UTTARA KANNADA": "Uttara Kannada",
    "SOUTH KANARA": "Dakshina Kannada",
    "DAKSHIN KANNAD": "Dakshina Kannada",
    "DAKSHINA KANNADA": "Dakshina Kannada",
    "HOSPET": "Vijayanagara",
    "VIJAYANAGAR": "Vijayanagara",
    "VIJAYANAGARA": "Vijayanagara",
    "YADGIRI": "Yadgir",
    "YADGIR": "Yadgir",
    "CHAMARAJNAGAR": "Chamarajanagar",
    "CHAMARAJANAGAR": "Chamarajanagar",
    "DAVANGERE": "Davanagere",
    "DAVANAGERE": "Davanagere",
    "BAGALKOT": "Bagalkote",
    "BAGALKOTE": "Bagalkote",
    "BIDAR": "Bidar",
    "CHITRADURGA": "Chitradurga",
    "DHARWAD": "Dharwad",
    "GADAG": "Gadag",
    "HASSAN": "Hassan",
    "HAVERI": "Haveri",
    "KODAGU": "Kodagu",
    "KOLAR": "Kolar",
    "KOPPAL": "Koppal",
    "MANDYA": "Mandya",
    "RAICHUR": "Raichur",
    "RAMANAGARA": "Ramanagara",
    "BANGALORE SOUTH": "Ramanagara",
    "BENGALURU SOUTH": "Ramanagara",
    "UDUPI": "Udupi",
}


# ==============================================================================
# 4. NORMALIZATION FUNCTIONS
# ==============================================================================

def normalize_key(s: Optional[str]) -> str:
    """Normalizes input string for dictionary lookup (trimmed, uppercase, single-spaced)."""
    if not s:
        return ""
    return " ".join(s.strip().upper().split())


def resolve_commodity(upstream_commodity: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Resolves upstream commodity string to canonical Crop.code.
    Returns (crop_code, rejection_reason).
    If ambiguous or unmapped, returns (None, reason).
    """
    clean = normalize_key(upstream_commodity)
    if not clean:
        return None, "EMPTY_COMMODITY_TITLE"

    if clean in AMBIGUOUS_COMMODITIES:
        return None, f"AMBIGUOUS_COMMODITY: '{upstream_commodity}' is ambiguous and cannot be auto-mapped"

    code = COMMODITY_ALIASES.get(clean)
    if code:
        return code, None

    return None, f"UNMAPPED_COMMODITY: '{upstream_commodity}' not present in controlled commodity dictionary"


def resolve_market(upstream_market: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Resolves upstream market string to canonical Market.code.
    Returns (market_code, rejection_reason).
    If ambiguous or unmapped, returns (None, reason).
    """
    clean = normalize_key(upstream_market)
    if not clean:
        return None, "EMPTY_MARKET_TITLE"

    if clean in AMBIGUOUS_MARKETS:
        return None, f"AMBIGUOUS_MARKET: '{upstream_market}' is too generic or ambiguous"

    code = MARKET_ALIASES.get(clean)
    if code:
        return code, None

    return None, f"UNMAPPED_MARKET: '{upstream_market}' not present in verified Karnataka markets dictionary"


def normalize_district(upstream_district: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Normalizes upstream district name to one of Karnataka's canonical 31 districts.
    Returns (canonical_district, rejection_reason).
    """
    clean = normalize_key(upstream_district)
    if not clean:
        return None, "EMPTY_DISTRICT_TITLE"

    district = DISTRICT_ALIASES.get(clean)
    if district:
        return district, None

    return None, f"UNRESOLVED_DISTRICT: '{upstream_district}' is not recognized as a Karnataka district"


def normalize_variety(upstream_variety: Optional[str]) -> Optional[str]:
    """
    Normalizes upstream variety string.
    In accordance with Phase 6.1 schema rules:
    - Generic placeholders ('Other', 'Others', 'General', 'Common', 'Local', '', None)
      are strictly normalized to None (never defaulted).
    - Genuine cultivars are cleaned and preserved.
    """
    if not upstream_variety:
        return None
    clean = upstream_variety.strip()
    norm = clean.upper()
    generic_tokens = {"OTHER", "OTHERS", "GENERAL", "COMMON", "ALL", "LOCAL", "N/A", "-", "NONE"}
    if norm in generic_tokens or not clean:
        return None
    return clean


def normalize_grade(upstream_grade: Optional[str]) -> Optional[str]:
    """
    Normalizes commercial quality grades.
    Standardizes 'FAQ', 'Medium', 'Large', 'Small', 'Grade-A', 'Grade-B'.
    Returns None if unstated or generic.
    """
    if not upstream_grade:
        return None
    clean = upstream_grade.strip()
    norm = clean.upper()
    if norm in {"FAQ", "F.A.Q.", "FAIR AVERAGE QUALITY"}:
        return "FAQ"
    if norm in {"MEDIUM", "MED"}:
        return "Medium"
    if norm in {"LARGE", "LRG"}:
        return "Large"
    if norm in {"SMALL", "SML"}:
        return "Small"
    if norm in {"GRADE-A", "GRADE A", "A"}:
        return "Grade-A"
    if norm in {"GRADE-B", "GRADE B", "B"}:
        return "Grade-B"
    if norm in {"OTHER", "OTHERS", "-", "N/A", "NONE"} or not clean:
        return None
    return clean


def normalize_unit(upstream_unit: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Validates and normalizes price units.
    AGMARKNET standard unit is ₹/Quintal.
    Returns (normalized_unit, rejection_reason).
    """
    if not upstream_unit:
        return "₹/Quintal", None  # Default statutory AGMARKNET unit

    clean = upstream_unit.strip().upper()
    valid_quintal_tokens = {"₹/QUINTAL", "RS/QUINTAL", "QUINTAL", "RS./QUINTAL", "INR/QUINTAL", "QUINTALS"}
    if clean in valid_quintal_tokens:
        return "₹/Quintal", None

    return None, f"INCOMPATIBLE_UNIT: '{upstream_unit}' is not in ₹/Quintal (conversion formula required)"

