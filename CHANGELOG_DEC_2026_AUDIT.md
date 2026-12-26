# TailRisk Transit — December 26, 2026 Audit Implementation Changelog

> **Git Status:** Changes applied locally only (NOT pushed to GitHub, as requested).

## 1. Changes Implemented

### 1.1 Data & Regulatory Corrections (`backend/transit/management/commands/seed_bengaluru_data.py`)
- **Namma Metro Fare & Distance Fixes:**
  - `Silk Board Junction ↔ Majestic Interchange`: Corrected fare from `₹30` → **`₹60`** (`12.5 km`, BMRCL F6 slab).
  - `Electronic City Phase 1 ↔ Silk Board Junction`: Corrected distance from `9.5 km` → **`7.8 km`** (aligns with `₹40` slab).
- **Namma Metro Pink Line Added (Elevated opened 13 Nov 2026):**
  - Added `TransitNode`: **Jayadeva Hospital Interchange** (`12.9173, 77.5997`) and **Kalena Agrahara (Pink Line)** (`12.8758, 77.5959`).
  - Added Metro links: `Silk Board ↔ Jayadeva Hospital` (`2.4 km`, `6 min`, `₹20`) and `Kalena Agrahara ↔ Jayadeva Hospital` (`7.5 km`, `14 min`, `₹40`), plus Auto feeder `Koramangala ↔ Jayadeva Hospital` (`4.5 km`, `15 min`, `₹81`) and Direct Cabs `Kalena Agrahara ↔ Majestic / Electronic City`.
- **BMTC Vayu Vajra Fare Update (Nov 4 / Dec 4, 2026 revision):**
  - Updated `Electronic City ↔ Kempegowda Airport T1/T2 (KIA-8/8E)` from `₹410` → **`₹425`**.
- **Official Auto-Rickshaw Meter Tariff (1 Aug 2025 RTA):**
  - Replaced inflated static auto fares with `_official_auto_meter_fare(distance_km) = round(36 + max(0, dist - 2) * 18)` (e.g., `HSR ↔ Silk Board 2.5 km` = **`₹45`**, `Koramangala ↔ Silk Board 4.2 km` = **`₹76`**).
- **NICE Road Toll Label Fix:**
  - Removed `NICE/` from `Electronic City ↔ Airport T1/T2` cab labels (now `Direct Cab via ORR–Hebbal`, matching the included Sadahalli `₹120` toll).
- **Blue Line Phase 2A & Metro Alerts Updated:**
  - Updated ORR alert to reflect **trial runs started Nov 2026 & station-finishing works**, moderating multiplier from `1.30x` → **`1.18x`**.
  - Updated Metro alert to include **Pink Line elevated (opened 13 Nov 2026)** and underground trial runs.
- **7-Day × 24-Hour `TravelObservation` Coverage (Fixes Sparsity):**
  - Expanded from 5 buckets × 3 days (`7,020` rows) to **all 7 days × 24 hourly buckets** with weekday/weekend congestion curves (**`27,888` rows**).

### 1.2 Backend, Mathematical & Architectural Fixes (`backend/transit/services/simulator.py`)
- **Unified Non-Additive BMRCL Metro Fare (`calculate_bmrcl_fare`):** Groups consecutive `metro` legs, sums rail distance, and applies one official BMRCL distance-slab fare (capped at **`₹90`**).
- **Dynamic Night Charges & Cab Surge Range (`_calculate_route_fares`):**
  - Auto-rickshaw **`1.5x`** night charge (`22:00–05:00 IST`).
  - Cab **`1.10x`** night charge (`00:00–06:00 IST`).
  - Returns `fare_range_display` (e.g., `₹518 – ₹780`) during peak/rain for cabs.
- **Namma Metro Operating Hours Guardrail (`is_metro_operational`):** Excludes Metro routes outside `05:00–23:00` Mon–Sat and `07:00–23:00` Sun.
- **Synthetic `transfer_wait` Injection (`_sample_transfer_wait`):** Automatically samples mode-switch waiting time (`Uniform(3, 7) + 8% Exp(4)` for Metro, `Uniform(3, 9) + 10% Exp(5)` for Bus, `Uniform(2, 5)` for Auto/Cab) whenever consecutive segments change modes.
- **Correlated Corridor Sampling (Gaussian Copula):** Shares a latent congestion factor `Z_corridor ~ N(0, 1)` (`ρ = 0.60`) across road segments in the same route so multi-hop delays stay positively correlated.
- **Asymmetric Directional / Tidal Rush Hours (`_infer_directional_rush_multiplier`):** Inbound tech hubs peak harder in morning (`08:00–11:00`, `1.35x`); outbound tech hubs peak harder in evening (`17:00–20:00`, `1.38x`).
- **Fixed Delay Risk Formula:** Replaced broken `P(T > p50)` (~always 50%) with `P(T > mean)` and `late_probability_from_planned_start_pct` (`P(T > available_from_start_min)`).
- **Observation Fallback Hierarchy (`_get_base_stats_with_fallback`):** Exact `(day, bucket ± 2)` → weekday/weekend group `(bucket ± 4)` → `base_duration_min * directional_rush_multiplier`.

### 1.3 Frontend & Tests (`frontend/src/components/RouteComparisonCards.jsx`, `frontend/src/App.jsx`, `backend/transit/tests.py`)
- Updated route cards and hero banner to display **`fare_range_display`**, actual **Miss Risk %** (`late_probability_from_planned_start_pct`), and **`transfer_wait_min`**.
- Added unit tests in `backend/transit/tests.py` covering unified BMRCL Metro slabs (`₹80` for `20.3 km`), Pink Line nodes, `₹425` Vayu Vajra fare, `₹45` auto meter fare, synthetic transfer waits, and overnight Metro exclusion (**14/14 tests passed**).

## 2. Items Intentionally NOT Changed (Future Roadmap)
These require paid external API credentials, live historical GPS datasets, or production infrastructure outside this local MVP:
1. **Live Traffic API Polling** (Google Routes / TomTom Traffic Flow API in Celery Beat).
2. **BMTC GTFS-RT Live Bus Tracking** & automated BTP civic-alert web scraping.
3. **PostgreSQL + PostGIS** migration (`ST_DWithin` drop-a-pin hub lookup) and **Redis caching layer**.
4. **Trained LightGBM / CatBoost Quantile Regression** & **Normal-Inverse-Gamma online Bayesian calibration** (requires real collected traffic logs rather than synthetic seeds).
5. **Gemini Function-Calling Agentic Tool Loop** (`resimulate_departure`, `check_rain_sensitivity`, `get_metro_last_train`) and automated CI/CD LLM evaluation suite.
6. **GitHub Push:** Left local as explicitly requested.
