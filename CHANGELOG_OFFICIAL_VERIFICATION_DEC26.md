# TailRisk Transit — Official Dec 26, 2026 Verification Changelog

> **Git Status:** Changes applied locally only (**NOT pushed to GitHub**, as requested).

## 1. Changes Implemented

### 1.1 Graph Topology & Distance Fixes (`backend/transit/management/commands/seed_bengaluru_data.py`)
1. **Pink Line Distance Fix (`Kalena Agrahara ↔ Jayadeva Hospital`):**
   - Updated from `7.5 km` / `14.0 min` → **`6.2 km` / `11.5 min`** (`₹40`, 6–8 km slab), matching Jayadeva Hospital's actual position before SG Palya.
2. **Yellow→Green Line Direct Link (`Jayadeva Hospital ↔ Majestic Interchange`):**
   - Added bidirectional segment: **`10.1 km`, `21.0 min`, `std = 2.2 min`, `₹60`** (`Namma Metro Yellow→Green Line (Jayadeva ↔ RV Rd ↔ Majestic)`).
   - Eliminates the `+4.8 km` backtracking bug via Silk Board on all Jayadeva and Pink Line northbound trips.
3. **Missing Adjacent-Hub Road Segments Added (Fixes 30–43 km Detours):**
   - `Koramangala (Sony World) ↔ HSR Layout (27th Main)` (`auto`): `4.5 km`, `15.0 min`, `std = 5.0`, **`₹81`**
   - `Electronic City Phase 1 ↔ HSR Layout (27th Main)` (`cab`): `10.5 km`, `30.0 min`, `std = 10.0`, **`₹377`** (incl. `₹65` E-City Elevated toll)
   - `Indiranagar Metro ↔ MG Road Metro` (`auto`): `4.2 km`, `14.0 min`, `std = 4.5`, **`₹76`**
   - `Indiranagar Metro ↔ MG Road Metro` (`bus`): `4.2 km`, `18.0 min`, `std = 5.5`, **`₹20`**
   - `Jayadeva Hospital ↔ MG Road Metro` (`cab`): `8.5 km`, `28.0 min`, `std = 9.5`, **`₹253`**
   - `Jayadeva Hospital ↔ HSR Layout (27th Main)` (`auto`): `4.8 km`, `16.0 min`, `std = 5.0`, **`₹86`**
- Re-seeded DB: **`14 nodes, 180 segments, 30,240 observations, 3 active alerts`**.

### 1.2 Simulator Guardrails & Official Schedule Rules (`backend/transit/services/simulator.py`)
1. **Line-Specific Namma Metro Operating Hours (`is_metro_operational`):**
   - **Purple & Green Lines:** Mon `04:15–23:05`, Tue–Sat `05:00–23:05`, Sun `07:00–23:05`.
   - **Yellow Line:** Mon `05:05–23:55`, Tue–Sat **`06:00–23:55`**, Sun `07:00–23:55`.
   - **Pink Line:** Mon `04:55–22:54`, Tue–Sat **`06:00–22:54`**, Sun `07:00–22:54`.
   - Applied directly per-segment inside `dijkstra` so e.g. at `05:30 AM` on Tuesday, Purple/Green remain available while Yellow/Pink are excluded.
2. **`2.2x` Detour Ratio Cap:**
   - Discards any candidate route whose `total_distance_km > max(1.0, 2.2 * shortest_dist)` (except `metro_multimodal`).
   - Suppresses absurd `53.0 km` Airport T1↔T2 Hebbal detours and any phantom multi-hop detours.
3. **Smart Card / NCMC Discount Calculation (`is_metro_peak_hour`, `calculate_metro_smart_card_fare`):**
   - Computes **5% off** during peak (`Mon–Sat 08:00–12:00 & 16:00–21:00`) and **10% off** off-peak & Sundays, returned in each route payload as `smart_card_savings_inr`.

### 1.3 Tests (`backend/transit/tests.py`)
- Added `test_dec_26_topology_detour_cap_and_line_hours` verifying:
  - Tuesday `05:30 AM` line-specific hours (Purple open, Yellow/Pink closed).
  - `Jayadeva → Majestic` = `10.1 km` (no Silk Board backtracking).
  - `Airport T1 → T2` suppresses `53.0 km` Hebbal detour (`< 2.0 km`).
  - `Koramangala → HSR Layout` = `Direct Auto (₹81)`.
- **Result:** All **15/15** tests pass.

## 2. What Was NOT Changed
1. **Frontend UI display of `smart_card_savings_inr`:** The backend now calculates and returns `smart_card_savings_inr` on every Metro route, but the frontend card layout was kept clean/unchanged to avoid cluttering fare badges.
2. **Verified Accurate Tariffs (Left Unchanged):** BMRCL `₹10–₹90` fare slabs, Auto `₹36 + ₹18/km` (`1.5x` night), Cab `₹115 + ₹28/km + 5% GST + tolls` (`1.10x` night), NHAI tolls (`₹120` Sadahalli, `₹65` E-City), and BMTC Vayu Vajra (`₹200–₹425`).
3. **GitHub Push:** Left local only, as explicitly requested.
