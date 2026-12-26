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
    case 'cab':
    default:
      return '🚕';
  }
}

function getLaneAccent(route, idx) {
  if (route.is_recommended) return 'var(--risk-low)';
  return idx % 2 === 0 ? 'var(--accent-primary)' : 'var(--risk-high)';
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
  const [isPaused, setIsPaused] = useState(false);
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
    const runDurationMs = 4200; // smooth pace until slowest vehicle finishes
    const pauseMs = 2500; // 2.5s pause after the last vehicle finishes before restarting

    const startCycle = () => {
      if (cancelled) return;
      setIsPaused(false);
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
          setIsPaused(true);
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

  return (
    <div className="d-flex flex-column gap-3">
      {/* Subtle Live Clock Header (no manual buttons) */}
      <div className="d-flex align-items-center justify-content-between">
        <span className="text-muted-cc" style={{ fontSize: '0.75rem' }}>
          {isPaused ? 'Finished — restarting automatically...' : 'Auto-simulating displayed typical times'}
        </span>
        <span
          className="fw-bold text-heading-cc"
          style={{ fontSize: '0.8rem', fontVariantNumeric: 'tabular-nums' }}
        >
          {Math.round(elapsedMin)} / {Math.round(raceData.maxTime)} min
        </span>
      </div>

      {/* Horizontal Vehicle Lanes */}
      <div className="d-flex flex-column gap-3">
        {raceData.items.map(({ route, idx, displayTime, segments, finishRank }) => {
          const accent = getLaneAccent(route, idx);
          const frac = Math.min(1, elapsedMin / displayTime);
          const pct = Math.min(96, Math.max(0, frac * 94));
          const finished = elapsedMin >= displayTime - 0.05;

          // Determine which actual vehicle icon is currently active along this lane
          const activeSeg =
            segments.find((s) => frac >= s.startFrac && frac <= s.endFrac) ||
            segments[segments.length - 1] || { mode: 'cab' };
          const activeEmoji = getModeEmoji(activeSeg.mode);

          // Transfer markers for multi-modal switches (e.g. Auto -> Metro)
          const transferPoints = segments.slice(1).map((s) => s.startFrac * 94);

          return (
            <div key={route.strategy_key} className="cc-subcard p-2 px-3">
              <div className="d-flex align-items-center justify-content-between gap-2 mb-2">
                <div className="d-flex align-items-center gap-2 flex-wrap">
                  <span className="fw-semibold text-heading-cc" style={{ fontSize: '0.84rem' }}>
                    {route.name}
                  </span>
                  <span className="text-muted-cc" style={{ fontSize: '0.7rem' }}>
                    ({route.total_distance_km} km • {route.fare_range_display || `₹${route.total_cost_inr}`})
                  </span>
                </div>

                <div className="d-flex align-items-center gap-2 flex-shrink-0">
                  {finished && finishRank === 1 && (
                    <Badge bg="" className="risk-badge-low d-flex align-items-center gap-1" style={{ fontSize: '0.65rem' }}>
                      <Trophy size={10} /> 1st
                    </Badge>
                  )}
                  {finished && finishRank > 1 && (
                    <span className="text-muted-cc" style={{ fontSize: '0.7rem' }}>
                      #{finishRank}
                    </span>
                  )}
                  <span
                    className="fw-bold"
                    style={{
                      color: finished ? accent : 'var(--text-primary)',
                      fontSize: '0.8rem',
                      fontVariantNumeric: 'tabular-nums',
                    }}
                  >
                    {finished
                      ? `~${Math.round(displayTime)} min`
                      : `${Math.min(Math.round(elapsedMin), Math.round(displayTime))} min`}
                  </span>
                </div>
              </div>

              {/* Road / Rail Track with Actual Moving Vehicle */}
              <div
                className="position-relative d-flex align-items-center"
                style={{ height: '38px' }}
              >
                {/* Dashed road/rail track line */}
                <div
                  className="w-100 rounded-pill"
                  style={{
                    height: '2px',
                    borderTop: `2px dashed var(--border-subtle)`,
                    position: 'relative',
                  }}
                />

                {/* Mode-switch transfer station markers (e.g., Auto → Metro handoff) */}
                {transferPoints.map((tp, tIdx) => (
                  <div
                    key={tIdx}
                    title="Mode transfer point"
                    className="position-absolute rounded-circle"
                    style={{
                      left: `calc(${tp}% + 10px)`,
                      top: '50%',
                      transform: 'translate(-50%, -50%)',
                      width: '9px',
                      height: '9px',
                      background: accent,
                      border: '2px solid var(--bg-surface-elevated)',
                      opacity: 0.85,
                      zIndex: 1,
                    }}
                  />
                ))}

                {/* Finish Line Flag */}
                <div
                  className="position-absolute end-0 d-flex align-items-center justify-content-center"
                  style={{
                    top: '50%',
                    transform: 'translateY(-50%)',
                    zIndex: 1,
                    color: 'var(--text-muted)',
                  }}
                >
                  <Flag size={14} />
                </div>

                {/* Moving Vehicle Icon (faces right using scaleX(-1) for standard emojis) */}
                <div
                  className="position-absolute d-flex flex-column align-items-center"
                  style={{
                    left: `${pct}%`,
                    top: '50%',
                    transform: 'translate(-15%, -52%)',
                    zIndex: 2,
                    willChange: 'left',
                  }}
                >
                  <span
                    role="img"
                    aria-label={activeSeg.mode}
                    style={{
                      fontSize: '1.55rem',
                      lineHeight: 1,
                      display: 'inline-block',
                      transform: activeSeg.mode === 'walk' ? 'none' : 'scaleX(-1)',
                      filter: finished ? `drop-shadow(0 0 8px ${accent})` : 'none',
                    }}
                  >
                    {activeEmoji}
                  </span>
                </div>
              </div>

              {/* Active mode label when switching mid-trip */}
              {segments.length > 1 && (
                <div className="d-flex align-items-center justify-content-between text-muted-cc" style={{ fontSize: '0.67rem' }}>
                  <span>
                    Currently: <strong className="text-heading-cc text-capitalize">{activeSeg.mode}</strong>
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

      {/* Exact 5,000-Run Win Rate Summary */}
      <div
        className="pt-2 border-top d-flex flex-wrap gap-2"
        style={{ borderColor: 'var(--border-subtle)' }}
      >
        {raceData.items.map(({ route, idx }) => (
          <div
            key={route.strategy_key}
            className="cc-subcard px-2 py-1 d-flex align-items-center gap-2"
            style={{ fontSize: '0.73rem' }}
          >
            <span
              className="rounded-circle"
              style={{
                width: 8,
                height: 8,
                background: getLaneAccent(route, idx),
                display: 'inline-block',
              }}
            />
            <span className="text-heading-cc fw-semibold">{route.name}:</span>
            <span className="text-muted-cc">
              fastest in <strong className="text-heading-cc">{route.win_rate_pct ?? 0}%</strong> of runs
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
