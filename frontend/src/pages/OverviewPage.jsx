import React from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Cloud,
  CloudSnow,
  Download,
  MapPin,
  ShieldCheck,
  Snowflake,
  Wind,
} from 'lucide-react';
import ShiftForm from '../components/ShiftForm.jsx';
import { AssessmentSkeleton, EmptyAssessmentState } from '../components/EmptyAssessmentState.jsx';
import { useShift } from '../context/ShiftContext.jsx';
import { formatHour, formatTime, riskClass } from '../utils/formatters.js';

export default function OverviewPage() {
  const {
    assessment,
    plans,
    loading,
    saving,
    saveAssessment,
    downloadPlan,
    loadPlanIntoWorkspace,
    completedActions,
  } = useShift();

  return (
    <div className="page-stack">
      <section
        className="hero hero-geo panel"
        style={{ backgroundImage: "url('/images/hero-alpine-shift.jpg')" }}
      >
        <div className="hero-geo-overlay">
          <div className="hero-copy">
            <div className="eyebrow">
              <span className="eyebrow-line" /> REAL WEATHER · SHIFT-AWARE PLANNING
            </div>
            <h1>
              Winter workforce planning,
              <br />
              <em>built for real shifts.</em>
            </h1>
            <p>
              Combine live Open-Meteo forecasts with outdoor exposure, shelter, intensity, and PPE context to plan
              safer winter shifts.
            </p>
            <div className="hero-points">
              <span>
                <ShieldCheck size={15} /> Explainable guidance
              </span>
              <span>
                <Activity size={15} /> Hourly analytics
              </span>
              <span>
                <Cloud size={15} /> Live Open-Meteo data
              </span>
            </div>
          </div>
          <div className="hero-visual-chips">
            <div className="weather-chip-card">
              <Cloud size={15} />
              <div>
                <strong>Live Geographical Weather</strong>
                <small>Open-Meteo hourly + wind chill</small>
              </div>
            </div>
            <div className="weather-chip-card">
              <Wind size={15} />
              <div>
                <strong>Shift-Aware Exposure</strong>
                <small>Shelter, intensity &amp; PPE context</small>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="workspace">
        <ShiftForm />

        <div className="results-column">
          {loading ? (
            <AssessmentSkeleton />
          ) : !assessment ? (
            <EmptyAssessmentState title="Your shift plan will appear here." />
          ) : (
            <div className="result-card panel">
              <div className="result-topline">
                <span className="step-label">SHIFT ASSESSMENT SUMMARY</span>
                <span className={`risk-badge ${riskClass(assessment.riskLevel)}`}>
                  {assessment.riskLevel} attention
                </span>
              </div>

              <div className="result-location">
                <MapPin size={16} />
                {assessment.city}
                <span>·</span>
                <small>
                  {assessment.weather.timezone}
                  {assessment.weather.fetchedAt ? ` · Updated ${formatTime(assessment.weather.fetchedAt)}` : ''}
                </small>
              </div>

              <div className="score-row">
                <div
                  className={`score-ring ${riskClass(assessment.riskLevel)}`}
                  style={{ '--score': `${assessment.score}%` }}
                >
                  <div>
                    <strong>{assessment.score}</strong>
                    <small>/ 100</small>
                  </div>
                </div>
                <div className="score-copy">
                  <span className="score-caption">
                    PLANNING INDICATOR · v{assessment.scoringVersion || '0.3.0'}
                  </span>
                  <h2>{assessment.summary}</h2>
                  <p>
                    {assessment.weather.feelsLikeC ?? '—'}°C feels like · wind {assessment.weather.windKmh ?? '—'} km/h
                    {assessment.rawWeatherScore != null ? ` · Raw weather ${assessment.rawWeatherScore}/100` : ''}
                  </p>
                </div>
              </div>

              <div className="weather-stats">
                <div className="weather-stat">
                  <span>Current feels like</span>
                  <strong>{assessment.weather.feelsLikeC ?? '—'}°C</strong>
                  <small>
                    {assessment.weather.windChillC != null
                      ? `Wind chill ${assessment.weather.windChillC}°C`
                      : 'Observed now'}
                  </small>
                </div>
                <div className="weather-stat">
                  <span>Wind</span>
                  <strong>{assessment.weather.windKmh ?? '—'}</strong>
                  <small>
                    km/h{assessment.weather.windGustKmh != null ? ` · gusts ${assessment.weather.windGustKmh}` : ''}
                  </small>
                </div>
                <div className="weather-stat">
                  <span>Humidity</span>
                  <strong>{assessment.weather.humidityPercent ?? '—'}%</strong>
                  <small>
                    {assessment.weather.visibilityM != null
                      ? `Vis ${(assessment.weather.visibilityM / 1000).toFixed(1)} km`
                      : 'Relative'}
                  </small>
                </div>
                <div className="weather-stat">
                  <span>Precipitation</span>
                  <strong>{assessment.weather.precipitationMm ?? '—'}</strong>
                  <small>mm now</small>
                </div>
              </div>

              <div className="peak-note">
                <Activity size={15} />
                <span>
                  <strong>Most challenging hour:</strong> {formatHour(assessment.peakHour.time)} · feels like{' '}
                  {assessment.peakHour.feelsLikeC ?? '—'}°C · wind {assessment.peakHour.windKmh ?? '—'} km/h ·{' '}
                  {assessment.challengingHours?.length || 0} elevated/high hour(s)
                </span>
              </div>

              <div className="quick-links-grid">
                <Link to="/forecast" className="quick-nav-card">
                  <CloudSnow size={16} />
                  <div>
                    <strong>Hourly Forecast &amp; Charts</strong>
                    <small>{assessment.hourly.length} shift hours</small>
                  </div>
                  <ArrowRight size={14} />
                </Link>
                <Link to="/insights" className="quick-nav-card">
                  <Activity size={16} />
                  <div>
                    <strong>Assessment Insights</strong>
                    <small>{assessment.factors.length} explainable factors</small>
                  </div>
                  <ArrowRight size={14} />
                </Link>
                <Link to="/actions" className="quick-nav-card">
                  <CheckCircle2 size={16} />
                  <div>
                    <strong>Action Center</strong>
                    <small>
                      {completedActions.length}/{assessment.recommendations.length} completed
                    </small>
                  </div>
                  <ArrowRight size={14} />
                </Link>
              </div>

              <div className="result-actions">
                <button className="primary-button compact" onClick={saveAssessment} disabled={saving}>
                  {saving ? 'Saving…' : 'Save shift plan'} <CheckCircle2 size={16} />
                </button>
                <button className="secondary-button" onClick={() => downloadPlan(assessment)}>
                  <Download size={16} /> Export JSON
                </button>
              </div>

              <p className="disclaimer">
                {assessment.scoringNote} {assessment.disclaimer}
              </p>
            </div>
          )}
        </div>
      </section>

      <section className="history-section panel">
        <div className="history-heading">
          <div>
            <span className="step-label">RECENT ACTIVITY</span>
            <h2>Recent shift plans</h2>
          </div>
          <Link to="/history" className="text-link-button">
            View all ({plans.length}) <ArrowRight size={12} />
          </Link>
        </div>
        {plans.length === 0 ? (
          <p className="history-empty">Your saved plans will appear here after you save an assessment.</p>
        ) : (
          <div className="history-list">
            {plans.slice(0, 4).map((p) => (
              <button
                type="button"
                className="history-item history-clickable"
                key={p.planId}
                onClick={() => loadPlanIntoWorkspace(p)}
              >
                <div className={`history-mark ${riskClass(p.riskLevel)}`}>
                  <Snowflake size={17} />
                </div>
                <div className="history-main">
                  <strong>{p.city}</strong>
                  <small>
                    {p.shiftHours}h shift · {p.outdoorPercent}% outdoors · {formatTime(p.createdAt)}
                  </small>
                </div>
                <div className="history-score">
                  <b>{p.score}</b>
                  <small>indicator</small>
                </div>
                <span className={`history-level ${riskClass(p.riskLevel)}`}>{p.riskLevel}</span>
              </button>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
