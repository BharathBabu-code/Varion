import React, { useCallback, useEffect, useState } from 'react';
import { Alert, Badge, Button, Col, Container, Form, Row, Spinner } from 'react-bootstrap';
import {
  AlertTriangle,
  Clock,
  Cloud,
  CloudLightning,
  CloudRain,
  Compass,
  MapPin,
  Moon,
  Navigation,
  Shield,
  Sparkles,
  Sun,
  Timer,
} from 'lucide-react';
import { fetchAlerts, fetchNodes, runSimulation } from './api/client';
import CommuteAssistant from './components/CommuteAssistant';
import CommuteRaceReplay from './components/CommuteRaceReplay';
import DisruptionFeed from './components/DisruptionFeed';
import DistributionChart from './components/DistributionChart';
import RouteComparisonCards from './components/RouteComparisonCards';
import VarionMascot from './components/VarionMascot';

function getISTClockString(date = new Date()) {
  return new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata',
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: true,
  }).format(date);
}

function getISTInputFromOffset(offsetHours = 0) {
  const target = new Date(Date.now() + offsetHours * 60 * 60 * 1000);
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).formatToParts(target);

  const get = (type) => parts.find((p) => p.type === type)?.value || '00';
  const hour = get('hour') === '24' ? '00' : get('hour');
  return `${get('year')}-${get('month')}-${get('day')}T${hour}:${get('minute')}`;
}

const WEATHER_OPTIONS = [
  { key: 'auto', label: 'Live / Forecast (Auto)', sub: 'Open-Meteo area weather', icon: Cloud },
  { key: 'clear', label: 'Custom: Clear Skies', sub: 'No weather delay', icon: Sun },
  { key: 'light_drizzle', label: 'Custom: Light Drizzle', sub: 'Moderate road slowdown', icon: CloudRain },
  {
    key: 'heavy_downpour',
    label: 'Custom: Heavy Rain',
    sub: 'Waterlogging & delays',
    icon: CloudLightning,
  },
];

const RISK_OPTIONS = [
  { key: 'aggressive', label: 'Flexible (75% On-Time)', sub: 'Shortest buffer' },
  { key: 'balanced', label: 'Balanced (90% On-Time)', sub: 'Recommended for daily trips' },
  { key: 'zero_risk', label: 'Zero-Risk Flight Mode (98%)', sub: 'Extra cushion for flights' },
];

const PRIORITY_OPTIONS = [
  { key: 'time_reliability', label: 'Time & Reliability', sub: 'Fastest & safest arrival' },
  { key: 'balanced', label: 'Balanced (Time + Cost)', sub: 'Best overall value' },
  { key: 'lowest_cost', label: 'Lowest Cost (₹)', sub: 'Cheapest fare priority' },
];

