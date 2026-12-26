# TailRisk Transit — Complete Base Formulas & All 182 Source–Destination Permutations

**Generated:** 26 Dec 2026, 04:40 PM IST  
**Hubs:** 14 Bengaluru `TransitNode` locations | **Ordered Pairs:** 182 (`14 × 13` permutations)  
**Database Segments:** 166 directional `CorridorSegment` records

---

## 1. How Base Distance, Cost & Time Are Calculated

### 1.1 Base Distances & Times (`seed_bengaluru_data.py`)
- **Namma Metro (Purple, Yellow→Green, Pink Line Elevated):** Verified rail corridor lengths (`2.4–14.5 km`), base times `6.0–27.0 min`, tight dwell/headway `base_std_min = 1.0–2.5 min`, `weather_sensitivity = 0.03–0.04`.
- **Auto-Rickshaw Feeders:** Road distances (`2.5–9.5 km`), off-peak urban speeds `~17–21 km/h`, `base_std_min = 3.5–9.5 min`, `weather_sensitivity = 0.85–1.00`.
- **Direct Cabs:** Road distances (`9.8–56.5 km`, including T2 loop `+1.5 km / +4 min`), off-peak speeds `~18–42 km/h`, `base_std_min = 11.0–28.5 min`, `weather_sensitivity = 1.10–1.35`.
- **BMTC Buses (City + Vayu Vajra KIA):** Sept 2026 Form 3 airport distances (`26.5–66.5 km`, `48–120 min`) and city routes (`9.3–23.5 km`, `30–68 min`), `weather_sensitivity = 0.65–1.00`.
- **Walk / BLR Inter-Terminal Shuttle:** `HSR ↔ Silk Board` (`2.2 km`, `25 min`, `₹0`) and `T1 ↔ T2` (`0.7 km`, `12 min`, `₹0`).

### 1.2 Base Prices (`₹`) & Regulatory Tariffs
- **Namma Metro (Unified BMRCL Slab, eff. 9 Feb 2025 — Non-Additive):** Consecutive `metro` legs sum their distance and map **once** to the slab table (capped at `₹90`):
  - `0–2 km: ₹10` | `2–4 km: ₹20` | `4–6 km: ₹30` | `6–8 km: ₹40` | `8–10 km: ₹50` | `10–15 km: ₹60` | `15–20 km: ₹70` | `20–25 km: ₹80` | `>25 km: ₹90`.
- **Auto-Rickshaw (Bengaluru Urban RTA, eff. 1 Aug 2025):** `₹36 + max(0, distance_km - 2.0) × ₹18`.
- **Cab (Karnataka Uniform Sedan Tariff + 5% GST + 2026 NHAI Tolls):** `round((115 + (km - 4) × 28) × 1.05) + Tolls` (`₹120` Sadahalli NH-44 Airport Toll; `₹65` E-City Elevated Flyover Toll).
- **BMTC Vayu Vajra (Nov 4 / Dec 4, 2026 Revision):** `₹200` (Hebbal) up to `₹425` (Electronic City). City BMTC buses: `₹35–₹70`.
- **Walk / Airport Shuttle:** `₹0`.

---

## 2. How External Factors Alter Base Data (`simulator.py`)

### 2.1 Time-of-Day, Day-of-Week & Tidal Rush-Hour Multipliers
1. **Observation Lookup Hierarchy (`_get_base_stats_with_fallback`):**
   - Tier 1: Exact `(segment, day_of_week, time_bucket ± 2)` from the `27,888` seeded `TravelObservation` rows (7 days × 24 hourly buckets).
   - Tier 2: Weekday (`Mon–Fri`) or Weekend (`Sat–Sun`) group + `time_bucket ± 4`.
   - Tier 3: `base_duration_min × _infer_directional_rush_multiplier`.
2. **Asymmetric Tidal Rush Hours (Road Modes `cab`, `auto`, `bus`):**
   - **Morning (`08:00–11:59`):** Inbound toward tech hubs (`whitefield`, `marathahalli`, `electronic_city`, `silk_board`) = **`1.35x`** | Outbound = **`1.10x`** | Other city roads = **`1.24x`**.
   - **Evening (`17:00–20:59`):** Outbound from tech hubs = **`1.38x`** | Inbound = **`1.12x`** | Other city roads = **`1.26x`**.
   - **Weekend (`Sat–Sun`, `11:00–14:59` & `17:00–21:59`):** **`1.12x`** (otherwise `1.0x`).

### 2.2 Weather Factor (Open-Meteo Live/Forecast or Custom Override)
- Formula: `weather_mult = 1.0 + (weather_factor × segment.weather_sensitivity)`.
- Scenarios: `clear` = **`0.0`**, `light_drizzle` = **`0.22`**, `heavy_downpour` = **`0.65`**.
- Example: On a `1.35`-sensitivity ORR cab segment in `heavy_downpour`, `weather_mult = 1.0 + (0.65 × 1.35) = 1.88x`. On a `0.04`-sensitivity Metro segment, `weather_mult = 1.0 + (0.65 × 0.04) = 1.026x`.
- `weather_delay_min = max(0, P50_with_weather − P50_clear_baseline)`.

### 2.3 Price Hikes, Night Charges & Cab Surge Ranges (`_calculate_route_fares`)
- **Auto Night Charge (`22:00–05:00 IST`):** **`1.5x`** applied dynamically to auto leg fares.
- **Cab Night Surcharge (`00:00–06:00 IST`):** **`1.10x`** applied dynamically to cab leg fares.
- **Cab Peak / Rain Surge Range (`fare_range_display`):** Shown during peak hours (`08:00–11:59`, `17:00–21:59`) or rain:
  - Clear Peak: **`1.0x – 1.25x`**
  - Light Drizzle: **`1.0x – 1.40x`**
  - Heavy Downpour: **`1.0x – 1.60x`**
- **Metro & BMTC Bus:** Fixed official fares (no surge).

