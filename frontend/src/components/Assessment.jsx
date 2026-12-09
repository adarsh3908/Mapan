import React, { useState, useEffect, useRef } from 'react';

const SESSION_STORAGE_KEY = 'mapan_session_candidates';

function saveCandidateToSession(entry) {
  try {
    const existing = JSON.parse(localStorage.getItem(SESSION_STORAGE_KEY) || '[]');
    const filtered = existing.filter(item => item.assessment_id !== entry.assessment_id);
    filtered.unshift(entry);
    localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(filtered.slice(0, 100)));
  } catch (e) {
    // Ignore storage quota errors
  }
}

export default function Assessment({ onComplete, onViewDashboard }) {
  // steps: 'consent', 'likert', 'sjt', 'forced_choice', 'submitting'
  const [step, setStep] = useState('consent');
  const [fullName, setFullName] = useState('');
  const [consentGiven, setConsentGiven] = useState(false);
  const [domainVariant, setDomainVariant] = useState('corporate');
  const [demographics, setDemographics] = useState({ age: '', gender: '', region: '' });
  const [assessmentId, setAssessmentId] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');

  // Battery items
  const [likertItems, setLikertItems] = useState([]);
  const [sjtItems, setSjtItems] = useState([]);
  const [fcItems, setFcItems] = useState([]);

  // Indices for sequential Part 2 & Part 3 steps
  const [sjtIndex, setSjtIndex] = useState(0);
  const [fcIndex, setFcIndex] = useState(0);

  // Candidate responses and timing
  const [responses, setResponses] = useState({});
  const [freeText, setFreeText] = useState({});
  const [latencies, setLatencies] = useState({});
  const [changeCounts, setChangeCounts] = useState({});

  const itemStartTime = useRef(Date.now());
  const likertStartTime = useRef(Date.now());

  useEffect(() => {
    if (step === 'sjt' || step === 'forced_choice') {
      itemStartTime.current = Date.now();
    } else if (step === 'likert') {
      likertStartTime.current = Date.now();
    }
  }, [sjtIndex, fcIndex, step]);

  const ageNum = parseInt(demographics.age, 10);
  const isIntakeValid =
    fullName.trim().length >= 2 &&
    Boolean(domainVariant) &&
    Number.isInteger(ageNum) &&
    ageNum >= 16 &&
    ageNum <= 90 &&
    Boolean(demographics.gender) &&
    Boolean(demographics.region) &&
    consentGiven;

  const handleStart = async () => {
    if (!isIntakeValid) {
      setErrorMsg('Please complete every required field and confirm consent before beginning.');
      return;
    }
    setErrorMsg('');
    try {
      const startRes = await fetch('/api/v1/assessment/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          full_name: fullName.trim(),
          consent_given: true,
          domain_variant: domainVariant,
          age: ageNum,
          gender: demographics.gender,
          region: demographics.region
        })
      });
      if (!startRes.ok) {
        const err = await startRes.json();
        throw new Error(err.detail || 'Unable to start assessment session.');
      }
      const startData = await startRes.json();
      setAssessmentId(startData.assessment_id);

      const batteryRes = await fetch(`/api/v1/assessment/battery?domain_variant=${encodeURIComponent(domainVariant)}`);
      if (!batteryRes.ok) {
        throw new Error('Unable to load assessment questions.');
      }
      const battery = await batteryRes.json();
      setLikertItems(battery.self_report_items || []);
      setSjtItems(battery.sjt_items || []);
      setFcItems(battery.forced_choice_items || []);

      if ((battery.self_report_items || []).length > 0) {
        setStep('likert');
      } else {
        setStep('sjt');
      }
    } catch (err) {
      setErrorMsg(err.message || 'Unable to connect to the assessment server.');
    }
  };

  const handleSelectOption = (itemId, optionId, isLikert = false) => {
    const prevSelected = responses[itemId];
    if (prevSelected && prevSelected !== optionId) {
      setChangeCounts(prev => ({ ...prev, [itemId]: (prev[itemId] || 0) + 1 }));
    }
    setResponses(prev => ({ ...prev, [itemId]: optionId }));

    if (isLikert) {
      const elapsed = Math.max(400, Date.now() - likertStartTime.current);
      setLatencies(prev => ({ ...prev, [itemId]: prev[itemId] || elapsed }));
    }
  };

  const handleNextLikert = () => {
    if (sjtItems.length > 0) {
      setSjtIndex(0);
      setStep('sjt');
    } else if (fcItems.length > 0) {
      setFcIndex(0);
      setStep('forced_choice');
    } else {
      handleSubmitAll({});
    }
  };

  const handleNextSjt = () => {
    const currentItem = sjtItems[sjtIndex];
    const reason = (freeText[currentItem.id] || '').trim();
    if (!responses[currentItem.id] || reason.length < 5) {
      return;
    }
    const latency = Date.now() - itemStartTime.current;
    const updatedLatencies = { ...latencies, [currentItem.id]: latency };
    setLatencies(updatedLatencies);

    if (sjtIndex + 1 < sjtItems.length) {
      setSjtIndex(prev => prev + 1);
    } else if (fcItems.length > 0) {
      setFcIndex(0);
      setStep('forced_choice');
    } else {
      handleSubmitAll(updatedLatencies);
    }
  };

  const handleNextFc = () => {
    const currentItem = fcItems[fcIndex];
    const latency = Date.now() - itemStartTime.current;
    const updatedLatencies = { ...latencies, [currentItem.id]: latency };
    setLatencies(updatedLatencies);

    if (fcIndex + 1 < fcItems.length) {
      setFcIndex(prev => prev + 1);
    } else {
      handleSubmitAll(updatedLatencies);
    }
  };

  const handleSubmitAll = async (finalLatencies) => {
    setStep('submitting');
    setErrorMsg('');
    const allItems = [...likertItems, ...sjtItems, ...fcItems];
    const submissionPayload = allItems.map(itm => ({
      item_id: itm.id,
      selected_option: responses[itm.id] || (itm.options[0]?.id ?? 'A'),
      latency_ms: finalLatencies[itm.id] || latencies[itm.id] || 3000.0,
      answer_change_count: changeCounts[itm.id] || 0,
      free_text_justification: (freeText[itm.id] || '').trim()
    }));

    try {
      const res = await fetch('/api/v1/assessment/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          assessment_id: assessmentId,
          responses: submissionPayload
        })
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || 'Submission failed.');
      }
      const data = await res.json();

      // Store candidate session record locally so Evaluator retains all session names & results
      const roleFitMap = {};
      let topRole = null;
      let topFitScore = -1;
      Object.entries(data.fit_scores || {}).forEach(([roleTitle, val]) => {
        const score = Number(val.fit_score || 0);
        roleFitMap[roleTitle] = Math.round(score * 10) / 10;
        if (score > topFitScore) {
          topFitScore = score;
          topRole = roleTitle;
        }
      });

      saveCandidateToSession({
        assessment_id: assessmentId,
        candidate_name: fullName.trim(),
        domain_variant: domainVariant,
        age: ageNum,
        gender: demographics.gender,
        region: demographics.region,
        top_role: topRole,
        top_fit_score: Math.round(topFitScore * 10) / 10,
        role_fit_map: roleFitMap,
        created_at: new Date().toISOString()
      });

      onComplete(assessmentId);
    } catch (err) {
      setErrorMsg(err.message || 'Error submitting assessment.');
      setStep('consent');
    }
  };

  if (step === 'consent') {
    return (
      <div style={{ maxWidth: '680px', margin: '2.5rem auto', padding: '0 1rem' }}>
        <div className="panel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid var(--border)', paddingBottom: '1rem', marginBottom: '1.25rem' }}>
            <div>
              <h1 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--ink)' }}>Project Mapan</h1>
              <p style={{ fontSize: '0.9rem', color: 'var(--ink-muted)' }}>Workplace &amp; Role Fit Assessment</p>
            </div>
            <button type="button" className="btn-secondary" onClick={onViewDashboard}>
              Evaluator Portal
            </button>
          </div>

          <p style={{ color: 'var(--ink-muted)', marginBottom: '1.25rem', fontSize: '0.92rem' }}>
            This assessment has three short parts: a work-style inventory, workplace scenario questions with written reasoning,
            and priority trade-off choices. All fields below are mandatory to begin.
          </p>

          <div style={{ marginBottom: '1.15rem' }}>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.35rem' }}>
              Full Name *
            </label>
            <input
              type="text"
              required
              placeholder="Enter your full name"
              value={fullName}
              onChange={e => setFullName(e.target.value)}
              style={{ width: '100%' }}
            />
          </div>

          <div style={{ marginBottom: '1.15rem' }}>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.35rem' }}>
              Assessment Track *
            </label>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
              {[
                { id: 'corporate', title: 'Corporate Roles', desc: 'Engineering, Data Analytics, Project Management' },
                { id: 'military', title: 'Defence & Operations', desc: 'Tactical readiness and field coordination' }
              ].map(dom => (
                <button
                  key={dom.id}
                  type="button"
                  onClick={() => setDomainVariant(dom.id)}
                  style={{
                    textAlign: 'left',
                    padding: '0.75rem',
                    background: domainVariant === dom.id ? '#eef2ff' : 'var(--bg-surface)',
                    border: domainVariant === dom.id ? '2px solid var(--accent)' : '1px solid var(--border-strong)',
                    borderRadius: 'var(--radius)'
                  }}
                >
                  <div style={{ fontWeight: 600, fontSize: '0.9rem', color: 'var(--ink)' }}>{dom.title}</div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--ink-muted)', marginTop: '0.15rem' }}>{dom.desc}</div>
                </button>
              ))}
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.75rem', marginBottom: '1.25rem' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.35rem' }}>Age *</label>
              <input
                type="number"
                required
                min="16"
                max="90"
                placeholder="16 - 90"
                value={demographics.age}
                onChange={e => setDemographics({ ...demographics, age: e.target.value })}
                style={{ width: '100%' }}
              />
            </div>
            <div>
              <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.35rem' }}>Gender *</label>
              <select
                required
                value={demographics.gender}
                onChange={e => setDemographics({ ...demographics, gender: e.target.value })}
                style={{ width: '100%' }}
              >
                <option value="">Select gender</option>
                <option value="Female">Female</option>
                <option value="Male">Male</option>
                <option value="Non-binary">Non-binary</option>
              </select>
            </div>
            <div>
              <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: '0.35rem' }}>Region *</label>
              <select
                required
                value={demographics.region}
                onChange={e => setDemographics({ ...demographics, region: e.target.value })}
                style={{ width: '100%' }}
              >
                <option value="">Select region</option>
                <option value="North">North</option>
                <option value="South">South</option>
                <option value="East">East</option>
                <option value="West">West</option>
                <option value="International">International</option>
              </select>
            </div>
          </div>

          <div style={{ background: 'var(--bg-subtle)', padding: '0.9rem 1rem', borderRadius: 'var(--radius)', border: '1px solid var(--border)', marginBottom: '1.25rem' }}>
            <div style={{ fontSize: '0.84rem', fontWeight: 600, marginBottom: '0.35rem' }}>
              Informed Consent &amp; Data Notice (India DPDP Framework) *
            </div>
            <p style={{ fontSize: '0.82rem', color: 'var(--ink-muted)', marginBottom: '0.65rem' }}>
              Your name, responses, response timing, and demographic entries are recorded strictly for role-fit evaluation
              and aggregate fairness verification.
            </p>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', cursor: 'pointer', fontSize: '0.88rem' }}>
              <input
                type="checkbox"
                checked={consentGiven}
                onChange={e => setConsentGiven(e.target.checked)}
                style={{ width: '16px', height: '16px' }}
              />
              <span>I confirm all entered details are accurate and I consent to participate.</span>
            </label>
          </div>

          {errorMsg && (
            <div style={{ background: 'var(--danger-bg)', border: '1px solid var(--danger-border)', color: 'var(--danger)', padding: '0.7rem', borderRadius: 'var(--radius)', marginBottom: '1rem', fontSize: '0.86rem' }}>
              {errorMsg}
            </div>
          )}

          <button
            type="button"
            className="btn-primary"
            style={{ width: '100%' }}
            disabled={!isIntakeValid}
            onClick={handleStart}
          >
            Begin Assessment
          </button>
        </div>
      </div>
    );
  }

  if (step === 'likert') {
    const allAnswered = likertItems.every(itm => Boolean(responses[itm.id]));
    const answeredCount = likertItems.filter(itm => Boolean(responses[itm.id])).length;

    return (
      <div style={{ maxWidth: '820px', margin: '2rem auto', padding: '0 1rem' }}>
        <div className="panel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border)', paddingBottom: '0.85rem', marginBottom: '1rem' }}>
            <div>
              <span className="tag">Part 1 of 3</span>
              <h2 style={{ fontSize: '1.25rem', marginTop: '0.35rem' }}>Personal Work Style Inventory</h2>
            </div>
            <span style={{ fontSize: '0.85rem', color: 'var(--ink-muted)', fontVariantNumeric: 'tabular-nums' }}>
              {answeredCount} of {likertItems.length} answered
            </span>
          </div>
          <p style={{ color: 'var(--ink-muted)', fontSize: '0.9rem', marginBottom: '1.25rem' }}>
            Candidate: <strong>{fullName}</strong>. Rate how accurately each statement describes your typical approach at work.
          </p>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.85rem', marginBottom: '1.5rem' }}>
            {likertItems.map((itm, idx) => (
              <div key={itm.id} style={{ padding: '0.9rem', borderRadius: 'var(--radius)', border: '1px solid var(--border)', background: 'var(--bg-page)' }}>
                <div style={{ fontSize: '0.93rem', marginBottom: '0.65rem', fontWeight: 500 }}>
                  {idx + 1}. {itm.prompt}
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: '0.45rem' }}>
                  {itm.options.map(opt => {
                    const selected = responses[itm.id] === opt.id;
                    return (
                      <button
                        key={opt.id}
                        type="button"
                        onClick={() => handleSelectOption(itm.id, opt.id, true)}
                        style={{
                          padding: '0.45rem 0.35rem',
                          fontSize: '0.78rem',
                          fontWeight: selected ? 600 : 400,
                          border: selected ? '2px solid var(--accent)' : '1px solid var(--border-strong)',
                          background: selected ? '#eef2ff' : 'var(--bg-surface)',
                          color: selected ? 'var(--accent)' : 'var(--ink)'
                        }}
                      >
                        {opt.text}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button
              type="button"
              className="btn-primary"
              disabled={!allAnswered}
              onClick={handleNextLikert}
            >
              Continue to Part 2: Scenarios
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (step === 'sjt' && sjtItems[sjtIndex]) {
    const currentItem = sjtItems[sjtIndex];
    const justificationText = freeText[currentItem.id] || '';
    const canProceed = Boolean(responses[currentItem.id]) && justificationText.trim().length >= 5;

    return (
      <div style={{ maxWidth: '780px', margin: '2.5rem auto', padding: '0 1rem' }}>
        <div className="panel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border)', paddingBottom: '0.85rem', marginBottom: '1rem' }}>
            <span className="tag">Part 2 of 3: Scenario {sjtIndex + 1} of {sjtItems.length}</span>
            <span style={{ fontSize: '0.84rem', color: 'var(--ink-muted)' }}>
              {fullName}
            </span>
          </div>

          <h3 style={{ fontSize: '1.18rem', fontWeight: 700, marginBottom: '0.6rem' }}>{currentItem.scenario_title}</h3>
          <p style={{ background: 'var(--bg-subtle)', padding: '0.9rem 1rem', borderRadius: 'var(--radius)', borderLeft: '3px solid var(--accent)', marginBottom: '1.15rem', fontSize: '0.94rem' }}>
            {currentItem.scenario_narrative}
          </p>

          <h4 style={{ fontSize: '1.02rem', fontWeight: 600, marginBottom: '0.85rem' }}>{currentItem.prompt}</h4>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem', marginBottom: '1.25rem' }}>
            {currentItem.options.map((opt, idx) => {
              const displayLetter = String.fromCharCode(65 + idx);
              const isSelected = responses[currentItem.id] === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => handleSelectOption(currentItem.id, opt.id)}
                  style={{
                    textAlign: 'left',
                    padding: '0.85rem 1rem',
                    borderRadius: 'var(--radius)',
                    border: isSelected ? '2px solid var(--accent)' : '1px solid var(--border-strong)',
                    background: isSelected ? '#eef2ff' : 'var(--bg-surface)',
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: '0.75rem',
                    fontSize: '0.92rem',
                    color: 'var(--ink)'
                  }}
                >
                  <span style={{
                    minWidth: '24px',
                    height: '24px',
                    borderRadius: '2px',
                    background: isSelected ? 'var(--accent)' : 'var(--bg-subtle)',
                    color: isSelected ? '#ffffff' : 'var(--ink)',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 700,
                    fontSize: '0.82rem'
                  }}>
                    {displayLetter}
                  </span>
                  <span>{opt.text}</span>
                </button>
              );
            })}
          </div>

          <div style={{ marginBottom: '1.25rem' }}>
            <label style={{ fontSize: '0.85rem', fontWeight: 600, display: 'block', marginBottom: '0.35rem' }}>
              Written Justification * <span style={{ fontWeight: 400, color: 'var(--ink-muted)' }}>(Required, minimum 5 characters)</span>
            </label>
            <textarea
              rows={3}
              required
              value={justificationText}
              onChange={e => setFreeText({ ...freeText, [currentItem.id]: e.target.value })}
              placeholder="Briefly explain why you selected this course of action..."
              style={{ width: '100%', resize: 'vertical' }}
            />
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--ink-muted)' }}>
              {!responses[currentItem.id]
                ? 'Select an option to continue.'
                : justificationText.trim().length < 5
                  ? 'Enter your written justification to continue.'
                  : 'Ready to proceed.'}
            </span>
            <button
              type="button"
              className="btn-primary"
              onClick={handleNextSjt}
              disabled={!canProceed}
            >
              {sjtIndex + 1 === sjtItems.length ? 'Continue to Part 3: Trade-offs' : 'Next Scenario'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (step === 'forced_choice' && fcItems[fcIndex]) {
    const currentFc = fcItems[fcIndex];
    return (
      <div style={{ maxWidth: '720px', margin: '2.5rem auto', padding: '0 1rem' }}>
        <div className="panel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border)', paddingBottom: '0.85rem', marginBottom: '1rem' }}>
            <span className="tag">Part 3 of 3: Choice {fcIndex + 1} of {fcItems.length}</span>
            <span style={{ fontSize: '0.84rem', color: 'var(--ink-muted)' }}>{fullName}</span>
          </div>

          <h4 style={{ fontSize: '1.08rem', fontWeight: 600, marginBottom: '1rem' }}>{currentFc.prompt}</h4>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', marginBottom: '1.5rem' }}>
            {currentFc.options.map((opt, idx) => {
              const displayLetter = String.fromCharCode(65 + idx);
              const isSelected = responses[currentFc.id] === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => handleSelectOption(currentFc.id, opt.id)}
                  style={{
                    textAlign: 'left',
                    padding: '1rem',
                    borderRadius: 'var(--radius)',
                    border: isSelected ? '2px solid var(--accent)' : '1px solid var(--border-strong)',
                    background: isSelected ? '#eef2ff' : 'var(--bg-surface)',
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: '0.75rem',
                    fontSize: '0.94rem',
                    color: 'var(--ink)'
                  }}
                >
                  <span style={{
                    minWidth: '24px',
                    height: '24px',
                    borderRadius: '2px',
                    background: isSelected ? 'var(--accent)' : 'var(--bg-subtle)',
                    color: isSelected ? '#ffffff' : 'var(--ink)',
                    display: 'inline-flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 700,
                    fontSize: '0.82rem'
                  }}>
                    {displayLetter}
                  </span>
                  <span>{opt.text}</span>
                </button>
              );
            })}
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button
              type="button"
              className="btn-primary"
              onClick={handleNextFc}
              disabled={!responses[currentFc.id]}
            >
              {fcIndex + 1 === fcItems.length ? 'Submit Assessment' : 'Next Pair'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: '540px', margin: '5rem auto', padding: '0 1rem' }}>
      <div className="panel" style={{ textAlign: 'center' }}>
        <h3 style={{ marginBottom: '0.5rem' }}>Saving Assessment</h3>
        <p style={{ color: 'var(--ink-muted)', fontSize: '0.92rem' }}>
          Recording your responses and generating your occupational fit summary.
        </p>
      </div>
    </div>
  );
}
