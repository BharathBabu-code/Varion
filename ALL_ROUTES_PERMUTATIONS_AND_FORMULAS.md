# TailRisk Transit — Complete Base Formulas & All 182 Source–Destination Permutations (Corrected Dec 26, 2026)

**Generated:** 26 Dec 2026, 04:55 PM IST  
**Hubs:** 14 Bengaluru `TransitNode` locations | **Ordered Pairs:** 182 (`14 × 13` permutations)  
**Database Segments:** 180 directional `CorridorSegment` records

## 1. Official Dec 26, 2026 Metro Operating Hours & Fares

- **Purple & Green Lines:** Mon `04:15–23:05`, Tue–Sat `05:00–23:05`, Sun `07:00–23:05`.
- **Yellow Line:** Mon `05:05–23:55`, Tue–Sat **`06:00–23:55`**, Sun `07:00–23:55`.
- **Pink Line:** Mon `04:55–22:54`, Tue–Sat **`06:00–22:54`**, Sun `07:00–22:54`.
- **Smart Card / NCMC:** 5% off peak (`Mon–Sat 08:00–12:00 & 16:00–21:00`), 10% off off-peak & Sundays.
- **Detour Guardrail:** Candidate routes exceeding `2.2 × shortest_candidate_distance` are suppressed (except `metro_multimodal`).

## 2. All 182 Ordered Source → Destination Permutations (Live Corrected Engine Output)

> Baseline snapshot: **Tuesday 12:00 PM IST (Weekday Midday), Clear Skies, Active Dec 2026 Alerts Applied**.


### From: Electronic City Phase 1 (`electronic-city`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| HSR Layout (27th Main) | **Direct Cab** | ★ **Direct Cab** (10.5 km, ~30/51m, ₹377) <br> **Namma Metro → Auto** (10.3 km, ~35/44m (+4m wait), ₹85) |
| Hebbal Flyover | **Namma Metro → Auto** | **Cab → BMTC Bus** (32.8 km, ~116/167m (+6m wait), ₹800) <br> ★ **Namma Metro → Auto** (29.6 km, ~82/102m (+4m wait), ₹247) <br> **BMTC Bus → Auto** (32.8 km, ~109/155m (+3m wait), ₹237) |
| Indiranagar Metro | **Direct Namma Metro** | **Cab → BMTC Bus** (22.7 km, ~69/103m (+6m wait), ₹632) <br> ★ **Direct Namma Metro** (27.8 km, ~56/61m, ₹90) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (10.2 km, ~23/26m, ₹60) |
| Kalena Agrahara (Pink Line) | **Direct Cab** | ★ **Direct Cab** (12.0 km, ~27/50m, ₹356) <br> **Direct Namma Metro** (16.4 km, ~35/38m, ₹70) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (55.0 km, ~80/136m, ₹1740) <br> **Direct BMTC Bus** (64.5 km, ~129/169m, ₹425) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (56.5 km, ~103/160m, ₹1784) <br> **Direct BMTC Bus** (66.5 km, ~126/165m, ₹425) |
| Koramangala (Sony World) | **Namma Metro → Auto** | ★ **Namma Metro → Auto** (12.0 km, ~41/52m (+4m wait), ₹116) |
| MG Road Metro | **Direct Namma Metro** | **Direct Cab** (18.5 km, ~45/74m, ₹612) <br> ★ **Direct Namma Metro** (24.1 km, ~50/54m, ₹80) <br> **Auto → Walk → Auto → BMTC Bus** (24.1 km, ~127/163m (+13m wait), ₹339) |
| Majestic Interchange | **Direct Namma Metro** | **Direct Cab** (23.5 km, ~70/110m, ₹765) <br> ★ **Direct Namma Metro** (20.3 km, ~42/46m, ₹80) <br> **Direct BMTC Bus** (23.5 km, ~69/105m, ₹70) |
| Marathahalli (ORR) | **Namma Metro → Auto** | **Cab → BMTC Bus → Auto** (30.5 km, ~105/148m (+10m wait), ₹772) <br> ★ **Namma Metro → Auto** (35.6 km, ~91/109m (+4m wait), ₹230) <br> **Auto → BMTC Bus → Auto** (34.7 km, ~138/193m (+10m wait), ₹343) |
| Silk Board Junction | **Direct Namma Metro** | **Direct Auto** (9.5 km, ~42/62m, ₹171) <br> ★ **Direct Namma Metro** (7.8 km, ~18/20m, ₹40) |
| Whitefield (ITPL) | **Direct Cab** | ★ **Direct Cab** (26.0 km, ~51/100m, ₹768) <br> **Direct Namma Metro** (42.3 km, ~82/87m, ₹90) <br> **Auto → BMTC Bus** (28.5 km, ~106/156m (+6m wait), ₹231) |