### 2.4 Disruption Feed (`DisruptionAlert`) Impact
- Raw alerts parsed via Gemini AI (if `GEMINI_API_KEY` set) or deterministic keyword rules, with `severity_multiplier` strictly clamped to **`[0.8, 3.0]`**.
- If an active alert matches **both** a segment's origin/destination `zone_tag` **and** `mode`, its multiplier multiplies `alert_mult` (capped at `3.0x`).
- Combined effect: `total_mult = weather_mult × alert_mult`, `mean_eff = base_mean × total_mult`, and **`std_eff = base_std × (total_mult ** 1.35)`** (widening tail variance nonlinearly).
- **Active Seeded Alerts Included in the Matrix Below:**
  - **ORR Blue Line Phase 2A Trial Runs & Station-Finishing Works** (`1.18x` on `cab, auto, bus` in `marathahalli, bellandur, silk_board`).

  - **Ballari Road (UAS–Mekhri) Elevated Corridor & Blue Line Phase 2B Works** (`1.2x` on `cab, auto, bus` in `hebbal`).

  - **Namma Metro Purple, Yellow & Pink Lines Running Normal Schedule** (`0.95x` on `metro` in `whitefield, indiranagar, mg_road, majestic, silk_board, electronic_city, jayadeva_hospital, kalena_agrahara`).

### 2.5 Correlated Monte Carlo Sampling & Synthetic Transfer Waits
- **Gaussian Copula (`ρ = 0.60`):** Adjacent road legs share a latent congestion factor `Z_corridor ~ N(0,1)` so multi-hop delays are positively correlated.
- **Distributions:** `cab/auto/bus` use right-skewed **Log-Normal**; `metro/walk` use tight **Gamma**.
- **Synthetic Transfer Waits (mode switch):** To `metro`: `Uniform(3,7) + 8% Exp(4) min`; to `bus`: `Uniform(3,9) + 10% Exp(5) min`; to `auto/cab`: `Uniform(2,5) min`.

### 2.6 Operating Hours & Routing Guardrails
- **Namma Metro Operating Hours:** `05:00–23:00` Mon–Sat; `07:00–23:00` Sun (excluded outside hours).
- **No consecutive road-hail switches:** Blocks `cab→cab`, `auto→auto`, `cab→auto`, `auto→cab`.
- **No airport layovers for city trips** & **no `cab→walk` T1↔T2 detours**.

---

## 3. All 182 Ordered Source → Destination Permutations (Live Engine Output)

> Baseline snapshot: **Tuesday 12:00 PM IST (Weekday Midday), Clear Skies, Active Dec 2026 Alerts Applied** (`1,000` Monte Carlo iterations per pair for matrix generation; live API uses `5,000`).  
> Columns show **Typical Time (`P50`)**, **Heavy Traffic (`P95`)**, **Transfer Wait**, **Distance (`km`)**, and **Fare (`₹`)**.


### From: Electronic City Phase 1 (`electronic-city`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| HSR Layout (27th Main) | **Namma Metro → Auto** | **Cab → BMTC Bus** (43.5 km, ~132/196m (+6m wait), ₹823) <br> ★ **Namma Metro → Auto** (10.3 km, ~33/42m (+4m wait), ₹85) |
| Hebbal Flyover | **Namma Metro → Auto** | **Cab → BMTC Bus** (32.8 km, ~108/165m (+6m wait), ₹800) <br> ★ **Namma Metro → Auto** (29.6 km, ~80/100m (+4m wait), ₹247) <br> **BMTC Bus → Auto** (32.8 km, ~103/146m (+4m wait), ₹237) |
| Indiranagar Metro | **Direct Namma Metro** | **Cab → BMTC Bus** (40.8 km, ~115/178m (+6m wait), ₹813) <br> ★ **Direct Namma Metro** (27.8 km, ~60/64m, ₹90) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | **Cab → BMTC Bus → Auto** (38.5 km, ~123/179m (+10m wait), ₹886) <br> ★ **Direct Namma Metro** (10.2 km, ~24/27m, ₹60) <br> **BMTC Bus → Auto** (38.5 km, ~123/177m (+4m wait), ₹191) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | **Direct Cab** (12.0 km, ~35/56m, ₹356) <br> ★ **Direct Namma Metro** (17.7 km, ~37/40m, ₹70) |
| Kempegowda Airport T1 | **Direct BMTC Bus** | **Direct Cab** (55.0 km, ~109/161m, ₹1740) <br> ★ **Direct BMTC Bus** (64.5 km, ~107/149m, ₹425) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (56.5 km, ~101/157m, ₹1784) <br> **Direct BMTC Bus** (66.5 km, ~114/155m, ₹425) |
| Koramangala (Sony World) | **Namma Metro → Auto** | **Cab → BMTC Bus** (34.0 km, ~105/157m (+6m wait), ₹805) <br> ★ **Namma Metro → Auto** (12.0 km, ~39/50m (+4m wait), ₹116) <br> **Direct BMTC Bus** (34.0 km, ~105/151m, ₹110) |
| MG Road Metro | **Direct Namma Metro** | **Direct Cab** (18.5 km, ~48/81m, ₹612) <br> ★ **Direct Namma Metro** (24.1 km, ~53/57m, ₹80) <br> **BMTC Bus → Auto** (40.5 km, ~130/178m (+3m wait), ₹227) |
| Majestic Interchange | **Direct Namma Metro** | **Direct Cab** (23.5 km, ~60/99m, ₹765) <br> ★ **Direct Namma Metro** (20.3 km, ~45/48m, ₹80) <br> **Direct BMTC Bus** (23.5 km, ~65/100m, ₹70) |
| Marathahalli (ORR) | **Namma Metro → Auto** | **Cab → BMTC Bus → Auto** (48.6 km, ~150/217m (+10m wait), ₹953) <br> ★ **Namma Metro → Auto** (35.6 km, ~94/112m (+4m wait), ₹230) <br> **Auto → BMTC Bus → Auto** (34.7 km, ~153/216m (+10m wait), ₹343) |
| Silk Board Junction | **Direct Namma Metro** | **Direct Auto** (9.5 km, ~45/68m, ₹171) <br> ★ **Direct Namma Metro** (7.8 km, ~18/21m, ₹40) |
| Whitefield (ITPL) | **Direct Cab** | ★ **Direct Cab** (26.0 km, ~63/108m, ₹768) <br> **Direct Namma Metro** (42.3 km, ~85/91m, ₹90) <br> **Auto → BMTC Bus** (28.5 km, ~123/176m (+6m wait), ₹231) |

