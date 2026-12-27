# Varion

**Smart commute planning for Bengaluru — showing not just how long a trip usually takes, but when you should actually leave to arrive on time.**

Most map apps give a single average travel time (for example, *"45 mins"*). In high-variance traffic like Bengaluru, that number is often unreliable once rush hour, rain, or roadworks hit. **Varion** compares **Cab**, **Auto**, **Namma Metro**, **BMTC / Vayu Vajra Airport Buses**, **Walk**, and **Personal Vehicle** (Car or Two-Wheeler) side by side using **5,000 simulated trips per route**, live weather forecasts, and active civic alerts — all anchored to **Indian Standard Time (IST)**.

---

## Why Varion?

- **Realistic Time Ranges, Not Guesses:** Every option shows both **Typical** travel time and **Heavy Traffic** time so you know the real risk before stepping out.
- **Exact "Leave By" Guidance:** Pick when you want to start, when you must arrive, and how safe you want to play it (`75%`, `90%`, or `98%` on-time confidence) — Varion calculates your departure window automatically.
- **All Major Transport Modes Compared Fairly:**
  - **Namma Metro** (Purple, Green, Yellow & Pink Lines) with official distance-slab fares (`₹10–₹90`) and direction-specific operating hours.
  - **BMTC & Vayu Vajra (`KIA`) Airport Buses** with post-November 2026 fares.
  - **Auto-Rickshaw** (official RTA meter fare) & **Cab** (Karnataka uniform tariff + night charge & demand estimate).
  - **Personal Vehicle (Car | Bike toggle)** with zero pickup wait, route-aware tolls (**BETL** & **NH-44 Sadahalli**; fuel excluded), and traffic/weather-aware two-wheeler speeds.
- **Live & Start-Time Weather:** Uses **Open-Meteo** (free, no API key required) to show both the forecast at your chosen start time and current live weather, adjusting road delays and pickup waits automatically.
- **Live Civic Disruption Feed:** Track active Bengaluru roadworks and alerts, preview new reports before publishing, mute alerts to run *"what-if"* checks, and mark incidents **Active** or **Cleared** (`3` cleared votes or `1` all-clear post automatically removes them).
- **Visual & Interactive:** Features a **Live Commute Race Replay**, a **Trip Predictability Chart**, light/dark themes, and the **Varion** side assistant with interactive commute Q&A (works 100% offline with a deterministic fallback if no AI key is configured).

---

## How to Use Varion

1. **Select Your Route:** Pick your **From** and **To** hubs (14 major Bengaluru hubs including Silk Board, HSR Layout, Indiranagar, MG Road, Whitefield, Electronic City, Hebbal, Koramangala, Marathahalli, Majestic, Jayadeva Hospital, Kalena Agrahara, and Airport T1/T2). Your selected **`Origin → Destination`** appears in bold at the top of the summary banner.
2. **Set Your Times (IST):** Choose your **Start Time** and **Must Arrive By** time. Past times are blocked, and any alert that expires before your start time is automatically ignored.
3. **Choose Your Priority:**
   - **Time & Reliability** — fastest and steadies arrival.
   - **Balanced (Time + Cost)** — weighs travel time (`55%`) and fare (`45%`).
   - **Lowest Cost (₹)** — recommends the cheapest public/shared option while keeping Personal Vehicle visible for comparison.
4. **Pick Weather & Confidence:**
   - Leave weather on **Live / Forecast (Auto)** for real Open-Meteo conditions, or test **Clear**, **Light Drizzle**, or **Heavy Rain**.
   - Set **Arrival Confidence**: `75%` (flexible), `90%` (balanced default), or `98%` (zero-risk flight mode).
5. **Explore the Results:** Compare cards side by side, toggle **Car / Bike** on Personal Vehicle, watch the **Live Commute Race Replay**, check the **Trip Predictability Curve**, manage alerts in the **Live Civic Disruption Feed**, or click the **Varion** figure in the bottom-right corner to ask questions about your trip.

---

## Verified Performance & Quality Benchmarks