export default function App() {
  const [theme, setTheme] = useState(() => localStorage.getItem('tailrisk-theme') || 'dark');
  const [istNow, setIstNow] = useState(() => getISTClockString());
  const [minISTInput, setMinISTInput] = useState(() => getISTInputFromOffset(0));

  const [nodes, setNodes] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [originSlug, setOriginSlug] = useState('hsr-layout');
  const [destinationSlug, setDestinationSlug] = useState('whitefield');
  const [startLocal, setStartLocal] = useState(() => getISTInputFromOffset(0));
  const [deadlineLocal, setDeadlineLocal] = useState(() => getISTInputFromOffset(2));
  const [weatherScenario, setWeatherScenario] = useState('auto');
  const [riskTolerance, setRiskTolerance] = useState('balanced');
  const [priorityMode, setPriorityMode] = useState('time_reliability');

  const [simData, setSimData] = useState(null);
  const [selectedRouteIndex, setSelectedRouteIndex] = useState(0);
  const [personalVehicleType, setPersonalVehicleType] = useState('car');
  const [mutedAlertIds, setMutedAlertIds] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const timer = setInterval(() => {
      const nextMin = getISTInputFromOffset(0);
      setIstNow(getISTClockString());
      setMinISTInput(nextMin);
      setStartLocal((prev) => (prev && prev < nextMin ? nextMin : prev));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    document.documentElement.setAttribute('data-bs-theme', theme);
    localStorage.setItem('tailrisk-theme', theme);
  }, [theme]);

  const toggleTheme = () => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));

  const loadReferenceData = useCallback(async () => {
    try {
      const [nodesRes, alertsRes] = await Promise.all([fetchNodes(), fetchAlerts()]);
      setNodes(nodesRes);
      setAlerts(alertsRes);
    } catch (err) {
      setError(`Backend connection error: ${err.message}`);
    }
  }, []);

  const executeSimulation = useCallback(
    async (
      oSlug = originSlug,
      dSlug = destinationSlug,
      w = weatherScenario,
      r = riskTolerance,
      st = startLocal,
      dl = deadlineLocal,
      p = priorityMode,
      mutedIds = mutedAlertIds
    ) => {
      if (!oSlug || !dSlug || oSlug === dSlug) return;
      const nowMinStr = getISTInputFromOffset(0);
      if (st && st < nowMinStr) {
        setError('Start Time cannot be before the current time (IST).');
        return;
      }
      if (dl && dl <= nowMinStr) {
        setError('Must Arrive By time must be after the current time (IST).');
        return;
      }
      setLoading(true);
      setError('');
      try {
        const istStart = st.length === 16 ? `${st}:00+05:30` : st;
        const istDeadline = dl.length === 16 ? `${dl}:00+05:30` : dl;
        const result = await runSimulation({
          origin_slug: oSlug,
          destination_slug: dSlug,
          planned_departure: istStart,
          hard_deadline: istDeadline,
          weather_scenario: w,
          risk_tolerance: r,
          priority_mode: p,
          iterations: 5000,
          muted_alert_ids: mutedIds,
        });
        const appliedRoutes = result.routes.map((rt) =>
          rt.is_personal_vehicle && rt.personal_variants?.[personalVehicleType]
            ? { ...rt, ...rt.personal_variants[personalVehicleType] }
            : rt
        );
        const reranked = rerankRoutesForPriority({ ...result, routes: appliedRoutes }, p);
        setSimData(reranked);
        setSelectedRouteIndex(reranked.recommended_route_index ?? 0);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    },
    [originSlug, destinationSlug, weatherScenario, riskTolerance, startLocal, deadlineLocal, priorityMode, mutedAlertIds]
  );

  useEffect(() => {
    loadReferenceData();
  }, [loadReferenceData]);

  useEffect(() => {
    if (nodes.length > 0) {
      executeSimulation();
    }
  }, [nodes.length]);

  const handleWeatherChange = (key) => {
    setWeatherScenario(key);
    executeSimulation(originSlug, destinationSlug, key, riskTolerance, startLocal, deadlineLocal, priorityMode);
  };

  const handleRiskChange = (key) => {
    setRiskTolerance(key);
    executeSimulation(originSlug, destinationSlug, weatherScenario, key, startLocal, deadlineLocal, priorityMode);
  };

  const rerankRoutesForPriority = (data, newPriority) => {
    if (!data?.routes?.length) return data;
    const routesCopy = data.routes.map((r) => ({ ...r }));
    const maxCost = Math.max(...routesCopy.map((r) => r.total_cost_inr || 0), 1);
    const maxTime = Math.max(...routesCopy.map((r) => r.p50_min || 0), 1);

    let indices = routesCopy.map((_, i) => i);
    if (newPriority === 'lowest_cost') {
      // Exclude Personal Vehicle (toll-only, fuel excluded) from winning Lowest Cost priority
      const nonPersonal = indices.filter((i) => !routesCopy[i].is_personal_vehicle);
      if (nonPersonal.length > 0) indices = nonPersonal;
    }
    indices.sort((a, b) => {
      const ra = routesCopy[a];
      const rb = routesCopy[b];
      if (newPriority === 'lowest_cost') {
        return ra.total_cost_inr - rb.total_cost_inr || ra.p50_min - rb.p50_min;
      }
      if (newPriority === 'balanced') {
        const sa = 0.55 * (ra.p50_min / maxTime) + 0.45 * (ra.total_cost_inr / maxCost);
        const sb = 0.55 * (rb.p50_min / maxTime) + 0.45 * (rb.total_cost_inr / maxCost);
        return sa - sb;
      }
      const sa = 0.55 * ra.p50_min + 0.30 * ra.target_buffer_min + 0.15 * ra.p95_min;
      const sb = 0.55 * rb.p50_min + 0.30 * rb.target_buffer_min + 0.15 * rb.p95_min;
      return sa - sb;
    });

    const newRecIdx = indices[0];
    routesCopy.forEach((r, idx) => {
      r.is_recommended = idx === newRecIdx;
    });

    return {
      ...data,
      priority_mode: newPriority,
      routes: routesCopy,
      recommended_route_index: newRecIdx,
    };
  };

  const handlePriorityChange = (key) => {
    setPriorityMode(key);
    // Re-rank existing simulated routes locally so times, distances, and fares NEVER change.
    if (simData?.routes?.length) {
      const updated = rerankRoutesForPriority(simData, key);
      setSimData(updated);
      setSelectedRouteIndex(updated.recommended_route_index ?? 0);
    }
  };

  const handleToggleMuteAlert = (alertId) => {
    setMutedAlertIds((prev) => {
      const next = prev.includes(alertId) ? prev.filter((id) => id !== alertId) : [...prev, alertId];
      executeSimulation(
        originSlug,
        destinationSlug,
        weatherScenario,
        riskTolerance,
        startLocal,
        deadlineLocal,
        priorityMode,
        next
      );
      return next;
    });
  };

  const handleTogglePersonalVehicle = (vehicleType) => {
    setPersonalVehicleType(vehicleType);
    if (!simData?.routes?.length) return;
    const swapped = simData.routes.map((r) => {
      if (r.is_personal_vehicle && r.personal_variants?.[vehicleType]) {
        return {
          ...r,
          ...r.personal_variants[vehicleType],
        };
      }
      return r;
    });
    const updated = rerankRoutesForPriority({ ...simData, routes: swapped }, priorityMode);
    setSimData(updated);
    setSelectedRouteIndex(updated.recommended_route_index ?? 0);
  };

  const selectedRoute = simData?.routes?.[selectedRouteIndex] || simData?.routes?.[0];
  const recommendedRoute =
    simData?.routes?.[simData?.recommended_route_index ?? 0] || simData?.routes?.[0];
  const weatherInfo = simData?.weather_info;

  const isUrgent = Boolean(
    simData &&
      (simData.schedule_status !== 'ON_TRACK' ||
        simData.available_window_min <= (recommendedRoute?.target_buffer_min || 0) + 15)
  );

  useEffect(() => {
    document.documentElement.setAttribute('data-urgency', isUrgent ? 'urgent' : 'calm');
  }, [isUrgent]);

  useEffect(() => {
    const wAttr = simData?.weather_scenario || 'clear';
    document.documentElement.setAttribute('data-weather', wAttr);
  }, [simData?.weather_scenario]);

  const handleScrollToChat = () => {
    const el = document.getElementById('varion-ai-chat');
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      setTimeout(() => {
        document.getElementById('varion-chat-input')?.focus();
      }, 400);
    }
  };

  return (
    <div className="pb-5">
      {/* Top Header */}
      <header
        className="border-bottom py-3 mb-4"
        style={{
          borderColor: 'var(--border-subtle)',
          background: 'var(--bg-header)',
          backdropFilter: 'blur(12px)',
          position: 'sticky',
          top: 0,
          zIndex: 1020,
        }}
      >
        <Container
          fluid="xxl"
          className="px-3 px-lg-4 d-flex flex-wrap align-items-center justify-content-between gap-2"
        >
          <div className="d-flex align-items-center gap-3">
            <img
              src="/logo.jpg"
              alt="Varion Logo"
              className="rounded-3 flex-shrink-0"
              style={{
                width: 44,
                height: 44,
                objectFit: 'cover',
                border: '1px solid var(--border-subtle)',
                boxShadow: '0 4px 14px -4px rgba(15, 23, 42, 0.35)',
              }}
            />
            <div>
              <div className="d-flex align-items-center gap-2">
                <h1 className="h5 mb-0 fw-bold text-heading-cc brand-font">Varion</h1>
                <Badge bg="" className="risk-badge-low" style={{ fontSize: '0.7rem' }}>
                  Bengaluru Planner
                </Badge>
              </div>
              <small className="text-muted-cc">
                Smart Commute Time & Reliability Predictor
              </small>
            </div>
          </div>

          <div className="d-flex flex-wrap align-items-center gap-2">
            {/* Live IST Clock with Pulsing Telemetry Dot */}
            <div
              className="d-flex align-items-center gap-2 rounded-pill px-3 py-1"
              style={{
                background: 'var(--bg-surface-elevated)',
                border: '1px solid var(--border-subtle)',
                fontSize: '0.78rem',
              }}
            >
              <span className="live-dot" aria-hidden="true" />
              <Clock size={14} strokeWidth={1.75} className="text-accent-cc" />
              <span
                className="fw-semibold text-heading-cc"
                style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: '0.74rem', fontVariantNumeric: 'tabular-nums' }}
              >
                {istNow} IST
              </span>
            </div>

            {/* Theme Switcher */}
            <Button
              variant=""
              size="sm"
              onClick={toggleTheme}
              className="btn-cc-outline d-flex align-items-center gap-1 px-3 py-1"
              title="Switch Dark / Light Theme"
            >
              {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
              <span>{theme === 'dark' ? 'Light Theme' : 'Dark Theme'}</span>
            </Button>
          </div>
        </Container>
      </header>

      <Container fluid="xxl" className="px-3 px-lg-4">
        {error && (
          <Alert variant="danger" dismissible onClose={() => setError('')} className="mb-3">
            {error}
          </Alert>
        )}

        <Row className="g-4">
          {/* LEFT CONTROL RAIL */}
          <Col xs={12} lg={4} xl={3} className="d-flex flex-column gap-3">
            <div className="cc-card p-3 p-md-4">
              <div className="d-flex align-items-center gap-2 mb-3">
                <Compass size={18} className="text-accent-cc" />
                <h6 className="mb-0 fw-bold text-heading-cc">Plan Your Trip</h6>
              </div>

              <Form
                onSubmit={(e) => {
                  e.preventDefault();
                  executeSimulation();
                }}
                className="d-flex flex-column gap-3"
              >
                <Form.Group>
                  <Form.Label className="small text-muted-cc mb-1">From</Form.Label>
                  <Form.Select
                    value={originSlug}
                    onChange={(e) => setOriginSlug(e.target.value)}
                  >
                    {nodes.map((n) => (
                      <option key={n.slug} value={n.slug}>
                        {n.name}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>

                <Form.Group>
                  <Form.Label className="small text-muted-cc mb-1">To</Form.Label>
                  <Form.Select
                    value={destinationSlug}
                    onChange={(e) => setDestinationSlug(e.target.value)}
                  >
                    {nodes.map((n) => (
                      <option key={n.slug} value={n.slug}>
                        {n.name}
                      </option>
                    ))}
                  </Form.Select>
                  {originSlug && destinationSlug && originSlug === destinationSlug && (
                    <Form.Text className="d-block mt-1 fw-semibold" style={{ color: 'var(--risk-high)', fontSize: '0.74rem' }}>
                      Origin and destination must be different.
                    </Form.Text>
                  )}
                </Form.Group>

                <Form.Group>
                  <Form.Label className="small text-muted-cc mb-1">
                    Start Time (IST)
                  </Form.Label>
                  <Form.Control
                    type="datetime-local"
                    min={minISTInput}
                    value={startLocal}
                    onChange={(e) => {
                      const val = e.target.value;
                      if (val && val < minISTInput) {
                        setStartLocal(minISTInput);
                        setError('Start Time cannot be before the current time (IST).');
                      } else {
                        setStartLocal(val);
                      }
                    }}
                  />
                </Form.Group>

                <Form.Group>
                  <Form.Label className="small text-muted-cc mb-1">
                    Must Arrive By (IST)
                  </Form.Label>
                  <Form.Control
                    type="datetime-local"
                    min={minISTInput}
                    value={deadlineLocal}
                    onChange={(e) => {
                      const val = e.target.value;
                      if (val && val < minISTInput) {
                        setDeadlineLocal(minISTInput);
                        setError('Must Arrive By time cannot be before the current time (IST).');
                      } else {
                        setDeadlineLocal(val);
                      }
                    }}
                  />
                </Form.Group>

                <div>
                  <Form.Label className="small text-muted-cc mb-1">
                    Priority: Cost vs Time
                  </Form.Label>
                  <div className="cc-pill-group">
                    {PRIORITY_OPTIONS.map((p) => (
                      <button
                        key={p.key}
                        type="button"
                        onClick={() => handlePriorityChange(p.key)}
                        className={`cc-pill-btn ${priorityMode === p.key ? 'active' : ''}`}
                      >
                        <div className="fw-semibold">{p.label}</div>
                        <div className="text-muted-cc" style={{ fontSize: '0.7rem' }}>
                          {p.sub}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <Form.Label className="small text-muted-cc mb-1">
                    Weather Condition (Auto or Custom)
                  </Form.Label>
                  <div className="cc-pill-group">
                    {WEATHER_OPTIONS.map((w) => {
                      const Icon = w.icon;
                      return (
                        <button
                          key={w.key}
                          type="button"
                          onClick={() => handleWeatherChange(w.key)}
                          className={`cc-pill-btn d-flex align-items-center justify-content-between ${
                            weatherScenario === w.key ? 'active' : ''
                          }`}
                        >
                          <span className="d-flex align-items-center gap-2">
                            <Icon size={15} />
                            <span>{w.label}</span>
                          </span>
                          <small className="text-muted-cc" style={{ fontSize: '0.7rem' }}>
                            {w.sub}
                          </small>
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <Form.Label className="small text-muted-cc mb-1">
                    Arrival Confidence
                  </Form.Label>
                  <div className="cc-pill-group">
                    {RISK_OPTIONS.map((r) => (
                      <button
                        key={r.key}
                        type="button"
                        onClick={() => handleRiskChange(r.key)}
                        className={`cc-pill-btn ${riskTolerance === r.key ? 'active' : ''}`}
                      >
                        <div className="fw-semibold">{r.label}</div>
                        <div className="text-muted-cc" style={{ fontSize: '0.7rem' }}>
                          {r.sub}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>

                <Button
                  type="submit"
                  className="btn-cc-primary w-100 d-flex align-items-center justify-content-center gap-2 mt-1"
                  disabled={loading || originSlug === destinationSlug}
                >
                  {loading ? (
                    <>
                      <Spinner size="sm" animation="border" /> Calculating Best Route...
                    </>
                  ) : (
                    <>
                      <Navigation size={16} /> Check Commute Plan
                    </>
                  )}
                </Button>
              </Form>
            </div>

            <DisruptionFeed
              alerts={alerts}
              mutedAlertIds={mutedAlertIds}
              onToggleMuteAlert={handleToggleMuteAlert}
              onAlertIngested={() => {
                loadReferenceData();
                executeSimulation();
              }}
            />
          </Col>

          {/* RIGHT ANALYTICS CANVAS */}
          <Col xs={12} lg={8} xl={9} className="d-flex flex-column gap-4">
            {!simData ? (
              <div className="cc-card p-5 text-center">
                <Spinner animation="border" style={{ color: 'var(--accent-primary)' }} className="mb-3" />
                <p className="text-muted-cc mb-0">
                  Fetching regional weather & calculating Bengaluru commute options...
                </p>
              </div>
            ) : (
              <>
                {/* Late Start / Already Late Alert Banner */}
                {simData.schedule_status !== 'ON_TRACK' && (
                  <div
                    className="cc-card p-3 p-md-4"
                    style={{
                      borderColor: 'var(--risk-high)',
                      background: 'var(--risk-high-bg)',
                    }}
                  >
                    <div className="d-flex align-items-start gap-3">
                      <AlertTriangle size={22} style={{ color: 'var(--risk-high)' }} className="flex-shrink-0 mt-1" />
                      <div>
                        <h6 className="fw-bold mb-1" style={{ color: 'var(--risk-high-text)' }}>
                          {simData.schedule_status === 'ALREADY_LATE'
                            ? 'You Are Already Past Your Arrival Deadline'
                            : 'Your Chosen Start Time Is Too Late'}
                        </h6>
                        <p className="mb-1 text-heading-cc" style={{ fontSize: '0.9rem' }}>
                          {simData.schedule_warning}
                        </p>
                        <p className="mb-0 fw-semibold" style={{ fontSize: '0.86rem', color: 'var(--risk-low-text)' }}>
                          What you can do: {simData.alternative_advice}
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {/* 1. Clear Commuter Summary Banner */}
                <div className="cc-hero-banner p-3 p-md-4">
                  <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
                    <div className="d-flex align-items-center gap-2">
                      <Sparkles size={16} className="text-accent-cc" />
                      <span
                        className="text-uppercase fw-bold text-accent-cc"
                        style={{ fontSize: '0.72rem', letterSpacing: '0.08em' }}
                      >
                        Best Choice ({PRIORITY_OPTIONS.find((p) => p.key === priorityMode)?.label})
                      </span>
                    </div>
                    {weatherInfo && (
                      <div className="d-flex flex-wrap align-items-center gap-1 justify-content-end">
                        <Badge bg="" className="zone-pill">
                          {weatherInfo.is_forecast ? `At Start (${simData.planned_departure_display})` : 'At Start (Now)'}:{' '}
                          {weatherInfo.condition_label} • {weatherInfo.temperature_c}°C ({weatherInfo.precipitation_mm} mm)
                        </Badge>
                        {weatherInfo.is_forecast && weatherInfo.live_condition_label && (
                          <Badge
                            bg=""
                            className="zone-pill"
                            style={{ opacity: 0.85 }}
                          >
                            Live Now ({simData.origin?.name}): {weatherInfo.live_condition_label} • {weatherInfo.live_temperature_c}°C
                          </Badge>
                        )}
                      </div>
                    )}
                  </div>

                  <div
                    className="fw-bold text-heading-cc mb-2"
                    style={{ fontSize: '1.15rem', letterSpacing: '-0.01em' }}
                  >
                    {simData.origin?.name} <span className="text-accent-cc mx-1">→</span> {simData.destination?.name}
                  </div>

                  <h2 className="h4 fw-bold text-heading-cc mb-2">
                    {recommendedRoute?.name} — ~{Math.round(recommendedRoute?.p50_min || 0)} mins ({recommendedRoute?.total_distance_km} km • ₹{recommendedRoute?.total_cost_inr})
                  </h2>

                  {recommendedRoute?.mode_steps_summary && (
                    <div className="cc-subcard p-2 px-3 mb-3" style={{ fontSize: '0.86rem', lineHeight: 1.45 }}>
                      <strong className="text-accent-cc">What to do: </strong>
                      <span className="text-heading-cc">{recommendedRoute.mode_steps_summary}</span>
                    </div>
                  )}

                  <Row className="g-2 my-2">
                    <Col xs={6} sm={3}>
                      <div className="cc-subcard p-2 px-3">
                        <div className="text-muted-cc" style={{ fontSize: '0.72rem' }}>Time Required</div>
                        <div className="metric-value fs-5 text-heading-cc">
                          ~{Math.round(recommendedRoute?.p50_min || 0)} min
                        </div>
                        <div className="text-muted-cc" style={{ fontSize: '0.7rem' }}>
                          {recommendedRoute?.weather_delay_min > 0
                            ? `Includes +${Math.round(recommendedRoute.weather_delay_min)}m weather delay`
                            : 'No weather delay'}
                        </div>
                      </div>
                    </Col>
                    <Col xs={6} sm={3}>
                      <div className="cc-subcard p-2 px-3">
                        <div className="text-muted-cc" style={{ fontSize: '0.72rem' }}>Distance Covered</div>
                        <div className="metric-value fs-5 text-heading-cc d-flex align-items-center gap-1">
                          <MapPin size={14} className="text-accent-cc" />
                          {recommendedRoute?.total_distance_km} km
                        </div>
                      </div>
                    </Col>
                    <Col xs={6} sm={3}>
                      <div className="cc-subcard p-2 px-3">
                        <div className="text-muted-cc" style={{ fontSize: '0.72rem' }}>Leave By (IST)</div>
                        <div className="metric-value fs-6 text-accent-cc">
                          {recommendedRoute?.recommended_latest_departure_display}
                        </div>
                      </div>
                    </Col>
                    <Col xs={6} sm={3}>
                      <div className="cc-subcard p-2 px-3">
                        <div className="text-muted-cc" style={{ fontSize: '0.72rem' }}>Estimated Fare</div>
                        <div
                          className="metric-value"
                          style={{
                            color: 'var(--risk-low)',
                            fontSize: recommendedRoute?.fare_range_display?.includes('–') ? '1.0rem' : '1.25rem',
                          }}
                        >
                          {recommendedRoute?.fare_range_display || `₹${recommendedRoute?.total_cost_inr}`}
                        </div>
                      </div>
                    </Col>
                  </Row>

                  <div
                    className="d-inline-flex align-items-center gap-2 rounded-3 risk-badge-low mt-2"
                    style={{ padding: '0.38rem 0.78rem', fontSize: '0.84rem' }}
                  >
                    <Shield size={15} />
                    <strong>{recommendedRoute?.departure_advice}</strong>
                  </div>
                </div>

                {/* Official Advisory & Estimate Disclaimer */}
                <div
                  className="cc-card px-3 py-2 d-flex align-items-start gap-2"
                  role="note"
                  style={{
                    borderColor: 'var(--border-subtle)',
                    fontSize: '0.78rem',
                    lineHeight: 1.45,
                  }}
                >
                  <AlertTriangle
                    size={15}
                    className="flex-shrink-0 mt-1"
                    style={{ color: 'var(--risk-med)' }}
                  />
                  <div className="text-muted-cc">
                    <strong className="text-heading-cc">Official Advisory Notice:</strong>{' '}
                    Displayed travel durations, route schedules, and fare figures (anchored to BMRCL, BMTC Vayu Vajra,
                    Bengaluru Urban DTA, Karnataka Transport Department, and NHAI December 2026 baselines) are
                    statistical estimates and remain subject to variation under live traffic conditions, inclement
                    weather, operator surge pricing, and unforeseen civic or operational disruptions. Commuters are
                    advised to verify real-time fares and departures prior to travel.
                  </div>
                </div>

                {/* 2. Route Comparison Cards */}
                <RouteComparisonCards
                  routes={simData.routes}
                  selectedRouteIndex={selectedRouteIndex}
                  onSelectRoute={setSelectedRouteIndex}
                  personalVehicleType={personalVehicleType}
                  onTogglePersonalVehicle={handleTogglePersonalVehicle}
                />

                {/* 3. Trip Predictability Chart */}
                <div className="cc-card p-3 p-md-4">
                  <div className="mb-3">
                    <h5 className="h6 fw-bold text-heading-cc mb-1">
                      How Predictable Is Your Trip?
                    </h5>
                    <small className="text-muted-cc">
                      Taller, narrower curves mean steady arrival times. Wide, stretched curves mean unpredictable traffic jams.
                    </small>
                  </div>
                  <DistributionChart
                    xAxisMinutes={simData.distribution_x_axis_min}
                    routes={simData.routes}
                    theme={theme}
                  />
                </div>

                {/* 4. Interactive Corridor Map & Step-by-Step Timeline */}
                <Row className="g-4">
                  <Col xs={12} xl={6}>
                    <div className="cc-card p-3 h-100">
                      <CommuteRaceReplay routes={simData.routes} />
                    </div>
                  </Col>

                  <Col xs={12} xl={6}>
                    <div className="cc-card p-3 h-100">
                      <div className="d-flex align-items-center justify-content-between mb-3">
                        <div>
                          <h6 className="fw-bold text-heading-cc mb-0">Step-by-Step Journey</h6>
                          <small className="text-muted-cc">{selectedRoute?.name}</small>
                        </div>
                        <Badge bg="" className="risk-badge-low d-flex align-items-center gap-1">
                          <Timer size={12} /> Total: ~{Math.round(selectedRoute?.p50_min || 0)} min
                        </Badge>
                      </div>

                      <div className="mt-2">
                        {selectedRoute?.legs?.map((leg, i) => (
                          <div key={`${leg.segment_id}-${i}`} className="timeline-step">
                            <span className="timeline-dot" />
                            <div className="d-flex align-items-start justify-content-between gap-2">
                              <div>
                                <div className="fw-semibold text-heading-cc" style={{ fontSize: '0.88rem' }}>
                                  {leg.label}
                                </div>
                                <div className="text-muted-cc" style={{ fontSize: '0.76rem' }}>
                                  <span className="text-accent-cc fw-semibold text-uppercase">{leg.mode}</span> •{' '}
                                  {leg.distance_km} km • ₹{leg.cost_inr}
                                </div>
                              </div>
                              <div className="text-end flex-shrink-0">
                                <div className="fw-bold text-heading-cc" style={{ fontSize: '0.85rem' }}>
                                  ~{Math.round(leg.p50_min)} min
                                </div>
                                <div style={{ fontSize: '0.7rem' }} className="text-muted-cc">
                                  up to {Math.round(leg.p95_min)} min
                                </div>
                              </div>
                            </div>

                            {leg.active_alerts?.length > 0 && (
                              <div className="mt-1 d-flex flex-wrap gap-1">
                                {leg.active_alerts.map((al) => (
                                  <Badge key={al.id} bg="" className="risk-badge-high" style={{ fontSize: '0.68rem' }}>
                                    ⚠ {al.title}
                                  </Badge>
                                ))}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  </Col>
                </Row>

                {/* 5. Live Interactive AI Agent */}
                <CommuteAssistant simData={simData} />
              </>
            )}
          </Col>
        </Row>
      </Container>

      <VarionMascot simData={simData} onOpenChat={handleScrollToChat} />
    </div>
  );
}
