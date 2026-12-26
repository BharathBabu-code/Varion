import React, { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { Button } from 'react-bootstrap';
import { Maximize2, X } from 'lucide-react';
import { MapContainer, TileLayer, Polyline, CircleMarker, Popup, useMap } from 'react-leaflet';

function FitBounds({ points, isFullscreen }) {
  const map = useMap();
  useEffect(() => {
    const t = setTimeout(() => {
      map.invalidateSize();
      if (points && points.length >= 2) {
        map.fitBounds(points, { padding: [40, 40] });
      }
    }, 150);
    return () => clearTimeout(t);
  }, [map, points, isFullscreen]);
  return null;
}

function MapLayers({ origin, destination, routes, selectedRouteIndex, isFullscreen }) {
  const activeRoute = routes?.[selectedRouteIndex] || routes?.[0];
  const allPoints = [
    [origin.latitude, origin.longitude],
    [destination.latitude, destination.longitude],
    ...(activeRoute?.geometry || []),
  ];

  return (
    <MapContainer
      center={[12.9716, 77.5946]}
      zoom={12}
      zoomControl={true}
      scrollWheelZoom={true}
      doubleClickZoom={true}
      dragging={true}
      style={{ height: '100%', width: '100%' }}
    >
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <FitBounds points={allPoints} isFullscreen={isFullscreen} />

      {routes?.map((route, idx) => {
        const isSelected = idx === selectedRouteIndex;
        const color = route.is_recommended
          ? '#c59b49'
          : isSelected
          ? '#7c2440'
          : '#b84458';
        if (!route.geometry?.length) return null;
        return (
          <Polyline
            key={route.strategy_key}
            positions={route.geometry}
            pathOptions={{
              color,
              weight: isSelected ? 5 : 2.5,
              opacity: isSelected ? 0.95 : 0.5,
              dashArray: isSelected ? undefined : '6 6',
            }}
          />
        );
      })}

      <CircleMarker
        center={[origin.latitude, origin.longitude]}
        radius={8}
        pathOptions={{ color: '#7c2440', fillColor: '#a84464', fillOpacity: 0.95, weight: 2 }}
      >
        <Popup>
          <strong>Origin:</strong> {origin.name}
        </Popup>
      </CircleMarker>

      <CircleMarker
        center={[destination.latitude, destination.longitude]}
        radius={8}
        pathOptions={{ color: '#8c6219', fillColor: '#c59b49', fillOpacity: 0.95, weight: 2 }}
      >
        <Popup>
          <strong>Destination:</strong> {destination.name}
        </Popup>
      </CircleMarker>
    </MapContainer>
  );
}

export default function CorridorMap({ origin, destination, routes, selectedRouteIndex }) {
  const [isFullscreen, setIsFullscreen] = useState(false);

  useEffect(() => {
    if (!isFullscreen) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const onKeyDown = (e) => {
      if (e.key === 'Escape') setIsFullscreen(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [isFullscreen]);

  if (!origin || !destination) return null;

  const selectedRoute = routes?.[selectedRouteIndex] || routes?.[0];

  return (
    <>
      {/* Inline Interactive Map (supports pan, scroll-wheel zoom, and +/- buttons) */}
      <div className="position-relative" style={{ height: '300px', width: '100%' }}>
        <MapLayers
          origin={origin}
          destination={destination}
          routes={routes}
          selectedRouteIndex={selectedRouteIndex}
          isFullscreen={false}
        />
        <Button
          variant=""
          size="sm"
          onClick={() => setIsFullscreen(true)}
          className="btn-cc-primary position-absolute d-flex align-items-center gap-1"
          style={{ top: '10px', right: '10px', zIndex: 1000, padding: '0.35rem 0.7rem', fontSize: '0.76rem' }}
        >
          <Maximize2 size={13} /> Full Screen
        </Button>
      </div>

      {/* True Viewport Full-Screen Portal (outside backdrop-filter cards) */}
      {isFullscreen &&
        createPortal(
          <div className="map-fullscreen-overlay">
            <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
              <div>
                <h5 className="mb-0 fw-bold text-heading-cc">
                  {origin.name} → {destination.name}
                </h5>
                <small className="text-muted-cc">
                  Path: <strong className="text-heading-cc">{selectedRoute?.name}</strong> ({selectedRoute?.total_distance_km} km • ~{Math.round(selectedRoute?.p50_min || 0)} min)
                </small>
              </div>
              <Button
                variant=""
                onClick={() => setIsFullscreen(false)}
                className="btn-cc-primary d-flex align-items-center gap-1 px-3 py-2"
              >
                <X size={16} /> Exit Full Screen
              </Button>
            </div>
            <div style={{ flex: 1, minHeight: 0, width: '100%' }}>
              <MapLayers
                origin={origin}
                destination={destination}
                routes={routes}
                selectedRouteIndex={selectedRouteIndex}
                isFullscreen={true}
              />
            </div>
          </div>,
          document.body
        )}
    </>
  );
}
