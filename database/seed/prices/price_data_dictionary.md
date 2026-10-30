# KrishiMitra MarketLink — Phase 6.3: Price Data Dictionary & Controlled Aliases

**Component:** Upstream-to-Master Normalization & Controlled Mapping Reference  
**Phase:** Phase 6.3  
**Status:** Validated  

---

## 1. Upstream Commodity Mapping Architecture

Controlled alias mapping resolves AGMARKNET / data.gov.in upstream commodity strings into the canonical 36 `Crop.code` identifiers.

### 1.1 Complete 36 Crop Master Mapping

| Canonical Crop Code | Standard Title | Sample Upstream AGMARKNET Aliases |
| :--- | :--- | :--- |
| `rice` | Rice | `Rice`, `Paddy(Dhan)(Common)`, `Paddy(Dhan)(Basmati)`, `Paddy`, `Dhan`, `Rice(Raw)` |
| `jowar` | Jowar | `Jowar(Sorghum)`, `Jowar`, `Sorghum`, `Jowar (White)`, `Jowar (Yellow)` |
| `ragi` | Ragi | `Ragi (Finger Millet)`, `Ragi`, `Finger Millet` |
| `maize` | Maize | `Maize`, `Makka`, `Corn` |
| `bajra` | Bajra | `Bajra(Pearl Millet/Cumbu)`, `Bajra`, `Pearl Millet`, `Cumbu` |
| `wheat` | Wheat | `Wheat`, `Gehun`, `Wheat(Husked)` |
| `minor_millet` | Minor millet | `Minor Millets`, `Foxtail Millet`, `Navane`, `Little Millet`, `Kodo Millet` |
| `tur` | Tur | `Arhar (Tur/Red Gram)(Whole)`, `Tur (Arhar)(Whole)`, `Tur`, `Arhar`, `Red Gram` |
| `bengal_gram` | Bengal gram | `Bengal Gram(Gram)(Whole)`, `Bengal Gram`, `Gram(Chana)`, `Chana`, `Chickpeas` |
| `horse_gram` | Horse gram | `Horse Gram(Kulthi)`, `Horse Gram`, `Kulthi`, `Hurali` |
| `black_gram` | Black gram | `Black Gram (Urd Beans)(Whole)`, `Black Gram`, `Urad`, `Urd Beans` |
| `green_gram` | Green gram | `Green Gram (Moong)(Whole)`, `Green Gram`, `Moong`, `Mung Bean` |
| `cowpea` | Cowpea | `Cowpea (Lobia/Karamani)`, `Cowpea`, `Lobia`, `Karamani`, `Alasande` |
| `groundnut` | Groundnut | `Groundnut`, `Peanut`, `Groundnut (Split)`, `Groundnut Pods` |
| `sesamum` | Sesamum | `Sesamum(Sesame,Gingelly,Til)`, `Sesamum`, `Sesame`, `Til`, `Ellu` |
| `sunflower` | Sunflower | `Sunflower`, `Suryakanthi` |
| `castor` | Castor | `Castor Seed`, `Castor`, `Haralu` |
| `soyabean` | Soyabean | `Soyabean`, `Soybean`, `Soya` |
| `safflower` | Safflower | `Safflower`, `Kardi`, `Kusube` |
| `cotton` | Cotton | `Cotton`, `Kapas`, `Cotton (Unhusked)`, `Cotton (Lint)`, `Hatti` |
| `sugarcane` | Sugarcane | `Sugarcane`, `Kabbu` |
| `tobacco` | Tobacco | `Tobacco`, `Tambaku` |
| `arecanut` | Arecanut | `Arecanut(Betelnut/Supari)`, `Arecanut`, `Betelnut`, `Supari`, `Adike`, `Chali` |
| `black_pepper` | Black pepper | `Black Pepper`, `Pepper`, `Kali Mirch`, `Karimenasu` |
| `banana` | Banana | `Banana`, `Banana - Green`, `Banana - Ripe`, `Bale` |
| `potato` | Potato | `Potato`, `Aloo`, `Alugadde` |
| `ginger` | Ginger | `Ginger(Green)`, `Ginger`, `Ginger(Dry)`, `Adrak`, `Shunti` |
| `mango` | Mango | `Mango`, `Mango (Raw-Ripe)`, `Aam`, `Mavu` |
| `sapota` | Sapota | `Sapota`, `Chikoo`, `Chiku` |
| `guava` | Guava | `Guava`, `Amrud`, `Seebehannu` |
| `coconut` | Coconut | `Coconut`, `Copra`, `Coconut Seed`, `Thenga`, `Tender Coconut` |
| `lime_citrus` | Lime/Citrus | `Lime`, `Lemon`, `Citrus`, `Nimbe`, `Nimbu` |
| `cashew` | Cashew | `Cashewnuts`, `Cashew`, `Kaju`, `Godambi` |
| `papaya` | Papaya | `Papaya`, `Papita`, `Pappayi` |
| `betelvine` | Betelvine | `Betel Leaves`, `Betelvine`, `Paan`, `Veelyadele` |
| `drumstick` | Drumstick | `Drumstick`, `Moringa`, `Nuggekayi` |

