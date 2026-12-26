# TailRisk Transit — Bengaluru Verified Data, Pricing & Routing Reference (December 2026)

This reference reflects the audited **December 2026** dataset seeded into the database (`seed_bengaluru_data.py`), cross-verified against official BMRCL, BMTC, Bengaluru Urban DTA, Karnataka Transport Department, and NHAI records.

## 1. Official December 2026 Rate Cards & Baselines

- **Namma Metro (BMRCL, effective 9 Feb 2025; Feb 2026 5% hike suspended):** ₹10–₹90 in exact ₹10 token slabs (`F1` 0–2km ₹10, `F2` 2–4km ₹20, `F3` 4–6km ₹30, `F4` 6–8km ₹40, `F5` 8–10km ₹50, `F6` 10–15km ₹60, `F7` 15–20km ₹70, `F8` 20–25km ₹80, `F9/F10` >25km ₹90). Smart Card/NCMC gets 5% peak / 10% off-peak & Sunday discount. **Purple Line** AND **Yellow Line** (Electronic City ↔ Central Silk Board, opened 11 Aug 2025) are both operational.
- **BMTC Vayu Vajra KIA Airport Buses (Form 3 17 Sept 2026; Fare revision 4 Nov 2026):** Minimum Hebbal–KIA fare ₹200; maximum fare ₹425; identical fares for T1 and T2. Direct KIA-4/4A (Indiranagar), KIA-7A (MG Rd/Koramangala/HSR BDA), KIA-8/8E (Electronic City/Silk Board/Marathahalli), KIA-9 (Majestic), KIA-15/6A (Whitefield ITPL).
- **Auto-Rickshaw (Bengaluru Urban DTA, effective 1 Aug 2025):** ₹36 for first 2 km + ₹18/km thereafter. Stored fares reflect non-surge app-auto estimates (`₹120–₹190`); Electronic City ↔ Silk Board runs on Surface Hosur Rd (passenger autos restricted from E-City Elevated Flyover).
- **Cab / Taxi (Karnataka Uniform Tariff Feb 2024 + 5% GST + 2026 NHAI Tolls):** Sedan ₹115 (4 km) + ₹28/km + 5% GST + actual tolls (**₹120** Sadahalli NH-44 Airport Toll eff. 1 Apr 2026; **₹65** E-City Elevated Flyover toll eff. 1 Jul 2026). App-cab pickups at BLR Airport operate at P3/P4 parking zones (550–700m walk/shuttle).
- **Monte Carlo & Weather:** Road modes (`cab`, `auto`, `bus`) sample from right-skewed **Log-Normal** distributions; `metro` and `walk` sample from tight **Gamma** distributions across 5,000 iterations.

## 2. All 12 Audited Bengaluru Hubs (`TransitNode`)

