import React from 'react';
import { AlertTriangle, Info, ShieldAlert } from 'lucide-react';
import { EmptyAssessmentState } from '../components/EmptyAssessmentState.jsx';
import { useShift } from '../context/ShiftContext.jsx';
import { riskClass } from '../utils/formatters.js';

export default function InsightsPage() {
  const { assessment } = useShift();

  if (!assessment) {
    return <EmptyAssessmentState title="Generate a shift plan to inspect scoring insights" showAction />;
  }

  const ctx = assessment.contextualAdjustments || {};
  const methodology = assessment.methodology || {};
  const missingHours = assessment.hourly.filter((h) => h.missingFields && h.missingFields.length > 0);

  return (
    <div className="page-stack">
      <div className="page-header panel">
        <div>
          <span className="step-label">EXPLAINABLE ASSESSMENT INSIGHTS</span>
          <h1>Why this shift scored {assessment.score}/100</h1>
          <p className="section-subtitle">{assessment.scoringNote}</p>
        </div>
        <span className={`risk-badge ${riskClass(assessment.riskLevel)}`}>{assessment.riskLevel} attention</span>
      </div>

      <div className="insights-grid">
        <div className="panel section-pad">
          <div className="subsection-title">
            <h3>Raw weather vs. contextual score</h3>
            <span>v{assessment.scoringVersion || '0.3.0'}</span>
          </div>
          <div className="kpi-row">
            <div className="kpi-box">
              <span>Raw weather signal</span>
              <strong>{assessment.rawWeatherScore ?? '—'} / 100</strong>
              <small>Unadjusted weather severity</small>
            </div>
            <div className="kpi-box">
              <span>Contextual multiplier</span>
              <strong>{ctx.combinedMultiplier ?? '—'}x</strong>
              <small>
                {ctx.outdoorPercent ?? assessment.outdoorPercent}% outdoor ·{' '}
                {ctx.hasShelter ? 'shelter' : 'no shelter'} · {ctx.workIntensity || 'moderate'} ·{' '}
                {(ctx.clothingLevel || 'standard').replace('_', ' ')}
              </small>
            </div>
            <div className="kpi-box">
              <span>Adjusted shift score</span>
              <strong>{assessment.score} / 100</strong>
              <small>{assessment.riskLevel} attention</small>
            </div>
          </div>

          <div className="subsection-title">
            <h3>Factor breakdown</h3>
            <span>Weighted contributions</span>
          </div>
          <div className="factor-list">
            {assessment.factors.map((f) => {
              const pct = f.maxPoints ? Math.min(100, Math.round((f.points / f.maxPoints) * 100)) : 0;
              return (
                <div className="factor-row factor-bar-row" key={f.name}>
                  <div className="factor-info">
                    <div className="factor-head">
                      <strong>{f.name}</strong>
                      <b>
                        {f.points}
                        {f.maxPoints ? ` / ${f.maxPoints}` : ''}
                      </b>
                    </div>
                    <div className="progress-track">
                      <div className="progress-fill" style={{ width: `${pct}%` }} />
                    </div>
                    <small>{f.detail}</small>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="panel section-pad">
          <div className="subsection-title">
            <h3>Data quality &amp; methodology</h3>
            <span>Transparency</span>
          </div>

          {missingHours.length > 0 ? (
            <div className="alert error">
              <AlertTriangle size={16} />
              <div>
                <strong>Missing forecast fields detected</strong> in {missingHours.length} hour(s). Values were kept as
                unavailable rather than fabricated.
              </div>
            </div>
          ) : (
            <div className="alert success">
              <Info size={16} />
              <div>All requested weather fields were present across {assessment.hourly.length} shift hours.</div>
            </div>
          )}

          {assessment.coverage?.hasPartialCoverage && (
            <div className="alert error">
              <AlertTriangle size={16} />
              <div>
                Partial forecast coverage: {assessment.coverage.coveredHours} of {assessment.coverage.expectedHours}{' '}
                expected hours were available.
              </div>
            </div>
          )}

          <div className="methodology-block">
            <h4>Validation status</h4>
            <p>{methodology.validationStatus || 'Prototype planning heuristic'}</p>
            <h4>Reference guidance</h4>
            <ul>
              {(methodology.references || []).map((ref) => (
                <li key={ref}>{ref}</li>
              ))}
            </ul>
            <h4>Known limitations</h4>
            <ul>
              {(methodology.limitations || []).map((lim) => (
                <li key={lim}>{lim}</li>
              ))}
            </ul>
          </div>

          <div className="disclaimer-box">
            <ShieldAlert size={15} />
            <span>{assessment.disclaimer}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