Every metric below was measured across **all 182 directed origin–destination pairs** (`14 × 13`) at **5,000 iterations per route** (`3,040,000` total route-iterations). You can reproduce these results locally with `python manage.py benchmark_varion`.

| Metric | Measured Result |
| --- | --- |
| **Total Simulations / Routes Evaluated** | `182` pairs · `608` routes · `3,040,000` route-iterations |
| **Total Benchmark Wall Time** | `2.76 s` |
| **Average Simulation Latency** | **`15.10 ms`** |
| **Median (`p50`) Latency** | **`14.45 ms`** |
| **95th Percentile (`p95`) Latency** | **`23.05 ms`** |
| **Min / Max Latency** | `7.79 ms` / `45.75 ms` |
| **Simulation Throughput** | **`1,101,460` route-iterations/sec** |
| **Connected O–D Pairs** | **`182 / 182` (`100.0%`)** |
| **Personal Vehicle Coverage** *(all non-walk pairs)* | **`180 / 180` (`100.0%`)** |
| **Invalid Road-Hail Chains** *(e.g. `cab → auto`)* | **`0`** |
| **Unnecessary `auto/cab → walk` Backtracking** | **`0`** |
| **Seeded Dataset Size** | `14` hubs · `270` segments · `45,360` observations · `4` active alerts |
| **SQLite Concurrency Mode** | `WAL` (`synchronous=NORMAL`, `5s` busy timeout) |
| **Automated Test Suite** | **`27 / 27` passed** (`manage.py test transit`) |

---

## Tech Stack

| Layer | Tools |
| --- | --- |
| **Backend** | Python 3.11+, Django 5.1, Django REST Framework, NumPy, Pydantic, SQLite (`WAL`) / PostgreSQL, Celery + Redis (optional) |
| **Frontend** | React 18, Vite 5, Bootstrap 5.3 (`react-bootstrap`), Chart.js (`react-chartjs-2`), Lucide Icons |
| **External APIs** | Open-Meteo (weather, no key required); optional Gemini (`gemini-3.5-flash-lite`) or OpenAI for live AI chat & alert parsing |

---

## Project Structure

```text
commute_planner/
├── backend/
│   ├── tailrisk_project/          # Django settings, URLs, WSGI & Celery config
│   ├── transit/
│   │   ├── models.py              # TransitNode, CorridorSegment, TravelObservation, DisruptionAlert
│   │   ├── serializers.py         # DRF request/response validation
│   │   ├── views.py               # Rate-limited REST endpoints
│   │   ├── urls.py                # /api/* route table
│   │   ├── tasks.py               # Optional Celery sampling & alert cleanup tasks
│   │   ├── tests.py               # 27 unit, routing, and security tests
│   │   ├── services/
│   │   │   ├── simulator.py       # Vectorized Monte Carlo engine & multi-modal routing
│   │   │   ├── ai_reasoning.py    # Prompt-hardened AI parser/chat & offline fallback
│   │   │   ├── weather.py         # Open-Meteo live + start-time forecast client
│   │   │   └── security.py        # SSRF validation, input sanitization & error handler
│   │   └── management/commands/
│   │       ├── seed_bengaluru_data.py
│   │       └── benchmark_varion.py
│   └── requirements.txt
├── frontend/
│   ├── public/                    # Logo, mascot & dark/light backgrounds
│   └── src/
│       ├── api/client.js          # Backend API wrapper
│       ├── App.jsx                # Main planner layout & IST state
│       └── components/
│           ├── RouteComparisonCards.jsx
│           ├── DistributionChart.jsx
│           ├── CommuteRaceReplay.jsx
│           ├── DisruptionFeed.jsx
│           ├── CommuteAssistant.jsx
│           └── VarionMascot.jsx
├── .env.example
└── README.md
```

---

## Getting Started

### 1. Backend (Django API)

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_bengaluru_data
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

**macOS / Linux / WSL:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_bengaluru_data
python manage.py runserver 127.0.0.1:8000
```

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```
*(Use `npm.cmd` on Windows PowerShell if script execution policy blocks `npm`.)*