### From: HSR Layout (27th Main) (`hsr-layout`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Auto → Namma Metro** | **Direct Cab** (10.5 km, ~36/55m, ₹377) <br> ★ **Auto → Namma Metro** (10.3 km, ~38/46m (+5m wait), ₹85) |
| Hebbal Flyover | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (24.3 km, ~110/145m (+10m wait), ₹288) <br> ★ **Auto → Namma Metro → Auto** (24.3 km, ~84/105m (+8m wait), ₹272) <br> **Auto → BMTC Bus → Auto** (20.4 km, ~83/120m (+10m wait), ₹312) |
| Indiranagar Metro | **Direct Auto** | ★ **Direct Auto** (8.2 km, ~27/43m, ₹148) |
| Jayadeva Hospital Interchange | **Direct Auto** | ★ **Direct Auto** (4.8 km, ~19/29m, ₹86) <br> **Auto → Namma Metro** (4.9 km, ~25/35m (+5m wait), ₹65) |
| Kalena Agrahara (Pink Line) | **Auto → Namma Metro** | ★ **Auto → Namma Metro** (11.1 km, ~37/47m (+5m wait), ₹95) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (43.0 km, ~75/123m, ₹1387) <br> **Direct BMTC Bus** (48.0 km, ~97/130m, ₹315) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (44.5 km, ~99/146m, ₹1431) <br> **Direct BMTC Bus** (50.0 km, ~116/148m, ₹315) |
| Koramangala (Sony World) | **Direct Auto** | ★ **Direct Auto** (4.5 km, ~17/27m, ₹81) |
| MG Road Metro | **Direct Cab** | ★ **Direct Cab** (10.2 km, ~30/55m, ₹303) <br> **Auto → Namma Metro** (18.8 km, ~52/61m (+5m wait), ₹115) <br> **Auto → BMTC Bus** (12.4 km, ~52/73m (+6m wait), ₹168) |
| Majestic Interchange | **Auto → Namma Metro** | **Auto → BMTC Bus** (15.0 km, ~70/94m (+6m wait), ₹121) <br> ★ **Auto → Namma Metro** (15.0 km, ~45/54m (+5m wait), ₹105) |
| Marathahalli (ORR) | **Auto → Namma Metro → Auto** | ★ **Auto → Namma Metro → Auto** (28.9 km, ~89/117m (+9m wait), ₹320) <br> **BMTC Bus → Auto** (23.7 km, ~92/130m (+4m wait), ₹167) |
| Silk Board Junction | **Direct Auto** | ★ **Direct Auto** (2.5 km, ~14/23m, ₹45) |
| Whitefield (ITPL) | **Auto → Namma Metro** | **Direct Cab** (17.5 km, ~52/88m, ₹518) <br> ★ **Auto → Namma Metro** (22.7 km, ~58/74m (+5m wait), ₹208) <br> **Direct BMTC Bus** (17.5 km, ~61/91m, ₹55) |

### From: Hebbal Flyover (`hebbal`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Auto → Namma Metro** | **Auto → BMTC Bus** (32.8 km, ~124/167m (+6m wait), ₹237) <br> ★ **Auto → Namma Metro** (29.6 km, ~84/103m (+5m wait), ₹247) |
| HSR Layout (27th Main) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (20.4 km, ~83/118m (+10m wait), ₹312) <br> ★ **Auto → Namma Metro → Auto** (24.3 km, ~85/106m (+9m wait), ₹272) |
| Indiranagar Metro | **Auto → Namma Metro** | **Auto → BMTC Bus** (12.2 km, ~54/79m (+6m wait), ₹164) <br> ★ **Auto → Namma Metro** (11.7 km, ~42/62m (+5m wait), ₹164) |
| Jayadeva Hospital Interchange | **Auto → Namma Metro** | ★ **Auto → Namma Metro** (19.4 km, ~62/80m (+5m wait), ₹227) |
| Kalena Agrahara (Pink Line) | **Auto → Namma Metro** | **Auto → BMTC Bus → Cab** (44.8 km, ~153/207m (+10m wait), ₹593) <br> ★ **Auto → Namma Metro** (25.6 km, ~74/93m (+5m wait), ₹237) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (24.5 km, ~42/70m, ₹843) <br> **Direct BMTC Bus** (26.5 km, ~62/80m, ₹200) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (26.0 km, ~46/77m, ₹888) <br> **Direct BMTC Bus** (28.5 km, ~68/87m, ₹200) |
| Koramangala (Sony World) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (18.0 km, ~79/112m (+10m wait), ₹268) <br> ★ **Auto → Namma Metro → Auto** (17.5 km, ~67/92m (+9m wait), ₹268) |
| MG Road Metro | **Direct Auto** | ★ **Direct Auto** (8.0 km, ~29/48m, ₹144) |
| Majestic Interchange | **Direct Auto** | ★ **Direct Auto** (9.3 km, ~35/53m, ₹167) <br> **Direct BMTC Bus** (9.3 km, ~42/65m, ₹35) |
| Marathahalli (ORR) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (20.0 km, ~89/128m (+10m wait), ₹304) <br> ★ **Auto → Namma Metro → Auto** (19.5 km, ~76/107m (+9m wait), ₹304) |
| Silk Board Junction | **Auto → Namma Metro** | **Auto → BMTC Bus → Auto** (20.7 km, ~96/136m (+10m wait), ₹317) <br> ★ **Auto → Namma Metro** (21.8 km, ~66/84m (+5m wait), ₹227) |
| Whitefield (ITPL) | **Auto → Namma Metro** | **Auto → BMTC Bus** (27.5 km, ~88/130m (+6m wait), ₹199) <br> ★ **Auto → Namma Metro** (26.2 km, ~67/88m (+5m wait), ₹214) |