| Hub Name | Slug | Zone Tag | Type | Latitude | Longitude | Dec 2026 Operational Notes |
|---|---|---|---|---|---|---|
| Electronic City Phase 1 | `electronic-city` | `electronic_city` | tech_park | 12.8452 | 77.6602 | Yellow Line Metro (Electronic City Stn) & Vayu Vajra KIA-8/8E |
| HSR Layout (27th Main) | `hsr-layout` | `hsr_layout` | residential | 12.9121 | 77.6446 | Nearest metro: Bommanahalli/Central Silk Board; KIA-7A airport bus |
| Hebbal Flyover | `hebbal` | `hebbal` | junction | 13.0425 | 77.5908 | Verified NH-44 Hebbal Flyover junction (loops opened Aug 2025 & Jan 2026) |
| Indiranagar Metro | `indiranagar` | `indiranagar` | metro_hub | 12.9784 | 77.6408 | Purple Line Metro & Vayu Vajra KIA-4/4A hub |
| Kempegowda Airport T1 | `airport-t1` | `airport_t1` | airport | 13.1986 | 77.7066 | BLR Domestic Terminal T1 (App-cab pickup at P3/P4; 550-700m walk/shuttle) |
| Kempegowda Airport T2 | `airport-t2` | `airport_t2` | airport | 13.1995 | 77.7102 | BLR Terminal T2 (2.1km loop; free 24x7 shuttle from T1 every 5-10 min) |
| Koramangala (Sony World) | `koramangala` | `koramangala` | residential | 12.9352 | 77.6245 | 80ft Rd Junction; served directly by Vayu Vajra KIA-7A |
| MG Road Metro | `mg-road` | `mg_road` | metro_hub | 12.9756 | 77.6066 | Purple Line Metro (CBD) & KIA-7A Manipal Centre stop |
| Majestic Interchange | `majestic` | `majestic` | metro_hub | 12.9757 | 77.5728 | Nadaprabhu Kempegowda Metro Interchange (Purple ↔ Green) & KIA-9 hub |
| Marathahalli (ORR) | `marathahalli` | `marathahalli` | junction | 12.9592 | 77.6974 | Kalamandira / Marathahalli Bridge on ORR (Blue Line Phase 2A works) |
| Silk Board Junction | `silk-board` | `silk_board` | junction | 12.9177 | 77.6238 | Central Silk Board Yellow Line Metro (operational) & ORR KIA-8 hub |
| Whitefield (ITPL) | `whitefield` | `whitefield` | tech_park | 12.985 | 77.7366 | ITPL & Pattandur Agrahara Purple Line Metro (12 hops from Indiranagar) |

## 3. All 130 Audited Corridor Segments (`CorridorSegment`)

