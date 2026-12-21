import React from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Cloud, CloudSnow, Sun } from 'lucide-react';
import { EmptyAssessmentState } from '../components/EmptyAssessmentState.jsx';
import { useShift } from '../context/ShiftContext.jsx';
import { formatHour, weatherLabel } from '../utils/formatters.js';

export default function ForecastPage() {
  const { assessment, selectedHour, setSelectedHour } = useShift();

  if (!assessment) {
    return <EmptyAssessmentState title="Generate a shift plan to view hourly charts" showAction />;
  }

  const chartData = assessment.hourly.map((h) => ({
    hour: formatHour(h.time),
    temp: h.temperatureC,
    feelsLike: h.feelsLikeC,
    wind: h.windKmh,
    gusts: h.windGustKmh,
    precip: h.precipitationMm ?? 0,
    snow: h.snowfallCm ?? 0,
    score: h.hourScore,
  }));

  const activeHour = selectedHour || assessment.hourly[0];

  return (
    <div className="page-stack">
      <div
        className="visual-banner panel"
        style={{ backgroundImage: "url('/images/weather-terrain.jpg')" }}
      >
        <div className="visual-banner-overlay">
          <span className="step-label">HOURLY WEATHER INTELLIGENCE</span>
          <h1>{assessment.city} — Shift Forecast</h1>
          <p className="section-subtitle">
            {assessment.hourly.length} hourly points in {assessment.weather.timezone}. Click any hour card to inspect.
          </p>
        </div>
      </div>

      <div className="panel section-pad">
        <div className="subsection-title">
          <h3>Interactive hourly timeline</h3>
          <span>{assessment.hourly.length} points</span>
        </div>
        <div className="hourly-timeline">
          {assessment.hourly.map((h) => (
            <button
              type="button"
              className={`hour-card ${activeHour?.time === h.time ? 'selected' : ''}`}
              key={h.time}
              onClick={() => setSelectedHour(h)}
              aria-pressed={activeHour?.time === h.time}
            >
              <small>{formatHour(h.time)}</small>
              <span className="hour-weather-icon">
                {(h.snowfallCm ?? 0) > 0 ? (
                  <CloudSnow size={17} />
                ) : (h.precipitationMm ?? 0) > 0 ? (
                  <Cloud size={17} />
                ) : (
                  <Sun size={17} />
                )}
              </span>
              <strong>{h.temperatureC ?? '—'}°</strong>
              <span className="hour-feels">Feels {h.feelsLikeC ?? '—'}°</span>
              <div className="hour-score-track">
                <i style={{ height: `${Math.max(4, h.hourScore)}%` }} />
              </div>
              <small>{h.windKmh ?? '—'} km/h</small>
              <small className="hour-level">{h.conditions}</small>
            </button>
          ))}
        </div>

        <div className="hour-detail">
          <div>
            <span className="step-label">
              SELECTED HOUR · {(activeHour.dataType || 'forecast').toUpperCase()}
            </span>
            <strong>{formatHour(activeHour.time)}</strong>
          </div>
          <span>
            {activeHour.conditions} · {weatherLabel(activeHour.weatherCode)} · planning indicator {activeHour.hourScore}/100
          </span>
          <small>
            Temp {activeHour.temperatureC ?? '—'}°C · Feels {activeHour.feelsLikeC ?? '—'}°C · Wind{' '}
            {activeHour.windKmh ?? '—'} km/h · Gusts {activeHour.windGustKmh ?? '—'} km/h · Precip{' '}
            {activeHour.precipitationMm ?? '—'} mm
            {activeHour.windChillC != null ? ` · Wind chill ${activeHour.windChillC}°C` : ''}
          </small>
        </div>
      </div>

      <div className="charts-grid">
        <div className="panel chart-card">
          <h3>Temperature &amp; Apparent Temperature (°C)</h3>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height={230}>
              <LineChart data={chartData}>
                <CartesianGrid stroke="rgba(145,180,204,0.12)" strokeDasharray="3 3" />
                <XAxis dataKey="hour" stroke="#85a4b8" fontSize={11} />
                <YAxis stroke="#85a4b8" fontSize={11} />
                <Tooltip contentStyle={{ background: '#0e2036', border: '1px solid rgba(139,174,200,0.25)', borderRadius: 8 }} />
                <Line type="monotone" dataKey="temp" name="Temp °C" stroke="#7fd0e2" strokeWidth={2} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="feelsLike" name="Feels like °C" stroke="#e69b63" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel chart-card">
          <h3>Wind Speed &amp; Gusts (km/h)</h3>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height={230}>
              <AreaChart data={chartData}>
                <CartesianGrid stroke="rgba(145,180,204,0.12)" strokeDasharray="3 3" />
                <XAxis dataKey="hour" stroke="#85a4b8" fontSize={11} />
                <YAxis stroke="#85a4b8" fontSize={11} />
                <Tooltip contentStyle={{ background: '#0e2036', border: '1px solid rgba(139,174,200,0.25)', borderRadius: 8 }} />
                <Area type="monotone" dataKey="gusts" name="Gusts km/h" stroke="#dfbd70" fill="rgba(223,189,112,0.18)" />
                <Area type="monotone" dataKey="wind" name="Wind km/h" stroke="#68d6a0" fill="rgba(104,214,160,0.18)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel chart-card">
          <h3>Precipitation (mm) &amp; Snowfall (cm)</h3>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height={230}>
              <BarChart data={chartData}>
                <CartesianGrid stroke="rgba(145,180,204,0.12)" strokeDasharray="3 3" />
                <XAxis dataKey="hour" stroke="#85a4b8" fontSize={11} />
                <YAxis stroke="#85a4b8" fontSize={11} />
                <Tooltip contentStyle={{ background: '#0e2036', border: '1px solid rgba(139,174,200,0.25)', borderRadius: 8 }} />
                <Bar dataKey="precip" name="Precipitation (mm)" fill="#77c9da" radius={[4, 4, 0, 0]} />
                <Bar dataKey="snow" name="Snowfall (cm)" fill="#c9e9f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel chart-card">
          <h3>Hourly Planning Indicator (0–100)</h3>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height={230}>
              <BarChart data={chartData}>
                <CartesianGrid stroke="rgba(145,180,204,0.12)" strokeDasharray="3 3" />
                <XAxis dataKey="hour" stroke="#85a4b8" fontSize={11} />
                <YAxis domain={[0, 100]} stroke="#85a4b8" fontSize={11} />
                <Tooltip contentStyle={{ background: '#0e2036', border: '1px solid rgba(139,174,200,0.25)', borderRadius: 8 }} />
                <Bar dataKey="score" name="Planning Indicator" fill="#e69b63" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