### From: Indiranagar Metro (`indiranagar`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (39.8 km, ~145/197m (+10m wait), ₹909) <br> ★ **Direct Namma Metro** (27.8 km, ~58/62m, ₹90) <br> **Auto → BMTC Bus** (39.8 km, ~156/210m (+6m wait), ₹214) |
| HSR Layout (27th Main) | **Direct Auto** | ★ **Direct Auto** (8.2 km, ~26/42m, ₹148) |
| Hebbal Flyover | **Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (25.6 km, ~116/155m (+10m wait), ₹311) <br> ★ **Namma Metro → Auto** (11.7 km, ~38/58m (+4m wait), ₹164) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (17.6 km, ~36/39m, ₹70) <br> **Auto → Namma Metro** (10.9 km, ~48/71m (+5m wait), ₹173) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (30.8 km, ~129/175m (+10m wait), ₹573) <br> ★ **Direct Namma Metro** (23.8 km, ~47/51m, ₹80) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (35.0 km, ~60/100m, ₹1032) <br> **Direct BMTC Bus** (40.0 km, ~101/127m, ₹325) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (36.5 km, ~59/104m, ₹1076) <br> **Direct BMTC Bus** (42.0 km, ~106/133m, ₹325) |
| Koramangala (Sony World) | **Direct Auto** | ★ **Direct Auto** (5.8 km, ~22/34m, ₹104) |
| MG Road Metro | **Direct Namma Metro** | **Direct Auto** (4.2 km, ~15/24m, ₹76) <br> ★ **Direct Namma Metro** (3.7 km, ~7/8m, ₹20) <br> **Direct BMTC Bus** (4.2 km, ~17/28m, ₹20) |
| Majestic Interchange | **Direct Namma Metro** | **Auto → BMTC Bus** (16.3 km, ~76/104m (+6m wait), ₹144) <br> ★ **Direct Namma Metro** (7.5 km, ~14/17m, ₹40) |
| Marathahalli (ORR) | **Direct Auto** | ★ **Direct Auto** (7.8 km, ~30/47m, ₹140) |
| Silk Board Junction | **Direct Namma Metro** | **Direct Auto** (8.5 km, ~38/60m, ₹153) <br> ★ **Direct Namma Metro** (20.0 km, ~40/44m, ₹70) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Direct Cab** (14.8 km, ~42/73m, ₹438) <br> ★ **Direct Namma Metro** (14.5 km, ~26/28m, ₹60) <br> **Direct BMTC Bus** (14.8 km, ~47/72m, ₹45) |

### From: Jayadeva Hospital Interchange (`jayadeva-hospital`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | ★ **Direct Namma Metro** (10.2 km, ~24/26m, ₹60) |
| HSR Layout (27th Main) | **Direct Auto** | ★ **Direct Auto** (4.8 km, ~20/30m, ₹86) <br> **Namma Metro → Auto** (4.9 km, ~24/32m (+4m wait), ₹65) |
| Hebbal Flyover | **Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (24.3 km, ~111/149m (+10m wait), ₹288) <br> ★ **Namma Metro → Auto** (19.4 km, ~60/78m (+4m wait), ₹227) |
| Indiranagar Metro | **Direct Namma Metro** | **Cab → BMTC Bus** (12.7 km, ~52/78m (+6m wait), ₹273) <br> ★ **Direct Namma Metro** (17.6 km, ~35/38m, ₹70) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | ★ **Direct Namma Metro** (6.2 km, ~11/14m, ₹40) |
| Kempegowda Airport T1 | **Cab → BMTC Bus** | ★ **Cab → BMTC Bus** (45.0 km, ~120/156m (+6m wait), ₹558) <br> **Auto → BMTC Bus** (48.0 km, ~138/177m (+6m wait), ₹426) |
| Kempegowda Airport T2 | **Cab → BMTC Bus** | ★ **Cab → BMTC Bus** (47.0 km, ~122/158m (+6m wait), ₹558) <br> **Auto → BMTC Bus** (50.0 km, ~136/172m (+6m wait), ₹426) |
| Koramangala (Sony World) | **Direct Auto** | ★ **Direct Auto** (4.5 km, ~18/28m, ₹81) |
| MG Road Metro | **Direct Namma Metro** | **Direct Cab** (8.5 km, ~27/47m, ₹253) <br> ★ **Direct Namma Metro** (13.9 km, ~28/31m, ₹60) |
| Majestic Interchange | **Direct Namma Metro** | **Auto → BMTC Bus** (15.0 km, ~71/99m (+6m wait), ₹121) <br> ★ **Direct Namma Metro** (10.1 km, ~20/23m, ₹60) |
| Marathahalli (ORR) | **Namma Metro → Auto** | **Cab → BMTC Bus → Auto** (20.5 km, ~88/123m (+10m wait), ₹413) <br> ★ **Namma Metro → Auto** (25.4 km, ~69/87m (+4m wait), ₹210) <br> **Auto → BMTC Bus → Auto** (28.5 km, ~119/167m (+10m wait), ₹253) |
| Silk Board Junction | **Direct Namma Metro** | ★ **Direct Namma Metro** (2.4 km, ~6/7m, ₹20) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Auto → BMTC Bus** (22.3 km, ~88/120m (+6m wait), ₹141) <br> ★ **Direct Namma Metro** (32.1 km, ~60/65m, ₹90) |

