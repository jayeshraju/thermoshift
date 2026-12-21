import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Map, MapPin, Search } from 'lucide-react';
import LocationMapPicker from './LocationMapPicker.jsx';

export default function LocationSearch({
  apiBase,
  query,
  onQueryChange,
  selectedLocation,
  onSelectLocation,
}) {
  const [locations, setLocations] = useState([]);
  const [searching, setSearching] = useState(false);
  const [searchError, setSearchError] = useState('');
  const [hasSearched, setHasSearched] = useState(false);
  const [showMap, setShowMap] = useState(false);

  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setLocations([]);
      setSearchError('');
      setHasSearched(false);
      return;
    }
    if (selectedLocation?.label === query) {
      setLocations([]);
      setSearchError('');
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(async () => {
      setSearching(true);
      setSearchError('');
      try {
        const res = await fetch(
          `${apiBase}/locations?query=${encodeURIComponent(trimmed)}`,
          { signal: controller.signal }
        );
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.error || 'Location search failed.');
        }
        setLocations(data.locations || []);
        setHasSearched(true);
      } catch (err) {
        if (err.name !== 'AbortError') {
          setLocations([]);
          setHasSearched(true);
          setSearchError(err.message || 'Unable to search locations. Check connection and try again.');
        }
      } finally {
        setSearching(false);
      }
    }, 350);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [apiBase, query, selectedLocation]);

  function handleSelect(loc) {
    onSelectLocation(loc);
    onQueryChange(loc.label);
    setLocations([]);
    setSearchError('');
    setHasSearched(false);
  }

  return (
    <div className="location-search-field">
      <div className="label-row">
        <label className="field-label" htmlFor="city">
          Work location
        </label>
        <button
          type="button"
          className="text-link-button"
          onClick={() => setShowMap(true)}
        >
          <Map size={12} /> Pick on map
        </button>
      </div>

      <div className="input-wrap">
        <MapPin size={17} />
        <input
          id="city"
          value={query}
          onChange={(e) => {
            onQueryChange(e.target.value);
            onSelectLocation(null);
          }}
          placeholder="Search city or town (min. 2 characters)…"
          autoComplete="off"
          required
        />
        <span className="search-status" aria-live="polite">
          {searching ? <span className="spinner small" title="Searching locations" /> : <Search size={14} />}
        </span>
      </div>

      {searchError && (
        <div className="location-feedback error" role="alert">
          <AlertCircle size={13} /> {searchError}
        </div>
      )}

      {!selectedLocation && !searching && !searchError && hasSearched && query.trim().length >= 2 && locations.length === 0 && (
        <div className="location-feedback empty">
          No matching locations found for &ldquo;{query.trim()}&rdquo;. Try another city or pick on the map.
        </div>
      )}

      {locations.length > 0 && !selectedLocation && (
        <div className="location-results" role="listbox" aria-label="Matching locations">
          {locations.map((loc) => (
            <button
              type="button"
              role="option"
              aria-selected={false}
              className="location-option"
              key={loc.id}
              onClick={() => handleSelect(loc)}
            >
              <MapPin size={15} />
              <span>
                <strong>{loc.name}</strong>
                <small>
                  {[loc.admin1, loc.country].filter(Boolean).join(', ')}
                  {loc.timezone ? ` · ${loc.timezone}` : ''}
                </small>
              </span>
            </button>
          ))}
        </div>
      )}

      {selectedLocation && (
        <div className="selected-location">
          <CheckCircle2 size={13} /> Selected · {selectedLocation.latitude.toFixed(3)}, {selectedLocation.longitude.toFixed(3)}
          {selectedLocation.timezone && selectedLocation.timezone !== 'auto' ? ` (${selectedLocation.timezone})` : ''}
        </div>
      )}

      {showMap && (
        <LocationMapPicker
          initialLocation={selectedLocation}
          onSelect={(loc) => {
            handleSelect(loc);
            setShowMap(false);
          }}
          onClose={() => setShowMap(false)}
        />
      )}
    </div>
  );
}
