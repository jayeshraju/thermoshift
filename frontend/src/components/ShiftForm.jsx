import React from 'react';
import {
  Activity,
  AlertCircle,
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  Clock3,
  Cloud,
  MapPin,
  RotateCcw,
  ShieldCheck,
  Wind,
} from 'lucide-react';
import LocationSearch from './LocationSearch.jsx';
import { useShift } from '../context/ShiftContext.jsx';

export default function ShiftForm() {
  const {
    apiBase,
    apiStatus,
    city,
    setCity,
    selectedLocation,
    setSelectedLocation,
    shiftStart,
    setShiftStart,
    shiftHours,
    setShiftHours,
    outdoorPercent,
    setOutdoorPercent,
    hasShelter,
    setHasShelter,
    workIntensity,
    setWorkIntensity,
    clothingLevel,
    setClothingLevel,
    loading,
    error,
    notice,
    runAssessment,
    applyProfileDefaults,
  } = useShift();

  async function handleSubmit(e) {
    e.preventDefault();
    await runAssessment();
  }

  return (
    <div className="form-card panel">
      <div className="section-heading">
        <div>
          <span className="step-label">SHIFT PLANNER</span>
          <h2>Set up your shift</h2>
        </div>
        <button
          type="button"
          className="text-link-button"
          onClick={applyProfileDefaults}
          title="Load default shift preferences from Profile"
        >
          <RotateCcw size={12} /> Defaults
        </button>
      </div>
      <p className="section-subtitle">Choose a real location and define working conditions.</p>

      <form onSubmit={handleSubmit}>
        <LocationSearch
          apiBase={apiBase}
          query={city}
          onQueryChange={setCity}
          selectedLocation={selectedLocation}
          onSelectLocation={setSelectedLocation}
        />

        <label className="field-label shift-start-label" htmlFor="shiftStart">
          Shift start · location local time
        </label>
        <div className="input-wrap">
          <CalendarClock size={16} />
          <input
            id="shiftStart"
            type="datetime-local"
            value={shiftStart}
            onChange={(e) => setShiftStart(e.target.value)}
            required
          />
        </div>

        <div className="form-grid">
          <div>
            <label className="field-label" htmlFor="hours">
              Shift duration
            </label>
            <div className="select-wrap">
              <Clock3 size={16} />
              <select id="hours" value={shiftHours} onChange={(e) => setShiftHours(e.target.value)}>
                {[2, 4, 6, 8, 10, 12].map((n) => (
                  <option key={n} value={n}>
                    {n} hours
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="field-label" htmlFor="outdoor">
              Time outdoors
            </label>
            <div className="select-wrap">
              <Wind size={16} />
              <select id="outdoor" value={outdoorPercent} onChange={(e) => setOutdoorPercent(e.target.value)}>
                <option value="0">0% — Indoors</option>
                <option value="25">25% — Occasional</option>
                <option value="50">50% — About half</option>
                <option value="70">70% — Most of shift</option>
                <option value="90">90% — Almost all</option>
                <option value="100">100% — Outdoors</option>
              </select>
            </div>
          </div>
        </div>

        <div className="form-grid">
          <div>
            <label className="field-label" htmlFor="intensity">
              Work intensity
            </label>
            <div className="select-wrap">
              <Activity size={16} />
              <select id="intensity" value={workIntensity} onChange={(e) => setWorkIntensity(e.target.value)}>
                <option value="light">Light (stationary)</option>
                <option value="moderate">Moderate (standard)</option>
                <option value="heavy">Heavy (active)</option>
              </select>
            </div>
          </div>
          <div>
            <label className="field-label" htmlFor="clothing">
              Clothing / PPE
            </label>
            <div className="select-wrap">
              <ShieldCheck size={16} />
              <select id="clothing" value={clothingLevel} onChange={(e) => setClothingLevel(e.target.value)}>
                <option value="standard">Standard layers</option>
                <option value="insulated">Insulated winter gear</option>
                <option value="arctic_ppe">Heavy / Arctic PPE</option>
              </select>
            </div>
          </div>
        </div>

        <label className="check-row">
          <input type="checkbox" checked={hasShelter} onChange={(e) => setHasShelter(e.target.checked)} />
          <span className="custom-check">
            <CheckCircle2 size={14} />
          </span>
          <span>
            <strong>Warm-up space available</strong>
            <small>A nearby indoor or sheltered place is available.</small>
          </span>
        </label>

        <button
          className="primary-button"
          type="submit"
          disabled={loading || apiStatus === 'offline' || !selectedLocation}
        >
          {loading ? (
            <>
              <span className="spinner" /> Analysing hourly forecast…
            </>
          ) : (
            <>
              Generate shift plan <ArrowRight size={17} />
            </>
          )}
        </button>
        <p className="form-footnote">
          <Cloud size={13} /> Forecast data is retrieved for your selected shift.
        </p>
      </form>

      {error && (
        <div className="alert error" role="alert">
          <AlertCircle size={16} />
          {error}
        </div>
      )}
      {notice && (
        <div className="alert success" role="status">
          <CheckCircle2 size={16} />
          {notice}
        </div>
      )}
    </div>
  );
}
