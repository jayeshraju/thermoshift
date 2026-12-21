import React from 'react';
import { Link } from 'react-router-dom';
import { Activity, ArrowRight, CheckCircle2, CloudSnow, Sun } from 'lucide-react';

export function EmptyAssessmentState({ title = 'No active shift assessment', showAction = false }) {
  return (
    <div className="empty-state panel">
      <div className="empty-icon">
        <CloudSnow size={30} />
      </div>
      <span className="step-label">SHIFT SNAPSHOT</span>
      <h2>{title}</h2>
      <p>Choose a location, set the shift time, and generate an hourly weather-based planning assessment.</p>
      <div className="empty-divider" />
      <div className="empty-mini-grid">
        <span>
          <Sun size={16} /> Local weather
        </span>
        <span>
          <Activity size={16} /> Hourly analysis
        </span>
        <span>
          <CheckCircle2 size={16} /> Action checklist
        </span>
      </div>
      {showAction && (
        <Link to="/" className="primary-button compact empty-cta">
          Go to Overview &amp; Plan Shift <ArrowRight size={15} />
        </Link>
      )}
    </div>
  );
}

export function AssessmentSkeleton() {
  return (
    <div className="result-card panel skeleton-card" aria-busy="true" aria-label="Loading assessment">
      <div className="skeleton-line short" />
      <div className="skeleton-line wide" />
      <div className="skeleton-grid">
        <div className="skeleton-box" />
        <div className="skeleton-box" />
        <div className="skeleton-box" />
        <div className="skeleton-box" />
      </div>
      <div className="skeleton-line wide" />
    </div>
  );
}