### 1.2 Explicitly Ambiguous Commodities (Forbidden from Auto-Mapping)
The following tokens are systematically flagged and rejected with `AMBIGUOUS_COMMODITY`:
- `CHILLI` / `CHILLIES` / `RED CHILLI` / `GREEN CHILLI`: Ambiguous between green culinary vegetables and dried spice red chillies.
- `PULSES`, `MILLETS`, `BEANS`, `OILSEEDS`, `VEGETABLES`, `FRUITS`, `SPICES`, `GRAINS`: Broad generic groupings lacking single commodity specificity.
- `OTHER`, `OTHERS`, `MIXED`: Unspecified commodities.

---

## 2. Upstream Market Yard Mapping Architecture

Controlled alias mapping resolves AGMARKNET mandi titles into the canonical 43 `Market.code` slugs.

### 2.1 Sample Controlled APMC Market Mappings

| Canonical Market Code | Market Name | Sample Upstream Mandi Titles |
| :--- | :--- | :--- |
| `yeshwanthpur-apmc` | Yeshwanthpur APMC Yard | `Yeshwanthpur`, `Bangalore`, `Bengaluru`, `Bangalore (Yeshwanthpur)` |
| `binny-mill-apmc` | Binny Mill Cotton Market | `Binny Mill`, `Binny Mills`, `Cottonpet` |
| `kolar-apmc` | Kolar APMC Market | `Kolar`, `Kolar APMC`, `Gulpet` |
| `srinivaspur-apmc` | Srinivaspur APMC Market | `Srinivaspur`, `Srinivaspura` |
| `chintamani-apmc` | Chintamani APMC Yard | `Chintamani`, `Chinthamani` |
| `chikkaballapur-apmc` | Chikkaballapura APMC Yard | `Chikkaballapur`, `Chickballapur` |
| `tumakuru-apmc` | Tumakuru APMC Market Yard | `Tumakuru`, `Tumkur` |
| `tiptur-apmc` | Tiptur APMC Copra Yard | `Tiptur`, `Thiptur` |
| `mandya-apmc` | Mandya APMC Market Yard | `Mandya` |
| `maddur-apmc` | Maddur APMC Tender Coconut Yard | `Maddur` |
| `bandipalya-apmc` | Bandipalya APMC Yard (Mysuru) | `Bandipalya`, `Mysore`, `Mysuru`, `Mysore (Bandipalya)` |
| `nanjangud-apmc` | Nanjangud APMC Yard | `Nanjangud` |
| `hassan-apmc` | Hassan APMC Market Yard | `Hassan` |
| `arsikere-apmc` | Arsikere APMC Copra Market | `Arsikere`, `Arasikere` |
| `shivamogga-apmc` | Shivamogga APMC Market Yard | `Shivamogga`, `Shimoga` |
| `sagara-apmc` | Sagara APMC Arecanut Yard | `Sagara`, `Sagar` |
| `davanagere-apmc` | Davanagere APMC Market Yard | `Davanagere`, `Davangere` |
| `chitradurga-apmc` | Chitradurga APMC Market Yard | `Chitradurga` |
| `challakere-apmc` | Challakere APMC Oilseeds Market | `Challakere` |
| `ballari-apmc` | Ballari APMC Market Yard | `Ballari`, `Bellary` |
| `hosapete-apmc` | Hosapete APMC Yard | `Hosapete`, `Hospet` |
| `gangavathi-apmc` | Gangavathi APMC Paddy Yard | `Gangavathi` |
| `raichur-apmc` | Raichur APMC Cotton Yard | `Raichur` |
| `sindhanur-apmc` | Sindhanur APMC Paddy Yard | `Sindhanur` |
| `kalaburagi-apmc` | Kalaburagi APMC Yard (Nehru Gunj) | `Kalaburagi`, `Gulbarga`, `Nehru Gunj` |
| `yadgir-apmc` | Yadgir APMC Market Yard | `Yadgir` |
| `bidar-apmc` | Bidar APMC Market Yard | `Bidar` |
| `belagavi-apmc` | Belagavi APMC Market Yard | `Belagavi`, `Belgaum` |
| `bailhongal-apmc` | Bailhongal APMC Cotton Market | `Bailhongal` |
| `bagalkote-apmc` | Bagalkote APMC Market Yard | `Bagalkote`, `Bagalkot` |
| `jamkhandi-apmc` | Jamkhandi APMC Market Yard | `Jamkhandi` |
| `vijayapura-apmc` | Vijayapura APMC Market Yard | `Vijayapura`, `Bijapur` |
| `amargol-apmc` | Amargol APMC Market Yard (Hubballi) | `Amargol`, `Hubli`, `Hubballi`, `Hubli (Amaragol)` |
| `gadag-apmc` | Gadag APMC Market Yard | `Gadag` |
| `byadgi-apmc` | Byadgi APMC Chilli Yard | `Byadgi`, `Byadagi` |
| `ranibennur-apmc` | Ranebennur APMC Seed Market | `Ranebennur`, `Ranibennur` |
| `sirsi-apmc` | Sirsi APMC Arecanut Yard | `Sirsi` |
| `udupi-apmc` | Udupi APMC Market Yard | `Udupi` |
| `baikampady-apmc` | Baikampady APMC Yard (Mangaluru) | `Baikampady`, `Mangalore`, `Mangaluru` |
| `channapatna-apmc` | Channapatna APMC Market Yard | `Channapatna` |
| `ramanagara-silk-market` | Ramanagara Govt Silk Cocoon Market | `Ramanagara Silk`, `Ramanagara Silk Cocoon` |
| `madikeri-apmc` | Madikeri APMC Spices Yard | `Madikeri`, `Mercara` |
| `chamarajanagar-apmc` | Chamarajanagar APMC Market Yard | `Chamarajanagar` |

