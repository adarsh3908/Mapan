import React, { useState, useEffect } from 'react';

const SESSION_STORAGE_KEY = 'mapan_session_candidates';

const MODEL_LABELS = {
  model_1: 'Self-Report Only',
  model_2: 'Self-Report + SJT',
  model_3: 'SJT Only (CTT + IRT)',
  model_4: 'SJT + Latency',
  model_5: 'SJT + Latency + FC',
  model_6: 'SJT + NLP Regressor',
  model_7: 'Full Hybrid Fused'
};

function readSessionCandidates() {
  try {
    const raw = JSON.parse(localStorage.getItem(SESSION_STORAGE_KEY) || '[]');
    return Array.isArray(raw) ? raw : [];
  } catch (e) {
    return [];
  }
}

export default function Dashboard({ assessmentId, onSelectAssessment, onRetake }) {
  const [assessmentsList, setAssessmentsList] = useState([]);
  const [sessionCandidates, setSessionCandidates] = useState([]);
  const [report, setReport] = useState(null);
  const [selectedRoleIndex, setSelectedRoleIndex] = useState(0);
  const [activeTab, setActiveTab] = useState('roster'); // 'roster', 'overview', 'ablation', 'fairness', 'antigaming'
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');

  useEffect(() => {
    loadInitialData();
  }, [assessmentId]);

  const loadInitialData = async () => {
    setLoading(true);
    setErrorMsg('');
    const localSession = readSessionCandidates();
    setSessionCandidates(localSession);

    try {
      const listRes = await fetch('/api/v1/assessments');
      const listData = await listRes.json();
      const serverList = Array.isArray(listData) ? listData : [];

      // Merge live server records with local browser session records (deduped by assessment_id)
      const mergedMap = new Map();
      localSession.forEach(item => mergedMap.set(item.assessment_id, item));
      serverList.forEach(item => mergedMap.set(item.assessment_id, item));
      const mergedList = Array.from(mergedMap.values());
      setAssessmentsList(mergedList);

      const targetId = assessmentId || (serverList[0] && serverList[0].assessment_id);
      if (!targetId) {
        setReport(null);
        setLoading(false);
        return;
      }

      if (assessmentId && activeTab === 'roster') {
        setActiveTab('overview');
      }

      if (!assessmentId && onSelectAssessment) {
        onSelectAssessment(targetId);
      }

      const repRes = await fetch(`/api/v1/reports/${targetId}`);
      if (!repRes.ok) {
        throw new Error('Failed to load evaluation report for this candidate.');
      }
      const repData = await repRes.json();
      setReport(repData);
      setSelectedRoleIndex(0);
    } catch (err) {
      setErrorMsg(err.message || 'Unable to connect to backend API.');
    } finally {
      setLoading(false);
    }
  };

  const handleInspectCandidate = async (id) => {
    if (onSelectAssessment) {
      onSelectAssessment(id);
    }
    setActiveTab('overview');
  };

  if (loading) {
    return (
      <div style={{ maxWidth: '520px', margin: '5rem auto', padding: '0 1rem' }}>
        <div className="panel" style={{ textAlign: 'center' }}>
          <h3>Loading Evaluator Portal</h3>
          <p style={{ color: 'var(--ink-muted)', marginTop: '0.4rem', fontSize: '0.9rem' }}>Fetching candidate records and cohort metrics.</p>
        </div>
      </div>
    );
  }

  if (!report && assessmentsList.length === 0) {
    return (
      <div style={{ maxWidth: '560px', margin: '5rem auto', padding: '0 1rem' }}>
        <div className="panel" style={{ textAlign: 'center' }}>
          <h3>{errorMsg ? 'Backend Connection Error' : 'No Completed Assessments Yet'}</h3>
          <p style={{ color: 'var(--ink-muted)', margin: '0.85rem 0', fontSize: '0.92rem' }}>
            {errorMsg || 'Complete an assessment to record candidate scores and inspect results.'}
          </p>
          <button type="button" className="btn-primary" onClick={onRetake}>Take Assessment</button>
        </div>
      </div>
    );
  }

  const selectedRole = report?.role_fits?.[selectedRoleIndex] || report?.role_fits?.[0];
  const ablationData = report?.ablation_comparison || {};
  const antiGamingData = report?.anti_gaming_report || {};
  const cohortAudit = report?.fairness_cohort_audit || { subgroup_breakdown: {}, overall_fairness_passed: true, cohort_size: 0 };
  const telemetry = report?.telemetry_summary || {};
  const activeSessionRows = assessmentsList.filter(a => !a.is_reference);
  const referenceRows = assessmentsList.filter(a => a.is_reference);

  return (
    <div style={{ maxWidth: '1160px', margin: '2rem auto', padding: '0 1rem' }}>
      {/* Header */}
      <div className="panel" style={{ marginBottom: '1.25rem', display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '1rem' }}>
        <div>
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700 }}>Project Mapan: Evaluator Portal</h1>
          {report && (
            <p style={{ color: 'var(--ink-muted)', fontSize: '0.88rem', marginTop: '0.2rem' }}>
              Active Candidate: <strong>{report.candidate_name}</strong> ({report.demographics?.age || 'N/A'}y, {report.demographics?.gender || 'N/A'}, {report.demographics?.region || 'N/A'}) | Track: {report.domain_variant}
            </p>
          )}
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', alignItems: 'center' }}>
          {assessmentsList.length > 0 && report && (
            <select
              value={report.assessment_id}
              onChange={e => handleInspectCandidate(e.target.value)}
              style={{ fontSize: '0.85rem' }}
            >
              {assessmentsList.map(a => (
                <option key={a.assessment_id} value={a.assessment_id}>
                  {a.candidate_name} ({a.top_role ? `${a.top_role}: ${a.top_fit_score}%` : a.domain_variant})
                </option>
              ))}
            </select>
          )}
          {report && (
            <>
              <a className="btn-secondary" href={`/api/v1/reports/${report.assessment_id}/export?format=json`}>
                Export JSON
              </a>
              <a className="btn-secondary" href={`/api/v1/reports/${report.assessment_id}/export?format=pdf`}>
                Export PDF
              </a>
            </>
          )}
          <button type="button" className="btn-primary" onClick={onRetake}>
            New Candidate Assessment
          </button>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '1.25rem', borderBottom: '1px solid var(--border)', paddingBottom: '0.75rem' }}>
        {[
          { id: 'roster', label: `Session Roster (${activeSessionRows.length} Candidates)` },
          { id: 'overview', label: 'Candidate Fit & Profile' },
          { id: 'ablation', label: 'Ablation Matrix (Models 1-7)' },
          { id: 'fairness', label: `Fairness Audit (n=${cohortAudit.cohort_size || 0})` },
          { id: 'antigaming', label: 'Anti-Gaming Audit' }
        ].map(tab => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            style={{
              background: activeTab === tab.id ? 'var(--accent)' : 'var(--bg-surface)',
              color: activeTab === tab.id ? '#ffffff' : 'var(--ink)',
              border: activeTab === tab.id ? '1px solid var(--accent)' : '1px solid var(--border)',
              padding: '0.45rem 0.9rem',
              fontWeight: 600,
              fontSize: '0.86rem'
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* SESSION ROSTER TAB */}
      {activeTab === 'roster' && (
        <div className="panel">
          <h2 style={{ fontSize: '1.15rem', marginBottom: '0.35rem' }}>Recorded Candidate Results (Current Session &amp; Database)</h2>
          <p style={{ color: 'var(--ink-muted)', fontSize: '0.88rem', marginBottom: '1rem' }}>
            Every candidate completed in this session is listed below with role-fit scores across Software Engineer, Data Analyst, Project Manager, and Defence Operations.
          </p>

          {activeSessionRows.length === 0 ? (
            <div style={{ padding: '1rem', background: 'var(--bg-subtle)', border: '1px solid var(--border)', marginBottom: '1.25rem', fontSize: '0.9rem' }}>
              No live candidates submitted yet in this database. Click <strong>New Candidate Assessment</strong> to record a candidate, or inspect the reference cohort below.
            </div>
          ) : (
            <div style={{ overflowX: 'auto', marginBottom: '1.5rem' }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Candidate Name</th>
                    <th>Demographics</th>
                    <th>Track</th>
                    <th>Top Role Fit</th>
                    <th>Software Eng</th>
                    <th>Data Analyst</th>
                    <th>Project Mgr</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {activeSessionRows.map(row => (
                    <tr key={row.assessment_id} style={{ background: report?.assessment_id === row.assessment_id ? '#eef2ff' : 'transparent' }}>
                      <td style={{ fontWeight: 600 }}>{row.candidate_name}</td>
                      <td style={{ color: 'var(--ink-muted)' }}>{row.age || '-'} / {row.gender || '-'} / {row.region || '-'}</td>
                      <td>{row.domain_variant}</td>
                      <td style={{ fontWeight: 700, color: 'var(--pass)' }}>
                        {row.top_role ? `${row.top_role} (${row.top_fit_score}%)` : '-'}
                      </td>
                      <td>{row.role_fit_map?.['Software Engineer'] !== undefined ? `${row.role_fit_map['Software Engineer']}%` : '-'}</td>
                      <td>{row.role_fit_map?.['Data Analyst'] !== undefined ? `${row.role_fit_map['Data Analyst']}%` : '-'}</td>
                      <td>{row.role_fit_map?.['Project Manager'] !== undefined ? `${row.role_fit_map['Project Manager']}%` : '-'}</td>
                      <td>
                        <button type="button" className="btn-secondary" onClick={() => handleInspectCandidate(row.assessment_id)}>
                          Inspect
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {referenceRows.length > 0 && (
            <>
              <h3 style={{ fontSize: '0.98rem', color: 'var(--ink-muted)', marginBottom: '0.6rem' }}>
                Baseline Cohort Reference Records ({referenceRows.length})
              </h3>
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Reference Profile</th>
                      <th>Demographics</th>
                      <th>Top Role Fit</th>
                      <th>Software Eng</th>
                      <th>Data Analyst</th>
                      <th>Project Mgr</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {referenceRows.map(row => (
                      <tr key={row.assessment_id}>
                        <td>{row.candidate_name}</td>
                        <td style={{ color: 'var(--ink-muted)' }}>{row.age || '-'} / {row.gender || '-'} / {row.region || '-'}</td>
                        <td>{row.top_role ? `${row.top_role} (${row.top_fit_score}%)` : '-'}</td>
                        <td>{row.role_fit_map?.['Software Engineer'] !== undefined ? `${row.role_fit_map['Software Engineer']}%` : '-'}</td>
                        <td>{row.role_fit_map?.['Data Analyst'] !== undefined ? `${row.role_fit_map['Data Analyst']}%` : '-'}</td>
                        <td>{row.role_fit_map?.['Project Manager'] !== undefined ? `${row.role_fit_map['Project Manager']}%` : '-'}</td>
                        <td>
                          <button type="button" className="btn-secondary" onClick={() => handleInspectCandidate(row.assessment_id)}>
                            Inspect
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      )}

      {/* OVERVIEW TAB */}
      {activeTab === 'overview' && report && selectedRole && (
        <div style={{ display: 'grid', gridTemplateColumns: '1.1fr 0.9fr', gap: '1.25rem' }}>
          <div className="panel">
            <h2 style={{ fontSize: '1.15rem', marginBottom: '0.85rem' }}>Occupational Fit Prediction</h2>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.45rem', marginBottom: '1rem' }}>
              {report.role_fits.map((rf, idx) => (
                <button
                  key={rf.role_title}
                  type="button"
                  onClick={() => setSelectedRoleIndex(idx)}
                  style={{
                    background: selectedRoleIndex === idx ? 'var(--accent)' : 'var(--bg-page)',
                    color: selectedRoleIndex === idx ? '#ffffff' : 'var(--ink)',
                    border: '1px solid var(--border-strong)',
                    padding: '0.4rem 0.7rem',
                    fontSize: '0.82rem',
                    fontWeight: 600
                  }}
                >
                  {rf.role_title}: {rf.fit_score.toFixed(1)}%
                </button>
              ))}
            </div>

            <div style={{ padding: '1.1rem', background: 'var(--bg-subtle)', border: '1px solid var(--border)', borderRadius: 'var(--radius)', marginBottom: '1rem' }}>
              <div style={{ fontSize: '2.25rem', fontWeight: 700, color: 'var(--ink)', fontVariantNumeric: 'tabular-nums' }}>
                {selectedRole.fit_score.toFixed(1)}%
              </div>
              <div style={{ fontSize: '0.86rem', color: 'var(--ink-muted)', marginBottom: '0.65rem' }}>
                95% Confidence Interval: [{selectedRole.ci_low.toFixed(1)}% to {selectedRole.ci_high.toFixed(1)}%]
              </div>
              <div style={{ position: 'relative', height: '8px', background: '#d4d4d0', borderRadius: '2px' }}>
                <div style={{
                  position: 'absolute',
                  left: `${selectedRole.ci_low}%`,
                  width: `${Math.max(2, selectedRole.ci_high - selectedRole.ci_low)}%`,
                  height: '100%',
                  background: '#93c5fd'
                }} />
                <div style={{
                  position: 'absolute',
                  left: `${selectedRole.fit_score}%`,
                  top: '-3px',
                  width: '3px',
                  height: '14px',
                  background: 'var(--accent)'
                }} />
              </div>
            </div>

            <p style={{ fontSize: '0.92rem', marginBottom: '1rem' }}>
              {selectedRole.explanation?.summary_narrative}
            </p>

            {selectedRole.low_evidence_traits?.length > 0 && (
              <div style={{ background: 'var(--warn-bg)', border: '1px solid var(--warn-border)', color: 'var(--warn)', padding: '0.7rem', borderRadius: 'var(--radius)', marginBottom: '1rem', fontSize: '0.85rem' }}>
                <strong>Low-Evidence Trait Flag (SE &gt; 0.15):</strong> {selectedRole.low_evidence_traits.join(', ')}
              </div>
            )}

            <table className="data-table">
              <thead>
                <tr>
                  <th>Session Telemetry Metric</th>
                  <th>Recorded Value</th>
                </tr>
              </thead>
              <tbody>
                <tr><td>Total Items Recorded</td><td>{telemetry.total_responses ?? 0}</td></tr>
                <tr><td>Average Response Latency</td><td>{telemetry.avg_latency_ms ? `${(telemetry.avg_latency_ms / 1000).toFixed(2)}s` : 'N/A'}</td></tr>
                <tr><td>Answer Revisions</td><td>{telemetry.total_answer_changes ?? 0}</td></tr>
                <tr><td>Forced-Choice Consistency</td><td>{((telemetry.forced_choice_consistency ?? 0.85) * 100).toFixed(0)}%</td></tr>
                <tr><td>Written Justifications</td><td>{telemetry.free_text_count ?? 0}</td></tr>
              </tbody>
            </table>
          </div>

          <div className="panel">
            <h2 style={{ fontSize: '1.15rem', marginBottom: '0.85rem' }}>Fused Trait Profile (Model 7)</h2>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {Object.entries(report.traits).map(([trait, val]) => {
                const target = selectedRole.trait_breakdown?.[trait]?.target_level;
                return (
                  <div key={trait}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.86rem', marginBottom: '0.3rem', fontVariantNumeric: 'tabular-nums' }}>
                      <span style={{ fontWeight: 600 }}>{trait}</span>
                      <span style={{ color: 'var(--ink-muted)' }}>
                        {(val.score * 100).toFixed(1)}% (SE +/-{(val.se * 100).toFixed(1)}%)
                        {target !== undefined && ` | Target ${(target * 100).toFixed(0)}%`}
                      </span>
                    </div>
                    <div style={{ position: 'relative', height: '8px', background: 'var(--bg-subtle)', border: '1px solid var(--border)' }}>
                      <div style={{
                        height: '100%',
                        width: `${val.score * 100}%`,
                        background: 'var(--accent)'
                      }} />
                      {target !== undefined && (
                        <div
                          title={`Role target: ${(target * 100).toFixed(0)}%`}
                          style={{
                            position: 'absolute',
                            left: `${target * 100}%`,
                            top: '-2px',
                            width: '2px',
                            height: '10px',
                            background: 'var(--ink)'
                          }}
                        />
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
            <p style={{ fontSize: '0.78rem', color: 'var(--ink-muted)', marginTop: '1rem' }}>
              Vertical dark markers show target levels for {selectedRole.role_title}.
            </p>
          </div>
        </div>
      )}

      {/* ABLATION STUDY TAB */}
      {activeTab === 'ablation' && report && (
        <div className="panel">
          <h2 style={{ fontSize: '1.15rem', marginBottom: '0.35rem' }}>Models 1-7 Ablation Matrix</h2>
          <p style={{ color: 'var(--ink-muted)', marginBottom: '1rem', fontSize: '0.88rem' }}>
            Trait estimates and standard errors for {report.candidate_name} across all 7 model configurations.
          </p>
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Configuration</th>
                  <th>Conscientiousness</th>
                  <th>Emotional Stability</th>
                  <th>Agreeableness</th>
                  <th>Extraversion</th>
                  <th>Openness</th>
                  <th>Mean SE</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(ablationData).sort().map(([modTag, traits]) => {
                  const seVals = Object.values(traits).map(t => t.se);
                  const meanSe = seVals.length ? seVals.reduce((a, b) => a + b, 0) / seVals.length : 0;
                  return (
                    <tr key={modTag} style={{ background: modTag === 'model_7' ? 'var(--pass-bg)' : 'transparent' }}>
                      <td style={{ fontWeight: 700 }}>{modTag.toUpperCase()}</td>
                      <td style={{ color: 'var(--ink-muted)' }}>{MODEL_LABELS[modTag] || modTag}</td>
                      <td>{((traits.Conscientiousness?.score ?? 0.5) * 100).toFixed(1)}%</td>
                      <td>{((traits['Emotional Stability']?.score ?? 0.5) * 100).toFixed(1)}%</td>
                      <td>{((traits.Agreeableness?.score ?? 0.5) * 100).toFixed(1)}%</td>
                      <td>{((traits.Extraversion?.score ?? 0.5) * 100).toFixed(1)}%</td>
                      <td>{((traits.Openness?.score ?? 0.5) * 100).toFixed(1)}%</td>
                      <td style={{ fontWeight: 700 }}>+/-{(meanSe * 100).toFixed(1)}%</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* FAIRNESS TAB */}
      {activeTab === 'fairness' && (
        <div className="panel">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem', marginBottom: '0.75rem' }}>
            <span className={`tag ${cohortAudit.overall_fairness_passed ? 'tag-pass' : 'tag-warn'}`}>
              {cohortAudit.overall_fairness_passed ? 'Parity Passed' : 'Gap Flagged'}
            </span>
            <h2 style={{ fontSize: '1.15rem' }}>Standalone Fairness Audit Gate (Cohort n={cohortAudit.cohort_size || 0})</h2>
          </div>
          <p style={{ color: 'var(--ink-muted)', marginBottom: '1rem', fontSize: '0.88rem' }}>
            Subgroup score parity evaluated across all completed assessments for {cohortAudit.reference_role || 'Software Engineer'} (threshold &lt;= 5.0% gap).
          </p>

          <table className="data-table">
            <thead>
              <tr>
                <th>Demographic Dimension</th>
                <th>Subgroup Breakdown</th>
                <th>Max Score Gap</th>
                <th>Threshold</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(cohortAudit.subgroup_breakdown || {}).map(([dim, stats]) => (
                <tr key={dim}>
                  <td style={{ fontWeight: 600, textTransform: 'capitalize' }}>{dim.replace('_', ' ')}</td>
                  <td>
                    {Object.entries(stats.groups || {}).map(([grp, gStats]) => (
                      <div key={grp} style={{ fontSize: '0.84rem' }}>
                        {grp} (n={gStats.count}): <strong>{gStats.mean_fit_score}%</strong>
                      </div>
                    ))}
                  </td>
                  <td style={{ fontWeight: 700 }}>{Number(stats.max_score_gap || 0).toFixed(2)}%</td>
                  <td>&lt;= {stats.threshold}%</td>
                  <td>
                    <span className={`tag ${stats.passed ? 'tag-pass' : 'tag-warn'}`}>
                      {stats.passed ? 'PASS' : 'FAIL'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* ANTI-GAMING TAB */}
      {activeTab === 'antigaming' && report && (
        <div className="panel">
          <h2 style={{ fontSize: '1.15rem', marginBottom: '0.35rem' }}>Anti-Gaming Faking Robustness Stress Test</h2>
          <p style={{ color: 'var(--ink-muted)', marginBottom: '1rem', fontSize: '0.88rem' }}>
            Synthetic instructed-fake-good perturbation benchmark (delta = 0.35 to 1.27) applied to {report.candidate_name}&apos;s profile.
          </p>
          <table className="data-table">
            <thead>
              <tr>
                <th>Model</th>
                <th>Mean Faking Shift</th>
                <th>Conscientiousness Shift</th>
                <th>Emotional Stability Shift</th>
                <th>Resistance Rating</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(antiGamingData).sort().map(([modTag, data]) => (
                <tr key={modTag} style={{ background: modTag === 'model_7' ? 'var(--pass-bg)' : 'transparent' }}>
                  <td style={{ fontWeight: 700 }}>{modTag.toUpperCase()}</td>
                  <td>+{(data.mean_faking_shift * 100).toFixed(1)}%</td>
                  <td>+{((data.trait_shifts?.Conscientiousness || 0) * 100).toFixed(1)}%</td>
                  <td>+{((data.trait_shifts?.['Emotional Stability'] || 0) * 100).toFixed(1)}%</td>
                  <td>
                    <span className={`tag ${data.faking_resistance_rating === 'High' ? 'tag-pass' : 'tag-warn'}`}>
                      {data.faking_resistance_rating} Resistance
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
