import React, { useState } from 'react';
import { Check, CheckCircle2, Clock3, ShieldCheck, Sparkles } from 'lucide-react';
import { EmptyAssessmentState } from '../components/EmptyAssessmentState.jsx';
import { useShift } from '../context/ShiftContext.jsx';

export default function ActionsPage() {
  const { assessment, completedActions, toggleAction } = useShift();
  const [filter, setFilter] = useState('all'); // all | pending | completed

  if (!assessment) {
    return <EmptyAssessmentState title="Generate a shift plan to view recommended actions" showAction />;
  }

  const recommendations = assessment.recommendations || [];
  const filtered = recommendations.filter((item, idx) => {
    const key = item.id || String(idx);
    const done = completedActions.includes(key);
    if (filter === 'pending') return !done;
    if (filter === 'completed') return done;
    return true;
  });

  const pct = recommendations.length
    ? Math.round((completedActions.length / recommendations.length) * 100)
    : 0;

  return (
    <div className="page-stack">
      <div
        className="visual-banner panel"
        style={{ backgroundImage: "url('/images/warmup-shelter.jpg')" }}
      >
        <div className="visual-banner-overlay">
          <div className="visual-banner-head">
            <div>
              <span className="step-label">ACTION CENTER</span>
              <h1>Precautions &amp; Schedules</h1>
              <p className="section-subtitle">
                {completedActions.length} of {recommendations.length} precautions completed ({pct}%) for{' '}
                <strong>{assessment.city}</strong>. Supervisors remain responsible for operational decisions.
              </p>
            </div>
            <div className="filter-pills">
              {['all', 'pending', 'completed'].map((tab) => (
                <button
                  key={tab}
                  type="button"
                  className={`filter-pill ${filter === tab ? 'active' : ''}`}
                  onClick={() => setFilter(tab)}
                >
                  {tab.charAt(0).toUpperCase() + tab.slice(1)}
                </button>
              ))}
            </div>
          </div>
          <div className="progress-track large" style={{ marginTop: 14, marginBottom: 0 }}>
            <div className="progress-fill" style={{ width: `${pct}%` }} />
          </div>
        </div>
      </div>

      {(assessment.warmUpSchedule || assessment.checkInSchedule) && (
        <div className="schedule-cards-grid">
          {assessment.warmUpSchedule && (
            <div className="panel schedule-card">
              <div className="schedule-card-top">
                <div className="schedule-icon">
                  <Clock3 size={18} />
                </div>
                <div>
                  <span className="step-label">WARM-UP CADENCE</span>
                  <h3>Warm-up Break Guidance</h3>
                </div>
                {assessment.warmUpSchedule.recommendedIntervalMinutes && (
                  <span className="interval-badge">
                    Every {assessment.warmUpSchedule.recommendedIntervalMinutes} min
                  </span>
                )}
              </div>
              <p className="schedule-guidance">{assessment.warmUpSchedule.guidance}</p>
            </div>
          )}

          {assessment.checkInSchedule && (
            <div className="panel schedule-card">
              <div className="schedule-card-top">
                <div className="schedule-icon">
                  <ShieldCheck size={18} />
                </div>
                <div>
                  <span className="step-label">SUPERVISION</span>
                  <h3>Supervisor Check-in Schedule</h3>
                </div>
                {assessment.checkInSchedule.recommendedIntervalMinutes && (
                  <span className="interval-badge">
                    Every {assessment.checkInSchedule.recommendedIntervalMinutes} min
                  </span>
                )}
              </div>
              <p className="schedule-guidance">{assessment.checkInSchedule.guidance}</p>
            </div>
          )}
        </div>
      )}

      <div className="panel section-pad">
        <div className="subsection-title" style={{ marginTop: 0 }}>
          <h3>Shift Precaution Checklist</h3>
          <span>{filtered.length} shown</span>
        </div>

        {filtered.length === 0 ? (
          <p className="history-empty">No actions match the selected filter.</p>
        ) : (
          <div className="actions-grid">
            {filtered.map((item, i) => {
              const key = item.id || String(i);
              const isDone = completedActions.includes(key);
              return (
                <button
                  type="button"
                  key={key}
                  onClick={() => toggleAction(assessment.planId, key)}
                  className={`action-card ${isDone ? 'completed' : ''}`}
                  aria-pressed={isDone}
                >
                  <div className="action-card-top">
                    <span className={`action-check ${isDone ? 'checked' : ''}`}>
                      {isDone ? <Check size={13} /> : null}
                    </span>
                    <span className="action-index">{String(i + 1).padStart(2, '0')}</span>
                    <span className="action-category">{item.category}</span>
                    <span className={`priority-tag ${String(item.priority || 'routine').toLowerCase()}`}>
                      {item.priority}
                    </span>
                  </div>

                  <div className="action-card-body">
                    <h4>{item.title}</h4>
                    <p>{item.detail}</p>
                  </div>

                  <div className="action-card-foot">
                    {item.linkedFactor && (
                      <span className="factor-chip">
                        <Sparkles size={11} /> {item.linkedFactor}
                      </span>
                    )}
                    {item.rationale && <small className="rec-rationale">{item.rationale}</small>}
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