### From: HSR Layout (27th Main) (`hsr-layout`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Auto → Namma Metro** | **Auto → BMTC Bus → Cab** (40.0 km, ~148/211m (+10m wait), ₹860) <br> ★ **Auto → Namma Metro** (10.3 km, ~36/44m (+5m wait), ₹85) <br> **Auto → BMTC Bus** (40.0 km, ~160/210m (+6m wait), ₹165) |
| Hebbal Flyover | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (25.8 km, ~118/165m (+10m wait), ₹262) <br> ★ **Auto → Namma Metro → Auto** (24.3 km, ~80/102m (+9m wait), ₹272) |
| Indiranagar Metro | **Direct Auto** | ★ **Direct Auto** (8.2 km, ~20/37m, ₹148) |
| Jayadeva Hospital Interchange | **Auto → Namma Metro** | **Auto → BMTC Bus → Auto** (31.5 km, ~141/192m (+10m wait), ₹216) <br> ★ **Auto → Namma Metro** (4.9 km, ~23/32m (+5m wait), ₹65) |
| Kalena Agrahara (Pink Line) | **Auto → Namma Metro** | **Auto → BMTC Bus → Cab** (31.0 km, ~132/181m (+10m wait), ₹524) <br> ★ **Auto → Namma Metro** (12.4 km, ~36/46m (+5m wait), ₹95) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (43.0 km, ~82/130m, ₹1387) <br> **Direct BMTC Bus** (48.0 km, ~119/152m, ₹315) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (44.5 km, ~64/112m, ₹1431) <br> **Direct BMTC Bus** (50.0 km, ~127/161m, ₹315) |
| Koramangala (Sony World) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus** (27.0 km, ~121/169m (+6m wait), ₹135) <br> ★ **Auto → Namma Metro → Auto** (9.4 km, ~42/57m (+9m wait), ₹146) |
| MG Road Metro | **Direct Cab** | ★ **Direct Cab** (10.2 km, ~31/55m, ₹303) <br> **Auto → Namma Metro** (18.8 km, ~52/63m (+5m wait), ₹115) <br> **Direct BMTC Bus** (37.0 km, ~114/161m, ₹110) |
| Majestic Interchange | **Auto → Namma Metro** | **Auto → BMTC Bus** (16.5 km, ~84/122m (+6m wait), ₹95) <br> ★ **Auto → Namma Metro** (15.0 km, ~44/54m (+5m wait), ₹105) |
| Marathahalli (ORR) | **Auto → Namma Metro → Auto** | ★ **Auto → Namma Metro → Auto** (28.9 km, ~81/109m (+9m wait), ₹320) <br> **BMTC Bus → Auto** (23.7 km, ~91/130m (+4m wait), ₹167) |
| Silk Board Junction | **Direct Auto** | ★ **Direct Auto** (2.5 km, ~12/21m, ₹45) |
| Whitefield (ITPL) | **Auto → Namma Metro** | **Direct Cab** (17.5 km, ~46/84m, ₹518) <br> ★ **Auto → Namma Metro** (22.7 km, ~51/67m (+5m wait), ₹208) <br> **Direct BMTC Bus** (17.5 km, ~61/91m, ₹55) |

### From: Hebbal Flyover (`hebbal`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Auto → Namma Metro** | **Auto → BMTC Bus** (32.8 km, ~118/162m (+6m wait), ₹237) <br> ★ **Auto → Namma Metro** (29.6 km, ~81/101m (+5m wait), ₹247) |
| HSR Layout (27th Main) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (25.8 km, ~104/147m (+10m wait), ₹262) <br> ★ **Auto → Namma Metro → Auto** (24.3 km, ~78/102m (+9m wait), ₹272) |
| Indiranagar Metro | **Auto → Namma Metro** | **Auto → BMTC Bus → Auto** (25.6 km, ~98/139m (+10m wait), ₹311) <br> ★ **Auto → Namma Metro** (11.7 km, ~44/64m (+5m wait), ₹164) |
| Jayadeva Hospital Interchange | **Auto → Namma Metro** | **Auto → BMTC Bus → Auto** (24.3 km, ~95/134m (+10m wait), ₹288) <br> ★ **Auto → Namma Metro** (24.2 km, ~69/88m (+5m wait), ₹227) |
| Kalena Agrahara (Pink Line) | **Auto → Namma Metro** | **Auto → BMTC Bus → Cab** (44.8 km, ~158/212m (+10m wait), ₹593) <br> ★ **Auto → Namma Metro** (31.7 km, ~82/100m (+5m wait), ₹247) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (24.5 km, ~58/85m, ₹843) <br> **Direct BMTC Bus** (26.5 km, ~66/85m, ₹200) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (26.0 km, ~47/77m, ₹888) <br> **Direct BMTC Bus** (28.5 km, ~69/89m, ₹200) |
| Koramangala (Sony World) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus** (19.8 km, ~76/112m (+6m wait), ₹207) <br> ★ **Auto → Namma Metro → Auto** (17.5 km, ~69/96m (+9m wait), ₹268) |
| MG Road Metro | **Direct Auto** | ★ **Direct Auto** (8.0 km, ~32/53m, ₹144) |
| Majestic Interchange | **Direct Auto** | ★ **Direct Auto** (9.3 km, ~33/52m, ₹167) <br> **Direct BMTC Bus** (9.3 km, ~39/59m, ₹35) |
| Marathahalli (ORR) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (33.7 km, ~129/177m (+10m wait), ₹311) <br> ★ **Auto → Namma Metro → Auto** (19.5 km, ~78/108m (+9m wait), ₹304) |
| Silk Board Junction | **Auto → Namma Metro** | **Auto → BMTC Bus** (23.3 km, ~88/131m (+6m wait), ₹217) <br> ★ **Auto → Namma Metro** (21.8 km, ~64/83m (+5m wait), ₹227) |
| Whitefield (ITPL) | **Auto → Namma Metro** | **Auto → BMTC Bus** (27.5 km, ~100/139m (+6m wait), ₹199) <br> ★ **Auto → Namma Metro** (26.2 km, ~69/90m (+5m wait), ₹214) |

