import React, { useState } from 'react';
import { Alert, Badge, Button, Form, Modal } from 'react-bootstrap';
import { AlertTriangle, PlusCircle, Radio, ShieldCheck } from 'lucide-react';
import { ingestAlert } from '../api/client';

function getMultiplierBadge(mult) {
  if (mult >= 1.4) return 'risk-badge-high';
  if (mult >= 1.15) return 'risk-badge-med';
  return 'risk-badge-low';
}

export default function DisruptionFeed({ alerts, onAlertIngested }) {
  const [showModal, setShowModal] = useState(false);
  const [rawText, setRawText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleIngest = async (e) => {
    e.preventDefault();
    if (!rawText.trim()) return;
    setSubmitting(true);
    setError('');
    try {
      await ingestAlert({ raw_text: rawText.trim(), source_name: 'Command Center Operator' });
      setRawText('');
      setShowModal(false);
      onAlertIngested?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <div className="cc-card p-3">
        <div className="d-flex align-items-center justify-content-between mb-3">
          <div className="d-flex align-items-center gap-2">
            <Radio size={17} style={{ color: 'var(--risk-med)' }} />
            <h6 className="mb-0 fw-bold text-heading-cc">Live Civic Disruption Feed</h6>
          </div>
          <Button
            variant=""
            size="sm"
            className="btn-cc-outline d-flex align-items-center gap-1"
            onClick={() => setShowModal(true)}
          >
            <PlusCircle size={14} /> Ingest Alert
          </Button>
        </div>

        {!alerts?.length ? (
          <p className="text-muted-cc small mb-0">No active disruptions reported.</p>
        ) : (
          <div className="d-flex flex-column gap-2">
            {alerts.map((alert) => (
              <div
                key={alert.id}
                className="cc-subcard"
                style={{ padding: '0.7rem 0.85rem' }}
              >
                <div className="d-flex align-items-start justify-content-between gap-2 mb-1">
                  <span className="fw-semibold text-heading-cc" style={{ fontSize: '0.84rem' }}>
                    {alert.title}
                  </span>
                  <Badge bg="" className={`${getMultiplierBadge(alert.severity_multiplier)} flex-shrink-0`}>
                    {alert.severity_multiplier}x Delay
                  </Badge>
                </div>
                <p className="text-muted-cc mb-2" style={{ fontSize: '0.78rem', lineHeight: 1.4 }}>
                  {alert.summary}
                </p>
                <div className="d-flex flex-wrap gap-1">
                  {(alert.affected_zones || []).map((z) => (
                    <span key={z} className="badge rounded-pill zone-pill">
                      #{z}
                    </span>
                  ))}
                  {(alert.affected_modes || []).map((m) => (
                    <span
                      key={m}
                      className="badge rounded-pill"
                      style={{
                        background: 'var(--bg-surface-elevated)',
                        color: 'var(--text-secondary)',
                        border: '1px solid var(--border-subtle)',
                        fontSize: '0.68rem',
                      }}
                    >
                      {m}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <Modal show={showModal} onHide={() => setShowModal(false)} centered contentClassName="cc-card">
        <Modal.Header closeButton className="border-bottom" style={{ borderColor: 'var(--border-subtle)' }}>
          <Modal.Title className="fs-6 fw-bold text-heading-cc d-flex align-items-center gap-2">
            <AlertTriangle size={18} style={{ color: 'var(--risk-med)' }} />
            Ingest Civic / Traffic Disruption Alert
          </Modal.Title>
        </Modal.Header>
        <Form onSubmit={handleIngest}>
          <Modal.Body>
            {error && <Alert variant="danger" className="py-2 small">{error}</Alert>}
            <Form.Group className="mb-3">
              <Form.Label className="small text-muted-cc">
                Paste raw BTP / Citizen traffic alert (parsed via Pydantic + XML-delimited defense)
              </Form.Label>
              <Form.Control
                as="textarea"
                rows={3}
                value={rawText}
                onChange={(e) => setRawText(e.target.value)}
                placeholder="e.g. Heavy waterlogging reported at Silk Board and Bellandur ORR causing severe cab delays."
                required
              />
            </Form.Group>
            <div className="d-flex align-items-center gap-2 text-muted-cc" style={{ fontSize: '0.75rem' }}>
              <ShieldCheck size={14} style={{ color: 'var(--risk-low)' }} className="flex-shrink-0" />
              <span>Multiplier is strictly clamped [0.8x – 3.0x] and HTML-sanitized server-side.</span>
            </div>
          </Modal.Body>
          <Modal.Footer className="border-top" style={{ borderColor: 'var(--border-subtle)' }}>
            <Button variant="" className="btn-cc-outline btn-sm" onClick={() => setShowModal(false)}>
              Cancel
            </Button>
            <Button type="submit" className="btn-cc-primary btn-sm" disabled={submitting}>
              {submitting ? 'Parsing & Saving...' : 'Parse & Activate Alert'}
            </Button>
          </Modal.Footer>
        </Form>
      </Modal>
    </>
  );
}
