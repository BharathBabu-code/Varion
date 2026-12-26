import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Badge } from 'react-bootstrap';
import { Flag, Trophy } from 'lucide-react';

function getModeEmoji(mode) {
  switch ((mode || '').toLowerCase()) {
    case 'metro':
      return '🚇';
    case 'bus':
      return '🚌';
    case 'auto':
      return '🛺';
    case 'walk':
      return '🚶';
    case 'bike':
      return '🏍️';
    case 'car':
      return '🚗';
    case 'cab':
    default:
      return '🚕';
  }
}

function getModeColor(mode) {
  switch ((mode || '').toLowerCase()) {
    case 'metro':
      return 'var(--mode-metro)';
    case 'bus':
      return 'var(--mode-bus)';
    case 'auto':
    case 'bike':
      return 'var(--mode-auto)';
    case 'walk':
      return 'var(--mode-walk)';
    case 'car':
    case 'cab':
    default:
      return 'var(--mode-cab)';
  }
}

function getModeBg(mode) {
  switch ((mode || '').toLowerCase()) {
    case 'metro':
      return 'var(--mode-metro-bg)';
    case 'bus':
      return 'var(--mode-bus-bg)';
    case 'auto':
    case 'bike':
      return 'var(--mode-auto-bg)';
    case 'car':
    case 'cab':
    default:
      return 'var(--mode-cab-bg)';
  }
}

function buildRouteSegments(route) {
  const legs = (route?.legs || []).filter((l) => l.mode !== 'transfer_wait');
  const totalLegTime = legs.reduce((acc, l) => acc + Math.max(1, l.p50_min || 1), 0) || 1;
  let cursor = 0;
  return legs.map((leg) => {
    const share = Math.max(1, leg.p50_min || 1) / totalLegTime;
    const startFrac = cursor;
    cursor += share;
    return {
      mode: leg.mode,
      label: leg.label,
      startFrac,
      endFrac: cursor,
      originName: leg.origin_name,
      destinationName: leg.destination_name,
    };
  });
}