### From: Indiranagar Metro (`indiranagar`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (39.8 km, ~132/192m (+10m wait), ₹909) <br> ★ **Direct Namma Metro** (27.8 km, ~58/62m, ₹90) <br> **Auto → BMTC Bus** (39.8 km, ~149/201m (+6m wait), ₹214) |
| HSR Layout (27th Main) | **Direct Auto** | ★ **Direct Auto** (8.2 km, ~26/42m, ₹148) |
| Hebbal Flyover | **Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (25.6 km, ~109/144m (+10m wait), ₹311) <br> ★ **Namma Metro → Auto** (11.7 km, ~47/67m (+4m wait), ₹164) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (22.4 km, ~45/48m, ₹80) <br> **Auto → Namma Metro** (10.9 km, ~40/63m (+5m wait), ₹173) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (30.8 km, ~120/169m (+10m wait), ₹573) <br> ★ **Direct Namma Metro** (29.9 km, ~58/62m, ₹90) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (35.0 km, ~68/106m, ₹1032) <br> **Direct BMTC Bus** (40.0 km, ~97/124m, ₹325) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (36.5 km, ~64/105m, ₹1076) <br> **Direct BMTC Bus** (42.0 km, ~111/138m, ₹325) |
| Koramangala (Sony World) | **Direct Auto** | ★ **Direct Auto** (5.8 km, ~21/32m, ₹104) |
| MG Road Metro | **Direct Namma Metro** | **Cab → BMTC Bus** (34.3 km, ~104/150m (+6m wait), ₹493) <br> ★ **Direct Namma Metro** (3.7 km, ~7/8m, ₹20) <br> **Direct BMTC Bus** (34.3 km, ~105/151m, ₹100) |
| Majestic Interchange | **Direct Namma Metro** | **Auto → BMTC Bus** (16.3 km, ~71/98m (+6m wait), ₹144) <br> ★ **Direct Namma Metro** (7.5 km, ~15/17m, ₹40) |
| Marathahalli (ORR) | **Direct Auto** | ★ **Direct Auto** (7.8 km, ~30/49m, ₹140) |
| Silk Board Junction | **Direct Auto** | ★ **Direct Auto** (8.5 km, ~30/50m, ₹153) <br> **Direct Namma Metro** (20.0 km, ~39/43m, ₹70) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Direct Cab** (14.8 km, ~42/75m, ₹438) <br> ★ **Direct Namma Metro** (14.5 km, ~25/28m, ₹60) <br> **Direct BMTC Bus** (14.8 km, ~52/76m, ₹45) |

### From: Jayadeva Hospital Interchange (`jayadeva-hospital`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (38.5 km, ~127/180m (+10m wait), ₹886) <br> ★ **Direct Namma Metro** (10.2 km, ~24/27m, ₹60) <br> **Auto → BMTC Bus** (38.5 km, ~143/190m (+6m wait), ₹191) |
| HSR Layout (27th Main) | **Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (31.5 km, ~127/181m (+10m wait), ₹216) <br> ★ **Namma Metro → Auto** (4.9 km, ~22/30m (+3m wait), ₹65) |
| Hebbal Flyover | **Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (24.3 km, ~101/141m (+10m wait), ₹288) <br> ★ **Namma Metro → Auto** (24.2 km, ~67/86m (+3m wait), ₹227) |
| Indiranagar Metro | **Direct Namma Metro** | **Auto → BMTC Bus → Auto** (37.5 km, ~153/215m (+10m wait), ₹324) <br> ★ **Direct Namma Metro** (22.4 km, ~48/52m, ₹80) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (29.5 km, ~115/159m (+10m wait), ₹550) <br> ★ **Direct Namma Metro** (7.5 km, ~13/15m, ₹40) |
| Kempegowda Airport T1 | **Namma Metro → Cab** | **Auto → BMTC Bus** (48.0 km, ~121/160m (+6m wait), ₹426) <br> ★ **Namma Metro → Cab** (44.4 km, ~114/168m (+4m wait), ₹1378) |
| Kempegowda Airport T2 | **Auto → BMTC Bus** | **Auto → BMTC Bus → Cab** (50.5 km, ~132/187m (+10m wait), ₹1288) <br> ★ **Auto → BMTC Bus** (50.0 km, ~136/177m (+6m wait), ₹426) |
| Koramangala (Sony World) | **Direct Auto** | ★ **Direct Auto** (4.5 km, ~15/26m, ₹81) |
| MG Road Metro | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (38.8 km, ~161/232m (+10m wait), ₹462) <br> ★ **Direct Namma Metro** (18.7 km, ~41/44m, ₹70) <br> **Auto → BMTC Bus** (57.5 km, ~198/264m (+6m wait), ₹241) |
| Majestic Interchange | **Direct Namma Metro** | **Auto → BMTC Bus** (15.0 km, ~66/90m (+6m wait), ₹121) <br> ★ **Direct Namma Metro** (14.9 km, ~32/35m, ₹60) |
| Marathahalli (ORR) | **Namma Metro → Auto** | ★ **Namma Metro → Auto** (30.2 km, ~82/102m (+4m wait), ₹220) <br> **Auto → BMTC Bus → Auto** (44.2 km, ~176/235m (+10m wait), ₹298) |
| Silk Board Junction | **Direct Namma Metro** | **Auto → BMTC Bus** (29.0 km, ~112/162m (+6m wait), ₹171) <br> ★ **Direct Namma Metro** (2.4 km, ~6/7m, ₹20) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (38.0 km, ~140/203m (+10m wait), ₹800) <br> ★ **Direct Namma Metro** (36.9 km, ~73/77m, ₹90) <br> **Auto → BMTC Bus** (38.0 km, ~146/194m (+6m wait), ₹186) |

