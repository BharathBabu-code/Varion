import React from 'react';
import { Badge, Col, Row } from 'react-bootstrap';
import { CheckCircle2, Clock, MapPin, ShieldAlert } from 'lucide-react';

function getRiskBadgeClass(latePct) {
  if (latePct <= 15) return 'risk-badge-low';
  if (latePct <= 35) return 'risk-badge-med';
  return 'risk-badge-high';
}

function getModeAccentVar(name) {
  const n = (name || '').toLowerCase();
  if (n.includes('metro')) return 'var(--mode-metro)';
  if (n.includes('bus')) return 'var(--mode-bus)';
  if (n.includes('auto')) return 'var(--mode-auto)';
  return 'var(--mode-cab)';
}

export default function RouteComparisonCards({
  routes,
  selectedRouteIndex,
  onSelectRoute,
  personalVehicleType = 'car',
  onTogglePersonalVehicle,
}) {
  if (!routes?.length) return null;

  const colMd = routes.length === 4 ? 6 : routes.length === 2 ? 6 : 4;

  return (
    <Row className="g-3">
      {routes.map((route, idx) => {
        const isSelected = idx === selectedRouteIndex;
        const lateRiskPct =
          route.late_probability_from_planned_start_pct ??
          route.late_probability_on_average_departure_pct;
        const riskClass = getRiskBadgeClass(lateRiskPct);
        const modeAccent = getModeAccentVar(route.name);
        const hasSurge = route.fare_range_display?.includes('–');

        return (
          <Col key={route.strategy_key} xs={12} md={colMd}>
            <div
              role="button"
              tabIndex={0}
              onClick={() => onSelectRoute(idx)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') onSelectRoute(idx);
              }}
              className={`p-3 pt-4 h-100 d-flex flex-column justify-content-between position-relative ${
                route.is_recommended ? 'cc-card cc-card-recommended' : 'cc-card'
              }`}
              style={{
                cursor: 'pointer',
                outline:
                  isSelected && !route.is_recommended
                    ? '1.5px solid var(--border-glow)'
                    : 'none',
              }}
            >
              {/* Floating top-left Recommended pill */}
              {route.is_recommended && (
                <Badge
                  bg=""
                  className="position-absolute d-flex align-items-center gap-1 px-2 py-1"
                  style={{
                    top: '-10px',
                    left: '14px',
                    background: 'var(--accent-gradient)',
                    color: '#ffffff',
                    fontSize: '0.68rem',
                    fontWeight: 600,
                    borderRadius: '999px',
                    boxShadow: '0 4px 12px -4px var(--border-glow)',
                  }}
                >
                  <CheckCircle2 size={11} strokeWidth={2} /> Recommended
                </Badge>
              )}

              <div>
                <div className="d-flex align-items-start justify-content-between gap-2 mb-2">
                  <div>
                    <div className="d-flex align-items-center gap-2">
                      <span
                        className="rounded-circle flex-shrink-0"
                        style={{ width: 9, height: 9, background: modeAccent }}
                      />
                      <span className="fw-semibold text-heading-cc" style={{ fontSize: '0.96rem' }}>
                        {route.name}
                      </span>
                    </div>
                    <div className="d-flex align-items-center gap-1 text-muted-cc mt-1" style={{ fontSize: '0.78rem' }}>
                      <MapPin size={12} strokeWidth={1.75} style={{ color: modeAccent }} />
                      <strong className="text-heading-cc">{route.total_distance_km} km</strong> • {route.legs.length} step{route.legs.length > 1 ? 's' : ''}
                    </div>
                  </div>

                  {!route.is_recommended && !route.is_personal_vehicle && (
                    <Badge bg="" className={`${riskClass} d-flex align-items-center gap-1 px-2 py-1`} style={{ fontSize: '0.68rem' }}>
                      <ShieldAlert size={11} strokeWidth={1.75} /> {Math.round(lateRiskPct)}% Miss Risk
                    </Badge>
                  )}

                  {route.is_personal_vehicle && onTogglePersonalVehicle && (
                    <div
                      className="d-flex rounded-pill p-0.5"
                      style={{
                        background: 'var(--bg-subcard)',
                        border: '1px solid var(--border-subtle)',
                        padding: '2px',
                        gap: '2px',
                      }}
                      onClick={(e) => e.stopPropagation()}
                    >
                      {['car', 'bike'].map((vType) => {
                        const active = personalVehicleType === vType;
                        return (
                          <button
                            key={vType}
                            type="button"
                            onClick={() => onTogglePersonalVehicle(vType)}
                            className="btn btn-sm rounded-pill px-2 py-0"
                            style={{
                              fontSize: '0.68rem',
                              fontWeight: 600,
                              border: 'none',
                              background: active ? 'var(--accent-gradient)' : 'transparent',
                              color: active ? '#ffffff' : 'var(--text-secondary)',
                              lineHeight: '1.7',
                            }}
                          >
                            {vType === 'car' ? 'Car' : 'Bike'}
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>

                {route.mode_steps_summary && (
                  <div className="text-muted-cc mb-2" style={{ fontSize: '0.73rem', lineHeight: 1.4 }}>
                    {route.mode_steps_summary}
                  </div>
                )}

                <div
                  className="row g-2 my-2 py-2 border-top border-bottom"
                  style={{ borderColor: 'var(--border-subtle)' }}
                >
                  <div className="col-4">
                    <div className="text-muted-cc" style={{ fontSize: '0.7rem' }}>Typical</div>
                    <div className="metric-value fs-5 text-heading-cc">{Math.round(route.p50_min)}m</div>
                  </div>
                  <div className="col-4">
                    <div className="text-muted-cc" style={{ fontSize: '0.7rem' }}>Heavy Traffic</div>
                    <div
                      className="metric-value fs-5"
                      style={{
                        color:
                          Math.round(route.p95_min - route.p50_min) <= 10
                            ? 'var(--risk-low)'
                            : Math.round(route.p95_min - route.p50_min) <= 20
                            ? 'var(--risk-med)'
                            : 'var(--risk-high)',
                      }}
                    >
                      {Math.round(route.p95_min)}m
                    </div>
                  </div>
                  <div className="col-4">
                    <div className="text-muted-cc" style={{ fontSize: '0.7rem' }}>Est. Fare</div>
                    <div className="d-flex flex-column">
                      <span
                        className="metric-value text-heading-cc"
                        style={{ fontSize: hasSurge ? '0.88rem' : '1.15rem' }}
                      >
                        {route.fare_range_display || `₹${route.total_cost_inr}`}
                      </span>
                      {(hasSurge || route.has_surge_warning) && (
                        <Badge bg="" className="risk-badge-med mt-1" style={{ fontSize: '0.6rem', width: 'fit-content' }}>
                          {route.has_surge_warning ? 'Surge Warning' : 'Surge Est.'}
                        </Badge>
                      )}
                      {route.is_personal_vehicle && route.fuel_note && (
                        <span className="text-muted-cc mt-1" style={{ fontSize: '0.62rem', lineHeight: 1.2 }}>
                          {route.fuel_note}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              </div>

              <div>
                <div className="d-flex align-items-center justify-content-between pt-1">
                  <span className="text-muted-cc d-flex align-items-center gap-1" style={{ fontSize: '0.76rem' }}>
                    <Clock size={13} strokeWidth={1.75} /> Leave By (IST):
                  </span>
                  <span className="fw-bold text-accent-cc" style={{ fontSize: '0.84rem', fontVariantNumeric: 'tabular-nums' }}>
                    {route.recommended_latest_departure_display}
                  </span>
                </div>
                {route.transfer_wait_min > 0 && (
                  <div className="text-muted-cc mt-1" style={{ fontSize: '0.71rem' }}>
                    Includes ~{Math.round(route.transfer_wait_min)} min pickup / waiting time
                  </div>
                )}
                {route.weather_delay_min > 0 && (
                  <div className="text-muted-cc mt-1" style={{ fontSize: '0.71rem' }}>
                    Weather impact: +{Math.round(route.weather_delay_min)} min
                  </div>
                )}
                {route.alert_delay_min >= 2 && (
                  <div className="mt-1 fw-semibold" style={{ fontSize: '0.71rem', color: 'var(--risk-med)' }}>
                    ⚠️ +{Math.round(route.alert_delay_min)}m from active alerts
                  </div>
                )}
                {route.departure_advice && (
                  <div className="text-muted-cc mt-1" style={{ fontSize: '0.71rem', lineHeight: 1.35 }}>
                    {route.departure_advice}
                  </div>
                )}
              </div>
            </div>
          </Col>
        );
      })}
    </Row>
  );
}
