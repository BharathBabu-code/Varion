import React from 'react';
import { Badge, Col, Row } from 'react-bootstrap';
import { CheckCircle2, Clock, MapPin, ShieldAlert } from 'lucide-react';

function getRiskBadgeClass(latePct) {
  if (latePct <= 15) return 'risk-badge-low';
  if (latePct <= 35) return 'risk-badge-med';
  return 'risk-badge-high';
}

export default function RouteComparisonCards({
  routes,
  selectedRouteIndex,
  onSelectRoute,
}) {
  if (!routes?.length) return null;

  return (
    <Row className="g-3">
      {routes.map((route, idx) => {
        const isSelected = idx === selectedRouteIndex;
        const lateRiskPct = route.late_probability_from_planned_start_pct ?? route.late_probability_on_average_departure_pct;
        const riskClass = getRiskBadgeClass(lateRiskPct);

        return (
          <Col key={route.strategy_key} xs={12} md={routes.length === 2 ? 6 : 4}>
            <div
              role="button"
              tabIndex={0}
              onClick={() => onSelectRoute(idx)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') onSelectRoute(idx);
              }}
              className={`p-3 h-100 d-flex flex-column justify-content-between ${
                route.is_recommended ? 'cc-card cc-card-recommended' : 'cc-card'
              }`}
              style={{
                cursor: 'pointer',
                outline: isSelected ? '2px solid var(--accent-primary)' : 'none',
              }}
            >
              <div>
                <div className="d-flex align-items-start justify-content-between gap-2 mb-2">
                  <div>
                    <span className="fw-semibold text-heading-cc" style={{ fontSize: '0.96rem' }}>
                      {route.name}
                    </span>
                    <div className="d-flex align-items-center gap-1 text-muted-cc" style={{ fontSize: '0.78rem' }}>
                      <MapPin size={12} className="text-accent-cc" />
                      <strong>{route.total_distance_km} km</strong> • {route.legs.length} step{route.legs.length > 1 ? 's' : ''}
                    </div>
                  </div>

                  {route.is_recommended ? (
                    <Badge bg="" className="risk-badge-low d-flex align-items-center gap-1 px-2 py-1">
                      <CheckCircle2 size={12} /> Best Choice
                    </Badge>
                  ) : (
                    <Badge bg="" className={`${riskClass} d-flex align-items-center gap-1 px-2 py-1`}>
                      <ShieldAlert size={12} /> {Math.round(lateRiskPct)}% Miss Risk
                    </Badge>
                  )}
                </div>

                {route.mode_steps_summary && (
                  <div className="text-muted-cc mb-2" style={{ fontSize: '0.73rem', lineHeight: 1.35 }}>
                    {route.mode_steps_summary}
                  </div>
                )}

                <div className="row g-2 my-2 py-2 border-top border-bottom" style={{ borderColor: 'var(--border-subtle)' }}>
                  <div className="col-4">
                    <div className="text-muted-cc" style={{ fontSize: '0.72rem' }}>Typical Time</div>
                    <div className="metric-value fs-5 text-heading-cc">{Math.round(route.p50_min)} min</div>
                  </div>
                  <div className="col-4">
                    <div className="text-muted-cc" style={{ fontSize: '0.72rem' }}>Heavy Traffic</div>
                    <div
                      className="metric-value fs-5"
                      style={{
                        color: route.is_recommended ? 'var(--risk-low)' : 'var(--risk-high)',
                      }}
                    >
                      {Math.round(route.p95_min)} min
                    </div>
                  </div>
                  <div className="col-4">
                    <div className="text-muted-cc" style={{ fontSize: '0.72rem' }}>Est. Fare</div>
                    <div className="metric-value text-heading-cc" style={{ fontSize: route.fare_range_display?.includes('–') ? '0.92rem' : '1.15rem' }}>
                      {route.fare_range_display || `₹${route.total_cost_inr}`}
                    </div>
                  </div>
                </div>
              </div>

              <div>
                <div className="d-flex align-items-center justify-content-between pt-1">
                  <span className="text-muted-cc d-flex align-items-center gap-1" style={{ fontSize: '0.76rem' }}>
                    <Clock size={13} /> Leave By (IST):
                  </span>
                  <span className="fw-bold text-accent-cc" style={{ fontSize: '0.84rem' }}>
                    {route.recommended_latest_departure_display}
                  </span>
                </div>
                {route.transfer_wait_min > 0 && (
                  <div className="text-muted-cc mt-1" style={{ fontSize: '0.72rem' }}>
                    Includes ~{Math.round(route.transfer_wait_min)} min transfer / boarding wait
                  </div>
                )}
                {route.weather_delay_min > 0 && (
                  <div className="text-muted-cc mt-1" style={{ fontSize: '0.72rem' }}>
                    Weather impact: +{Math.round(route.weather_delay_min)} min
                  </div>
                )}
                {route.departure_advice && (
                  <div className="text-muted-cc mt-1" style={{ fontSize: '0.72rem', lineHeight: 1.35 }}>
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
