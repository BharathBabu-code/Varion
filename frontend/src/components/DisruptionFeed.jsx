import React, { useState } from 'react';
import { Alert, Badge, Button, Form, Modal } from 'react-bootstrap';
import {
  AlertTriangle,
  CheckCircle2,
  Eye,
  EyeOff,
  PlusCircle,
  Radio,
  ShieldCheck,
  ThumbsUp,
} from 'lucide-react';
import { ingestAlert, voteAlert } from '../api/client';

function getMultiplierBadge(mult) {
  if (mult >= 1.4) return 'risk-badge-high';
  if (mult >= 1.15) return 'risk-badge-med';
  return 'risk-badge-low';
}

const CATEGORY_LABELS = {
  vip_breakdown: 'VIP / Breakdown',
  waterlogging: 'Waterlogging',
  maintenance: 'Maintenance',
  long_term_infra: 'Long-Term Infra',
  cleared: 'Cleared',
  congestion: 'Congestion',
};

export default function DisruptionFeed({
  alerts,
  onAlertIngested,
  mutedAlertIds = [],
  onToggleMuteAlert,
}) {
  const [showModal, setShowModal] = useState(false);
  const [rawText, setRawText] = useState('');
  const [preview, setPreview] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [votingId, setVotingId] = useState(null);
  const [error, setError] = useState('');
  const [feedbackMsg, setFeedbackMsg] = useState('');

  const resetModal = () => {
    setShowModal(false);
    setRawText('');
    setPreview(null);
    setError('');
  };

  const handlePreview = async (e) => {
    e.preventDefault();
    const cleaned = rawText.trim();
    if (cleaned.length < 10) {
      setError('Please enter at least 10 characters describing the traffic alert.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const result = await ingestAlert({
        raw_text: cleaned,
        source_name: 'Command Center Operator',
        preview_only: true,
      });
      setPreview(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmPublish = async () => {
    setSubmitting(true);
    setError('');
    try {
      const res = await ingestAlert({
        raw_text: rawText.trim(),
        source_name: 'Command Center Operator',
        preview_only: false,
      });
      if (res.is_cleared) {
        setFeedbackMsg(`Cleared ${res.cleared_count || 0} matching active alert(s).`);
      } else if (res.merged) {
        setFeedbackMsg(`Merged into existing alert (now ${res.report_count} reports).`);
      } else {
        setFeedbackMsg('Alert published and applied to your simulation.');
      }
      resetModal();
      onAlertIngested?.();
      setTimeout(() => setFeedbackMsg(''), 4500);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleVote = async (alertId, vote) => {
    setVotingId(alertId);
    try {
      await voteAlert(alertId, vote);
      onAlertIngested?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setVotingId(null);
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

        {feedbackMsg && (
          <Alert variant="success" className="py-1 px-2 small mb-2">
            {feedbackMsg}
          </Alert>
        )}

        {!alerts?.length ? (
          <p className="text-muted-cc small mb-0">No active disruptions reported.</p>
        ) : (
          <div className="d-flex flex-column gap-2">
            {alerts.map((alert) => {
              const isMuted = mutedAlertIds.includes(alert.id);
              const catLabel = CATEGORY_LABELS[alert.category] || 'Congestion';
              return (
                <div
                  key={alert.id}
                  className="cc-subcard"
                  style={{
                    padding: '0.7rem 0.85rem',
                    opacity: isMuted ? 0.55 : 1,
                    transition: 'opacity 0.15s ease',
                  }}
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
                  <div className="d-flex flex-wrap gap-1 mb-2">
                    <span
                      className="badge rounded-pill"
                      style={{
                        background: 'var(--bg-surface-elevated)',
                        color: 'var(--accent-primary)',
                        border: '1px solid var(--border-subtle)',
                        fontSize: '0.66rem',
                      }}
                    >
                      {catLabel}
                    </span>
                    {alert.report_count > 1 && (
                      <span
                        className="badge rounded-pill"
                        style={{
                          background: 'var(--bg-surface-elevated)',
                          color: 'var(--text-primary)',
                          border: '1px solid var(--border-subtle)',
                          fontSize: '0.66rem',
                        }}
                      >
                        {alert.report_count} reports
                      </span>
                    )}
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
                          fontSize: '0.66rem',
                        }}
                      >
                        {m}
                      </span>
                    ))}
                  </div>

                  {/* Interactive Controls: What-If Mute + Crowd Votes */}
                  <div
                    className="d-flex flex-wrap align-items-center justify-content-between gap-1 pt-2 border-top"
                    style={{ borderColor: 'var(--border-subtle)' }}
                  >
                    {onToggleMuteAlert && (
                      <button
                        type="button"
                        className="btn btn-sm py-0 px-2 d-flex align-items-center gap-1"
                        style={{
                          fontSize: '0.68rem',
                          borderRadius: '999px',
                          background: isMuted ? 'var(--accent-primary)' : 'var(--bg-surface-elevated)',
                          color: isMuted ? '#ffffff' : 'var(--text-secondary)',
                          border: '1px solid var(--border-subtle)',
                        }}
                        onClick={() => onToggleMuteAlert(alert.id)}
                        title="Temporarily exclude this alert from your route simulation"
                      >
                        {isMuted ? <Eye size={11} /> : <EyeOff size={11} />}
                        {isMuted ? 'Muted (What-If)' : 'Mute'}
                      </button>
                    )}

                    <div className="d-flex align-items-center gap-1">
                      <button
                        type="button"
                        disabled={votingId === alert.id}
                        className="btn btn-sm py-0 px-2 d-flex align-items-center gap-1"
                        style={{
                          fontSize: '0.66rem',
                          borderRadius: '999px',
                          background: 'var(--bg-surface-elevated)',
                          color: 'var(--text-secondary)',
                          border: '1px solid var(--border-subtle)',
                        }}
                        onClick={() => handleVote(alert.id, 'still_active')}
                        title="Confirm this alert is still happening (+30 min)"
                      >
                        <ThumbsUp size={10} /> Active
                      </button>
                      <button
                        type="button"
                        disabled={votingId === alert.id}
                        className="btn btn-sm py-0 px-2 d-flex align-items-center gap-1"
                        style={{
                          fontSize: '0.66rem',
                          borderRadius: '999px',
                          background: 'var(--bg-surface-elevated)',
                          color: 'var(--risk-low)',
                          border: '1px solid var(--border-subtle)',
                        }}
                        onClick={() => handleVote(alert.id, 'cleared')}
                        title="Vote cleared (auto-removes at 3 votes)"
                      >
                        <CheckCircle2 size={10} /> Cleared ({alert.cleared_votes || 0}/3)
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <Modal show={showModal} onHide={resetModal} centered contentClassName="cc-card">
        <Modal.Header closeButton className="border-bottom" style={{ borderColor: 'var(--border-subtle)' }}>
          <Modal.Title className="fs-6 fw-bold text-heading-cc d-flex align-items-center gap-2">
            <AlertTriangle size={18} style={{ color: 'var(--risk-med)' }} />
            Ingest Civic / Traffic Disruption Alert
          </Modal.Title>
        </Modal.Header>
        <Form onSubmit={preview ? (e) => { e.preventDefault(); handleConfirmPublish(); } : handlePreview}>
          <Modal.Body>
            {error && <Alert variant="danger" className="py-2 small">{error}</Alert>}
            <Form.Group className="mb-3">
              <Form.Label className="small text-muted-cc">
                Paste raw BTP / Citizen traffic alert (10–600 chars, previewed before publishing)
              </Form.Label>
              <Form.Control
                as="textarea"
                rows={3}
                maxLength={600}
                value={rawText}
                onChange={(e) => {
                  setRawText(e.target.value);
                  if (preview) setPreview(null);
                }}
                placeholder="e.g. Heavy waterlogging reported at Silk Board and Bellandur ORR causing severe cab delays."
                required
              />
              <div className="d-flex justify-content-end text-muted-cc mt-1" style={{ fontSize: '0.68rem' }}>
                {rawText.length}/600
              </div>
            </Form.Group>

            {preview && (
              <div
                className="cc-subcard p-2 px-3 mb-3"
                style={{ borderColor: preview.is_cleared ? 'var(--risk-low)' : 'var(--border-glow)' }}
              >
                <div className="d-flex align-items-center justify-content-between mb-1">
                  <span className="fw-bold text-heading-cc" style={{ fontSize: '0.8rem' }}>
                    {preview.is_cleared ? '✅ All-Clear Report Detected' : 'Preview Before Publishing'}
                  </span>
                  <Badge bg="" className={preview.is_cleared ? 'risk-badge-low' : getMultiplierBadge(preview.severity_multiplier)}>
                    {preview.is_cleared ? 'Resolves Matching' : `${preview.severity_multiplier}x • ${preview.ttl_hours}h TTL`}
                  </Badge>
                </div>
                <p className="text-muted-cc mb-2" style={{ fontSize: '0.76rem' }}>{preview.summary}</p>
                <div className="d-flex flex-wrap gap-1">
                  <span className="badge rounded-pill zone-pill">
                    {CATEGORY_LABELS[preview.category] || preview.category}
                  </span>
                  {(preview.affected_zones || []).map((z) => (
                    <span key={z} className="badge rounded-pill zone-pill">#{z}</span>
                  ))}
                  {(preview.affected_modes || []).map((m) => (
                    <span
                      key={m}
                      className="badge rounded-pill"
                      style={{
                        background: 'var(--bg-surface-elevated)',
                        color: 'var(--text-secondary)',
                        border: '1px solid var(--border-subtle)',
                        fontSize: '0.66rem',
                      }}
                    >
                      {m}
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div className="d-flex align-items-center gap-2 text-muted-cc" style={{ fontSize: '0.75rem' }}>
              <ShieldCheck size={14} style={{ color: 'var(--risk-low)' }} className="flex-shrink-0" />
              <span>Multiplier is strictly clamped [0.8x – 3.0x], XML-isolated, and HTML-sanitized server-side.</span>
            </div>
          </Modal.Body>
          <Modal.Footer className="border-top" style={{ borderColor: 'var(--border-subtle)' }}>
            <Button variant="" className="btn-cc-outline btn-sm" onClick={resetModal}>
              Cancel
            </Button>
            {preview ? (
              <>
                <Button variant="" className="btn-cc-outline btn-sm" onClick={() => setPreview(null)}>
                  Edit Text
                </Button>
                <Button type="submit" className="btn-cc-primary btn-sm" disabled={submitting}>
                  {submitting ? 'Publishing...' : preview.is_cleared ? 'Confirm & Clear Alerts' : 'Confirm & Publish'}
                </Button>
              </>
            ) : (
              <Button type="submit" className="btn-cc-primary btn-sm" disabled={submitting}>
                {submitting ? 'Parsing Preview...' : 'Preview Alert'}
              </Button>
            )}
          </Modal.Footer>
        </Form>
      </Modal>
    </>
  );
}
