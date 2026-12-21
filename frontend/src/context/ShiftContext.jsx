import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { API_BASE, defaultShiftStart } from '../utils/formatters.js';
import { useAuth } from './AuthContext.jsx';

const PROFILE_KEY = 'thermoshift_profile_v1';
const ACTIONS_KEY = 'thermoshift_actions_v1';

const DEFAULT_PROFILE = {
  fullName: '',
  role: 'worker',
  team: '',
  defaultLocation: null,
  defaultShiftHours: '8',
  defaultOutdoorPercent: '70',
  defaultHasShelter: true,
  defaultWorkIntensity: 'moderate',
  defaultClothingLevel: 'standard',
};

function readStorage(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? { ...fallback, ...JSON.parse(raw) } : fallback;
  } catch {
    return fallback;
  }
}

const ShiftContext = createContext(null);

export function ShiftProvider({ children }) {
  const { authHeaders, isAuthenticated } = useAuth();
  const [profile, setProfile] = useState(() => readStorage(PROFILE_KEY, DEFAULT_PROFILE));
  const [city, setCity] = useState(() => profile.defaultLocation?.label || '');
  const [selectedLocation, setSelectedLocation] = useState(() => profile.defaultLocation || null);
  const [shiftStart, setShiftStart] = useState(defaultShiftStart);
  const [shiftHours, setShiftHours] = useState(() => profile.defaultShiftHours || '8');
  const [outdoorPercent, setOutdoorPercent] = useState(() => profile.defaultOutdoorPercent || '70');
  const [hasShelter, setHasShelter] = useState(() =>
    typeof profile.defaultHasShelter === 'boolean' ? profile.defaultHasShelter : true
  );
  const [workIntensity, setWorkIntensity] = useState(() => profile.defaultWorkIntensity || 'moderate');
  const [clothingLevel, setClothingLevel] = useState(() => profile.defaultClothingLevel || 'standard');

  const [assessment, setAssessment] = useState(null);
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [apiStatus, setApiStatus] = useState('checking');
  const [selectedHour, setSelectedHour] = useState(null);
  const [actionsByPlan, setActionsByPlan] = useState(() => {
    try {
      const raw = localStorage.getItem(ACTIONS_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch {
      return {};
    }
  });

  const loadPlans = useCallback(async () => {
    if (!isAuthenticated) {
      setPlans([]);
      return;
    }
    try {
      const r = await fetch(`${API_BASE}/shifts`, { headers: authHeaders });
      if (!r.ok) throw new Error();
      const d = await r.json();
      setPlans(d.shifts || d.plans || []);
    } catch {
      setPlans([]);
    }
  }, [authHeaders, isAuthenticated]);

  useEffect(() => {
    fetch(`${API_BASE}/health`)
      .then((r) => {
        if (!r.ok) throw new Error();
        return r.json();
      })
      .then(() => setApiStatus('connected'))
      .catch(() => setApiStatus('offline'));
    loadPlans();
  }, [loadPlans]);

  async function updateProfile(nextProfile) {
    const merged = { ...profile, ...nextProfile };
    setProfile(merged);
    try {
      localStorage.setItem(PROFILE_KEY, JSON.stringify(merged));
    } catch {
      // Ignore storage quota errors
    }
    if (isAuthenticated) {
      try {
        await fetch(`${API_BASE}/profile`, {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json', ...authHeaders },
          body: JSON.stringify(merged),
        });
      } catch {
        // Keep local copy if offline
      }
    }
  }

  function applyProfileDefaults() {
    if (profile.defaultLocation) {
      setSelectedLocation(profile.defaultLocation);
      setCity(profile.defaultLocation.label);
    }
    setShiftHours(profile.defaultShiftHours || '8');
    setOutdoorPercent(profile.defaultOutdoorPercent || '70');
    setHasShelter(Boolean(profile.defaultHasShelter));
    setWorkIntensity(profile.defaultWorkIntensity || 'moderate');
    setClothingLevel(profile.defaultClothingLevel || 'standard');
  }

  async function runAssessment(overrideLocation) {
    const targetLocation = overrideLocation || selectedLocation;
    setError('');
    setNotice('');
    setSelectedHour(null);
    if (!targetLocation) {
      setError('Choose a location from the suggestions or map before generating your plan.');
      return null;
    }
    setLoading(true);
    try {
      const r = await fetch(`${API_BASE}/shifts/assess`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...authHeaders },
        body: JSON.stringify({
          location: targetLocation,
          shiftStart,
          shiftHours: Number(shiftHours),
          outdoorPercent: Number(outdoorPercent),
          hasShelter,
          workIntensity,
          clothingLevel,
        }),
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'Assessment could not be completed.');
      setAssessment(d);
      setSelectedHour(d.hourly?.[0] || null);
      return d;
    } catch (err) {
      setError(err.message || 'Unable to reach the service.');
      return null;
    } finally {
      setLoading(false);
    }
  }

  async function saveAssessment() {
    if (!assessment) return;
    setSaving(true);
    setError('');
    setNotice('');
    try {
      const r = await fetch(`${API_BASE}/shifts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...authHeaders },
        body: JSON.stringify({ ...assessment, completedActions }),
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'Could not save this plan.');
      setNotice('Shift plan saved to your account.');
      await loadPlans();
    } catch (err) {
      setError(err.message || 'Could not save this plan.');
    } finally {
      setSaving(false);
    }
  }

  async function toggleAction(planId, actionId) {
    if (!planId || !actionId) return;
    const current = actionsByPlan[planId] || [];
    const willComplete = !current.includes(actionId);
    setActionsByPlan((prev) => {
      const list = prev[planId] || [];
      const nextList = willComplete ? [...list, actionId] : list.filter((id) => id !== actionId);
      const next = { ...prev, [planId]: nextList };
      try {
        localStorage.setItem(ACTIONS_KEY, JSON.stringify(next));
      } catch {
        // Ignore storage errors
      }
      return next;
    });
    if (isAuthenticated) {
      try {
        await fetch(`${API_BASE}/shifts/${encodeURIComponent(planId)}/actions/${encodeURIComponent(actionId)}/complete`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', ...authHeaders },
          body: JSON.stringify({ completed: willComplete }),
        });
      } catch {
        // Local UI state remains updated if shift has not been persisted yet
      }
    }
  }

  function loadPlanIntoWorkspace(plan) {
    if (!plan) return;
    setAssessment(plan);
    setSelectedHour(plan.hourly?.[0] || null);
    if (plan.location) {
      setSelectedLocation({
        id: plan.planId,
        name: plan.city,
        label: plan.city,
        latitude: plan.location.latitude,
        longitude: plan.location.longitude,
        timezone: plan.location.timezone,
      });
      setCity(plan.city);
    }
    if (plan.shiftStart) setShiftStart(plan.shiftStart.slice(0, 16));
    if (plan.shiftHours) setShiftHours(String(plan.shiftHours));
    if (plan.outdoorPercent != null) setOutdoorPercent(String(plan.outdoorPercent));
    if (plan.hasShelter != null) setHasShelter(Boolean(plan.hasShelter));
    if (plan.workIntensity) setWorkIntensity(plan.workIntensity);
    if (plan.clothingLevel) setClothingLevel(plan.clothingLevel);
  }

  function downloadPlan(plan = assessment) {
    if (!plan) return;
    const blob = new Blob([JSON.stringify(plan, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `thermoshift-${(plan.city || 'shift').toLowerCase().replace(/[^a-z0-9]+/g, '-')}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const completedActions = assessment ? actionsByPlan[assessment.planId] || [] : [];

  return (
    <ShiftContext.Provider
      value={{
        apiBase: API_BASE,
        apiStatus,
        profile,
        updateProfile,
        applyProfileDefaults,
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
        assessment,
        plans,
        loading,
        saving,
        error,
        setError,
        notice,
        setNotice,
        selectedHour,
        setSelectedHour,
        completedActions,
        toggleAction,
        runAssessment,
        saveAssessment,
        loadPlans,
        loadPlanIntoWorkspace,
        downloadPlan,
      }}
    >
      {children}
    </ShiftContext.Provider>
  );
}

export function useShift() {
  const ctx = useContext(ShiftContext);
  if (!ctx) throw new Error('useShift must be used inside ShiftProvider');
  return ctx;
}
