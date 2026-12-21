import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { MapPin, RefreshCw } from 'lucide-react';
import LocationSearch from '../components/LocationSearch.jsx';
import { useShift } from '../context/ShiftContext.jsx';

export default function LocationPage() {
  const {
    apiBase,
    city,
    setCity,
    selectedLocation,
    setSelectedLocation,
    assessment,
    loading,
    runAssessment,
  } = useShift();

  const mapRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markerRef = useRef(null);

  const activeLat = selectedLocation?.latitude ?? assessment?.location?.latitude ?? 31.1048;
  const activeLon = selectedLocation?.longitude ?? assessment?.location?.longitude ?? 77.1734;

  useEffect(() => {
    if (!mapRef.current || mapInstanceRef.current) return;

    const map = L.map(mapRef.current, { center: [activeLat, activeLon], zoom: 9 });
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 18,
    }).addTo(map);

    const marker = L.circleMarker([activeLat, activeLon], {
      radius: 9,
      color: '#7ddaed',
      fillColor: '#4f9db2',
      fillOpacity: 0.9,
      weight: 2,
    }).addTo(map);

    mapInstanceRef.current = map;
    markerRef.current = marker;

    return () => {
      map.remove();
      mapInstanceRef.current = null;
      markerRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (mapInstanceRef.current && markerRef.current) {
      mapInstanceRef.current.setView([activeLat, activeLon], 10);
      markerRef.current.setLatLng([activeLat, activeLon]);
    }
  }, [activeLat, activeLon]);

  return (
    <div className="page-stack">
      <div className="page-header panel">
        <div>
          <span className="step-label">LOCATION INTELLIGENCE</span>
          <h1>Work Site &amp; Map View</h1>
          <p className="section-subtitle">
            Search cities worldwide or pin coordinates on the map, then refresh the shift forecast.
          </p>
        </div>
      </div>

      <div className="location-page-grid">
        <div className="panel section-pad">
          <LocationSearch
            apiBase={apiBase}
            query={city}
            onQueryChange={setCity}
            selectedLocation={selectedLocation}
            onSelectLocation={setSelectedLocation}
          />
          <button
            type="button"
            className="primary-button"
            style={{ marginTop: 14 }}
            disabled={loading || !selectedLocation}
            onClick={() => runAssessment(selectedLocation)}
          >
            <RefreshCw size={15} /> {loading ? 'Refreshing forecast…' : 'Assess this location'}
          </button>

          {assessment && (
            <div className="location-summary-box">
              <h4>Current Forecast Summary</h4>
              <p>
                <MapPin size={14} /> {assessment.city} ({assessment.location.latitude.toFixed(3)},{' '}
                {assessment.location.longitude.toFixed(3)})
              </p>
              <small>
                Timezone: {assessment.weather.timezone} · Feels like {assessment.weather.feelsLikeC ?? '—'}°C · Wind{' '}
                {assessment.weather.windKmh ?? '—'} km/h
              </small>
            </div>
          )}
        </div>

        <div className="panel section-pad">
          <div ref={mapRef} className="map-canvas large" aria-label="Selected work location map" />
        </div>
      </div>
    </div>
  );
}
