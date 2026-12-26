# TailRisk Transit — Complete Backend Architecture, Calculation Methods & Data Audit

Generated directly from the live codebase and SQLite database (`backend/db.sqlite3`) for verification.

## 1. Project Description & Primary Goals

**TailRisk Transit** is a hyper-local, multi-modal commute reliability predictor built for high-variance traffic cities (anchored on **Bengaluru, India**). Unlike standard map applications that report a single deterministic average travel time, TailRisk Transit models **travel-time variance and worst-case right-tail risk**.

### Primary Goals
1. **Quantify Tail-Risk:** Show commuters both *Typical Time* (`P50`) and *Heavy Traffic / Worst-Case Time* (`P95`) across 5,000 simulated trips so they understand delay risk before leaving.
2. **Multi-Modal Comparison:** Compare **Direct Cab**, **Nearest Metro + Auto/Walk Feeder**, and **BMTC City / Vayu Vajra Airport Buses** side-by-side.
3. **IST-Anchored Departure Planning:** Calculate the exact optimal departure window in **Indian Standard Time (`Asia/Kolkata`)** for a user's Start Time, Arrival Deadline, and Confidence Level (`75%`, `90%`, `98%`), and warn with alternatives if the planned start time is too late.
4. **Cost vs. Time Prioritization:** Let users optimize for *Time & Reliability*, *Balanced (Time + Cost)*, or *Lowest Cost (₹)*.
5. **Weather & Civic Disruption Awareness:** Adjust road delays dynamically using live/forecast regional weather and parsed traffic/civic disruption alerts, plus provide an interactive AI Commute Agent grounded strictly in the calculated numbers.

## 2. Backend Architecture & Security (`backend/`)

### 2.1 Core Stack & Files
- **Framework:** Python 3.14, Django 5.1.15, Django REST Framework (DRF) 3.16.1
- **Numerical Engine:** NumPy 2.5.5, SciPy 1.18.1
- **Validation & HTTP:** Pydantic 2.14.4, `requests` 2.34.2, `django-cors-headers` 4.7.0, `python-dotenv` 1.2.4
- **Async / Database:** Celery 5.5.3 + Redis 5.3.1 (optional for periodic tasks), PostgreSQL (`psycopg` + `dj-database-url`) with automatic **SQLite** fallback (`backend/db.sqlite3`).
- **Key Backend Files:**
  - `backend/tailrisk_project/settings.py` — Security baseline, CORS, DRF throttling, Celery beat schedule, DB config.
  - `backend/tailrisk_project/celery.py` — Celery app initialization.
  - `backend/transit/models.py` — `TransitNode`, `CorridorSegment`, `TravelObservation`, `DisruptionAlert`.
  - `backend/transit/serializers.py` — Input validation (`SimulationRequestSerializer`, `AlertIngestSerializer`, `CommuteChatSerializer`).
  - `backend/transit/views.py` — All REST API endpoints.
  - `backend/transit/services/simulator.py` — Multi-modal Dijkstra graph search & 5,000-iteration vectorized NumPy `MonteCarloEngine`.
  - `backend/transit/services/weather.py` — Open-Meteo live & 7-day hourly forecast client.
  - `backend/transit/services/ai_reasoning.py` — Gemini/OpenAI structured JSON parser, tactical briefing, Q&A agent, and deterministic offline fallback.
  - `backend/transit/services/security.py` — SSRF URL/IP validator, HTML/XSS sanitizer, generic 500 error handler.
  - `backend/transit/tasks.py` — Periodic Celery tasks (`sample_corridor_observations` every 15 min, `deactivate_expired_alerts` every 5 min).
  - `backend/transit/management/commands/seed_bengaluru_data.py` — Database seeder.

### 2.2 API Endpoints (`backend/transit/urls.py`)
| Endpoint | Method | Purpose | Throttling / Security |
|---|---|---|---|
| `/api/health/` | `GET` | Returns service status, hub count, active alert count | Default DRF (`60/min` anon, `120/min` user) |
| `/api/nodes/` | `GET` | Lists all 12 Bengaluru `TransitNode` hubs | Default DRF |
| `/api/simulate/` | `POST` | Runs route discovery, weather lookup, 5,000-run Monte Carlo, and briefing | `SimulationRateThrottle` (`20/min`) + `MAX_MONTE_CARLO_ITERATIONS = 5000` |
| `/api/alerts/` | `GET` | Lists active, non-expired `DisruptionAlert` records | Default DRF |
| `/api/alerts/ingest/` | `POST` | Parses raw alert text or allowlisted HTTPS URL via AI/fallback and stores alert | `AIIngestRateThrottle` (`10/min`), SSRF check, XML delimiters, Pydantic `[0.8, 3.0]` clamp |
| `/api/chat/` | `POST` | Interactive AI Q&A agent fed with live IST time, simulation context & alerts | `AIIngestRateThrottle` (`10/min`), XML delimiters, key redaction regex |

### 2.3 Security Controls Implemented
- **Prompt Injection Defense:** Untrusted alert text and user chat questions are wrapped in `<untrusted_alert_data>` and `<untrusted_user_question>` XML delimiters; LLM outputs are validated against Pydantic schemas (`severity_multiplier` clamped to `[0.8, 3.0]`, zones/modes filtered to strict allowlists) and HTML tags are stripped via `sanitize_plain_text()`.
- **API Key Redaction:** `CommuteAnswer` strips `AIza...` and `sk-...` patterns if ever echoed; keys are loaded strictly via `os.environ` from `.env` (gitignored) and never exposed to the frontend.
- **SSRF Protection:** `validate_external_url()` / `safe_fetch_url()` enforce HTTPS-only, `ALLOWED_FEED_HOSTS` allowlist, DNS resolution check blocking private/loopback/link-local/metadata IPs, 5s timeout, 512 KB response cap, and disabled redirects.
- **Django Baseline:** Explicit `CORS_ALLOWED_ORIGINS`, `HttpOnly` & `SameSite=Lax` cookies, `X_FRAME_OPTIONS = 'DENY'`, and generic 500 responses when `DEBUG=False`.

## 3. Calculation Methods & Rationale (How Every Displayed Feature Is Computed)

### 3.1 Route Discovery (`_find_candidate_routes` in `simulator.py`)
- **Method:** Finds up to 3 contrasting candidate routes using **Dijkstra's shortest-path algorithm** + 1-hop direct lookups:
  1. **Direct Cab:** Prefers a 1-hop direct `cab` segment if available; otherwise shortest `cab`-only path.
  2. **Multi-Modal Metro (`Auto + Namma Metro + Walk`):** Dijkstra over `{"metro", "auto", "walk", "transfer_wait"}` with a `0.45x` edge-weight bonus on `metro` segments so every non-airport pair evaluates a nearest-Metro-station route.
  3. **BMTC Bus:** Prefers a 1-hop direct `bus` segment (city BMTC or Vayu Vajra KIA) if available; otherwise Dijkstra over `{"bus", "auto", "walk", "transfer_wait"}`.
