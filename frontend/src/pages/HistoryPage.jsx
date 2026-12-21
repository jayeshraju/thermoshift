import React, { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowUpRight, Download, Search, Snowflake } from 'lucide-react';
import { useShift } from '../context/ShiftContext.jsx';
import { formatTime, riskClass } from '../utils/formatters.js';

export default function HistoryPage() {
  const { plans, loadPlanIntoWorkspace, downloadPlan } = useShift();
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('all');
  const [compareIds, setCompareIds] = useState([]);

  const filtered = useMemo(() => {
    return plans.filter((p) => {
      const matchesQuery = !search.trim() || (p.city || '').toLowerCase().includes(search.trim().toLowerCase());
      const matchesRisk = riskFilter === 'all' || riskClass(p.riskLevel) === riskFilter;
      return matchesQuery && matchesRisk;
    });
  }, [plans, search, riskFilter]);

  function toggleCompare(planId) {
    setCompareIds((prev) => {
      if (prev.includes(planId)) return prev.filter((id) => id !== planId);
      if (prev.length >= 2) return [prev[1], planId];
      return [...prev, planId];
    });
  }

  const comparedPlans = compareIds.map((id) => plans.find((p) => p.planId === id)).filter(Boolean);

  return (
    <div className="page-stack">
      <div className="page-header panel">
        <div>
          <span className="step-label">SHIFT HISTORY</span>
          <h1>Saved Shift Plans ({plans.length})</h1>
          <p className="section-subtitle">
            Filter previous shift assessments, open them in the workspace, or select two plans to compare.
          </p>
        </div>
      </div>

      <div className="panel section-pad">
        <div className="history-controls">
          <div className="input-wrap" style={{ flex: 1 }}>
            <Search size={15} />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter by city or location…"
            />
          </div>
          <div className="filter-pills">
            {['all', 'lower', 'watch', 'elevated', 'high'].map((lvl) => (
              <button
                key={lvl}
                type="button"
                className={`filter-pill ${riskFilter === lvl ? 'active' : ''}`}
                onClick={() => setRiskFilter(lvl)}
              >
                {lvl === 'all' ? 'All levels' : lvl}
              </button>
            ))}
          </div>
        </div>

        {comparedPlans.length === 2 && (
          <div className="compare-grid">
            {comparedPlans.map((p) => (
              <div className="compare-card" key={p.planId}>
                <span className={`risk-badge ${riskClass(p.riskLevel)}`}>{p.riskLevel}</span>
                <h4>{p.city}</h4>
                <p>
                  Score: <strong>{p.score}/100</strong> · {p.shiftHours}h · {p.outdoorPercent}% outdoors
                </p>
                <small>{formatTime(p.createdAt)}</small>
              </div>
            ))}
          </div>
        )}

        {filtered.length === 0 ? (
          <p className="history-empty">No saved shift plans match your filters.</p>
        ) : (
          <div className="history-list">
            {filtered.map((p) => (
              <div className="history-item" key={p.planId}>
                <input
                  type="checkbox"
                  checked={compareIds.includes(p.planId)}
                  onChange={() => toggleCompare(p.planId)}
                  title="Select to compare"
                />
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
                <button
                  type="button"
                  className="secondary-button compact-btn"
                  onClick={() => {
                    loadPlanIntoWorkspace(p);
                    navigate('/insights');
                  }}
                >
                  Open <ArrowUpRight size={13} />
                </button>
                <button
                  type="button"
                  className="icon-button"
                  onClick={() => downloadPlan(p)}
                  aria-label={`Download ${p.city} JSON`}
                >
                  <Download size={14} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
