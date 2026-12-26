const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api';

async function requestJson(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed with status ${res.status}`);
  }
  return data;
}

export function fetchNodes() {
  return requestJson('/nodes/');
}

export function fetchAlerts() {
  return requestJson('/alerts/');
}

export function runSimulation(payload) {
  return requestJson('/simulate/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function ingestAlert(payload) {
  return requestJson('/alerts/ingest/', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function voteAlert(alertId, vote) {
  return requestJson(`/alerts/${alertId}/vote/`, {
    method: 'POST',
    body: JSON.stringify({ vote }),
  });
}

export function askCommuteAI(question, simulationContext, history = []) {
  return requestJson('/chat/', {
    method: 'POST',
    body: JSON.stringify({
      question,
      simulation_context: simulationContext,
      history,
    }),
  });
}
