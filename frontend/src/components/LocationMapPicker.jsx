import React, { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { MapPin, X, Check } from 'lucide-react';

export default function LocationMapPicker({ initialLocation, onSelect, onClose }) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markerRef = useRef(null);

  const startLat = initialLocation?.latitude ?? 31.1048;
  const startLon = initialLocation?.longitude ?? 77.1734;

  const [coords, setCoords] = useState({
    latitude: startLat,
    longitude: startLon,
  });

  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    const map = L.map(mapContainerRef.current, {
      center: [startLat, startLon],
      zoom: initialLocation ? 10 : 5,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map);

    const marker = L.circleMarker([startLat, startLon], {
      radius: 8,
      color: '#7ddaed',
      fillColor: '#4f9db2',
      fillOpacity: 0.9,
      weight: 2,
    }).addTo(map);

    map.on('click', (event) => {
      const lat = Number(event.latlng.lat.toFixed(5));
      const lon = Number(event.latlng.lng.toFixed(5));
      marker.setLatLng([lat, lon]);
      setCoords({ latitude: lat, longitude: lon });
    });

    mapInstanceRef.current = map;
    markerRef.current = marker;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
      markerRef.current = null;
    };
  }, [startLat, startLon, initialLocation]);

  function confirmSelection() {
    const label = `Pinned site (${coords.latitude.toFixed(3)}, ${coords.longitude.toFixed(3)})`;
    onSelect({
      id: `pin-${coords.latitude}-${coords.longitude}`,
      name: label,
      admin1: null,
      country: null,
      label,
      latitude: coords.latitude,
      longitude: coords.longitude,
      timezone: 'auto',
    });
  }

  return (
    <div className="map-modal-backdrop" role="dialog" aria-modal="true" aria-label="Select work location on map">
      <div className="map-modal panel">
        <div className="map-modal-header">
          <div>
            <span className="step-label">MAP PICKER</span>
            <h3>Click on the map to pin a work site</h3>
          </div>
          <button type="button" className="icon-button" onClick={onClose} aria-label="Close map picker">
            <X size={16} />
          </button>
        </div>

        <div ref={mapContainerRef} className="map-canvas" />

        <div className="map-modal-footer">
          <div className="map-coords">
            <MapPin size={14} />
            <span>
              {coords.latitude.toFixed(5)}, {coords.longitude.toFixed(5)}
            </span>
          </div>
          <div className="map-actions">
            <button type="button" className="secondary-button" onClick={onClose}>
              Cancel
            </button>
            <button type="button" className="primary-button compact" onClick={confirmSelection}>
              <Check size={15} /> Use pinned location
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