### From: Kalena Agrahara (Pink Line) (`kalena-agrahara`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Cab** (12.0 km, ~34/58m, ₹356) <br> ★ **Direct Namma Metro** (17.7 km, ~37/41m, ₹70) |
| HSR Layout (27th Main) | **Namma Metro → Auto** | **Cab → BMTC Bus → Auto** (31.0 km, ~113/163m (+10m wait), ₹524) <br> ★ **Namma Metro → Auto** (12.4 km, ~34/44m (+4m wait), ₹95) |
| Hebbal Flyover | **Namma Metro → Auto** | **Cab → BMTC Bus** (23.8 km, ~92/132m (+6m wait), ₹464) <br> ★ **Namma Metro → Auto** (31.7 km, ~81/103m (+4m wait), ₹247) |
| Indiranagar Metro | **Direct Namma Metro** | **Cab → BMTC Bus → Auto** (30.8 km, ~107/150m (+10m wait), ₹573) <br> ★ **Direct Namma Metro** (29.9 km, ~61/65m, ₹90) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | **Cab → BMTC Bus → Auto** (29.5 km, ~106/150m (+10m wait), ₹550) <br> ★ **Direct Namma Metro** (7.5 km, ~13/15m, ₹40) |
| Kempegowda Airport T1 | **Cab → BMTC Bus** | ★ **Cab → BMTC Bus** (47.5 km, ~106/147m (+6m wait), ₹734) <br> **Namma Metro → Cab** (51.9 km, ~129/185m (+3m wait), ₹1408) |
| Kempegowda Airport T2 | **Cab → BMTC Bus** | ★ **Cab → BMTC Bus** (49.5 km, ~121/161m (+6m wait), ₹734) <br> **Namma Metro → Cab** (53.4 km, ~130/186m (+4m wait), ₹1452) |
| Koramangala (Sony World) | **Namma Metro → Auto** | **Cab → BMTC Bus** (25.0 km, ~88/129m (+6m wait), ₹469) <br> ★ **Namma Metro → Auto** (12.0 km, ~32/42m (+4m wait), ₹121) |
| MG Road Metro | **Direct Namma Metro** | **Cab → BMTC Bus → Auto** (31.8 km, ~126/174m (+10m wait), ₹608) <br> ★ **Direct Namma Metro** (26.2 km, ~54/58m, ₹90) |
| Majestic Interchange | **Direct Namma Metro** | **Direct Cab** (14.5 km, ~43/70m, ₹429) <br> ★ **Direct Namma Metro** (22.4 km, ~46/49m, ₹80) |
| Marathahalli (ORR) | **Namma Metro → Auto → Namma Metro → Auto** | **Cab → BMTC Bus → Auto** (43.7 km, ~160/219m (+10m wait), ₹606) <br> ★ **Namma Metro → Auto → Namma Metro → Auto** (39.1 km, ~116/150m (+12m wait), ₹375) |
| Silk Board Junction | **Direct Namma Metro** | **Cab → BMTC Bus** (28.5 km, ~97/139m (+6m wait), ₹479) <br> ★ **Direct Namma Metro** (9.9 km, ~19/22m, ₹50) |
| Whitefield (ITPL) | **Namma Metro → Auto → Namma Metro** | **Cab → BMTC Bus** (37.5 km, ~128/178m (+6m wait), ₹494) <br> ★ **Namma Metro → Auto → Namma Metro** (32.9 km, ~86/110m (+9m wait), ₹263) |

### From: Kempegowda Airport T1 (`airport-t1`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Cab** | ★ **Direct Cab** (55.0 km, ~107/162m, ₹1740) <br> **Direct BMTC Bus** (64.5 km, ~135/178m, ₹425) |
| HSR Layout (27th Main) | **Direct Cab** | ★ **Direct Cab** (43.0 km, ~78/127m, ₹1387) <br> **Direct BMTC Bus** (48.0 km, ~120/152m, ₹315) |
| Hebbal Flyover | **Direct Cab** | ★ **Direct Cab** (24.5 km, ~50/78m, ₹843) <br> **Direct BMTC Bus** (26.5 km, ~64/82m, ₹200) |
| Indiranagar Metro | **Direct Cab** | ★ **Direct Cab** (35.0 km, ~44/87m, ₹1032) <br> **Direct BMTC Bus** (40.0 km, ~98/125m, ₹325) |
| Jayadeva Hospital Interchange | **Cab → Namma Metro** | **BMTC Bus → Auto** (48.0 km, ~126/168m (+4m wait), ₹426) <br> ★ **Cab → Namma Metro** (44.4 km, ~101/159m (+5m wait), ₹1378) |
| Kalena Agrahara (Pink Line) | **BMTC Bus → Cab** | ★ **BMTC Bus → Cab** (47.5 km, ~116/155m (+4m wait), ₹734) <br> **Cab → Namma Metro** (51.9 km, ~113/170m (+5m wait), ₹1408) |
| Kempegowda Airport T2 | **Direct Walk** | **Cab → BMTC Bus** (53.0 km, ~125/162m (+6m wait), ₹1043) <br> ★ **Direct Walk** (0.7 km, ~12/17m, ₹0) |
| Koramangala (Sony World) | **Direct Cab** | ★ **Direct Cab** (40.0 km, ~89/133m, ₹1299) <br> **Direct BMTC Bus** (45.0 km, ~102/132m, ₹315) |
| MG Road Metro | **Direct Cab** | ★ **Direct Cab** (34.5 km, ~63/99m, ₹1137) <br> **Direct BMTC Bus** (36.5 km, ~89/114m, ₹305) |
| Majestic Interchange | **Direct BMTC Bus** | **Direct Cab** (34.0 km, ~70/106m, ₹1123) <br> ★ **Direct BMTC Bus** (33.0 km, ~69/89m, ₹305) |
| Marathahalli (ORR) | **Direct Cab** | ★ **Direct Cab** (38.0 km, ~87/136m, ₹1120) <br> **Direct BMTC Bus** (44.5 km, ~108/144m, ₹325) |
| Silk Board Junction | **Direct Cab** | ★ **Direct Cab** (42.0 km, ~92/145m, ₹1358) <br> **Direct BMTC Bus** (54.5 km, ~120/162m, ₹380) |
| Whitefield (ITPL) | **Direct Cab** | ★ **Direct Cab** (37.0 km, ~67/108m, ₹1091) <br> **Direct BMTC Bus** (40.5 km, ~103/130m, ₹320) |

### From: Kempegowda Airport T2 (`airport-t2`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Cab** | ★ **Direct Cab** (56.5 km, ~90/149m, ₹1784) <br> **Direct BMTC Bus** (66.5 km, ~118/159m, ₹425) |
| HSR Layout (27th Main) | **Direct Cab** | ★ **Direct Cab** (44.5 km, ~98/148m, ₹1431) <br> **Direct BMTC Bus** (50.0 km, ~109/141m, ₹315) |
| Hebbal Flyover | **Direct Cab** | ★ **Direct Cab** (26.0 km, ~50/76m, ₹888) <br> **Direct BMTC Bus** (28.5 km, ~63/83m, ₹200) |
| Indiranagar Metro | **Direct Cab** | ★ **Direct Cab** (36.5 km, ~76/113m, ₹1076) <br> **Direct BMTC Bus** (42.0 km, ~106/135m, ₹325) |
| Jayadeva Hospital Interchange | **Cab → Namma Metro** | **BMTC Bus → Auto** (50.0 km, ~124/163m (+4m wait), ₹426) <br> ★ **Cab → Namma Metro** (45.9 km, ~110/168m (+5m wait), ₹1422) |
| Kalena Agrahara (Pink Line) | **Cab → Namma Metro** | ★ **Cab → Namma Metro** (53.4 km, ~120/181m (+5m wait), ₹1452) |
| Kempegowda Airport T1 | **Direct Walk** | **Cab → BMTC Bus** (52.5 km, ~122/164m (+6m wait), ₹1088) <br> ★ **Direct Walk** (0.7 km, ~11/16m, ₹0) |
| Koramangala (Sony World) | **Direct Cab** | ★ **Direct Cab** (41.5 km, ~81/124m, ₹1343) <br> **Direct BMTC Bus** (47.0 km, ~103/134m, ₹315) |
| MG Road Metro | **Direct Cab** | ★ **Direct Cab** (36.0 km, ~74/109m, ₹1182) <br> **Direct BMTC Bus** (38.5 km, ~84/108m, ₹305) |
| Majestic Interchange | **Direct BMTC Bus** | **Direct Cab** (35.5 km, ~64/102m, ₹1167) <br> ★ **Direct BMTC Bus** (35.0 km, ~68/91m, ₹305) |
| Marathahalli (ORR) | **Direct Cab** | ★ **Direct Cab** (39.5 km, ~84/136m, ₹1164) <br> **Direct BMTC Bus** (46.5 km, ~108/147m, ₹325) |
| Silk Board Junction | **Direct Cab** | ★ **Direct Cab** (43.5 km, ~95/150m, ₹1402) <br> **Direct BMTC Bus** (56.5 km, ~105/152m, ₹380) |
| Whitefield (ITPL) | **Direct Cab** | ★ **Direct Cab** (38.5 km, ~70/114m, ₹1135) <br> **Direct BMTC Bus** (42.5 km, ~112/142m, ₹320) |