Open **http://127.0.0.1:5173/** in your browser.

### 3. Optional Environment Configuration
Copy `.env.example` to `.env` if you want to customize settings or enable an optional AI key. If no key is provided, Varion runs seamlessly using its built-in offline deterministic mode.

```env
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

# Token & request limits
AI_REQUEST_TIMEOUT_SEC=5
AI_MAX_OUTPUT_TOKENS=350
AI_MAX_DAILY_CALLS=30
AI_MAX_CHAT_CALLS_PER_DAY=15
AI_CHAT_RATE_LIMIT=5/minute
AI_USE_LLM_FOR_BRIEFING=False
```

---

## API Reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health/` | Service status, hub count, and active alert count |
| `GET` | `/api/nodes/` | List all 14 Bengaluru transit hubs |
| `POST` | `/api/simulate/` | Run 5,000-iteration simulation (supports `muted_alert_ids`) |
| `GET` | `/api/alerts/` | List active, non-expired civic & traffic alerts |
| `POST` | `/api/alerts/ingest/` | Preview, parse, deduplicate, or clear alerts |
| `POST` | `/api/alerts/<id>/vote/` | Crowd vote (`still_active` or `cleared`; removes at `3/3`) |
| `POST` | `/api/chat/` | Context-aware commute Q&A with topic & token guardrails |

---

## Security & Reliability

- **Prompt Injection Defense:** External alert and chat text is sanitized (`sanitize_prompt_input`), isolated in `<untrusted_*>` XML tags, and validated with **Pydantic** (clamping severity multipliers to `[0.8, 3.0]` and TTLs to `[0.5, 720.0]` hours).
- **SSRF Protection:** External feed fetches enforce HTTPS, host allowlisting, private/loopback IP blocking, `Content-Type` validation, `5s` timeout, `512 KB` response cap, and disabled redirects.
- **Abuse & Cost Controls:** Server-side `max_iterations = 5000`, DRF rate limits (`simulation`: `20/min`, `ai_ingest`: `10/min`, `ai_chat`: `5/min`), daily AI caps, `30-min` parse caching, and zero-token filtering for off-topic chat questions.
- **Secret Handling:** API keys live strictly on the backend in `.env` (gitignored), never in frontend bundles.

---

## Running Checks & Benchmarks

```bash
cd backend
python manage.py check
python manage.py test transit
python manage.py benchmark_varion

cd ../frontend
npm run build
```

---

## Project Status & Before Production Deployment

Varion is currently a **functional local MVP / portfolio project** and is **not yet fully hardened for public, industry-grade production**. Default settings are intentionally tuned so anyone can clone the repo and run it locally out of the box.

Before deploying this publicly, apply the following changes via environment variables and server setup:

- **Turn off debug mode:** Set `DJANGO_DEBUG=False` in your production environment.
- **Set a strong secret key:** Provide a long, random `DJANGO_SECRET_KEY` (the dev fallback key is ephemeral and only used when `DEBUG=True`).
- **Restrict hosts & origins:** Configure `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` to your real domain(s).
- **Use a production WSGI server:** Serve Django with `gunicorn` (or similar) instead of `manage.py runserver`.
- **Switch to PostgreSQL:** Set `DATABASE_URL` to a managed PostgreSQL instance instead of local SQLite for concurrent multi-user writes (and configure Redis/Celery if running scheduled background tasks).
- **Add auth or disable write/AI endpoints:** User login/admin permissions are not enabled yet. For a public demo, either add authentication/authorization or disable alert ingestion/voting and leave LLM API keys blank (so it runs on the free deterministic fallback).

---

## Advisory Notice

Travel times, schedules, and fare figures (anchored to BMRCL, BMTC Vayu Vajra, Bengaluru Urban RTA, Karnataka Transport Department, and NHAI December 2026 baselines) are **statistical estimates** and may vary with live traffic, weather, operator surge pricing, and unforeseen civic disruptions.