- **Guardrails:** Blocks consecutive road-hail switches (`cab->cab`, `auto->auto`, `cab->auto`, `auto->cab`), blocks using Kempegowda Airport T1/T2 as an intermediate layover for city trips, and blocks `cab -> walk` T1↔T2 detours unless the user's origin is T1/T2.
- **Why:** Ensures every displayed route is physically sensible for real Bengaluru commuters.

### 3.2 Travel Time, Tail-Risk & Weather Delays (`MonteCarloEngine.simulate`)
- **Base Mean & Std Dev:** Queries `TravelObservation` within `±30 min` (`time_bucket ± 2`) on the same `day_of_week` as the planned start time; falls back to `CorridorSegment.base_duration_min` and `base_std_min` if no observations match.
- **Multipliers Applied:**
  - `weather_mult = 1.0 + (weather_factor * segment.weather_sensitivity)` where `clear = 0.0`, `light_drizzle = 0.22`, `heavy_downpour = 0.65`.
  - `alert_mult` = product of `severity_multiplier` for all active `DisruptionAlert`s matching both the segment's origin/destination `zone_tag` and `mode` (capped at `3.0`).
  - `mean_eff = base_mean * weather_mult * alert_mult`
  - `std_eff = base_std * (total_mult ** 1.35)` (bad weather/disruptions widen variance nonlinearly).
- **5,000-Iteration Vectorized Sampling:**
  - **Road (`cab`, `auto`, `bus`):** Sampled from a **Log-Normal** distribution (`mu = ln(mean_eff) - 0.5*sigma^2`, `sigma^2 = ln(1 + std_eff^2 / mean_eff^2)`). *Why:* Road congestion in Bengaluru is right-skewed—trips rarely finish much faster than average, but gridlock creates a long right tail.
  - **Namma Metro (`metro`):** Sampled from a tight **Gamma** distribution (`std_tight = std_eff * 0.75`). *Why:* Grade-separated rail has bounded dwell/headway variance and near-zero weather sensitivity (`0.03–0.04`).
  - **Walk (`walk`):** Sampled from a **Gamma** distribution.
  - **Transfer Wait (`transfer_wait`):** Uniform wait + 8% missed-connection Exponential tail.
- **Displayed Metrics Computed from the 5,000 Samples:**
  - **Typical Time (`p50_min`):** 50th percentile (median) of summed segment samples.
  - **Heavy Traffic Time (`p95_min`):** 95th percentile (worst-case 1-in-20 day).
  - **Weather Delay (`weather_delay_min`):** `max(0, p50_with_weather - p50_clear_baseline)`.
  - **Safety Buffer (`target_buffer_min`):** 75th (`aggressive`), 90th (`balanced`), or 98th (`zero_risk`) percentile.
  - **Leave By (IST):** `hard_deadline_ist - timedelta(minutes=target_buffer_min)` (with a 10-min optimal window).
  - **Delay Risk % (`late_probability_on_average_departure_pct`):** Percentage of the 5,000 runs exceeding `p50_min`.
  - **Schedule Status:** Compares `available_from_start_min = hard_deadline - planned_departure` against `target_buffer_min` to flag `ON_TRACK`, `START_TIME_TOO_LATE` (suggesting fitting alternatives or earlier departure), or `ALREADY_LATE`.

### 3.3 Priority Ranking & Fare Calculation
- **Fare (`total_cost_inr`):** Sum of static `base_cost_inr` across all segments in the route (anchored to Dec 2026 official tariffs + non-surge app-auto estimates + 2026 NHAI tolls; no live Uber/Ola surge API).
- **Ranking (`priority_mode`):**
  - `time_reliability`: Minimizes `0.55 * p50_min + 0.30 * target_buffer_min + 0.15 * p95_min`.
  - `balanced`: Minimizes `0.55 * (p50_min / max_time) + 0.45 * (total_cost_inr / max_cost)`.
  - `lowest_cost`: Minimizes `(total_cost_inr, p50_min)`.

## 4. External API Calls & Dependencies

| Dependency / API | Purpose | How Achieved | Key Required? | Fallback Behavior |
|---|---|---|---|---|
| **Open-Meteo API** (`api.open-meteo.com/v1/forecast`) | Live current weather & 7-day hourly forecast for Bengaluru hubs | Backend `fetch_region_weather()` via SSRF-validated `requests.get`, 5s timeout | **No** (100% free) | Falls back to `Clear Skies (25.0°C)` if offline |
| **Google Gemini API** (`generativelanguage.googleapis.com`) | Optional LLM alert parsing, tactical briefing, and AI chat Q&A | Backend `_call_llm_json()` via `requests.post` with `GEMINI_API_KEY` from `.env`, 5s timeout | **Optional** (`GEMINI_API_KEY`) | Uses deterministic keyword/rule engine offline |
| **OpenAI API** (`api.openai.com`) | Optional secondary LLM provider if `OPENAI_API_KEY` is set | Backend `_call_llm_json()` with `OPENAI_API_KEY` from `.env`, 5s timeout | **Optional** (`OPENAI_API_KEY`) | Uses deterministic keyword/rule engine offline |
| **OpenStreetMap Tiles** (`tile.openstreetmap.org`) | Interactive & full-screen map tiles in Leaflet | Frontend `CorridorMap.jsx` `<TileLayer>` + CSS dark filter | **No** (100% free) | N/A |
| **Google Fonts** (`fonts.googleapis.com`) | `DM Sans` and `Outfit` typography | Loaded in `frontend/index.html` | **No** | Falls back to system sans-serif |
| **Celery + Redis** | Optional periodic 15-min observation sampling & 5-min alert expiry | Configured in `settings.py` & `tasks.py` | **Optional** (local Redis) | On-demand seeding & query-time expiry filtering |
| **SQLite / PostgreSQL** | Persistent storage for hubs, segments, observations, alerts | `DATABASE_URL` env var -> Postgres; empty -> `backend/db.sqlite3` | **No** (SQLite built-in) | SQLite default |

## 5. Actual Saved Data in the Database (`backend/db.sqlite3`)