| Origin | Destination | Mode | Dist (km) | Base Time (min) | Std Dev (min) | Fare (₹) | Weather Sens. | Route Label |
|---|---|---|---|---|---|---|---|---|
| Electronic City Phase 1 | Silk Board Junction | `auto` | 9.5 | 32.0 | 9.5 | ₹190 | 0.9 | Auto via Hosur Rd (Surface) |
| HSR Layout (27th Main) | Indiranagar Metro | `auto` | 8.2 | 26.0 | 8.0 | ₹165 | 0.95 | Auto via 100ft Rd / Ejipura |
| Hebbal Flyover | MG Road Metro | `auto` | 8.0 | 25.0 | 8.0 | ₹160 | 0.95 | Auto via Mekhri Circle / Ballari Rd |
| Hebbal Flyover | Majestic Interchange | `auto` | 9.3 | 27.0 | 7.5 | ₹185 | 0.95 | Auto via Sankey Tank / Bellary Rd |
| Indiranagar Metro | HSR Layout (27th Main) | `auto` | 8.2 | 26.0 | 8.0 | ₹165 | 0.95 | Auto via 100ft Rd / Ejipura |
| Indiranagar Metro | Koramangala (Sony World) | `auto` | 5.8 | 19.0 | 6.0 | ₹120 | 0.9 | Auto via Domlur Flyover |
| Indiranagar Metro | Marathahalli (ORR) | `auto` | 7.8 | 25.0 | 7.5 | ₹155 | 0.95 | Auto via HAL Old Airport Rd |
| Indiranagar Metro | Silk Board Junction | `auto` | 8.5 | 28.0 | 9.0 | ₹170 | 1.0 | Auto via Inner Ring Rd |
| Koramangala (Sony World) | Indiranagar Metro | `auto` | 5.8 | 19.0 | 6.0 | ₹120 | 0.9 | Auto via Domlur Flyover |
| Koramangala (Sony World) | MG Road Metro | `auto` | 6.5 | 21.0 | 6.5 | ₹135 | 0.9 | Auto via Richmond / Residency Rd |
| MG Road Metro | Hebbal Flyover | `auto` | 8.0 | 25.0 | 8.0 | ₹160 | 0.95 | Auto via Mekhri Circle / Ballari Rd |
| MG Road Metro | Koramangala (Sony World) | `auto` | 6.5 | 21.0 | 6.5 | ₹135 | 0.9 | Auto via Richmond / Residency Rd |
| Majestic Interchange | Hebbal Flyover | `auto` | 9.3 | 27.0 | 7.5 | ₹185 | 0.95 | Auto via Sankey Tank / Bellary Rd |
| Marathahalli (ORR) | Indiranagar Metro | `auto` | 7.8 | 25.0 | 7.5 | ₹155 | 0.95 | Auto via HAL Old Airport Rd |
| Marathahalli (ORR) | Whitefield (ITPL) | `auto` | 6.2 | 22.0 | 7.5 | ₹130 | 1.0 | Auto via Kundalahalli Gate |
| Silk Board Junction | Electronic City Phase 1 | `auto` | 9.5 | 32.0 | 9.5 | ₹190 | 0.9 | Auto via Hosur Rd (Surface) |
| Silk Board Junction | Indiranagar Metro | `auto` | 8.5 | 28.0 | 9.0 | ₹170 | 1.0 | Auto via Inner Ring Rd |
| Whitefield (ITPL) | Marathahalli (ORR) | `auto` | 6.2 | 22.0 | 7.5 | ₹130 | 1.0 | Auto via Kundalahalli Gate |
| Electronic City Phase 1 | Kempegowda Airport T1 | `bus` | 64.5 | 116.0 | 21.0 | ₹410 | 0.88 | BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T1) |
| Electronic City Phase 1 | Kempegowda Airport T2 | `bus` | 66.5 | 120.0 | 22.0 | ₹410 | 0.88 | BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T2) |
| HSR Layout (27th Main) | Kempegowda Airport T1 | `bus` | 48.0 | 105.0 | 17.5 | ₹315 | 0.85 | BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T1) |
| HSR Layout (27th Main) | Kempegowda Airport T2 | `bus` | 50.0 | 110.0 | 18.0 | ₹315 | 0.85 | BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T2) |
| Hebbal Flyover | Kempegowda Airport T1 | `bus` | 26.5 | 48.0 | 8.0 | ₹200 | 0.65 | BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T1) |
| Hebbal Flyover | Kempegowda Airport T2 | `bus` | 28.5 | 52.0 | 8.5 | ₹200 | 0.65 | BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T2) |
| Indiranagar Metro | Kempegowda Airport T1 | `bus` | 40.0 | 93.0 | 14.5 | ₹325 | 0.78 | BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T1) |
| Indiranagar Metro | Kempegowda Airport T2 | `bus` | 42.0 | 98.0 | 15.0 | ₹325 | 0.78 | BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T2) |
| Kempegowda Airport T1 | Electronic City Phase 1 | `bus` | 64.5 | 116.0 | 21.0 | ₹410 | 0.88 | BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T1) |
| Kempegowda Airport T1 | HSR Layout (27th Main) | `bus` | 48.0 | 105.0 | 17.5 | ₹315 | 0.85 | BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T1) |
| Kempegowda Airport T1 | Hebbal Flyover | `bus` | 26.5 | 48.0 | 8.0 | ₹200 | 0.65 | BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T1) |
| Kempegowda Airport T1 | Indiranagar Metro | `bus` | 40.0 | 93.0 | 14.5 | ₹325 | 0.78 | BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T1) |
| Kempegowda Airport T1 | Koramangala (Sony World) | `bus` | 45.0 | 97.0 | 16.5 | ₹315 | 0.8 | BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T1) |
| Kempegowda Airport T1 | MG Road Metro | `bus` | 36.5 | 79.0 | 13.5 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T1) |
| Kempegowda Airport T1 | Majestic Interchange | `bus` | 33.0 | 60.0 | 11.5 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-9 (Majestic ↔ T1) |
| Kempegowda Airport T1 | Marathahalli (ORR) | `bus` | 44.5 | 79.0 | 15.5 | ₹325 | 0.82 | BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T1) |
| Kempegowda Airport T1 | Silk Board Junction | `bus` | 54.5 | 100.0 | 18.5 | ₹380 | 0.85 | BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T1) |
| Kempegowda Airport T1 | Whitefield (ITPL) | `bus` | 40.5 | 96.0 | 15.5 | ₹320 | 0.8 | BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T1) |
| Kempegowda Airport T2 | Electronic City Phase 1 | `bus` | 66.5 | 120.0 | 22.0 | ₹410 | 0.88 | BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T2) |
| Kempegowda Airport T2 | HSR Layout (27th Main) | `bus` | 50.0 | 110.0 | 18.0 | ₹315 | 0.85 | BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T2) |
| Kempegowda Airport T2 | Hebbal Flyover | `bus` | 28.5 | 52.0 | 8.5 | ₹200 | 0.65 | BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T2) |
| Kempegowda Airport T2 | Indiranagar Metro | `bus` | 42.0 | 98.0 | 15.0 | ₹325 | 0.78 | BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T2) |
| Kempegowda Airport T2 | Koramangala (Sony World) | `bus` | 47.0 | 102.0 | 17.0 | ₹315 | 0.8 | BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T2) |
| Kempegowda Airport T2 | MG Road Metro | `bus` | 38.5 | 84.0 | 14.0 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T2) |
| Kempegowda Airport T2 | Majestic Interchange | `bus` | 35.0 | 65.0 | 12.0 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-9 (Majestic ↔ T2) |
| Kempegowda Airport T2 | Marathahalli (ORR) | `bus` | 46.5 | 83.0 | 16.0 | ₹325 | 0.82 | BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T2) |
| Kempegowda Airport T2 | Silk Board Junction | `bus` | 56.5 | 104.0 | 19.0 | ₹380 | 0.85 | BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T2) |
| Kempegowda Airport T2 | Whitefield (ITPL) | `bus` | 42.5 | 100.0 | 16.0 | ₹320 | 0.8 | BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T2) |
| Koramangala (Sony World) | Kempegowda Airport T1 | `bus` | 45.0 | 97.0 | 16.5 | ₹315 | 0.8 | BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T1) |
| Koramangala (Sony World) | Kempegowda Airport T2 | `bus` | 47.0 | 102.0 | 17.0 | ₹315 | 0.8 | BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T2) |
| MG Road Metro | Kempegowda Airport T1 | `bus` | 36.5 | 79.0 | 13.5 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T1) |
| MG Road Metro | Kempegowda Airport T2 | `bus` | 38.5 | 84.0 | 14.0 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T2) |
| Majestic Interchange | Kempegowda Airport T1 | `bus` | 33.0 | 60.0 | 11.5 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-9 (Majestic ↔ T1) |
| Majestic Interchange | Kempegowda Airport T2 | `bus` | 35.0 | 65.0 | 12.0 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-9 (Majestic ↔ T2) |
| Marathahalli (ORR) | Kempegowda Airport T1 | `bus` | 44.5 | 79.0 | 15.5 | ₹325 | 0.82 | BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T1) |
| Marathahalli (ORR) | Kempegowda Airport T2 | `bus` | 46.5 | 83.0 | 16.0 | ₹325 | 0.82 | BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T2) |
| Silk Board Junction | Kempegowda Airport T1 | `bus` | 54.5 | 100.0 | 18.5 | ₹380 | 0.85 | BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T1) |
| Silk Board Junction | Kempegowda Airport T2 | `bus` | 56.5 | 104.0 | 19.0 | ₹380 | 0.85 | BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T2) |
| Whitefield (ITPL) | Kempegowda Airport T1 | `bus` | 40.5 | 96.0 | 15.5 | ₹320 | 0.8 | BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T1) |
| Whitefield (ITPL) | Kempegowda Airport T2 | `bus` | 42.5 | 100.0 | 16.0 | ₹320 | 0.8 | BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T2) |
| Electronic City Phase 1 | Kempegowda Airport T1 | `cab` | 55.0 | 95.0 | 28.0 | ₹1740 | 1.3 | Direct Cab via NICE/ORR–Hebbal (E-City ↔ T1) |
| Electronic City Phase 1 | Kempegowda Airport T2 | `cab` | 56.5 | 99.0 | 28.5 | ₹1784 | 1.3 | Direct Cab via NICE/ORR–Hebbal (E-City ↔ T2) |
| Electronic City Phase 1 | MG Road Metro | `cab` | 18.5 | 48.0 | 16.0 | ₹612 | 1.15 | Direct Cab via Hosur Rd Elevated (incl. ₹65 toll) |
| Electronic City Phase 1 | Whitefield (ITPL) | `cab` | 26.0 | 68.0 | 24.0 | ₹768 | 1.3 | Direct Cab via ORR / Sarjapur |
| HSR Layout (27th Main) | Kempegowda Airport T1 | `cab` | 43.0 | 78.0 | 24.0 | ₹1387 | 1.25 | Direct Cab via ORR–Hebbal (HSR ↔ T1) |
| HSR Layout (27th Main) | Kempegowda Airport T2 | `cab` | 44.5 | 82.0 | 25.0 | ₹1431 | 1.25 | Direct Cab via ORR–Hebbal (HSR ↔ T2) |
| HSR Layout (27th Main) | MG Road Metro | `cab` | 10.2 | 34.0 | 12.0 | ₹303 | 1.1 | Direct Cab via Koramangala–Richmond Rd |
| HSR Layout (27th Main) | Whitefield (ITPL) | `cab` | 17.5 | 52.0 | 19.0 | ₹518 | 1.25 | Direct Cab via ORR Bellandur–Marathahalli |
| Hebbal Flyover | Kempegowda Airport T1 | `cab` | 24.5 | 35.0 | 11.0 | ₹843 | 1.1 | Cab via NH44 Airport Expressway (incl. ₹120 toll) |
| Hebbal Flyover | Kempegowda Airport T2 | `cab` | 26.0 | 39.0 | 11.5 | ₹888 | 1.1 | Cab via NH44 Airport Expressway T2 (incl. ₹120 toll) |
| Indiranagar Metro | Kempegowda Airport T1 | `cab` | 35.0 | 62.0 | 20.0 | ₹1032 | 1.2 | Direct Cab via Hennur–Bagalur (Indiranagar ↔ T1) |
| Indiranagar Metro | Kempegowda Airport T2 | `cab` | 36.5 | 66.0 | 20.5 | ₹1076 | 1.2 | Direct Cab via Hennur–Bagalur (Indiranagar ↔ T2) |
| Indiranagar Metro | Whitefield (ITPL) | `cab` | 14.8 | 42.0 | 15.0 | ₹438 | 1.2 | Direct Cab via Old Madras Rd / KR Puram |
| Kempegowda Airport T1 | Electronic City Phase 1 | `cab` | 55.0 | 95.0 | 28.0 | ₹1740 | 1.3 | Direct Cab via NICE/ORR–Hebbal (E-City ↔ T1) |
| Kempegowda Airport T1 | HSR Layout (27th Main) | `cab` | 43.0 | 78.0 | 24.0 | ₹1387 | 1.25 | Direct Cab via ORR–Hebbal (HSR ↔ T1) |
| Kempegowda Airport T1 | Hebbal Flyover | `cab` | 24.5 | 35.0 | 11.0 | ₹843 | 1.1 | Cab via NH44 Airport Expressway (incl. ₹120 toll) |
| Kempegowda Airport T1 | Indiranagar Metro | `cab` | 35.0 | 62.0 | 20.0 | ₹1032 | 1.2 | Direct Cab via Hennur–Bagalur (Indiranagar ↔ T1) |
| Kempegowda Airport T1 | Koramangala (Sony World) | `cab` | 40.0 | 75.0 | 22.0 | ₹1299 | 1.25 | Direct Cab via Mekhri–Hebbal (Koramangala ↔ T1) |
| Kempegowda Airport T1 | MG Road Metro | `cab` | 34.5 | 62.0 | 19.0 | ₹1137 | 1.2 | Direct Cab via Bellary Rd (MG Rd ↔ T1) |
| Kempegowda Airport T1 | Majestic Interchange | `cab` | 34.0 | 60.0 | 19.0 | ₹1123 | 1.2 | Direct Cab via Bellary Rd (Majestic ↔ T1) |
| Kempegowda Airport T1 | Marathahalli (ORR) | `cab` | 38.0 | 68.0 | 21.0 | ₹1120 | 1.25 | Direct Cab via Budigere Cross (Marathahalli ↔ T1) |
| Kempegowda Airport T1 | Silk Board Junction | `cab` | 42.0 | 76.0 | 23.0 | ₹1358 | 1.25 | Direct Cab via Hebbal (Silk Board ↔ T1) |
| Kempegowda Airport T1 | Whitefield (ITPL) | `cab` | 37.0 | 65.0 | 21.0 | ₹1091 | 1.25 | Direct Cab via Budigere Cross (Whitefield ↔ T1) |
| Kempegowda Airport T2 | Electronic City Phase 1 | `cab` | 56.5 | 99.0 | 28.5 | ₹1784 | 1.3 | Direct Cab via NICE/ORR–Hebbal (E-City ↔ T2) |
| Kempegowda Airport T2 | HSR Layout (27th Main) | `cab` | 44.5 | 82.0 | 25.0 | ₹1431 | 1.25 | Direct Cab via ORR–Hebbal (HSR ↔ T2) |
| Kempegowda Airport T2 | Hebbal Flyover | `cab` | 26.0 | 39.0 | 11.5 | ₹888 | 1.1 | Cab via NH44 Airport Expressway T2 (incl. ₹120 toll) |
| Kempegowda Airport T2 | Indiranagar Metro | `cab` | 36.5 | 66.0 | 20.5 | ₹1076 | 1.2 | Direct Cab via Hennur–Bagalur (Indiranagar ↔ T2) |
| Kempegowda Airport T2 | Koramangala (Sony World) | `cab` | 41.5 | 79.0 | 22.5 | ₹1343 | 1.25 | Direct Cab via Mekhri–Hebbal (Koramangala ↔ T2) |
| Kempegowda Airport T2 | MG Road Metro | `cab` | 36.0 | 66.0 | 19.5 | ₹1182 | 1.2 | Direct Cab via Bellary Rd (MG Rd ↔ T2) |
| Kempegowda Airport T2 | Majestic Interchange | `cab` | 35.5 | 64.0 | 19.5 | ₹1167 | 1.2 | Direct Cab via Bellary Rd (Majestic ↔ T2) |
| Kempegowda Airport T2 | Marathahalli (ORR) | `cab` | 39.5 | 72.0 | 21.5 | ₹1164 | 1.25 | Direct Cab via Budigere Cross (Marathahalli ↔ T2) |
| Kempegowda Airport T2 | Silk Board Junction | `cab` | 43.5 | 80.0 | 23.5 | ₹1402 | 1.25 | Direct Cab via Hebbal (Silk Board ↔ T2) |
| Kempegowda Airport T2 | Whitefield (ITPL) | `cab` | 38.5 | 69.0 | 21.5 | ₹1135 | 1.25 | Direct Cab via Budigere Cross (Whitefield ↔ T2) |
| Koramangala (Sony World) | Kempegowda Airport T1 | `cab` | 40.0 | 75.0 | 22.0 | ₹1299 | 1.25 | Direct Cab via Mekhri–Hebbal (Koramangala ↔ T1) |
| Koramangala (Sony World) | Kempegowda Airport T2 | `cab` | 41.5 | 79.0 | 22.5 | ₹1343 | 1.25 | Direct Cab via Mekhri–Hebbal (Koramangala ↔ T2) |
| Koramangala (Sony World) | Whitefield (ITPL) | `cab` | 16.0 | 48.0 | 16.5 | ₹474 | 1.2 | Direct Cab via HAL–Marathahalli |
| MG Road Metro | Electronic City Phase 1 | `cab` | 18.5 | 48.0 | 16.0 | ₹612 | 1.15 | Direct Cab via Hosur Rd Elevated (incl. ₹65 toll) |
| MG Road Metro | HSR Layout (27th Main) | `cab` | 10.2 | 34.0 | 12.0 | ₹303 | 1.1 | Direct Cab via Koramangala–Richmond Rd |
| MG Road Metro | Kempegowda Airport T1 | `cab` | 34.5 | 62.0 | 19.0 | ₹1137 | 1.2 | Direct Cab via Bellary Rd (MG Rd ↔ T1) |
| MG Road Metro | Kempegowda Airport T2 | `cab` | 36.0 | 66.0 | 19.5 | ₹1182 | 1.2 | Direct Cab via Bellary Rd (MG Rd ↔ T2) |
| MG Road Metro | Silk Board Junction | `cab` | 9.8 | 35.0 | 13.0 | ₹291 | 1.15 | Direct Cab via Adugodi–Hosur Rd |
| MG Road Metro | Whitefield (ITPL) | `cab` | 19.5 | 54.0 | 18.5 | ₹576 | 1.25 | Direct Cab via Old Airport Rd |
| Majestic Interchange | Kempegowda Airport T1 | `cab` | 34.0 | 60.0 | 19.0 | ₹1123 | 1.2 | Direct Cab via Bellary Rd (Majestic ↔ T1) |
| Majestic Interchange | Kempegowda Airport T2 | `cab` | 35.5 | 64.0 | 19.5 | ₹1167 | 1.2 | Direct Cab via Bellary Rd (Majestic ↔ T2) |
| Majestic Interchange | Whitefield (ITPL) | `cab` | 23.0 | 64.0 | 22.0 | ₹679 | 1.25 | Direct Cab via KR Puram |
| Marathahalli (ORR) | Kempegowda Airport T1 | `cab` | 38.0 | 68.0 | 21.0 | ₹1120 | 1.25 | Direct Cab via Budigere Cross (Marathahalli ↔ T1) |
| Marathahalli (ORR) | Kempegowda Airport T2 | `cab` | 39.5 | 72.0 | 21.5 | ₹1164 | 1.25 | Direct Cab via Budigere Cross (Marathahalli ↔ T2) |
| Silk Board Junction | Kempegowda Airport T1 | `cab` | 42.0 | 76.0 | 23.0 | ₹1358 | 1.25 | Direct Cab via Hebbal (Silk Board ↔ T1) |
| Silk Board Junction | Kempegowda Airport T2 | `cab` | 43.5 | 80.0 | 23.5 | ₹1402 | 1.25 | Direct Cab via Hebbal (Silk Board ↔ T2) |
| Silk Board Junction | MG Road Metro | `cab` | 9.8 | 35.0 | 13.0 | ₹291 | 1.15 | Direct Cab via Adugodi–Hosur Rd |
| Silk Board Junction | Whitefield (ITPL) | `cab` | 19.0 | 58.0 | 22.0 | ₹562 | 1.35 | Direct Cab via ORR (Silk Board ↔ ITPL) |
| Whitefield (ITPL) | Electronic City Phase 1 | `cab` | 26.0 | 68.0 | 24.0 | ₹768 | 1.3 | Direct Cab via ORR / Sarjapur |
| Whitefield (ITPL) | HSR Layout (27th Main) | `cab` | 17.5 | 52.0 | 19.0 | ₹518 | 1.25 | Direct Cab via ORR Bellandur–Marathahalli |
| Whitefield (ITPL) | Indiranagar Metro | `cab` | 14.8 | 42.0 | 15.0 | ₹438 | 1.2 | Direct Cab via Old Madras Rd / KR Puram |
| Whitefield (ITPL) | Kempegowda Airport T1 | `cab` | 37.0 | 65.0 | 21.0 | ₹1091 | 1.25 | Direct Cab via Budigere Cross (Whitefield ↔ T1) |
| Whitefield (ITPL) | Kempegowda Airport T2 | `cab` | 38.5 | 69.0 | 21.5 | ₹1135 | 1.25 | Direct Cab via Budigere Cross (Whitefield ↔ T2) |
| Whitefield (ITPL) | Koramangala (Sony World) | `cab` | 16.0 | 48.0 | 16.5 | ₹474 | 1.2 | Direct Cab via HAL–Marathahalli |
| Whitefield (ITPL) | MG Road Metro | `cab` | 19.5 | 54.0 | 18.5 | ₹576 | 1.25 | Direct Cab via Old Airport Rd |
| Whitefield (ITPL) | Majestic Interchange | `cab` | 23.0 | 64.0 | 22.0 | ₹679 | 1.25 | Direct Cab via KR Puram |
| Whitefield (ITPL) | Silk Board Junction | `cab` | 19.0 | 58.0 | 22.0 | ₹562 | 1.35 | Direct Cab via ORR (Silk Board ↔ ITPL) |
| Electronic City Phase 1 | Silk Board Junction | `metro` | 9.5 | 19.0 | 2.0 | ₹40 | 0.04 | Namma Metro Yellow Line (Electronic City ↔ Silk Board) |
| Indiranagar Metro | MG Road Metro | `metro` | 3.7 | 7.5 | 1.2 | ₹20 | 0.03 | Namma Metro Purple Line (MG Rd ↔ Indiranagar) |
| Indiranagar Metro | Whitefield (ITPL) | `metro` | 14.5 | 27.0 | 2.5 | ₹60 | 0.04 | Namma Metro Purple Line (Indiranagar ↔ ITPL) |
| MG Road Metro | Indiranagar Metro | `metro` | 3.7 | 7.5 | 1.2 | ₹20 | 0.03 | Namma Metro Purple Line (MG Rd ↔ Indiranagar) |
| MG Road Metro | Majestic Interchange | `metro` | 3.8 | 8.0 | 1.2 | ₹20 | 0.03 | Namma Metro Purple Line (Majestic ↔ MG Rd) |
| Majestic Interchange | MG Road Metro | `metro` | 3.8 | 8.0 | 1.2 | ₹20 | 0.03 | Namma Metro Purple Line (Majestic ↔ MG Rd) |
| Silk Board Junction | Electronic City Phase 1 | `metro` | 9.5 | 19.0 | 2.0 | ₹40 | 0.04 | Namma Metro Yellow Line (Electronic City ↔ Silk Board) |
| Whitefield (ITPL) | Indiranagar Metro | `metro` | 14.5 | 27.0 | 2.5 | ₹60 | 0.04 | Namma Metro Purple Line (Indiranagar ↔ ITPL) |
| HSR Layout (27th Main) | Silk Board Junction | `walk` | 2.2 | 25.0 | 3.0 | ₹0 | 0.7 | Walk HSR Layout (27th Main) ↔ Silk Board |
| Kempegowda Airport T1 | Kempegowda Airport T2 | `walk` | 0.7 | 12.0 | 3.0 | ₹0 | 0.3 | BLR Free Inter-Terminal Shuttle / Walkway T1 ↔ T2 |
| Kempegowda Airport T2 | Kempegowda Airport T1 | `walk` | 0.7 | 12.0 | 3.0 | ₹0 | 0.3 | BLR Free Inter-Terminal Shuttle / Walkway T1 ↔ T2 |
| Silk Board Junction | HSR Layout (27th Main) | `walk` | 2.2 | 25.0 | 3.0 | ₹0 | 0.7 | Walk HSR Layout (27th Main) ↔ Silk Board |

## 4. Audited December 2026 Civic Disruption Alerts (`DisruptionAlert`)

| Title | Affected Zones | Affected Modes | Multiplier | Summary |
|---|---|---|---|---|
| Outer Ring Road Blue Line Metro Barricading (Silk Board – Bellandur – Marathahalli) | `marathahalli, bellandur, silk_board` | `cab, auto, bus` | 1.3x | Active BMRCL Phase 2A viaduct/station works narrow ORR carriageways (1.30x road delay). Retain 1.45x ORR Waterlogging only during Monsoon. |
| Ballari Road (UAS–Mekhri) Elevated Corridor & Blue Line Phase 2B Works | `hebbal` | `cab, auto, bus` | 1.2x | BDA elevated corridor & Blue Line Phase 2B works slow Hebbal–Bellary Rd airport approaches (1.20x) for cabs, autos, and KIA buses alike. |
| Namma Metro Purple & Yellow Lines Running Normal Schedule | `whitefield, indiranagar, mg_road, majestic, silk_board, electronic_city` | `metro` | 0.95x | Purple Line (4–6 min peak headway) and Yellow Line (6–7 min peak headway) operating with high schedule stability (0.95x). |