### 2.2 Ambiguous Market Placeholders (Forbidden from Auto-Mapping)
- `MARKET`, `APMC`, `YARD`, `SUB YARD`, `MAIN YARD`, `CENTRAL MARKET`, `OTHER` $\to$ rejected with `AMBIGUOUS_MARKET`.
- Any mandi located outside the 43 verified Karnataka markets $\to$ rejected with `UNMAPPED_MARKET`.

---

## 3. Normalization Rules

### 3.1 District Normalization
Standardizes Anglicized and historical district names into Karnataka's canonical 31 districts:
- `Bangalore` / `Bangalore Urban` $\to$ `Bengaluru Urban`
- `Bangalore Rural` $\to$ `Bengaluru Rural`
- `Belgaum` $\to$ `Belagavi`
- `Bellary` $\to$ `Ballari`
- `Bijapur` $\to$ `Vijayapura`
- `Chikmagalur` $\to$ `Chikkamagaluru`
- `Chickballapur` $\to$ `Chikkaballapura`
- `Gulbarga` $\to$ `Kalaburagi`
- `Mysore` $\to$ `Mysuru`
- `Shimoga` $\to$ `Shivamogga`
- `Tumkur` $\to$ `Tumakuru`
- `North Kanara` / `Uttar Kannad` $\to$ `Uttara Kannada`
- `South Kanara` / `Dakshin Kannad` $\to$ `Dakshina Kannada`
- `Hospet` $\to$ `Vijayanagara`

### 3.2 Cultivar / Variety Nullability
- Generic or unstated variety values (`'Other'`, `'Others'`, `'General'`, `'Common'`, `'Local'`, `''`, `None`, `'N/A'`, `'-'`) are normalized to `None`.
- Authentic cultivar names (e.g. `'Hybrid'`, `'Cavendish'`, `'Sugar Baby'`) are preserved verbatim.

### 3.3 Commercial Grades
Standardized into:
- `'FAQ'` (Fair Average Quality)
- `'Medium'`
- `'Large'`
- `'Small'`
- `'Grade-A'`, `'Grade-B'`
- Unstated or generic strings normalized to `None`.

### 3.4 Price Units
- Standard price unit: `₹/Quintal`.
- All observations must report in `₹/Quintal`. Incompatible units (`₹/Kg`, `₹/Box`, `₹/Bale`) without approved statutory conversion formulas are rejected with `INCOMPATIBLE_UNIT`.