### 5.1 How the Saved Data Was Sourced & Bootstrapped
- **Official Records (Dec 2026):** BMRCL Metro fare slabs (9 Feb 2025; ₹10–₹90), Yellow Line opening (11 Aug 2025), BMTC Vayu Vajra Form 3 (17 Sept 2026) & Nov 4 2026 fare revision, Bengaluru Urban DTA Auto tariff (1 Aug 2025), Karnataka Uniform Taxi Tariff (Feb 2024) + 5% GST, NHAI Sadahalli (₹120) & E-City Elevated (₹65) tolls, and verified Hebbal Flyover coordinates.
- **Synthetic / Estimated Fields:** Off-peak driving durations, statistical standard deviations (`base_std_min`), weather sensitivity coefficients, and 7,020 `TravelObservation` rows (3 seeded samples × 5 time buckets `[09:00, 10:00, 12:00, 18:00, 19:00]` × 3 days `[Mon, Wed, Fri]` across all 156 segments, with `1.28x` rush-hour multiplier on road modes at `09:00, 10:00, 18:00, 19:00`).

### 5.2 All 12 Saved `TransitNode` Records

| ID | Name | Slug | Zone Tag | Hub Type | Latitude | Longitude | Description |
|---|---|---|---|---|---|---|---|
| 1 | Silk Board Junction | `silk-board` | `silk_board` | `junction` | 12.9177 | 77.6238 | Central Silk Board Yellow Line Metro (operational) & ORR KIA-8 hub |
| 2 | HSR Layout (27th Main) | `hsr-layout` | `hsr_layout` | `residential` | 12.9121 | 77.6446 | Nearest metro: Bommanahalli/Central Silk Board; KIA-7A airport bus |
| 3 | Indiranagar Metro | `indiranagar` | `indiranagar` | `metro_hub` | 12.9784 | 77.6408 | Purple Line Metro & Vayu Vajra KIA-4/4A hub |
| 4 | MG Road Metro | `mg-road` | `mg_road` | `metro_hub` | 12.9756 | 77.6066 | Purple Line Metro (CBD) & KIA-7A Manipal Centre stop |
| 5 | Whitefield (ITPL) | `whitefield` | `whitefield` | `tech_park` | 12.985 | 77.7366 | ITPL & Pattandur Agrahara Purple Line Metro (12 hops from Indiranagar) |
| 6 | Electronic City Phase 1 | `electronic-city` | `electronic_city` | `tech_park` | 12.8452 | 77.6602 | Yellow Line Metro (Electronic City Stn) & Vayu Vajra KIA-8/8E |
| 7 | Hebbal Flyover | `hebbal` | `hebbal` | `junction` | 13.0425 | 77.5908 | Verified NH-44 Hebbal Flyover junction (loops opened Aug 2025 & Jan 2026) |
| 8 | Kempegowda Airport T1 | `airport-t1` | `airport_t1` | `airport` | 13.1986 | 77.7066 | BLR Domestic Terminal T1 (App-cab pickup at P3/P4; 550-700m walk/shuttle) |
| 9 | Kempegowda Airport T2 | `airport-t2` | `airport_t2` | `airport` | 13.1995 | 77.7102 | BLR Terminal T2 (2.1km loop; free 24x7 shuttle from T1 every 5-10 min) |
| 10 | Koramangala (Sony World) | `koramangala` | `koramangala` | `residential` | 12.9352 | 77.6245 | 80ft Rd Junction; served directly by Vayu Vajra KIA-7A |
| 11 | Marathahalli (ORR) | `marathahalli` | `marathahalli` | `junction` | 12.9592 | 77.6974 | Kalamandira / Marathahalli Bridge on ORR (Blue Line Phase 2A works) |
| 12 | Majestic Interchange | `majestic` | `majestic` | `metro_hub` | 12.9757 | 77.5728 | Nadaprabhu Kempegowda Metro Interchange (Purple ↔ Green) & KIA-9 hub |

### 5.3 All 156 Saved `CorridorSegment` Records