### From: Kalena Agrahara (Pink Line) (`kalena-agrahara`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Cab** (12.0 km, ~34/58m, ₹356) <br> ★ **Direct Namma Metro** (16.4 km, ~33/37m, ₹70) |
| HSR Layout (27th Main) | **Namma Metro → Auto** | ★ **Namma Metro → Auto** (11.1 km, ~33/41m (+4m wait), ₹95) |
| Hebbal Flyover | **Namma Metro → Auto** | **Cab → BMTC Bus** (23.8 km, ~90/129m (+6m wait), ₹464) <br> ★ **Namma Metro → Auto** (25.6 km, ~69/87m (+4m wait), ₹237) |
| Indiranagar Metro | **Direct Namma Metro** | **Cab → BMTC Bus → Auto** (30.8 km, ~112/154m (+10m wait), ₹573) <br> ★ **Direct Namma Metro** (23.8 km, ~44/48m, ₹80) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (6.2 km, ~9/12m, ₹40) |
| Kempegowda Airport T1 | **Namma Metro → BMTC Bus** | **Cab → BMTC Bus** (47.5 km, ~117/156m (+6m wait), ₹734) <br> ★ **Namma Metro → BMTC Bus** (49.3 km, ~101/122m (+6m wait), ₹375) |
| Kempegowda Airport T2 | **Namma Metro → Cab** | **Cab → BMTC Bus** (49.5 km, ~112/154m (+6m wait), ₹734) <br> ★ **Namma Metro → Cab** (51.8 km, ~102/138m (+4m wait), ₹1237) |
| Koramangala (Sony World) | **Namma Metro → Auto** | ★ **Namma Metro → Auto** (10.7 km, ~31/41m (+4m wait), ₹121) |
| MG Road Metro | **Direct Namma Metro** | **Cab → BMTC Bus → Auto** (31.8 km, ~122/172m (+10m wait), ₹608) <br> ★ **Direct Namma Metro** (20.1 km, ~37/41m, ₹80) |
| Majestic Interchange | **Direct Namma Metro** | **Direct Cab** (14.5 km, ~44/72m, ₹429) <br> ★ **Direct Namma Metro** (16.3 km, ~30/33m, ₹70) |
| Marathahalli (ORR) | **Namma Metro → Auto** | **Cab → BMTC Bus → Auto** (43.7 km, ~155/214m (+10m wait), ₹606) <br> ★ **Namma Metro → Auto** (31.6 km, ~78/96m (+4m wait), ₹220) |
| Silk Board Junction | **Direct Namma Metro** | ★ **Direct Namma Metro** (8.6 km, ~15/18m, ₹50) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Cab → BMTC Bus** (37.5 km, ~122/169m (+6m wait), ₹494) <br> ★ **Direct Namma Metro** (38.3 km, ~70/74m, ₹90) |

### From: Kempegowda Airport T1 (`airport-t1`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Cab** | ★ **Direct Cab** (55.0 km, ~113/167m, ₹1740) <br> **Direct BMTC Bus** (64.5 km, ~122/161m, ₹425) |
| HSR Layout (27th Main) | **Direct Cab** | ★ **Direct Cab** (43.0 km, ~80/123m, ₹1387) <br> **Direct BMTC Bus** (48.0 km, ~118/147m, ₹315) |
| Hebbal Flyover | **Direct Cab** | ★ **Direct Cab** (24.5 km, ~48/74m, ₹843) <br> **Direct BMTC Bus** (26.5 km, ~65/84m, ₹200) |
| Indiranagar Metro | **Direct Cab** | ★ **Direct Cab** (35.0 km, ~67/105m, ₹1032) <br> **Direct BMTC Bus** (40.0 km, ~106/131m, ₹325) |
| Jayadeva Hospital Interchange | **BMTC Bus → Namma Metro** | **BMTC Bus → Auto** (48.0 km, ~112/151m (+4m wait), ₹426) <br> ★ **BMTC Bus → Namma Metro** (43.1 km, ~86/108m (+5m wait), ₹365) |
| Kalena Agrahara (Pink Line) | **BMTC Bus → Namma Metro** | **BMTC Bus → Cab** (47.5 km, ~111/149m (+4m wait), ₹734) <br> ★ **BMTC Bus → Namma Metro** (49.3 km, ~97/119m (+5m wait), ₹375) |
| Kempegowda Airport T2 | **Direct Walk** | ★ **Direct Walk** (0.7 km, ~11/17m, ₹0) |
| Koramangala (Sony World) | **Direct Cab** | ★ **Direct Cab** (40.0 km, ~79/122m, ₹1299) <br> **Direct BMTC Bus** (45.0 km, ~102/131m, ₹315) |
| MG Road Metro | **Direct Cab** | ★ **Direct Cab** (34.5 km, ~56/92m, ₹1137) <br> **Direct BMTC Bus** (36.5 km, ~84/111m, ₹305) |
| Majestic Interchange | **Direct BMTC Bus** | **Direct Cab** (34.0 km, ~53/95m, ₹1123) <br> ★ **Direct BMTC Bus** (33.0 km, ~59/80m, ₹305) |
| Marathahalli (ORR) | **Direct Cab** | ★ **Direct Cab** (38.0 km, ~77/126m, ₹1120) <br> **Direct BMTC Bus** (44.5 km, ~108/143m, ₹325) |
| Silk Board Junction | **Direct Cab** | ★ **Direct Cab** (42.0 km, ~95/151m, ₹1358) <br> **Direct BMTC Bus** (54.5 km, ~126/168m, ₹380) |
| Whitefield (ITPL) | **Direct Cab** | ★ **Direct Cab** (37.0 km, ~60/100m, ₹1091) <br> **Direct BMTC Bus** (40.5 km, ~106/134m, ₹320) |