export default function CommuteRaceReplay({ routes }) {
  const [elapsedMin, setElapsedMin] = useState(0);
  const rafRef = useRef(null);
  const pauseTimerRef = useRef(null);
  const startTsRef = useRef(null);

  const raceData = useMemo(() => {
    if (!routes?.length) return { items: [], maxTime: 60 };
    const items = routes.map((route, idx) => {
      const displayTime = Math.max(1, Number(route.p50_min || 1));
      const segments = buildRouteSegments(route);
      return {
        route,
        idx,
        displayTime,
        segments,
      };
    });
    const maxTime = Math.max(...items.map((x) => x.displayTime), 5);
    const ranked = [...items].sort((a, b) => a.displayTime - b.displayTime);
    const rankMap = new Map();
    ranked.forEach((it, rIdx) => rankMap.set(it.route.strategy_key, rIdx + 1));

    return {
      maxTime,
      items: items.map((it) => ({
        ...it,
        finishRank: rankMap.get(it.route.strategy_key) || 1,
      })),
    };
  }, [routes]);

  useEffect(() => {
    if (!raceData.items.length) return;
    let cancelled = false;
    const runDurationMs = 4200;
    const pauseMs = 2500;

    const startCycle = () => {
      if (cancelled) return;
      setElapsedMin(0);
      startTsRef.current = null;

      const tick = (ts) => {
        if (cancelled) return;
        if (!startTsRef.current) startTsRef.current = ts;
        const frac = Math.min(1, (ts - startTsRef.current) / runDurationMs);
        setElapsedMin(frac * raceData.maxTime);

        if (frac < 1) {
          rafRef.current = requestAnimationFrame(tick);
        } else {
          pauseTimerRef.current = setTimeout(() => {
            if (!cancelled) startCycle();
          }, pauseMs);
        }
      };

      rafRef.current = requestAnimationFrame(tick);
    };

    startCycle();

    return () => {
      cancelled = true;
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      if (pauseTimerRef.current) clearTimeout(pauseTimerRef.current);
    };
  }, [raceData]);

  if (!raceData.items.length) return null;

  const rankedSummary = [...raceData.items].sort((a, b) => a.finishRank - b.finishRank);
  const rankLabel = (r) => (r === 1 ? '1st' : r === 2 ? '2nd' : r === 3 ? '3rd' : `${r}th`);

  return (
    <div className="d-flex flex-column gap-3">
      <div className="d-flex align-items-center justify-content-between">
        <h6 className="mb-0 fw-bold text-heading-cc brand-font">
          Fastest Route Comparison
        </h6>
        <span
          className="fw-bold text-heading-cc metric-value"
          style={{ fontSize: '0.88rem' }}
        >
          {Math.round(elapsedMin)} / {Math.round(raceData.maxTime)} min
        </span>
      </div>

      {/* F1-Style Telemetry Pill Lanes */}
      <div className="d-flex flex-column gap-3">
        {raceData.items.map(({ route, displayTime, segments, finishRank }) => {
          const frac = Math.min(1, elapsedMin / displayTime);
          const pct = Math.min(93, Math.max(0, frac * 91));
          const finished = elapsedMin >= displayTime - 0.05;

          const activeSeg =
            segments.find((s) => frac >= s.startFrac && frac <= s.endFrac) ||
            segments[segments.length - 1] || { mode: 'cab' };
          const activeEmoji = getModeEmoji(activeSeg.mode);
          const modeColor = getModeColor(activeSeg.mode);
          const modeBg = getModeBg(activeSeg.mode);

          const transferPoints = segments.slice(1).map((s) => s.startFrac * 91);

          return (
            <div key={route.strategy_key} className="d-flex flex-column gap-1">
              <div className="d-flex align-items-center justify-content-between gap-2 px-1">
                <div className="d-flex align-items-center gap-2 flex-wrap">
                  <span
                    className="rounded-circle"
                    style={{ width: 8, height: 8, background: modeColor }}
                  />
                  <span className="fw-semibold text-heading-cc" style={{ fontSize: '0.84rem' }}>
                    {route.name}
                  </span>
                  <span className="text-muted-cc" style={{ fontSize: '0.72rem', fontVariantNumeric: 'tabular-nums' }}>
                    {route.total_distance_km} km • {route.fare_range_display || `₹${route.total_cost_inr}`}
                  </span>
                </div>

                <div className="d-flex align-items-center gap-2 flex-shrink-0">
                  {finished && finishRank === 1 && (
                    <Badge
                      bg=""
                      className="risk-badge-low d-flex align-items-center gap-1"
                      style={{ fontSize: '0.66rem', boxShadow: '0 0 10px var(--risk-low-bg)' }}
                    >
                      <Trophy size={10} strokeWidth={2} /> 1st • {route.fare_range_display || `₹${route.total_cost_inr}`}
                    </Badge>
                  )}
                  {finished && finishRank > 1 && (
                    <span className="text-muted-cc" style={{ fontSize: '0.7rem' }}>
                      #{finishRank}
                    </span>
                  )}
                  <span
                    className="fw-bold metric-value"
                    style={{
                      color: finished && finishRank === 1 ? 'var(--risk-low)' : 'var(--text-primary)',
                      fontSize: '0.82rem',
                    }}
                  >
                    {finished
                      ? `~${Math.round(displayTime)}m`
                      : `${Math.min(Math.round(elapsedMin), Math.round(displayTime))}m`}
                  </span>
                </div>
              </div>

              {/* Pill-Shaped Telemetry Track */}
              <div
                className="race-lane-track"
                style={{
                  borderColor: finished && finishRank === 1 ? 'var(--risk-low)' : 'var(--border-subtle)',
                }}
              >
                {/* Mode-Tinted Motion Trail */}
                <div
                  className="position-absolute top-0 bottom-0 start-0"
                  style={{
                    width: `calc(${pct}% + 18px)`,
                    background: modeBg,
                    borderRight: `2px solid ${modeColor}`,
                    borderRadius: '999px',
                    transition: 'background 0.25s ease',
                    opacity: 0.72,
                  }}
                />

                {/* Faint Dashed Center Line */}
                <div
                  className="w-100"
                  style={{
                    borderTop: '2px dashed var(--border-subtle)',
                    position: 'relative',
                    zIndex: 1,
                  }}
                />

                {/* Transfer Station Dots */}
                {transferPoints.map((tp, tIdx) => (
                  <div
                    key={tIdx}
                    title="Mode transfer point"
                    className="position-absolute rounded-circle"
                    style={{
                      left: `calc(${tp}% + 14px)`,
                      top: '50%',
                      transform: 'translate(-50%, -50%)',
                      width: '9px',
                      height: '9px',
                      background: modeColor,
                      border: '2px solid var(--bg-canvas)',
                      zIndex: 2,
                    }}
                  />
                ))}

                {/* Finish Marker at 100% */}
                <div
                  className="position-absolute d-flex align-items-center justify-content-center"
                  style={{
                    right: '12px',
                    top: '50%',
                    transform: 'translateY(-50%)',
                    zIndex: 2,
                    color: 'var(--text-muted)',
                  }}
                >
                  <Flag size={14} strokeWidth={1.75} />
                </div>

                {/* Moving Vehicle Icon (all face RIGHT, including walking person) */}
                <div
                  className="position-absolute"
                  style={{
                    left: `calc(${pct}% + 4px)`,
                    top: '50%',
                    transform: 'translate(-15%, -52%)',
                    zIndex: 3,
                    willChange: 'left',
                  }}
                >
                  <span
                    role="img"
                    aria-label={activeSeg.mode}
                    style={{
                      fontSize: '1.5rem',
                      lineHeight: 1,
                      display: 'inline-block',
                      transform: 'scaleX(-1)',
                      filter: finished ? `drop-shadow(0 0 8px ${modeColor})` : 'none',
                    }}
                  >
                    {activeEmoji}
                  </span>
                </div>
              </div>

              {segments.length > 1 && (
                <div className="d-flex align-items-center justify-content-between text-muted-cc px-1" style={{ fontSize: '0.67rem' }}>
                  <span>
                    Active: <strong className="text-heading-cc text-capitalize">{activeSeg.mode}</strong>
                  </span>
                  <span>
                    {segments.map((s) => `${getModeEmoji(s.mode)} ${s.mode}`).join(' → ')}
                  </span>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Clean 1st / 2nd / 3rd Finish Order Summary */}
      <div
        className="pt-2 border-top d-flex flex-wrap gap-2"
        style={{ borderColor: 'var(--border-subtle)' }}
      >
        {rankedSummary.map(({ route, finishRank }) => {
          const primaryMode = route.legs?.[0]?.mode || 'cab';
          return (
            <div
              key={route.strategy_key}
              className={`cc-subcard px-2 py-1 d-flex align-items-center gap-2 ${
                finishRank === 1 ? 'risk-badge-low' : ''
              }`}
              style={{ fontSize: '0.74rem' }}
            >
              <span
                className="rounded-circle"
                style={{
                  width: 8,
                  height: 8,
                  background: getModeColor(primaryMode),
                  display: 'inline-block',
                }}
              />
              <strong>{rankLabel(finishRank)}:</strong>
              <span className="fw-semibold">{route.name}</span>
              <span className="text-muted-cc" style={{ fontVariantNumeric: 'tabular-nums' }}>
                (~{Math.round(route.p50_min)}m)
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