| ID | Origin | Destination | Mode | Dist (km) | Base Time (min) | Std Dev (min) | Fare (₹) | Weather Sens. | Label |
|---|---|---|---|---|---|---|---|---|---|
| 593 | HSR Layout (27th Main) | Silk Board Junction | `auto` | 2.5 | 10.0 | 3.5 | ₹65 | 0.85 | Auto Feeder HSR (27th Main) ↔ Silk Board Metro |
| 594 | Silk Board Junction | HSR Layout (27th Main) | `auto` | 2.5 | 10.0 | 3.5 | ₹65 | 0.85 | Auto Feeder HSR (27th Main) ↔ Silk Board Metro |
| 595 | HSR Layout (27th Main) | Indiranagar Metro | `auto` | 8.2 | 26.0 | 8.0 | ₹165 | 0.95 | Auto via 100ft Rd / Ejipura |
| 596 | Indiranagar Metro | HSR Layout (27th Main) | `auto` | 8.2 | 26.0 | 8.0 | ₹165 | 0.95 | Auto via 100ft Rd / Ejipura |
| 597 | Silk Board Junction | Indiranagar Metro | `auto` | 8.5 | 28.0 | 9.0 | ₹170 | 1.0 | Auto via Inner Ring Rd |
| 598 | Indiranagar Metro | Silk Board Junction | `auto` | 8.5 | 28.0 | 9.0 | ₹170 | 1.0 | Auto via Inner Ring Rd |
| 599 | Koramangala (Sony World) | Silk Board Junction | `auto` | 4.2 | 14.0 | 4.5 | ₹95 | 0.9 | Auto Feeder Koramangala ↔ Silk Board Metro |
| 600 | Silk Board Junction | Koramangala (Sony World) | `auto` | 4.2 | 14.0 | 4.5 | ₹95 | 0.9 | Auto Feeder Koramangala ↔ Silk Board Metro |
| 601 | Koramangala (Sony World) | Indiranagar Metro | `auto` | 5.8 | 19.0 | 6.0 | ₹120 | 0.9 | Auto via Domlur Flyover |
| 602 | Indiranagar Metro | Koramangala (Sony World) | `auto` | 5.8 | 19.0 | 6.0 | ₹120 | 0.9 | Auto via Domlur Flyover |
| 603 | Koramangala (Sony World) | MG Road Metro | `auto` | 6.5 | 21.0 | 6.5 | ₹135 | 0.9 | Auto via Richmond / Residency Rd |
| 604 | MG Road Metro | Koramangala (Sony World) | `auto` | 6.5 | 21.0 | 6.5 | ₹135 | 0.9 | Auto via Richmond / Residency Rd |
| 605 | Marathahalli (ORR) | Whitefield (ITPL) | `auto` | 6.2 | 22.0 | 7.5 | ₹130 | 1.0 | Auto via Kundalahalli Gate |
| 606 | Whitefield (ITPL) | Marathahalli (ORR) | `auto` | 6.2 | 22.0 | 7.5 | ₹130 | 1.0 | Auto via Kundalahalli Gate |
| 607 | Marathahalli (ORR) | Indiranagar Metro | `auto` | 7.8 | 25.0 | 7.5 | ₹155 | 0.95 | Auto via HAL Old Airport Rd |
| 608 | Indiranagar Metro | Marathahalli (ORR) | `auto` | 7.8 | 25.0 | 7.5 | ₹155 | 0.95 | Auto via HAL Old Airport Rd |
| 609 | Electronic City Phase 1 | Silk Board Junction | `auto` | 9.5 | 32.0 | 9.5 | ₹190 | 0.9 | Auto via Hosur Rd (Surface) |
| 610 | Silk Board Junction | Electronic City Phase 1 | `auto` | 9.5 | 32.0 | 9.5 | ₹190 | 0.9 | Auto via Hosur Rd (Surface) |
| 611 | Hebbal Flyover | MG Road Metro | `auto` | 8.0 | 25.0 | 8.0 | ₹160 | 0.95 | Auto via Mekhri Circle / Ballari Rd |
| 612 | MG Road Metro | Hebbal Flyover | `auto` | 8.0 | 25.0 | 8.0 | ₹160 | 0.95 | Auto via Mekhri Circle / Ballari Rd |
| 613 | Hebbal Flyover | Majestic Interchange | `auto` | 9.3 | 27.0 | 7.5 | ₹185 | 0.95 | Auto via Sankey Tank / Bellary Rd |
| 614 | Majestic Interchange | Hebbal Flyover | `auto` | 9.3 | 27.0 | 7.5 | ₹185 | 0.95 | Auto via Sankey Tank / Bellary Rd |
| 677 | Hebbal Flyover | Kempegowda Airport T1 | `bus` | 26.5 | 48.0 | 8.0 | ₹200 | 0.65 | BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T1) |
| 678 | Kempegowda Airport T1 | Hebbal Flyover | `bus` | 26.5 | 48.0 | 8.0 | ₹200 | 0.65 | BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T1) |
| 679 | Hebbal Flyover | Kempegowda Airport T2 | `bus` | 28.5 | 52.0 | 8.5 | ₹200 | 0.65 | BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T2) |
| 680 | Kempegowda Airport T2 | Hebbal Flyover | `bus` | 28.5 | 52.0 | 8.5 | ₹200 | 0.65 | BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T2) |
| 681 | Whitefield (ITPL) | Kempegowda Airport T1 | `bus` | 40.5 | 96.0 | 15.5 | ₹320 | 0.8 | BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T1) |
| 682 | Kempegowda Airport T1 | Whitefield (ITPL) | `bus` | 40.5 | 96.0 | 15.5 | ₹320 | 0.8 | BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T1) |
| 683 | Whitefield (ITPL) | Kempegowda Airport T2 | `bus` | 42.5 | 100.0 | 16.0 | ₹320 | 0.8 | BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T2) |
| 684 | Kempegowda Airport T2 | Whitefield (ITPL) | `bus` | 42.5 | 100.0 | 16.0 | ₹320 | 0.8 | BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T2) |
| 685 | MG Road Metro | Kempegowda Airport T1 | `bus` | 36.5 | 79.0 | 13.5 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T1) |
| 686 | Kempegowda Airport T1 | MG Road Metro | `bus` | 36.5 | 79.0 | 13.5 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T1) |
| 687 | MG Road Metro | Kempegowda Airport T2 | `bus` | 38.5 | 84.0 | 14.0 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T2) |
| 688 | Kempegowda Airport T2 | MG Road Metro | `bus` | 38.5 | 84.0 | 14.0 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T2) |
| 689 | Koramangala (Sony World) | Kempegowda Airport T1 | `bus` | 45.0 | 97.0 | 16.5 | ₹315 | 0.8 | BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T1) |
| 690 | Kempegowda Airport T1 | Koramangala (Sony World) | `bus` | 45.0 | 97.0 | 16.5 | ₹315 | 0.8 | BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T1) |
| 691 | Koramangala (Sony World) | Kempegowda Airport T2 | `bus` | 47.0 | 102.0 | 17.0 | ₹315 | 0.8 | BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T2) |
| 692 | Kempegowda Airport T2 | Koramangala (Sony World) | `bus` | 47.0 | 102.0 | 17.0 | ₹315 | 0.8 | BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T2) |
| 693 | Indiranagar Metro | Kempegowda Airport T1 | `bus` | 40.0 | 93.0 | 14.5 | ₹325 | 0.78 | BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T1) |
| 694 | Kempegowda Airport T1 | Indiranagar Metro | `bus` | 40.0 | 93.0 | 14.5 | ₹325 | 0.78 | BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T1) |
| 695 | Indiranagar Metro | Kempegowda Airport T2 | `bus` | 42.0 | 98.0 | 15.0 | ₹325 | 0.78 | BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T2) |
| 696 | Kempegowda Airport T2 | Indiranagar Metro | `bus` | 42.0 | 98.0 | 15.0 | ₹325 | 0.78 | BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T2) |
| 697 | HSR Layout (27th Main) | Kempegowda Airport T1 | `bus` | 48.0 | 105.0 | 17.5 | ₹315 | 0.85 | BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T1) |
| 698 | Kempegowda Airport T1 | HSR Layout (27th Main) | `bus` | 48.0 | 105.0 | 17.5 | ₹315 | 0.85 | BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T1) |
| 699 | HSR Layout (27th Main) | Kempegowda Airport T2 | `bus` | 50.0 | 110.0 | 18.0 | ₹315 | 0.85 | BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T2) |
| 700 | Kempegowda Airport T2 | HSR Layout (27th Main) | `bus` | 50.0 | 110.0 | 18.0 | ₹315 | 0.85 | BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T2) |
| 701 | Silk Board Junction | Kempegowda Airport T1 | `bus` | 54.5 | 100.0 | 18.5 | ₹380 | 0.85 | BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T1) |
| 702 | Kempegowda Airport T1 | Silk Board Junction | `bus` | 54.5 | 100.0 | 18.5 | ₹380 | 0.85 | BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T1) |
| 703 | Silk Board Junction | Kempegowda Airport T2 | `bus` | 56.5 | 104.0 | 19.0 | ₹380 | 0.85 | BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T2) |
| 704 | Kempegowda Airport T2 | Silk Board Junction | `bus` | 56.5 | 104.0 | 19.0 | ₹380 | 0.85 | BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T2) |
| 705 | Marathahalli (ORR) | Kempegowda Airport T1 | `bus` | 44.5 | 79.0 | 15.5 | ₹325 | 0.82 | BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T1) |
| 706 | Kempegowda Airport T1 | Marathahalli (ORR) | `bus` | 44.5 | 79.0 | 15.5 | ₹325 | 0.82 | BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T1) |
| 707 | Marathahalli (ORR) | Kempegowda Airport T2 | `bus` | 46.5 | 83.0 | 16.0 | ₹325 | 0.82 | BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T2) |
| 708 | Kempegowda Airport T2 | Marathahalli (ORR) | `bus` | 46.5 | 83.0 | 16.0 | ₹325 | 0.82 | BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T2) |
| 709 | Electronic City Phase 1 | Kempegowda Airport T1 | `bus` | 64.5 | 116.0 | 21.0 | ₹410 | 0.88 | BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T1) |
| 710 | Kempegowda Airport T1 | Electronic City Phase 1 | `bus` | 64.5 | 116.0 | 21.0 | ₹410 | 0.88 | BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T1) |
| 711 | Electronic City Phase 1 | Kempegowda Airport T2 | `bus` | 66.5 | 120.0 | 22.0 | ₹410 | 0.88 | BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T2) |
| 712 | Kempegowda Airport T2 | Electronic City Phase 1 | `bus` | 66.5 | 120.0 | 22.0 | ₹410 | 0.88 | BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T2) |
| 713 | Majestic Interchange | Kempegowda Airport T1 | `bus` | 33.0 | 60.0 | 11.5 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-9 (Majestic ↔ T1) |
| 714 | Kempegowda Airport T1 | Majestic Interchange | `bus` | 33.0 | 60.0 | 11.5 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-9 (Majestic ↔ T1) |
| 715 | Majestic Interchange | Kempegowda Airport T2 | `bus` | 35.0 | 65.0 | 12.0 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-9 (Majestic ↔ T2) |
| 716 | Kempegowda Airport T2 | Majestic Interchange | `bus` | 35.0 | 65.0 | 12.0 | ₹305 | 0.75 | BMTC Vayu Vajra KIA-9 (Majestic ↔ T2) |
| 717 | Electronic City Phase 1 | Majestic Interchange | `bus` | 23.5 | 68.0 | 18.0 | ₹70 | 0.95 | BMTC Vajra V-356C / 356C (Electronic City ↔ Majestic) |
| 718 | Majestic Interchange | Electronic City Phase 1 | `bus` | 23.5 | 68.0 | 18.0 | ₹70 | 0.95 | BMTC Vajra V-356C / 356C (Electronic City ↔ Majestic) |
| 719 | Silk Board Junction | Majestic Interchange | `bus` | 14.0 | 45.0 | 13.0 | ₹50 | 0.9 | BMTC 356C / G-3 (Silk Board ↔ Majestic) |
| 720 | Majestic Interchange | Silk Board Junction | `bus` | 14.0 | 45.0 | 13.0 | ₹50 | 0.9 | BMTC 356C / G-3 (Silk Board ↔ Majestic) |
| 721 | Silk Board Junction | Whitefield (ITPL) | `bus` | 19.0 | 58.0 | 16.0 | ₹60 | 1.0 | BMTC 500D / 500CA (ORR Silk Board ↔ ITPL) |
| 722 | Whitefield (ITPL) | Silk Board Junction | `bus` | 19.0 | 58.0 | 16.0 | ₹60 | 1.0 | BMTC 500D / 500CA (ORR Silk Board ↔ ITPL) |
| 723 | HSR Layout (27th Main) | Whitefield (ITPL) | `bus` | 17.5 | 55.0 | 15.0 | ₹55 | 0.95 | BMTC 500D / 500CA (HSR ↔ ITPL) |
| 724 | Whitefield (ITPL) | HSR Layout (27th Main) | `bus` | 17.5 | 55.0 | 15.0 | ₹55 | 0.95 | BMTC 500D / 500CA (HSR ↔ ITPL) |
| 725 | Indiranagar Metro | Whitefield (ITPL) | `bus` | 14.8 | 45.0 | 13.0 | ₹45 | 0.9 | BMTC 335E / 500F (Indiranagar ↔ ITPL) |
| 726 | Whitefield (ITPL) | Indiranagar Metro | `bus` | 14.8 | 45.0 | 13.0 | ₹45 | 0.9 | BMTC 335E / 500F (Indiranagar ↔ ITPL) |
| 727 | MG Road Metro | Whitefield (ITPL) | `bus` | 19.5 | 56.0 | 15.0 | ₹55 | 0.95 | BMTC 335E (MG Rd ↔ ITPL) |
| 728 | Whitefield (ITPL) | MG Road Metro | `bus` | 19.5 | 56.0 | 15.0 | ₹55 | 0.95 | BMTC 335E (MG Rd ↔ ITPL) |
| 729 | Majestic Interchange | Whitefield (ITPL) | `bus` | 23.0 | 66.0 | 17.0 | ₹65 | 0.95 | BMTC 335E / 500C (Majestic ↔ ITPL) |
| 730 | Whitefield (ITPL) | Majestic Interchange | `bus` | 23.0 | 66.0 | 17.0 | ₹65 | 0.95 | BMTC 335E / 500C (Majestic ↔ ITPL) |
| 731 | Koramangala (Sony World) | Majestic Interchange | `bus` | 10.5 | 36.0 | 11.0 | ₹40 | 0.9 | BMTC G-4 / 171 (Koramangala ↔ Majestic) |
| 732 | Majestic Interchange | Koramangala (Sony World) | `bus` | 10.5 | 36.0 | 11.0 | ₹40 | 0.9 | BMTC G-4 / 171 (Koramangala ↔ Majestic) |
| 733 | Hebbal Flyover | Majestic Interchange | `bus` | 9.3 | 30.0 | 9.0 | ₹35 | 0.85 | BMTC 284 / 401 (Hebbal ↔ Majestic) |
| 734 | Majestic Interchange | Hebbal Flyover | `bus` | 9.3 | 30.0 | 9.0 | ₹35 | 0.85 | BMTC 284 / 401 (Hebbal ↔ Majestic) |
| 615 | HSR Layout (27th Main) | Whitefield (ITPL) | `cab` | 17.5 | 52.0 | 19.0 | ₹518 | 1.25 | Direct Cab via ORR Bellandur–Marathahalli |
| 616 | Whitefield (ITPL) | HSR Layout (27th Main) | `cab` | 17.5 | 52.0 | 19.0 | ₹518 | 1.25 | Direct Cab via ORR Bellandur–Marathahalli |
| 617 | Silk Board Junction | Whitefield (ITPL) | `cab` | 19.0 | 58.0 | 22.0 | ₹562 | 1.35 | Direct Cab via ORR (Silk Board ↔ ITPL) |
| 618 | Whitefield (ITPL) | Silk Board Junction | `cab` | 19.0 | 58.0 | 22.0 | ₹562 | 1.35 | Direct Cab via ORR (Silk Board ↔ ITPL) |
| 619 | Koramangala (Sony World) | Whitefield (ITPL) | `cab` | 16.0 | 48.0 | 16.5 | ₹474 | 1.2 | Direct Cab via HAL–Marathahalli |
| 620 | Whitefield (ITPL) | Koramangala (Sony World) | `cab` | 16.0 | 48.0 | 16.5 | ₹474 | 1.2 | Direct Cab via HAL–Marathahalli |
| 621 | Indiranagar Metro | Whitefield (ITPL) | `cab` | 14.8 | 42.0 | 15.0 | ₹438 | 1.2 | Direct Cab via Old Madras Rd / KR Puram |
| 622 | Whitefield (ITPL) | Indiranagar Metro | `cab` | 14.8 | 42.0 | 15.0 | ₹438 | 1.2 | Direct Cab via Old Madras Rd / KR Puram |
| 623 | MG Road Metro | Whitefield (ITPL) | `cab` | 19.5 | 54.0 | 18.5 | ₹576 | 1.25 | Direct Cab via Old Airport Rd |
| 624 | Whitefield (ITPL) | MG Road Metro | `cab` | 19.5 | 54.0 | 18.5 | ₹576 | 1.25 | Direct Cab via Old Airport Rd |
| 625 | Electronic City Phase 1 | Whitefield (ITPL) | `cab` | 26.0 | 68.0 | 24.0 | ₹768 | 1.3 | Direct Cab via ORR / Sarjapur |
| 626 | Whitefield (ITPL) | Electronic City Phase 1 | `cab` | 26.0 | 68.0 | 24.0 | ₹768 | 1.3 | Direct Cab via ORR / Sarjapur |
| 627 | Electronic City Phase 1 | MG Road Metro | `cab` | 18.5 | 48.0 | 16.0 | ₹612 | 1.15 | Direct Cab via Hosur Rd Elevated (incl. ₹65 toll) |
| 628 | MG Road Metro | Electronic City Phase 1 | `cab` | 18.5 | 48.0 | 16.0 | ₹612 | 1.15 | Direct Cab via Hosur Rd Elevated (incl. ₹65 toll) |
| 629 | Electronic City Phase 1 | Majestic Interchange | `cab` | 23.5 | 60.0 | 20.0 | ₹765 | 1.2 | Direct Cab via Hosur Rd Elevated–Lalbagh (incl. ₹65 toll) |
| 630 | Majestic Interchange | Electronic City Phase 1 | `cab` | 23.5 | 60.0 | 20.0 | ₹765 | 1.2 | Direct Cab via Hosur Rd Elevated–Lalbagh (incl. ₹65 toll) |
| 631 | HSR Layout (27th Main) | MG Road Metro | `cab` | 10.2 | 34.0 | 12.0 | ₹303 | 1.1 | Direct Cab via Koramangala–Richmond Rd |
| 632 | MG Road Metro | HSR Layout (27th Main) | `cab` | 10.2 | 34.0 | 12.0 | ₹303 | 1.1 | Direct Cab via Koramangala–Richmond Rd |
| 633 | MG Road Metro | Silk Board Junction | `cab` | 9.8 | 35.0 | 13.0 | ₹291 | 1.15 | Direct Cab via Adugodi–Hosur Rd |
| 634 | Silk Board Junction | MG Road Metro | `cab` | 9.8 | 35.0 | 13.0 | ₹291 | 1.15 | Direct Cab via Adugodi–Hosur Rd |
| 635 | Majestic Interchange | Whitefield (ITPL) | `cab` | 23.0 | 64.0 | 22.0 | ₹679 | 1.25 | Direct Cab via KR Puram |
| 636 | Whitefield (ITPL) | Majestic Interchange | `cab` | 23.0 | 64.0 | 22.0 | ₹679 | 1.25 | Direct Cab via KR Puram |
| 637 | Hebbal Flyover | Kempegowda Airport T1 | `cab` | 24.5 | 35.0 | 11.0 | ₹843 | 1.1 | Cab via NH44 Airport Expressway (incl. ₹120 toll) |
| 638 | Kempegowda Airport T1 | Hebbal Flyover | `cab` | 24.5 | 35.0 | 11.0 | ₹843 | 1.1 | Cab via NH44 Airport Expressway (incl. ₹120 toll) |
| 639 | Hebbal Flyover | Kempegowda Airport T2 | `cab` | 26.0 | 39.0 | 11.5 | ₹888 | 1.1 | Cab via NH44 Airport Expressway T2 (incl. ₹120 toll) |
| 640 | Kempegowda Airport T2 | Hebbal Flyover | `cab` | 26.0 | 39.0 | 11.5 | ₹888 | 1.1 | Cab via NH44 Airport Expressway T2 (incl. ₹120 toll) |
| 641 | HSR Layout (27th Main) | Kempegowda Airport T1 | `cab` | 43.0 | 78.0 | 24.0 | ₹1387 | 1.25 | Direct Cab via ORR–Hebbal (HSR ↔ T1) |
| 642 | Kempegowda Airport T1 | HSR Layout (27th Main) | `cab` | 43.0 | 78.0 | 24.0 | ₹1387 | 1.25 | Direct Cab via ORR–Hebbal (HSR ↔ T1) |
| 643 | HSR Layout (27th Main) | Kempegowda Airport T2 | `cab` | 44.5 | 82.0 | 25.0 | ₹1431 | 1.25 | Direct Cab via ORR–Hebbal (HSR ↔ T2) |
| 644 | Kempegowda Airport T2 | HSR Layout (27th Main) | `cab` | 44.5 | 82.0 | 25.0 | ₹1431 | 1.25 | Direct Cab via ORR–Hebbal (HSR ↔ T2) |
| 645 | Silk Board Junction | Kempegowda Airport T1 | `cab` | 42.0 | 76.0 | 23.0 | ₹1358 | 1.25 | Direct Cab via Hebbal (Silk Board ↔ T1) |
| 646 | Kempegowda Airport T1 | Silk Board Junction | `cab` | 42.0 | 76.0 | 23.0 | ₹1358 | 1.25 | Direct Cab via Hebbal (Silk Board ↔ T1) |
| 647 | Silk Board Junction | Kempegowda Airport T2 | `cab` | 43.5 | 80.0 | 23.5 | ₹1402 | 1.25 | Direct Cab via Hebbal (Silk Board ↔ T2) |
| 648 | Kempegowda Airport T2 | Silk Board Junction | `cab` | 43.5 | 80.0 | 23.5 | ₹1402 | 1.25 | Direct Cab via Hebbal (Silk Board ↔ T2) |
| 649 | Indiranagar Metro | Kempegowda Airport T1 | `cab` | 35.0 | 62.0 | 20.0 | ₹1032 | 1.2 | Direct Cab via Hennur–Bagalur (Indiranagar ↔ T1) |
| 650 | Kempegowda Airport T1 | Indiranagar Metro | `cab` | 35.0 | 62.0 | 20.0 | ₹1032 | 1.2 | Direct Cab via Hennur–Bagalur (Indiranagar ↔ T1) |
| 651 | Indiranagar Metro | Kempegowda Airport T2 | `cab` | 36.5 | 66.0 | 20.5 | ₹1076 | 1.2 | Direct Cab via Hennur–Bagalur (Indiranagar ↔ T2) |
| 652 | Kempegowda Airport T2 | Indiranagar Metro | `cab` | 36.5 | 66.0 | 20.5 | ₹1076 | 1.2 | Direct Cab via Hennur–Bagalur (Indiranagar ↔ T2) |
| 653 | MG Road Metro | Kempegowda Airport T1 | `cab` | 34.5 | 62.0 | 19.0 | ₹1137 | 1.2 | Direct Cab via Bellary Rd (MG Rd ↔ T1) |
| 654 | Kempegowda Airport T1 | MG Road Metro | `cab` | 34.5 | 62.0 | 19.0 | ₹1137 | 1.2 | Direct Cab via Bellary Rd (MG Rd ↔ T1) |
| 655 | MG Road Metro | Kempegowda Airport T2 | `cab` | 36.0 | 66.0 | 19.5 | ₹1182 | 1.2 | Direct Cab via Bellary Rd (MG Rd ↔ T2) |
| 656 | Kempegowda Airport T2 | MG Road Metro | `cab` | 36.0 | 66.0 | 19.5 | ₹1182 | 1.2 | Direct Cab via Bellary Rd (MG Rd ↔ T2) |
| 657 | Koramangala (Sony World) | Kempegowda Airport T1 | `cab` | 40.0 | 75.0 | 22.0 | ₹1299 | 1.25 | Direct Cab via Mekhri–Hebbal (Koramangala ↔ T1) |
| 658 | Kempegowda Airport T1 | Koramangala (Sony World) | `cab` | 40.0 | 75.0 | 22.0 | ₹1299 | 1.25 | Direct Cab via Mekhri–Hebbal (Koramangala ↔ T1) |
| 659 | Koramangala (Sony World) | Kempegowda Airport T2 | `cab` | 41.5 | 79.0 | 22.5 | ₹1343 | 1.25 | Direct Cab via Mekhri–Hebbal (Koramangala ↔ T2) |
| 660 | Kempegowda Airport T2 | Koramangala (Sony World) | `cab` | 41.5 | 79.0 | 22.5 | ₹1343 | 1.25 | Direct Cab via Mekhri–Hebbal (Koramangala ↔ T2) |
| 661 | Marathahalli (ORR) | Kempegowda Airport T1 | `cab` | 38.0 | 68.0 | 21.0 | ₹1120 | 1.25 | Direct Cab via Budigere Cross (Marathahalli ↔ T1) |
| 662 | Kempegowda Airport T1 | Marathahalli (ORR) | `cab` | 38.0 | 68.0 | 21.0 | ₹1120 | 1.25 | Direct Cab via Budigere Cross (Marathahalli ↔ T1) |
| 663 | Marathahalli (ORR) | Kempegowda Airport T2 | `cab` | 39.5 | 72.0 | 21.5 | ₹1164 | 1.25 | Direct Cab via Budigere Cross (Marathahalli ↔ T2) |
| 664 | Kempegowda Airport T2 | Marathahalli (ORR) | `cab` | 39.5 | 72.0 | 21.5 | ₹1164 | 1.25 | Direct Cab via Budigere Cross (Marathahalli ↔ T2) |
| 665 | Whitefield (ITPL) | Kempegowda Airport T1 | `cab` | 37.0 | 65.0 | 21.0 | ₹1091 | 1.25 | Direct Cab via Budigere Cross (Whitefield ↔ T1) |
| 666 | Kempegowda Airport T1 | Whitefield (ITPL) | `cab` | 37.0 | 65.0 | 21.0 | ₹1091 | 1.25 | Direct Cab via Budigere Cross (Whitefield ↔ T1) |
| 667 | Whitefield (ITPL) | Kempegowda Airport T2 | `cab` | 38.5 | 69.0 | 21.5 | ₹1135 | 1.25 | Direct Cab via Budigere Cross (Whitefield ↔ T2) |
| 668 | Kempegowda Airport T2 | Whitefield (ITPL) | `cab` | 38.5 | 69.0 | 21.5 | ₹1135 | 1.25 | Direct Cab via Budigere Cross (Whitefield ↔ T2) |
| 669 | Electronic City Phase 1 | Kempegowda Airport T1 | `cab` | 55.0 | 95.0 | 28.0 | ₹1740 | 1.3 | Direct Cab via NICE/ORR–Hebbal (E-City ↔ T1) |
| 670 | Kempegowda Airport T1 | Electronic City Phase 1 | `cab` | 55.0 | 95.0 | 28.0 | ₹1740 | 1.3 | Direct Cab via NICE/ORR–Hebbal (E-City ↔ T1) |
| 671 | Electronic City Phase 1 | Kempegowda Airport T2 | `cab` | 56.5 | 99.0 | 28.5 | ₹1784 | 1.3 | Direct Cab via NICE/ORR–Hebbal (E-City ↔ T2) |
| 672 | Kempegowda Airport T2 | Electronic City Phase 1 | `cab` | 56.5 | 99.0 | 28.5 | ₹1784 | 1.3 | Direct Cab via NICE/ORR–Hebbal (E-City ↔ T2) |
| 673 | Majestic Interchange | Kempegowda Airport T1 | `cab` | 34.0 | 60.0 | 19.0 | ₹1123 | 1.2 | Direct Cab via Bellary Rd (Majestic ↔ T1) |
| 674 | Kempegowda Airport T1 | Majestic Interchange | `cab` | 34.0 | 60.0 | 19.0 | ₹1123 | 1.2 | Direct Cab via Bellary Rd (Majestic ↔ T1) |
| 675 | Majestic Interchange | Kempegowda Airport T2 | `cab` | 35.5 | 64.0 | 19.5 | ₹1167 | 1.2 | Direct Cab via Bellary Rd (Majestic ↔ T2) |
| 676 | Kempegowda Airport T2 | Majestic Interchange | `cab` | 35.5 | 64.0 | 19.5 | ₹1167 | 1.2 | Direct Cab via Bellary Rd (Majestic ↔ T2) |
| 583 | Majestic Interchange | MG Road Metro | `metro` | 3.8 | 8.0 | 1.2 | ₹20 | 0.03 | Namma Metro Purple Line (Majestic ↔ MG Rd) |
| 584 | MG Road Metro | Majestic Interchange | `metro` | 3.8 | 8.0 | 1.2 | ₹20 | 0.03 | Namma Metro Purple Line (Majestic ↔ MG Rd) |
| 585 | MG Road Metro | Indiranagar Metro | `metro` | 3.7 | 7.5 | 1.2 | ₹20 | 0.03 | Namma Metro Purple Line (MG Rd ↔ Indiranagar) |
| 586 | Indiranagar Metro | MG Road Metro | `metro` | 3.7 | 7.5 | 1.2 | ₹20 | 0.03 | Namma Metro Purple Line (MG Rd ↔ Indiranagar) |
| 587 | Indiranagar Metro | Whitefield (ITPL) | `metro` | 14.5 | 27.0 | 2.5 | ₹60 | 0.04 | Namma Metro Purple Line (Indiranagar ↔ ITPL) |
| 588 | Whitefield (ITPL) | Indiranagar Metro | `metro` | 14.5 | 27.0 | 2.5 | ₹60 | 0.04 | Namma Metro Purple Line (Indiranagar ↔ ITPL) |
| 589 | Electronic City Phase 1 | Silk Board Junction | `metro` | 9.5 | 19.0 | 2.0 | ₹40 | 0.04 | Namma Metro Yellow Line (Electronic City ↔ Silk Board) |
| 590 | Silk Board Junction | Electronic City Phase 1 | `metro` | 9.5 | 19.0 | 2.0 | ₹40 | 0.04 | Namma Metro Yellow Line (Electronic City ↔ Silk Board) |
| 591 | Silk Board Junction | Majestic Interchange | `metro` | 12.5 | 27.0 | 2.5 | ₹30 | 0.04 | Namma Metro Yellow→Green Line (Silk Board ↔ RV Rd ↔ Majestic) |
| 592 | Majestic Interchange | Silk Board Junction | `metro` | 12.5 | 27.0 | 2.5 | ₹30 | 0.04 | Namma Metro Yellow→Green Line (Silk Board ↔ RV Rd ↔ Majestic) |
| 735 | HSR Layout (27th Main) | Silk Board Junction | `walk` | 2.2 | 25.0 | 3.0 | ₹0 | 0.7 | Walk HSR Layout (27th Main) ↔ Silk Board |
| 736 | Silk Board Junction | HSR Layout (27th Main) | `walk` | 2.2 | 25.0 | 3.0 | ₹0 | 0.7 | Walk HSR Layout (27th Main) ↔ Silk Board |
| 737 | Kempegowda Airport T1 | Kempegowda Airport T2 | `walk` | 0.7 | 12.0 | 3.0 | ₹0 | 0.3 | BLR Free Inter-Terminal Shuttle / Walkway T1 ↔ T2 |
| 738 | Kempegowda Airport T2 | Kempegowda Airport T1 | `walk` | 0.7 | 12.0 | 3.0 | ₹0 | 0.3 | BLR Free Inter-Terminal Shuttle / Walkway T1 ↔ T2 |