### From: Koramangala (Sony World) (`koramangala`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Auto → Namma Metro** | **BMTC Bus → Cab** (34.0 km, ~104/154m (+3m wait), ₹805) <br> ★ **Auto → Namma Metro** (12.0 km, ~42/54m (+5m wait), ₹116) <br> **Direct BMTC Bus** (34.0 km, ~124/167m, ₹110) |
| HSR Layout (27th Main) | **Auto → Walk** | **Cab → BMTC Bus** (33.5 km, ~118/166m (+6m wait), ₹529) <br> ★ **Auto → Walk** (6.4 km, ~46/58m (+4m wait), ₹76) |
| Hebbal Flyover | **Auto → Namma Metro → Auto** | **BMTC Bus → Auto** (19.8 km, ~78/107m (+4m wait), ₹207) <br> ★ **Auto → Namma Metro → Auto** (19.6 km, ~73/100m (+9m wait), ₹304) |
| Indiranagar Metro | **Direct Auto** | ★ **Direct Auto** (5.8 km, ~16/29m, ₹104) |
| Jayadeva Hospital Interchange | **Direct Auto** | ★ **Direct Auto** (4.5 km, ~14/23m, ₹81) |
| Kalena Agrahara (Pink Line) | **Auto → Namma Metro** | **BMTC Bus → Cab** (25.0 km, ~91/134m (+4m wait), ₹469) <br> ★ **Auto → Namma Metro** (12.0 km, ~33/42m (+5m wait), ₹121) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (40.0 km, ~79/118m, ₹1299) <br> **Direct BMTC Bus** (45.0 km, ~106/134m, ₹315) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (41.5 km, ~91/135m, ₹1343) <br> **Direct BMTC Bus** (47.0 km, ~110/142m, ₹315) |
| MG Road Metro | **Direct Auto** | ★ **Direct Auto** (6.5 km, ~23/36m, ₹117) |
| Majestic Interchange | **Auto → Namma Metro** | **Direct BMTC Bus** (10.5 km, ~44/64m, ₹40) <br> ★ **Auto → Namma Metro** (10.3 km, ~37/50m (+5m wait), ₹137) |
| Marathahalli (ORR) | **Auto → Namma Metro → Auto** | ★ **Auto → Namma Metro → Auto** (26.5 km, ~76/102m (+8m wait), ₹276) <br> **Auto → BMTC Bus → Auto** (26.8 km, ~105/145m (+10m wait), ₹261) |
| Silk Board Junction | **Direct Auto** | ★ **Direct Auto** (4.2 km, ~18/30m, ₹76) |
| Whitefield (ITPL) | **Auto → Namma Metro** | **Direct Cab** (16.0 km, ~53/85m, ₹474) <br> ★ **Auto → Namma Metro** (20.3 km, ~47/60m (+5m wait), ₹164) <br> **Auto → BMTC Bus** (20.6 km, ~77/107m (+6m wait), ₹149) |

### From: MG Road Metro (`mg-road`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Cab** (18.5 km, ~48/83m, ₹612) <br> ★ **Direct Namma Metro** (24.1 km, ~51/55m, ₹80) <br> **Auto → BMTC Bus** (40.8 km, ~159/214m (+6m wait), ₹249) |
| HSR Layout (27th Main) | **Direct Cab** | ★ **Direct Cab** (10.2 km, ~30/56m, ₹303) <br> **Namma Metro → Auto** (18.8 km, ~48/57m (+4m wait), ₹115) <br> **Auto → BMTC Bus → Auto** (33.8 km, ~147/203m (+10m wait), ₹274) |
| Hebbal Flyover | **Direct Auto** | ★ **Direct Auto** (8.0 km, ~36/55m, ₹144) |
| Indiranagar Metro | **Direct Namma Metro** | **Cab → BMTC Bus** (34.3 km, ~101/150m (+6m wait), ₹621) <br> ★ **Direct Namma Metro** (3.7 km, ~7/8m, ₹20) <br> **Direct BMTC Bus** (34.3 km, ~104/148m, ₹100) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (18.7 km, ~38/41m, ₹70) <br> **Cab → Namma Metro** (12.2 km, ~51/84m (+5m wait), ₹311) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (31.8 km, ~130/185m (+10m wait), ₹608) <br> ★ **Direct Namma Metro** (26.2 km, ~51/55m, ₹90) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (34.5 km, ~58/98m, ₹1137) <br> **Direct BMTC Bus** (36.5 km, ~75/101m, ₹305) |
| Kempegowda Airport T2 | **Direct BMTC Bus** | **Direct Cab** (36.0 km, ~87/124m, ₹1182) <br> ★ **Direct BMTC Bus** (38.5 km, ~83/110m, ₹305) |
| Koramangala (Sony World) | **Direct Auto** | ★ **Direct Auto** (6.5 km, ~25/38m, ₹117) |
| Majestic Interchange | **Direct Namma Metro** | **Auto → BMTC Bus** (17.3 km, ~81/116m (+6m wait), ₹179) <br> ★ **Direct Namma Metro** (3.8 km, ~8/10m, ₹20) |
| Marathahalli (ORR) | **Namma Metro → Auto** | **Cab → BMTC Bus → Auto** (42.1 km, ~134/194m (+10m wait), ₹761) <br> ★ **Namma Metro → Auto** (11.5 km, ~42/60m (+4m wait), ₹160) <br> **BMTC Bus → Auto** (25.7 km, ~89/126m (+4m wait), ₹167) |
| Silk Board Junction | **Direct Namma Metro** | **Direct Cab** (9.8 km, ~40/68m, ₹291) <br> ★ **Direct Namma Metro** (16.3 km, ~32/36m, ₹70) <br> **Auto → BMTC Bus** (31.3 km, ~128/184m (+6m wait), ₹229) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Direct Cab** (19.5 km, ~47/81m, ₹576) <br> ★ **Direct Namma Metro** (18.2 km, ~32/35m, ₹70) <br> **Direct BMTC Bus** (19.5 km, ~60/88m, ₹55) |