### From: Kempegowda Airport T2 (`airport-t2`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Cab** | ★ **Direct Cab** (56.5 km, ~103/155m, ₹1784) <br> **Direct BMTC Bus** (66.5 km, ~121/163m, ₹425) |
| HSR Layout (27th Main) | **Direct Cab** | ★ **Direct Cab** (44.5 km, ~95/143m, ₹1431) <br> **Direct BMTC Bus** (50.0 km, ~109/143m, ₹315) |
| Hebbal Flyover | **Direct Cab** | ★ **Direct Cab** (26.0 km, ~48/75m, ₹888) <br> **Direct BMTC Bus** (28.5 km, ~66/85m, ₹200) |
| Indiranagar Metro | **Direct Cab** | ★ **Direct Cab** (36.5 km, ~65/103m, ₹1076) <br> **Direct BMTC Bus** (42.0 km, ~108/136m, ₹325) |
| Jayadeva Hospital Interchange | **Cab → Namma Metro** | **BMTC Bus → Auto** (50.0 km, ~121/160m (+4m wait), ₹426) <br> ★ **Cab → Namma Metro** (45.6 km, ~94/130m (+5m wait), ₹1227) |
| Kalena Agrahara (Pink Line) | **Cab → Namma Metro** | ★ **Cab → Namma Metro** (51.8 km, ~107/144m (+5m wait), ₹1237) |
| Kempegowda Airport T1 | **Direct Walk** | ★ **Direct Walk** (0.7 km, ~9/14m, ₹0) |
| Koramangala (Sony World) | **Direct Cab** | ★ **Direct Cab** (41.5 km, ~90/134m, ₹1343) <br> **Direct BMTC Bus** (47.0 km, ~109/140m, ₹315) |
| MG Road Metro | **Direct Cab** | ★ **Direct Cab** (36.0 km, ~57/98m, ₹1182) <br> **Direct BMTC Bus** (38.5 km, ~88/115m, ₹305) |
| Majestic Interchange | **Direct BMTC Bus** | **Direct Cab** (35.5 km, ~68/107m, ₹1167) <br> ★ **Direct BMTC Bus** (35.0 km, ~67/90m, ₹305) |
| Marathahalli (ORR) | **Direct Cab** | ★ **Direct Cab** (39.5 km, ~93/145m, ₹1164) <br> **Direct BMTC Bus** (46.5 km, ~102/141m, ₹325) |
| Silk Board Junction | **Direct Cab** | ★ **Direct Cab** (43.5 km, ~104/158m, ₹1402) <br> **Direct BMTC Bus** (56.5 km, ~138/184m, ₹380) |
| Whitefield (ITPL) | **Direct Cab** | ★ **Direct Cab** (38.5 km, ~75/118m, ₹1135) <br> **Direct BMTC Bus** (42.5 km, ~116/144m, ₹320) |

### From: Koramangala (Sony World) (`koramangala`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Auto → Namma Metro** | ★ **Auto → Namma Metro** (12.0 km, ~43/55m (+5m wait), ₹116) |
| HSR Layout (27th Main) | **Direct Auto** | ★ **Direct Auto** (4.5 km, ~16/27m, ₹81) |
| Hebbal Flyover | **Auto → Namma Metro → Auto** | **BMTC Bus → Auto** (19.8 km, ~86/118m (+4m wait), ₹207) <br> ★ **Auto → Namma Metro → Auto** (23.9 km, ~79/103m (+9m wait), ₹308) |
| Indiranagar Metro | **Direct Auto** | ★ **Direct Auto** (5.8 km, ~20/33m, ₹104) |
| Jayadeva Hospital Interchange | **Direct Auto** | ★ **Direct Auto** (4.5 km, ~13/23m, ₹81) |
| Kalena Agrahara (Pink Line) | **Auto → Namma Metro** | ★ **Auto → Namma Metro** (10.7 km, ~30/40m (+5m wait), ₹121) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (40.0 km, ~76/117m, ₹1299) <br> **Direct BMTC Bus** (45.0 km, ~111/143m, ₹315) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (41.5 km, ~75/117m, ₹1343) <br> **Direct BMTC Bus** (47.0 km, ~97/129m, ₹315) |
| MG Road Metro | **Direct Auto** | ★ **Direct Auto** (6.5 km, ~19/32m, ₹117) |
| Majestic Interchange | **Auto → Namma Metro** | **Direct BMTC Bus** (10.5 km, ~47/67m, ₹40) <br> ★ **Auto → Namma Metro** (14.6 km, ~40/51m (+5m wait), ₹141) |
| Marathahalli (ORR) | **Auto → Namma Metro → Auto** | ★ **Auto → Namma Metro → Auto** (26.5 km, ~81/106m (+9m wait), ₹276) <br> **Auto → BMTC Bus → Auto** (26.8 km, ~105/146m (+10m wait), ₹261) |
| Silk Board Junction | **Direct Auto** | ★ **Direct Auto** (4.2 km, ~20/31m, ₹76) |
| Whitefield (ITPL) | **Auto → Namma Metro** | **Direct Cab** (16.0 km, ~60/90m, ₹474) <br> ★ **Auto → Namma Metro** (20.3 km, ~50/63m (+5m wait), ₹164) <br> **Auto → BMTC Bus** (20.6 km, ~74/106m (+6m wait), ₹149) |