### 5.4 `TravelObservation` Summary (7020 Total Saved Rows)

| Mode | Observation Count | Time Buckets Seeded (IST) | Days Seeded | Rush-Hour Flagged |
|---|---|---|---|---|
| `auto` | 990 | `36 (09:00), 40 (10:00), 48 (12:00), 72 (18:00), 76 (19:00)` | Mon (0), Wed (2), Fri (4) | `rush_hour` at 09:00, 10:00, 18:00, 19:00 |
| `bus` | 2610 | `36 (09:00), 40 (10:00), 48 (12:00), 72 (18:00), 76 (19:00)` | Mon (0), Wed (2), Fri (4) | `rush_hour` at 09:00, 10:00, 18:00, 19:00 |
| `cab` | 2790 | `36 (09:00), 40 (10:00), 48 (12:00), 72 (18:00), 76 (19:00)` | Mon (0), Wed (2), Fri (4) | `rush_hour` at 09:00, 10:00, 18:00, 19:00 |
| `metro` | 450 | `36 (09:00), 40 (10:00), 48 (12:00), 72 (18:00), 76 (19:00)` | Mon (0), Wed (2), Fri (4) | `rush_hour` at 09:00, 10:00, 18:00, 19:00 |
| `walk` | 180 | `36 (09:00), 40 (10:00), 48 (12:00), 72 (18:00), 76 (19:00)` | Mon (0), Wed (2), Fri (4) | `rush_hour` at 09:00, 10:00, 18:00, 19:00 |