### From: Majestic Interchange (`majestic`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Cab** (23.5 km, ~57/96m, ₹765) <br> ★ **Direct Namma Metro** (20.3 km, ~42/46m, ₹80) <br> **Direct BMTC Bus** (23.5 km, ~76/114m, ₹70) |
| HSR Layout (27th Main) | **Namma Metro → Auto** | **BMTC Bus → Auto** (16.5 km, ~61/98m (+4m wait), ₹95) <br> ★ **Namma Metro → Auto** (15.0 km, ~39/48m (+4m wait), ₹105) |
| Hebbal Flyover | **Direct Auto** | ★ **Direct Auto** (9.3 km, ~32/51m, ₹167) <br> **Direct BMTC Bus** (9.3 km, ~40/61m, ₹35) |
| Indiranagar Metro | **Direct Namma Metro** | **BMTC Bus → Auto** (16.3 km, ~57/86m (+4m wait), ₹144) <br> ★ **Direct Namma Metro** (7.5 km, ~15/17m, ₹40) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | **BMTC Bus → Auto** (15.0 km, ~54/82m (+4m wait), ₹121) <br> ★ **Direct Namma Metro** (14.9 km, ~30/33m, ₹60) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | **Direct Cab** (14.5 km, ~43/72m, ₹429) <br> ★ **Direct Namma Metro** (22.4 km, ~43/47m, ₹80) |
| Kempegowda Airport T1 | **Direct BMTC Bus** | **Direct Cab** (34.0 km, ~56/95m, ₹1123) <br> ★ **Direct BMTC Bus** (33.0 km, ~55/77m, ₹305) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (35.5 km, ~61/100m, ₹1167) <br> **Direct BMTC Bus** (35.0 km, ~70/92m, ₹305) |
| Koramangala (Sony World) | **Namma Metro → Auto** | **Direct BMTC Bus** (10.5 km, ~37/58m, ₹40) <br> ★ **Namma Metro → Auto** (10.3 km, ~37/50m (+3m wait), ₹137) |
| MG Road Metro | **Direct Namma Metro** | **BMTC Bus → Auto** (17.0 km, ~64/93m (+3m wait), ₹157) <br> ★ **Direct Namma Metro** (3.8 km, ~8/10m, ₹20) |
| Marathahalli (ORR) | **Namma Metro → Auto** | ★ **Namma Metro → Auto** (15.3 km, ~49/68m (+4m wait), ₹180) <br> **BMTC Bus → Auto** (29.2 km, ~108/149m (+3m wait), ₹177) |
| Silk Board Junction | **Direct Namma Metro** | **Direct BMTC Bus** (14.0 km, ~46/78m, ₹50) <br> ★ **Direct Namma Metro** (12.5 km, ~24/27m, ₹60) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Direct Cab** (23.0 km, ~70/113m, ₹679) <br> ★ **Direct Namma Metro** (22.0 km, ~40/44m, ₹80) <br> **Direct BMTC Bus** (23.0 km, ~78/112m, ₹65) |

### From: Marathahalli (ORR) (`marathahalli`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Auto → Namma Metro** | **Auto → BMTC Bus → Auto** (34.7 km, ~151/211m (+10m wait), ₹343) <br> ★ **Auto → Namma Metro** (35.6 km, ~95/114m (+5m wait), ₹230) |
| HSR Layout (27th Main) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus** (23.7 km, ~100/140m (+6m wait), ₹167) <br> ★ **Auto → Namma Metro → Auto** (30.3 km, ~92/114m (+9m wait), ₹255) |
| Hebbal Flyover | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (33.7 km, ~136/182m (+10m wait), ₹311) <br> ★ **Auto → Namma Metro → Auto** (19.5 km, ~85/116m (+8m wait), ₹304) |
| Indiranagar Metro | **Direct Auto** | ★ **Direct Auto** (7.8 km, ~32/51m, ₹140) |
| Jayadeva Hospital Interchange | **Auto → Namma Metro** | ★ **Auto → Namma Metro** (30.2 km, ~84/103m (+5m wait), ₹220) <br> **Auto → Namma Metro → Cab → Namma Metro** (23.7 km, ~98/142m (+14m wait), ₹471) |
| Kalena Agrahara (Pink Line) | **Auto → Namma Metro → Cab** | **Auto → BMTC Bus → Cab** (43.7 km, ~152/209m (+10m wait), ₹606) <br> ★ **Auto → Namma Metro → Cab** (29.8 km, ~100/141m (+9m wait), ₹609) |
| Kempegowda Airport T1 | **Direct BMTC Bus** | **Direct Cab** (38.0 km, ~101/155m, ₹1120) <br> ★ **Direct BMTC Bus** (44.5 km, ~98/134m, ₹325) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (39.5 km, ~90/141m, ₹1164) <br> **Direct BMTC Bus** (46.5 km, ~110/148m, ₹325) |
| Koramangala (Sony World) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (29.4 km, ~137/192m (+10m wait), ₹248) <br> ★ **Auto → Namma Metro → Auto** (18.0 km, ~74/101m (+9m wait), ₹277) |
| MG Road Metro | **Auto → Namma Metro** | **Auto → BMTC Bus** (25.7 km, ~92/133m (+6m wait), ₹167) <br> ★ **Auto → Namma Metro** (11.5 km, ~44/62m (+5m wait), ₹160) |
| Majestic Interchange | **Auto → Namma Metro** | **Auto → BMTC Bus** (29.2 km, ~104/144m (+6m wait), ₹177) <br> ★ **Auto → Namma Metro** (15.3 km, ~52/70m (+5m wait), ₹180) |
| Silk Board Junction | **Auto → Namma Metro** | **Auto → BMTC Bus** (25.2 km, ~116/164m (+6m wait), ₹172) <br> ★ **Auto → Namma Metro** (27.8 km, ~76/97m (+5m wait), ₹210) |
| Whitefield (ITPL) | **Direct Auto** | ★ **Direct Auto** (6.2 km, ~32/50m, ₹112) |

