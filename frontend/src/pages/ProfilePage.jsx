import React, { useState } from 'react';
import { CheckCircle2, Save } from 'lucide-react';
import LocationSearch from '../components/LocationSearch.jsx';
import { useShift } from '../context/ShiftContext.jsx';

export default function ProfilePage() {
  const { apiBase, profile, updateProfile, applyProfileDefaults } = useShift();
  const [fullName, setFullName] = useState(profile.fullName || '');
  const [role, setRole] = useState(profile.role || 'worker');
  const [team, setTeam] = useState(profile.team || '');
  const [locQuery, setLocQuery] = useState(profile.defaultLocation?.label || '');
  const [defaultLocation, setDefaultLocation] = useState(profile.defaultLocation || null);
  const [defaultShiftHours, setDefaultShiftHours] = useState(profile.defaultShiftHours || '8');
  const [defaultOutdoorPercent, setDefaultOutdoorPercent] = useState(profile.defaultOutdoorPercent || '70');
  const [defaultHasShelter, setDefaultHasShelter] = useState(Boolean(profile.defaultHasShelter));
  const [defaultWorkIntensity, setDefaultWorkIntensity] = useState(profile.defaultWorkIntensity || 'moderate');
  const [defaultClothingLevel, setDefaultClothingLevel] = useState(profile.defaultClothingLevel || 'standard');
  const [savedNotice, setSavedNotice] = useState('');

  function handleSave(e) {
    e.preventDefault();
    updateProfile({
      fullName,
      role,
      team,
      defaultLocation,
      defaultShiftHours,
      defaultOutdoorPercent,
      defaultHasShelter,
      defaultWorkIntensity,
      defaultClothingLevel,
    });
    setSavedNotice('Preferences saved locally. Cognito & DynamoDB profile sync will be enabled in Phases 5–6.');
  }

  return (
    <div className="page-stack">
      <div className="page-header panel">
        <div>
          <span className="step-label">USER PROFILE &amp; DEFAULTS</span>
          <h1>Work Preferences</h1>
          <p className="section-subtitle">
            Configure your default work location and shift parameters to pre-fill new assessments.
          </p>
        </div>
      </div>

      <form className="panel section-pad profile-form" onSubmit={handleSave}>
        <div className="form-grid">
          <div>
            <label className="field-label" htmlFor="fullName">
              Display name
            </label>
            <div className="input-wrap">
              <input
                id="fullName"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="e.g. Aarav Sharma"
              />
            </div>
          </div>
          <div>
            <label className="field-label" htmlFor="team">
              Team / Crew
            </label>
            <div className="input-wrap">
              <input
                id="team"
                value={team}
                onChange={(e) => setTeam(e.target.value)}
                placeholder="e.g. North Grid Maintenance"
              />
            </div>
          </div>
        </div>

        <div className="form-grid">
          <div>
            <label className="field-label" htmlFor="role">
              Role (preview — enforced by Cognito in Phase 6)
            </label>
            <div className="select-wrap">
              <select id="role" value={role} onChange={(e) => setRole(e.target.value)}>
                <option value="worker">Worker</option>
                <option value="supervisor">Supervisor</option>
                <option value="admin">Administrator</option>
              </select>
            </div>
          </div>
          <div>
            <label className="field-label" htmlFor="defHours">
              Default shift duration
            </label>
            <div className="select-wrap">
              <select
                id="defHours"
                value={defaultShiftHours}
                onChange={(e) => setDefaultShiftHours(e.target.value)}
              >
                {[2, 4, 6, 8, 10, 12].map((n) => (
                  <option key={n} value={n}>
                    {n} hours
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <div style={{ margin: '12px 0' }}>
          <LocationSearch
            apiBase={apiBase}
            query={locQuery}
            onQueryChange={setLocQuery}
            selectedLocation={defaultLocation}
            onSelectLocation={setDefaultLocation}
          />
        </div>

        <div className="form-grid">
          <div>
            <label className="field-label" htmlFor="defOutdoor">
              Default outdoor share
            </label>
            <div className="select-wrap">
              <select
                id="defOutdoor"
                value={defaultOutdoorPercent}
                onChange={(e) => setDefaultOutdoorPercent(e.target.value)}
              >
                <option value="0">0% — Indoors</option>
                <option value="25">25% — Occasional</option>
                <option value="50">50% — About half</option>
                <option value="70">70% — Most of shift</option>
                <option value="90">90% — Almost all</option>
                <option value="100">100% — Outdoors</option>
              </select>
            </div>
          </div>
          <div>
            <label className="field-label" htmlFor="defIntensity">
              Default work intensity
            </label>
            <div className="select-wrap">
              <select
                id="defIntensity"
                value={defaultWorkIntensity}
                onChange={(e) => setDefaultWorkIntensity(e.target.value)}
              >
                <option value="light">Light</option>
                <option value="moderate">Moderate</option>
                <option value="heavy">Heavy</option>
              </select>
            </div>
          </div>
        </div>

        <div className="form-grid">
          <div>
            <label className="field-label" htmlFor="defClothing">
              Default clothing / PPE
            </label>
            <div className="select-wrap">
              <select
                id="defClothing"
                value={defaultClothingLevel}
                onChange={(e) => setDefaultClothingLevel(e.target.value)}
              >
                <option value="standard">Standard layers</option>
                <option value="insulated">Insulated winter gear</option>
                <option value="arctic_ppe">Heavy / Arctic PPE</option>
              </select>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <label className="check-row" style={{ margin: 0 }}>
              <input
                type="checkbox"
                checked={defaultHasShelter}
                onChange={(e) => setDefaultHasShelter(e.target.checked)}
              />
              <span className="custom-check">
                <CheckCircle2 size={14} />
              </span>
              <span>
                <strong>Warm-up shelter usually available</strong>
              </span>
            </label>
          </div>
        </div>

        <div className="result-actions">
          <button type="submit" className="primary-button compact">
            <Save size={15} /> Save preferences
          </button>
          <button type="button" className="secondary-button" onClick={applyProfileDefaults}>
            Apply to current shift
          </button>
        </div>

        {savedNotice && (
          <div className="alert success" role="status">
            <CheckCircle2 size={16} />
            {savedNotice}
          </div>
        )}
      </form>
    </div>
  );
}