### 5.5 All 3 Saved `DisruptionAlert` Records

| ID | Title | Source | Affected Zones | Affected Modes | Multiplier | Active | Summary |
|---|---|---|---|---|---|---|---|
| 18 | Outer Ring Road Blue Line Metro Barricading (Silk Board – Bellandur – Marathahalli) | BTP / BMRCL Phase 2A Advisory | `marathahalli, bellandur, silk_board` | `cab, auto, bus` | 1.3x | True | Active BMRCL Phase 2A viaduct/station works narrow ORR carriageways (1.30x road delay). Retain 1.45x ORR Waterlogging only during Monsoon. |
| 19 | Ballari Road (UAS–Mekhri) Elevated Corridor & Blue Line Phase 2B Works | BDA / BTP Airport Corridor Advisory | `hebbal` | `cab, auto, bus` | 1.2x | True | BDA elevated corridor & Blue Line Phase 2B works slow Hebbal–Bellary Rd airport approaches (1.20x) for cabs, autos, and KIA buses alike. |
| 20 | Namma Metro Purple & Yellow Lines Running Normal Schedule | BMRCL Operations | `whitefield, indiranagar, mg_road, majestic, silk_board, electronic_city` | `metro` | 0.95x | True | Purple Line (4–6 min peak headway) and Yellow Line (6–7 min peak headway) operating with high schedule stability (0.95x). |
