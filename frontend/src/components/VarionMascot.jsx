import React, { useEffect, useState } from 'react';
import { X } from 'lucide-react';

function getFunDressTip(weatherScenario, tempC, isForecast) {
  if (weatherScenario === 'heavy_downpour') {
    return isForecast
      ? 'Heavy rain expected at start! Pack a raincoat or sturdy umbrella so you don’t get drenched ☔🧥'
      : 'Heavy rain alert! Wear a raincoat or grab a sturdy umbrella if you don’t want to get drenched ☔🧥';
  }
  if (weatherScenario === 'light_drizzle') {
    return isForecast
      ? 'Light drizzle expected when you leave — keep an umbrella handy & skip white sneakers 🌂'
      : 'Light drizzle outside — keep an umbrella handy & skip white sneakers 🌂';
  }
  if (typeof tempC === 'number' && tempC >= 29) {
    return 'Toasty at start time! Light clothes, sunglasses & a water bottle recommended 😎💧';
  }
  if (typeof tempC === 'number' && tempC <= 19) {
    return 'Chilly Bengaluru breeze at your start time! Toss on a light hoodie or jacket 🧥';
  }
  return 'Pleasant skies at your start time — comfy outfit & no umbrella needed! ✨';
}

export default function VarionMascot({ simData, onOpenChat }) {
  const [bubbleOpen, setBubbleOpen] = useState(true);

  const weatherScenario = simData?.weather_scenario || 'clear';
  const weatherInfo = simData?.weather_info;
  const tempC = weatherInfo?.temperature_c;
  const isForecast = Boolean(weatherInfo?.is_forecast);
  const startDisplay = simData?.planned_departure_display || 'Now';
  const recommendedRoute =
    simData?.routes?.[simData?.recommended_route_index ?? 0] || simData?.routes?.[0];

  // Re-show the speech cloud automatically when weather, start time, or route changes
  useEffect(() => {
    if (simData) {
      setBubbleOpen(true);
    }
  }, [
    weatherScenario,
    simData?.planned_departure_iso,
    simData?.origin?.slug,
    simData?.destination?.slug,
    simData?.priority_mode,
  ]);

  if (!simData || !recommendedRoute) return null;

  const dressTip = getFunDressTip(weatherScenario, tempC, isForecast);
  const tempLabel = typeof tempC === 'number' ? `${tempC.toFixed(1)}°C` : 'mild';

  return (
    <div
      className="position-fixed d-flex flex-column align-items-end gap-2"
      style={{
        right: '20px',
        bottom: '20px',
        zIndex: 1050,
        pointerEvents: 'none',
      }}
    >
      {/* Cloud-like Speech Bubble */}
      {bubbleOpen && (
        <div
          className="varion-cloud-bubble position-relative p-3"
          style={{
            maxWidth: '290px',
            pointerEvents: 'auto',
          }}
        >
          <button
            type="button"
            aria-label="Close Varion message"
            onClick={() => setBubbleOpen(false)}
            className="btn btn-sm position-absolute d-flex align-items-center justify-content-center p-0 rounded-circle"
            style={{
              top: '8px',
              right: '8px',
              width: '22px',
              height: '22px',
              background: 'var(--bg-subcard)',
              border: '1px solid var(--border-subtle)',
              color: 'var(--text-secondary)',
            }}
          >
            <X size={13} strokeWidth={2} />
          </button>

          <div
            className="fw-bold text-accent-cc mb-1 pe-4"
            style={{ fontSize: '0.78rem', fontFamily: "'Sora', sans-serif" }}
          >
            Hey, I’m Varion!
          </div>

          <div className="text-heading-cc mb-1" style={{ fontSize: '0.8rem', lineHeight: 1.45 }}>
            Best way: <strong>{recommendedRoute.name}</strong> (~{Math.round(recommendedRoute.p50_min)}m)
          </div>

          <div
            className="text-muted-cc mb-1"
            style={{ fontSize: '0.73rem', fontFamily: "'JetBrains Mono', monospace" }}
          >
            🕒 Start: {startDisplay}
          </div>

          <div
            className="text-muted-cc mb-1"
            style={{ fontSize: '0.73rem', fontFamily: "'JetBrains Mono', monospace" }}
          >
            🌡️ {tempLabel} {isForecast ? 'forecast at start' : 'at departure'}
            {isForecast && typeof weatherInfo?.live_temperature_c === 'number'
              ? ` (Now: ${weatherInfo.live_temperature_c.toFixed(1)}°C)`
              : ''}
          </div>

          <div className="text-heading-cc mb-2" style={{ fontSize: '0.76rem', lineHeight: 1.4 }}>
            {dressTip}
          </div>

          <div
            className="fw-bold text-accent-cc"
            style={{ fontSize: '0.78rem', fontFamily: "'Sora', sans-serif" }}
          >
            Get set, vrooom! 🏁
          </div>

          {/* Little cloud speech tail pointing to Varion */}
          <div className="varion-cloud-tail" aria-hidden="true" />
        </div>
      )}

      {/* Clickable Hovering Varion Mascot Figure */}
      <button
        type="button"
        onClick={onOpenChat}
        title="Click to chat with Varion AI"
        className="varion-mascot-btn p-0 border-0 bg-transparent"
        style={{ pointerEvents: 'auto' }}
      >
        <img
          src="/varion-mascot.jpg"
          alt="Varion — click to open AI chat"
          className="varion-mascot-img"
        />
      </button>
    </div>
  );
}