### From: Silk Board Junction (`silk-board`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Auto** (9.5 km, ~31/54m, ₹171) <br> ★ **Direct Namma Metro** (7.8 km, ~18/20m, ₹40) |
| HSR Layout (27th Main) | **Direct Auto** | ★ **Direct Auto** (2.5 km, ~12/21m, ₹45) |
| Hebbal Flyover | **Namma Metro → Auto** | **BMTC Bus → Auto** (23.3 km, ~101/142m (+4m wait), ₹217) <br> ★ **Namma Metro → Auto** (21.8 km, ~62/79m (+3m wait), ₹227) |
| Indiranagar Metro | **Direct Auto** | ★ **Direct Auto** (8.5 km, ~33/55m, ₹153) <br> **Direct Namma Metro** (20.0 km, ~42/45m, ₹70) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (2.4 km, ~6/7m, ₹20) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | **BMTC Bus → Cab** (28.5 km, ~114/163m (+4m wait), ₹479) <br> ★ **Direct Namma Metro** (9.9 km, ~19/21m, ₹50) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (42.0 km, ~106/155m, ₹1358) <br> **Direct BMTC Bus** (54.5 km, ~126/168m, ₹380) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (43.5 km, ~106/163m, ₹1402) <br> **Direct BMTC Bus** (56.5 km, ~137/179m, ₹380) |
| Koramangala (Sony World) | **Direct Auto** | ★ **Direct Auto** (4.2 km, ~18/29m, ₹76) |
| MG Road Metro | **Direct Namma Metro** | **Direct Cab** (9.8 km, ~44/76m, ₹291) <br> ★ **Direct Namma Metro** (16.3 km, ~34/38m, ₹70) <br> **Direct BMTC Bus** (38.5 km, ~125/177m, ₹115) |
| Majestic Interchange | **Direct Namma Metro** | **Direct BMTC Bus** (14.0 km, ~64/96m, ₹50) <br> ★ **Direct Namma Metro** (12.5 km, ~26/29m, ₹60) |
| Marathahalli (ORR) | **Namma Metro → Auto** | **BMTC Bus → Auto** (25.2 km, ~104/149m (+4m wait), ₹172) <br> ★ **Namma Metro → Auto** (27.8 km, ~76/96m (+4m wait), ₹210) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Direct Cab** (19.0 km, ~62/122m, ₹562) <br> ★ **Direct Namma Metro** (34.5 km, ~67/71m, ₹90) <br> **Direct BMTC Bus** (19.0 km, ~72/113m, ₹60) |

### From: Whitefield (ITPL) (`whitefield`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Cab** (26.0 km, ~82/125m, ₹768) <br> ★ **Direct Namma Metro** (42.3 km, ~84/89m, ₹90) <br> **BMTC Bus → Auto** (28.5 km, ~110/163m (+4m wait), ₹231) |
| HSR Layout (27th Main) | **Direct Cab** | ★ **Direct Cab** (17.5 km, ~38/76m, ₹518) <br> **Namma Metro → Auto** (22.7 km, ~56/73m (+4m wait), ₹208) <br> **Direct BMTC Bus** (17.5 km, ~60/88m, ₹55) |
| Hebbal Flyover | **Namma Metro → Auto** | **Cab → BMTC Bus** (32.3 km, ~119/177m (+6m wait), ₹714) <br> ★ **Namma Metro → Auto** (26.2 km, ~73/93m (+4m wait), ₹214) <br> **BMTC Bus → Auto** (27.5 km, ~93/131m (+4m wait), ₹199) |
| Indiranagar Metro | **Direct Namma Metro** | **Direct Cab** (14.8 km, ~47/74m, ₹438) <br> ★ **Direct Namma Metro** (14.5 km, ~26/29m, ₹60) <br> **Direct BMTC Bus** (14.8 km, ~44/70m, ₹45) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (36.9 km, ~71/76m, ₹90) <br> **Namma Metro → Auto → Namma Metro** (25.4 km, ~71/96m (+8m wait), ₹233) |
| Kalena Agrahara (Pink Line) | **Namma Metro → Auto → Namma Metro** | ★ **Namma Metro → Auto → Namma Metro** (32.9 km, ~83/106m (+9m wait), ₹263) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (37.0 km, ~63/108m, ₹1091) <br> **Direct BMTC Bus** (40.5 km, ~98/127m, ₹320) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (38.5 km, ~77/117m, ₹1135) <br> **Direct BMTC Bus** (42.5 km, ~113/142m, ₹320) |
| Koramangala (Sony World) | **Namma Metro → Auto** | **Direct Cab** (16.0 km, ~47/80m, ₹474) <br> ★ **Namma Metro → Auto** (20.3 km, ~50/63m (+4m wait), ₹164) <br> **BMTC Bus → Auto** (20.6 km, ~69/98m (+4m wait), ₹149) |
| MG Road Metro | **Direct Namma Metro** | **Direct Cab** (19.5 km, ~40/80m, ₹576) <br> ★ **Direct Namma Metro** (18.2 km, ~33/36m, ₹70) <br> **Direct BMTC Bus** (19.5 km, ~54/84m, ₹55) |
| Majestic Interchange | **Direct Namma Metro** | **Direct Cab** (23.0 km, ~72/114m, ₹679) <br> ★ **Direct Namma Metro** (22.0 km, ~41/45m, ₹80) <br> **Direct BMTC Bus** (23.0 km, ~64/97m, ₹65) |
| Marathahalli (ORR) | **Direct Auto** | ★ **Direct Auto** (6.2 km, ~26/44m, ₹112) |
| Silk Board Junction | **Direct Namma Metro** | **Direct Cab** (19.0 km, ~72/122m, ₹562) <br> ★ **Direct Namma Metro** (34.5 km, ~66/70m, ₹90) <br> **Direct BMTC Bus** (19.0 km, ~77/118m, ₹60) |
