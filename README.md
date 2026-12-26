# TailRisk Transit — Hyper-Local Multi-Modal Commute Reliability Predictor

**TailRisk Transit** is a production-ready MVP built for high-variance traffic cities (anchored on **Bengaluru, India**). Instead of deterministic averages ("45 mins"), it models travel-time variance and **right-tail risk** using **5,000-iteration vectorized NumPy Monte Carlo simulations**, multi-modal transit graphs (Cab, Auto, Namma Metro, BMTC Vayu Vajra Bus, Walk), weather multipliers, and a prompt-injection-hardened AI disruption reasoning layer.

---

## Architecture

- **`backend/`**: Python 3.11+, Django 5.1, Django REST Framework, NumPy/SciPy, Pydantic v2, Celery + Redis (optional background sampling), PostgreSQL (with automatic SQLite fallback for local dev).
- **`frontend/`**: React 18, Vite, Bootstrap 5.3 (`react-bootstrap`), Chart.js (`react-chartjs-2`), Leaflet (`react-leaflet`), custom Command Center dark UI.

---

## Quickstart (Local Development)

### 1. Environment Setup
```bash
cp .env.example .env
```
*(Optional)* Add `OPENAI_API_KEY` or `GEMINI_API_KEY` in `.env`. If omitted, the deterministic rule-based reasoning fallback runs automatically offline.

### 2. Backend Setup, Migration & Seeding
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_bengaluru_data
python manage.py test transit
python manage.py runserver 127.0.0.1:8000
```

### 3. Frontend Setup & Startup
```bash
cd frontend
npm install
npm run dev
```
Open **http://127.0.0.1:5173** in your browser.

### 4. (Optional) Celery Worker & Beat (with Redis)
```bash
cd backend
celery -A tailrisk_project worker -l info
celery -A tailrisk_project beat -l info
```

---

## API Endpoints

- `GET /api/health/` — Service health & active alert count
- `GET /api/nodes/` — List all Bengaluru `TransitNode` hubs
- `POST /api/simulate/` — Run 5,000-iteration Monte Carlo simulation & generate tactical briefing
- `GET /api/alerts/` — List active, non-expired `DisruptionAlert` records
- `POST /api/alerts/ingest/` — Parse & store a raw civic alert or allowlisted HTTPS feed URL

---

## Security Controls Implemented

1. **Prompt Injection Defense:** Untrusted alert text is wrapped in `<untrusted_alert_data>` XML delimiters, validated via Pydantic (`severity_multiplier` clamped to `[0.8, 3.0]`, zones/modes filtered to allowlists).
2. **SSRF Protection:** `validate_external_url()` enforces HTTPS-only, host allowlisting (`ALLOWED_FEED_HOSTS`), DNS IP checks against private/loopback/link-local ranges, 5s timeout, 512 KB cap, and disabled redirects.
3. **DoS / CPU Protection:** Server-side `MAX_MONTE_CARLO_ITERATIONS = 5000` cap + DRF `AnonRateThrottle` / `UserRateThrottle`.
4. **Django Security Baseline:** Environment-loaded `SECRET_KEY`, explicit `CORS_ALLOWED_ORIGINS`, `HttpOnly` & `SameSite=Lax` cookies, HTML tag stripping, and generic 500 error masking when `DEBUG=False`.