### From: MG Road Metro (`mg-road`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Cab** (18.5 km, ~46/81m, ₹612) <br> ★ **Direct Namma Metro** (24.1 km, ~51/55m, ₹80) |
| HSR Layout (27th Main) | **Direct Cab** | ★ **Direct Cab** (10.2 km, ~36/60m, ₹303) <br> **Namma Metro → Auto** (18.8 km, ~51/60m (+3m wait), ₹115) |
| Hebbal Flyover | **Direct Auto** | ★ **Direct Auto** (8.0 km, ~27/48m, ₹144) |
| Indiranagar Metro | **Direct Namma Metro** | **Direct Auto** (4.2 km, ~16/25m, ₹76) <br> ★ **Direct Namma Metro** (3.7 km, ~7/8m, ₹20) <br> **Direct BMTC Bus** (4.2 km, ~18/29m, ₹20) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | **Direct Cab** (8.5 km, ~31/50m, ₹253) <br> ★ **Direct Namma Metro** (13.9 km, ~29/32m, ₹60) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | **Auto → BMTC Bus → Cab** (31.8 km, ~128/180m (+10m wait), ₹608) <br> ★ **Direct Namma Metro** (20.1 km, ~40/44m, ₹80) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (34.5 km, ~51/90m, ₹1137) <br> **Direct BMTC Bus** (36.5 km, ~84/109m, ₹305) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (36.0 km, ~72/108m, ₹1182) <br> **Direct BMTC Bus** (38.5 km, ~86/111m, ₹305) |
| Koramangala (Sony World) | **Direct Auto** | ★ **Direct Auto** (6.5 km, ~20/33m, ₹117) |
| Majestic Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (3.8 km, ~8/9m, ₹20) |
| Marathahalli (ORR) | **Namma Metro → Auto** | ★ **Namma Metro → Auto** (11.5 km, ~42/60m (+3m wait), ₹160) |
| Silk Board Junction | **Direct Namma Metro** | **Direct Cab** (9.8 km, ~51/82m, ₹291) <br> ★ **Direct Namma Metro** (16.3 km, ~33/36m, ₹70) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Direct Cab** (19.5 km, ~43/84m, ₹576) <br> ★ **Direct Namma Metro** (18.2 km, ~32/36m, ₹70) <br> **Direct BMTC Bus** (19.5 km, ~50/80m, ₹55) |

### From: Majestic Interchange (`majestic`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Cab** (23.5 km, ~67/107m, ₹765) <br> ★ **Direct Namma Metro** (20.3 km, ~43/47m, ₹80) <br> **Direct BMTC Bus** (23.5 km, ~80/114m, ₹70) |
| HSR Layout (27th Main) | **Namma Metro → Auto** | **BMTC Bus → Auto** (15.0 km, ~55/84m (+3m wait), ₹121) <br> ★ **Namma Metro → Auto** (15.0 km, ~43/51m (+4m wait), ₹105) |
| Hebbal Flyover | **Direct Auto** | ★ **Direct Auto** (9.3 km, ~36/55m, ₹167) <br> **Direct BMTC Bus** (9.3 km, ~37/60m, ₹35) |
| Indiranagar Metro | **Direct Namma Metro** | **BMTC Bus → Auto** (16.3 km, ~60/89m (+4m wait), ₹144) <br> ★ **Direct Namma Metro** (7.5 km, ~14/16m, ₹40) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | **BMTC Bus → Auto** (15.0 km, ~54/81m (+4m wait), ₹121) <br> ★ **Direct Namma Metro** (10.1 km, ~21/24m, ₹60) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | **Direct Cab** (14.5 km, ~49/77m, ₹429) <br> ★ **Direct Namma Metro** (16.3 km, ~33/36m, ₹70) |
| Kempegowda Airport T1 | **Direct BMTC Bus** | **Direct Cab** (34.0 km, ~74/114m, ₹1123) <br> ★ **Direct BMTC Bus** (33.0 km, ~64/86m, ₹305) |
| Kempegowda Airport T2 | **Direct BMTC Bus** | **Direct Cab** (35.5 km, ~68/105m, ₹1167) <br> ★ **Direct BMTC Bus** (35.0 km, ~61/83m, ₹305) |
| Koramangala (Sony World) | **Direct BMTC Bus** | ★ **Direct BMTC Bus** (10.5 km, ~36/57m, ₹40) <br> **Namma Metro → Auto** (14.6 km, ~43/53m (+4m wait), ₹141) |
| MG Road Metro | **Direct Namma Metro** | ★ **Direct Namma Metro** (3.8 km, ~7/9m, ₹20) |
| Marathahalli (ORR) | **Namma Metro → Auto** | ★ **Namma Metro → Auto** (15.3 km, ~49/66m (+4m wait), ₹180) <br> **BMTC Bus → Auto** (29.2 km, ~101/144m (+4m wait), ₹177) |
| Silk Board Junction | **Direct Namma Metro** | **Direct BMTC Bus** (14.0 km, ~54/88m, ₹50) <br> ★ **Direct Namma Metro** (12.5 km, ~25/28m, ₹60) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Direct Cab** (23.0 km, ~76/119m, ₹679) <br> ★ **Direct Namma Metro** (22.0 km, ~40/43m, ₹80) <br> **Direct BMTC Bus** (23.0 km, ~71/103m, ₹65) |

