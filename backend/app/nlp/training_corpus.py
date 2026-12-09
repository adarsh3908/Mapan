"""
Curated personality-justification training corpus for the NLP trait regressor.
Each entry maps a free-text behavioral justification to Big Five trait offsets
in [-0.12, +0.12] relative to a neutral baseline (0.0).
"""

TRAINING_SAMPLES = [
    # High Conscientiousness
    ("I verified regression test logs, documented the root cause, and followed the release checklist carefully.",
     {"Openness": 0.02, "Conscientiousness": 0.11, "Extraversion": 0.0, "Agreeableness": 0.02, "Emotional Stability": 0.05}),
    ("Before acting, I audited every safety log systematically and established a milestone tracker.",
     {"Openness": 0.01, "Conscientiousness": 0.12, "Extraversion": 0.0, "Agreeableness": 0.01, "Emotional Stability": 0.04}),
    ("I published a versioned specification with edge cases, validation rules, and formal sign-off.",
     {"Openness": 0.02, "Conscientiousness": 0.11, "Extraversion": 0.01, "Agreeableness": 0.02, "Emotional Stability": 0.03}),
    ("I ensured thorough verification and disciplined execution before signing off on the deployment.",
     {"Openness": 0.0, "Conscientiousness": 0.10, "Extraversion": 0.0, "Agreeableness": 0.01, "Emotional Stability": 0.04}),
    ("I double-checked manifests, contingency plans, and compliance documentation prior to moving.",
     {"Openness": 0.0, "Conscientiousness": 0.11, "Extraversion": 0.0, "Agreeableness": 0.01, "Emotional Stability": 0.03}),
    # Low Conscientiousness
    ("I skipped full testing and rushed a silent patch hoping nobody would notice the edge case.",
     {"Openness": -0.02, "Conscientiousness": -0.11, "Extraversion": 0.0, "Agreeableness": -0.03, "Emotional Stability": -0.04}),
    ("I left the paperwork unfinished and moved on without documenting what was decided.",
     {"Openness": -0.01, "Conscientiousness": -0.11, "Extraversion": -0.01, "Agreeableness": -0.02, "Emotional Stability": -0.02}),
    ("I spot-checked a single item and backfilled estimated values to save time.",
     {"Openness": -0.02, "Conscientiousness": -0.12, "Extraversion": 0.0, "Agreeableness": -0.04, "Emotional Stability": -0.03}),

    # High Emotional Stability
    ("I remained calm under pressure, took time to evaluate the situation, and communicated a steady plan.",
     {"Openness": 0.01, "Conscientiousness": 0.05, "Extraversion": 0.02, "Agreeableness": 0.03, "Emotional Stability": 0.12}),
    ("Even when stakeholders escalated sharply, I stayed composed and anchored the discussion on objective facts.",
     {"Openness": 0.01, "Conscientiousness": 0.04, "Extraversion": 0.02, "Agreeableness": 0.03, "Emotional Stability": 0.11}),
    ("I projected steady composure over comms and broke the emergency into calm, manageable steps.",
     {"Openness": 0.0, "Conscientiousness": 0.05, "Extraversion": 0.03, "Agreeableness": 0.02, "Emotional Stability": 0.11}),
    ("I owned the discrepancy calmly without getting defensive and presented a realistic recovery timeline.",
     {"Openness": 0.01, "Conscientiousness": 0.05, "Extraversion": 0.01, "Agreeableness": 0.04, "Emotional Stability": 0.10}),
    # Low Emotional Stability
    ("I panicked as pressure mounted, got visibly flustered, and deflected blame onto the QA team.",
     {"Openness": -0.02, "Conscientiousness": -0.05, "Extraversion": -0.02, "Agreeableness": -0.07, "Emotional Stability": -0.12}),
    ("I argued defensively when challenged and raised my voice to force compliance.",
     {"Openness": -0.03, "Conscientiousness": -0.03, "Extraversion": 0.01, "Agreeableness": -0.08, "Emotional Stability": -0.11}),
    ("I froze during the crisis and hesitated over every choice because of stress.",
     {"Openness": -0.02, "Conscientiousness": -0.04, "Extraversion": -0.05, "Agreeableness": 0.0, "Emotional Stability": -0.11}),

    # High Agreeableness
    ("I mediated the conflict fairly, listened to both perspectives, and supported overloaded teammates.",
     {"Openness": 0.02, "Conscientiousness": 0.03, "Extraversion": 0.03, "Agreeableness": 0.12, "Emotional Stability": 0.04}),
    ("I checked on team morale, paired with peers on blockers, and shared spare capacity to help others succeed.",
     {"Openness": 0.01, "Conscientiousness": 0.04, "Extraversion": 0.04, "Agreeableness": 0.11, "Emotional Stability": 0.03}),
    ("I offered empathetic mentoring and made sure every colleague felt heard before finalizing.",
     {"Openness": 0.02, "Conscientiousness": 0.02, "Extraversion": 0.03, "Agreeableness": 0.11, "Emotional Stability": 0.04}),
    # Low Agreeableness
    ("I issued rigid orders without discussion, blamed others publicly, and left as soon as my part ended.",
     {"Openness": -0.02, "Conscientiousness": -0.02, "Extraversion": 0.0, "Agreeableness": -0.12, "Emotional Stability": -0.05}),
    ("I refused to cooperate with the allied team and complained about their incompetence.",
     {"Openness": -0.03, "Conscientiousness": -0.02, "Extraversion": -0.01, "Agreeableness": -0.11, "Emotional Stability": -0.05}),

    # High Extraversion
    ("I took the floor, energized the room, warmly welcomed executives, and drove active cross-team dialogue.",
     {"Openness": 0.03, "Conscientiousness": 0.02, "Extraversion": 0.12, "Agreeableness": 0.05, "Emotional Stability": 0.04}),
    ("I proactively coordinated with the base officer, rallied the crew, and led an interactive joint briefing.",
     {"Openness": 0.02, "Conscientiousness": 0.04, "Extraversion": 0.11, "Agreeableness": 0.04, "Emotional Stability": 0.04}),
    ("I initiated introductions, facilitated lively alignment, and kept momentum high across teams.",
     {"Openness": 0.03, "Conscientiousness": 0.02, "Extraversion": 0.11, "Agreeableness": 0.05, "Emotional Stability": 0.03}),
    # Low Extraversion
    ("I muted myself during the debate, avoided speaking to the group, and kept completely isolated.",
     {"Openness": -0.01, "Conscientiousness": 0.0, "Extraversion": -0.11, "Agreeableness": -0.03, "Emotional Stability": -0.03}),
    ("I delegated the presentation to avoid interacting with unfamiliar stakeholders.",
     {"Openness": -0.01, "Conscientiousness": -0.01, "Extraversion": -0.10, "Agreeableness": -0.01, "Emotional Stability": -0.03}),

    # High Openness
    ("I prototyped the novel metric side-by-side and tested an innovative architectural plugin with bounded risk.",
     {"Openness": 0.12, "Conscientiousness": 0.03, "Extraversion": 0.02, "Agreeableness": 0.02, "Emotional Stability": 0.02}),
    ("I brainstormed creative alternatives, evaluated the improvised drone relay, and learned from unfamiliar workflows.",
     {"Openness": 0.11, "Conscientiousness": 0.02, "Extraversion": 0.02, "Agreeableness": 0.02, "Emotional Stability": 0.02}),
    ("I explored unconventional solutions and adapted rapidly when standard templates fell short.",
     {"Openness": 0.11, "Conscientiousness": 0.01, "Extraversion": 0.02, "Agreeableness": 0.01, "Emotional Stability": 0.03}),
    # Low Openness
    ("I rejected any unfamiliar pattern outright because legacy templates must never be changed.",
     {"Openness": -0.11, "Conscientiousness": 0.01, "Extraversion": -0.02, "Agreeableness": -0.03, "Emotional Stability": -0.01}),
    ("I dismissed the new workflow without inspecting it and insisted on sticking to rigid old habits.",
     {"Openness": -0.11, "Conscientiousness": -0.01, "Extraversion": -0.02, "Agreeableness": -0.04, "Emotional Stability": -0.02}),

    # Balanced / Neutral justifications
    ("Analyzed the problem before acting and balanced timeline constraints with team capacity.",
     {"Openness": 0.02, "Conscientiousness": 0.05, "Extraversion": 0.01, "Agreeableness": 0.02, "Emotional Stability": 0.04}),
    ("Reviewed available options carefully and picked the most practical compromise.",
     {"Openness": 0.01, "Conscientiousness": 0.03, "Extraversion": 0.0, "Agreeableness": 0.02, "Emotional Stability": 0.02}),
    ("Followed standard operating procedure for the scenario.",
     {"Openness": -0.01, "Conscientiousness": 0.04, "Extraversion": 0.0, "Agreeableness": 0.0, "Emotional Stability": 0.02}),
]