### From: Marathahalli (ORR) (`marathahalli`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Auto → Namma Metro** | **Auto → BMTC Bus → Cab** (30.5 km, ~109/151m (+10m wait), ₹772) <br> ★ **Auto → Namma Metro** (35.6 km, ~96/116m (+5m wait), ₹230) <br> **Auto → BMTC Bus → Auto** (34.7 km, ~160/218m (+10m wait), ₹343) |
| HSR Layout (27th Main) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus** (23.7 km, ~93/134m (+6m wait), ₹167) <br> ★ **Auto → Namma Metro → Auto** (30.3 km, ~96/120m (+9m wait), ₹255) |
| Hebbal Flyover | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (20.0 km, ~89/127m (+10m wait), ₹304) <br> ★ **Auto → Namma Metro → Auto** (19.5 km, ~77/110m (+8m wait), ₹304) |
| Indiranagar Metro | **Direct Auto** | ★ **Direct Auto** (7.8 km, ~33/52m, ₹140) |
| Jayadeva Hospital Interchange | **Auto → Namma Metro** | **Auto → BMTC Bus → Cab** (20.5 km, ~92/131m (+10m wait), ₹413) <br> ★ **Auto → Namma Metro** (25.4 km, ~75/92m (+5m wait), ₹210) <br> **Auto → BMTC Bus → Auto** (28.5 km, ~116/157m (+10m wait), ₹253) |
| Kalena Agrahara (Pink Line) | **Auto → Namma Metro** | **Auto → BMTC Bus → Cab** (43.7 km, ~155/216m (+10m wait), ₹606) <br> ★ **Auto → Namma Metro** (31.6 km, ~86/106m (+5m wait), ₹220) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (38.0 km, ~84/134m, ₹1120) <br> **Direct BMTC Bus** (44.5 km, ~105/140m, ₹325) |
| Kempegowda Airport T2 | **Direct BMTC Bus** | **Direct Cab** (39.5 km, ~103/153m, ₹1164) <br> ★ **Direct BMTC Bus** (46.5 km, ~108/146m, ₹325) |
| Koramangala (Sony World) | **Auto → Namma Metro → Auto** | **Auto → BMTC Bus → Auto** (18.5 km, ~82/113m (+10m wait), ₹277) <br> ★ **Auto → Namma Metro → Auto** (18.0 km, ~70/95m (+8m wait), ₹277) |
| MG Road Metro | **Auto → Namma Metro** | **Auto → BMTC Bus** (12.0 km, ~57/82m (+6m wait), ₹160) <br> ★ **Auto → Namma Metro** (11.5 km, ~46/63m (+5m wait), ₹160) |
| Majestic Interchange | **Auto → Namma Metro** | **Auto → BMTC Bus** (29.2 km, ~102/146m (+6m wait), ₹177) <br> ★ **Auto → Namma Metro** (15.3 km, ~54/72m (+5m wait), ₹180) |
| Silk Board Junction | **Auto → Namma Metro** | **Auto → BMTC Bus → Cab** (21.8 km, ~114/159m (+10m wait), ₹451) <br> ★ **Auto → Namma Metro** (27.8 km, ~78/98m (+5m wait), ₹210) <br> **Auto → BMTC Bus** (25.2 km, ~115/164m (+6m wait), ₹172) |
| Whitefield (ITPL) | **Direct Auto** | ★ **Direct Auto** (6.2 km, ~29/48m, ₹112) |

### From: Silk Board Junction (`silk-board`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Auto** (9.5 km, ~40/62m, ₹171) <br> ★ **Direct Namma Metro** (7.8 km, ~18/20m, ₹40) |
| HSR Layout (27th Main) | **Direct Auto** | ★ **Direct Auto** (2.5 km, ~14/23m, ₹45) |
| Hebbal Flyover | **Namma Metro → Auto** | **BMTC Bus → Auto** (23.3 km, ~92/133m (+4m wait), ₹217) <br> ★ **Namma Metro → Auto** (21.8 km, ~64/83m (+4m wait), ₹227) <br> **Auto → BMTC Bus → Auto** (20.7 km, ~81/121m (+10m wait), ₹317) |
| Indiranagar Metro | **Direct Auto** | ★ **Direct Auto** (8.5 km, ~26/46m, ₹153) <br> **Direct Namma Metro** (20.0 km, ~39/42m, ₹70) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (2.4 km, ~6/7m, ₹20) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | ★ **Direct Namma Metro** (8.6 km, ~17/20m, ₹50) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (42.0 km, ~97/157m, ₹1358) <br> **Direct BMTC Bus** (54.5 km, ~132/177m, ₹380) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (43.5 km, ~94/156m, ₹1402) <br> **Direct BMTC Bus** (56.5 km, ~123/169m, ₹380) |
| Koramangala (Sony World) | **Direct Auto** | ★ **Direct Auto** (4.2 km, ~19/30m, ₹76) |
| MG Road Metro | **Direct Namma Metro** | **Direct Cab** (9.8 km, ~46/78m, ₹291) <br> ★ **Direct Namma Metro** (16.3 km, ~32/35m, ₹70) <br> **Auto → BMTC Bus** (12.7 km, ~51/78m (+6m wait), ₹173) |
| Majestic Interchange | **Direct Namma Metro** | **Direct BMTC Bus** (14.0 km, ~54/84m, ₹50) <br> ★ **Direct Namma Metro** (12.5 km, ~25/28m, ₹60) |
| Marathahalli (ORR) | **Namma Metro → Auto** | **BMTC Bus → Auto** (25.2 km, ~89/135m (+4m wait), ₹172) <br> ★ **Namma Metro → Auto** (27.8 km, ~73/92m (+4m wait), ₹210) |
| Whitefield (ITPL) | **Direct Namma Metro** | **Direct Cab** (19.0 km, ~60/116m, ₹562) <br> ★ **Direct Namma Metro** (34.5 km, ~65/69m, ₹90) <br> **Direct BMTC Bus** (19.0 km, ~56/94m, ₹60) |

### From: Whitefield (ITPL) (`whitefield`)

| Destination | Recommended Route | Candidate Routes (Mode Path • Dist • Typical P50 / P95 • Transfer • Fare) |
|---|---|---|
| Electronic City Phase 1 | **Direct Namma Metro** | **Direct Cab** (26.0 km, ~78/129m, ₹768) <br> ★ **Direct Namma Metro** (42.3 km, ~83/88m, ₹90) <br> **BMTC Bus → Auto** (28.5 km, ~122/168m (+4m wait), ₹231) |
| HSR Layout (27th Main) | **Namma Metro → Auto** | **Direct Cab** (17.5 km, ~58/93m, ₹518) <br> ★ **Namma Metro → Auto** (22.7 km, ~54/69m (+3m wait), ₹208) <br> **Direct BMTC Bus** (17.5 km, ~56/85m, ₹55) |
| Hebbal Flyover | **Namma Metro → Auto** | **Cab → BMTC Bus** (32.3 km, ~89/145m (+6m wait), ₹714) <br> ★ **Namma Metro → Auto** (26.2 km, ~63/84m (+4m wait), ₹214) <br> **BMTC Bus → Auto** (27.5 km, ~95/136m (+4m wait), ₹199) |
| Indiranagar Metro | **Direct Namma Metro** | **Direct Cab** (14.8 km, ~34/65m, ₹438) <br> ★ **Direct Namma Metro** (14.5 km, ~25/28m, ₹60) <br> **Direct BMTC Bus** (14.8 km, ~48/72m, ₹45) |
| Jayadeva Hospital Interchange | **Direct Namma Metro** | ★ **Direct Namma Metro** (32.1 km, ~61/65m, ₹90) <br> **BMTC Bus → Auto** (22.3 km, ~78/111m (+4m wait), ₹141) |
| Kalena Agrahara (Pink Line) | **Direct Namma Metro** | ★ **Direct Namma Metro** (38.3 km, ~72/77m, ₹90) <br> **Namma Metro → Auto → Namma Metro** (31.6 km, ~88/111m (+9m wait), ₹263) |
| Kempegowda Airport T1 | **Direct Cab** | ★ **Direct Cab** (37.0 km, ~60/101m, ₹1091) <br> **Direct BMTC Bus** (40.5 km, ~106/134m, ₹320) |
| Kempegowda Airport T2 | **Direct Cab** | ★ **Direct Cab** (38.5 km, ~68/110m, ₹1135) <br> **Direct BMTC Bus** (42.5 km, ~108/135m, ₹320) |
| Koramangala (Sony World) | **Namma Metro → Auto** | **Direct Cab** (16.0 km, ~42/79m, ₹474) <br> ★ **Namma Metro → Auto** (20.3 km, ~50/61m (+4m wait), ₹164) <br> **BMTC Bus → Auto** (20.6 km, ~74/105m (+3m wait), ₹149) |
| MG Road Metro | **Direct Namma Metro** | **Direct Cab** (19.5 km, ~52/87m, ₹576) <br> ★ **Direct Namma Metro** (18.2 km, ~32/35m, ₹70) <br> **Direct BMTC Bus** (19.5 km, ~63/92m, ₹55) |
| Majestic Interchange | **Direct Namma Metro** | **Direct Cab** (23.0 km, ~44/91m, ₹679) <br> ★ **Direct Namma Metro** (22.0 km, ~39/43m, ₹80) <br> **Direct BMTC Bus** (23.0 km, ~65/98m, ₹65) |
| Marathahalli (ORR) | **Direct Auto** | ★ **Direct Auto** (6.2 km, ~27/45m, ₹112) |
| Silk Board Junction | **Direct Namma Metro** | **Direct Cab** (19.0 km, ~62/116m, ₹562) <br> ★ **Direct Namma Metro** (34.5 km, ~65/70m, ₹90) <br> **Direct BMTC Bus** (19.0 km, ~76/113m, ₹60) |
