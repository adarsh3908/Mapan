from sqlalchemy.orm import Session
from backend.app.models.entities import Scenario, Item

CORPORATE_SCENARIOS = [
    {
        "title": "Software Release Crisis",
        "domain": "corporate",
        "narrative": (
            "A critical production bug is detected 1 hour prior to a scheduled client product release. "
            "The bug causes intermittent data display errors for 5% of users under heavy load."
        ),
        "items": [
            {
                "item_type": "sjt",
                "target_trait": "Conscientiousness",
                "role_focus": None,
                "prompt": "What is your immediate priority step?",
                "options": [
                    {"id": "A", "text": "Halt release, isolate root cause with regression checks, and notify stakeholders.", "score": 0.95},
                    {"id": "B", "text": "Deploy a quick hotfix without full regression testing to meet the deadline.", "score": 0.50},
                    {"id": "C", "text": "Proceed with release and patch the bug silently in the background.", "score": 0.25},
                    {"id": "D", "text": "Pass responsibility to the QA lead since testing signed off earlier.", "score": 0.10}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Emotional Stability",
                "role_focus": None,
                "prompt": "How do you communicate the delay to frustrated cross-functional stakeholders?",
                "options": [
                    {"id": "A", "text": "Deliver a calm, structured briefing with impact scope, root cause, and ETA.", "score": 0.95},
                    {"id": "B", "text": "Wait until leadership asks directly before sharing any bad news.", "score": 0.25},
                    {"id": "C", "text": "Downplay the bug's severity so the client stays calm for now.", "score": 0.40},
                    {"id": "D", "text": "Point out that QA discovered the defect too late in the cycle.", "score": 0.15}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Agreeableness",
                "role_focus": None,
                "prompt": "How do you coordinate with engineers working overtime on the emergency patch?",
                "options": [
                    {"id": "A", "text": "Check workload distribution, pair on blockers, and acknowledge team effort.", "score": 0.95},
                    {"id": "B", "text": "Work silently on your own module without checking in on peers.", "score": 0.50},
                    {"id": "C", "text": "Issue strict directives demanding immediate completion without discussion.", "score": 0.35},
                    {"id": "D", "text": "Log off once your assigned subtask passes local checks.", "score": 0.10}
                ]
            }
        ]
    },
    {
        "title": "Cross-Department Analytics Alignment",
        "domain": "corporate",
        "narrative": (
            "You are leading a quarterly analytics review where Marketing and Finance disagree on customer "
            "churn definitions, stalling executive decision-making."
        ),
        "items": [
            {
                "item_type": "sjt",
                "target_trait": "Extraversion",
                "role_focus": None,
                "prompt": "How do you facilitate alignment during the stalled joint meeting?",
                "options": [
                    {"id": "A", "text": "Take the floor, summarize both viewpoints, and drive an interactive reconciliation.", "score": 0.92},
                    {"id": "B", "text": "Ask a few clarifying questions and suggest a smaller follow-up thread.", "score": 0.65},
                    {"id": "C", "text": "Stay quiet during the debate and email your notes afterward.", "score": 0.30},
                    {"id": "D", "text": "Mute your mic and let the two department heads argue it out.", "score": 0.12}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Openness",
                "role_focus": None,
                "prompt": "Marketing proposes an experimental cohort metric outside standard Finance templates. How do you respond?",
                "options": [
                    {"id": "A", "text": "Prototype both metrics side-by-side to test whether the new signal improves insight.", "score": 0.95},
                    {"id": "B", "text": "Hear out the idea conceptually while keeping the main deck strictly standard.", "score": 0.65},
                    {"id": "C", "text": "Reject any non-standard definition because legacy reports must remain unchanged.", "score": 0.25},
                    {"id": "D", "text": "Dismiss the proposal as unnecessary complexity without reviewing the math.", "score": 0.10}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Conscientiousness",
                "role_focus": None,
                "prompt": "After the meeting, how do you lock down the agreed churn specification?",
                "options": [
                    {"id": "A", "text": "Publish a versioned data dictionary with SQL logic, edge cases, and sign-offs.", "score": 0.95},
                    {"id": "B", "text": "Send a brief bullet summary of the main formula in chat.", "score": 0.60},
                    {"id": "C", "text": "Rely on meeting participants to remember what was verbally agreed.", "score": 0.20},
                    {"id": "D", "text": "Move on to the next sprint without documenting the definition.", "score": 0.10}
                ]
            }
        ]
    },
    {
        "title": "Client Scope Escalation & Team Conflict",
        "domain": "corporate",
        "narrative": (
            "Two senior team members clash sharply over architectural ownership while a key client requests "
            "an unplanned feature 48 hours before a milestone demo."
        ),
        "items": [
            {
                "item_type": "sjt",
                "target_trait": "Emotional Stability",
                "role_focus": None,
                "prompt": "The client expresses sharp dissatisfaction on a live call. How do you handle the moment?",
                "options": [
                    {"id": "A", "text": "Acknowledge concerns calmly, separate urgent needs from scope creep, and propose options.", "score": 0.95},
                    {"id": "B", "text": "Promise immediate delivery of everything requested just to end the tense call.", "score": 0.45},
                    {"id": "C", "text": "Push back defensively and remind the client of contract clauses.", "score": 0.30},
                    {"id": "D", "text": "Become visibly flustered and hand the call off mid-sentence.", "score": 0.10}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Agreeableness",
                "role_focus": None,
                "prompt": "How do you resolve the ownership dispute between the two senior engineers?",
                "options": [
                    {"id": "A", "text": "Hold a mediated 1:1/joint session focused on shared goals and fair interface boundaries.", "score": 0.95},
                    {"id": "B", "text": "Assign the module by seniority without hearing both technical arguments.", "score": 0.45},
                    {"id": "C", "text": "Tell them to sort it out privately or escalate to HR.", "score": 0.25},
                    {"id": "D", "text": "Side openly with your closer colleague to close the debate quickly.", "score": 0.10}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Extraversion",
                "role_focus": None,
                "prompt": "At the milestone demo, multiple unfamiliar client executives join unexpectedly. What is your approach?",
                "options": [
                    {"id": "A", "text": "Warmly welcome the executives, adapt the narrative on the fly, and invite dialogue.", "score": 0.92},
                    {"id": "B", "text": "Stick closely to your prepared slides and take questions at the end.", "score": 0.60},
                    {"id": "C", "text": "Ask a teammate to present instead so you can manage chat questions.", "score": 0.35},
                    {"id": "D", "text": "Rush through slides to minimize interaction time.", "score": 0.15}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Openness",
                "role_focus": None,
                "prompt": "To accommodate the client's unplanned request cleanly, a junior engineer suggests a novel plugin pattern.",
                "options": [
                    {"id": "A", "text": "Evaluate the novel pattern with a quick spike and adopt it if risk-bounded.", "score": 0.92},
                    {"id": "B", "text": "Log it for next quarter's R&D backlog and use a familiar workaround now.", "score": 0.60},
                    {"id": "C", "text": "Reject unfamiliar patterns outright to stay inside existing habits.", "score": 0.25},
                    {"id": "D", "text": "Ignore the suggestion during code review.", "score": 0.10}
                ]
            }
        ]
    },
    # Role-differentiating corporate scenarios to distinguish Software Engineer, Data Analyst, and Project Manager
    {
        "title": "System Latency Spike & Dashboard Anomaly",
        "domain": "corporate",
        "narrative": (
            "Overnight, checkout conversion dropped 14% on the executive dashboard while backend API logs show "
            "intermittent p99 latency spikes and three product teams are waiting on your morning guidance."
        ),
        "items": [
            {
                "item_type": "sjt",
                "target_trait": "Openness",
                "role_focus": "role_differentiator",
                "prompt": "Which diagnostic lens do you naturally step into first?",
                "options": [
                    {"id": "A", "text": "Profile service traces, inspect thread-pool locks and query plans, and isolate the failing code path.", "score": 0.90, "role_affinity": "Software Engineer"},
                    {"id": "B", "text": "Segment funnel telemetry by device, cohort, and timestamp to test whether it is a tracking schema bug or real behavior shift.", "score": 0.90, "role_affinity": "Data Analyst"},
                    {"id": "C", "text": "Convene engineering, analytics, and support leads for a 15-minute triage to assign owners and protect customer commitments.", "score": 0.90, "role_affinity": "Project Manager"},
                    {"id": "D", "text": "Wait until the afternoon sync to see if the anomaly clears on its own.", "score": 0.15, "role_affinity": "None"}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Conscientiousness",
                "role_focus": "role_differentiator",
                "prompt": "Midday, an executive asks for a permanent safeguard so this class of incident never repeats. What do you champion?",
                "options": [
                    {"id": "A", "text": "Automated load tests, circuit breakers, and canary rollback gates in the CI/CD pipeline.", "score": 0.92, "role_affinity": "Software Engineer"},
                    {"id": "B", "text": "Automated data-quality assertions, anomaly-detection alerts, and schema contract checks on event tables.", "score": 0.92, "role_affinity": "Data Analyst"},
                    {"id": "C", "text": "A cross-team incident playbook with clear escalation SLAs, dependency sign-offs, and postmortem tracking.", "score": 0.92, "role_affinity": "Project Manager"},
                    {"id": "D", "text": "Ask someone else to jot down a brief reminder note in Slack.", "score": 0.15, "role_affinity": "None"}
                ]
            }
        ]
    },
    {
        "title": "New Feature Launch & Resource Trade-off",
        "domain": "corporate",
        "narrative": (
            "Leadership wants to launch a personalization engine in 6 weeks. Data pipelines are noisy, "
            "core microservices need refactoring, and two squads have conflicting sprint priorities."
        ),
        "items": [
            {
                "item_type": "sjt",
                "target_trait": "Conscientiousness",
                "role_focus": "role_differentiator",
                "prompt": "Which part of the 6-week plan do you take personal ownership of?",
                "options": [
                    {"id": "A", "text": "Designing clean service interfaces, caching strategy, and low-latency API contracts.", "score": 0.90, "role_affinity": "Software Engineer"},
                    {"id": "B", "text": "Validating historical training signals, defining A/B evaluation metrics, and auditing sample bias.", "score": 0.90, "role_affinity": "Data Analyst"},
                    {"id": "C", "text": "Sequencing cross-squad milestones, negotiating scope cuts, and resolving critical-path blockers.", "score": 0.90, "role_affinity": "Project Manager"},
                    {"id": "D", "text": "Letting each squad build independently and integrating during launch week.", "score": 0.20, "role_affinity": "None"}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Extraversion",
                "role_focus": "role_differentiator",
                "prompt": "In the weekly steering review, how do you present progress and risk?",
                "options": [
                    {"id": "A", "text": "Walk through architecture diagrams, benchmark throughput numbers, and technical debt trade-offs.", "score": 0.88, "role_affinity": "Software Engineer"},
                    {"id": "B", "text": "Present confidence intervals, cohort lift distributions, and statistical power limitations.", "score": 0.88, "role_affinity": "Data Analyst"},
                    {"id": "C", "text": "Lead stakeholder alignment on schedule health, risk mitigations, and team bandwidth decisions.", "score": 0.92, "role_affinity": "Project Manager"},
                    {"id": "D", "text": "Keep your update to one sentence saying everything is on track.", "score": 0.20, "role_affinity": "None"}
                ]
            }
        ]
    }
]

MILITARY_SCENARIOS = [
    {
        "title": "Forward Logistics Convoy Disruption",
        "domain": "military",
        "narrative": (
            "During a time-critical resupply movement, satellite telemetry drops and the primary bridge "
            "along Route Alpha is reported structurally compromised."
        ),
        "items": [
            {
                "item_type": "sjt",
                "target_trait": "Conscientiousness",
                "role_focus": None,
                "prompt": "What is your first procedural action upon receiving the bridge alert?",
                "options": [
                    {"id": "A", "text": "Verify route intelligence, log vehicle manifests, and execute contingency checklist.", "score": 0.95},
                    {"id": "B", "text": "Reroute immediately using memory without verifying secondary bridge load limits.", "score": 0.45},
                    {"id": "C", "text": "Continue toward Route Alpha hoping the report is outdated.", "score": 0.20},
                    {"id": "D", "text": "Await external orders while vehicles remain unbriefed.", "score": 0.15}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Emotional Stability",
                "role_focus": None,
                "prompt": "Radio static increases and junior personnel show visible stress. How do you respond?",
                "options": [
                    {"id": "A", "text": "Maintain steady cadence on comms, issue concise roles, and project calm composure.", "score": 0.95},
                    {"id": "B", "text": "Focus solely on the map and leave crew morale unaddressed.", "score": 0.45},
                    {"id": "C", "text": "Show urgency through raised voice to speed up crew reactions.", "score": 0.30},
                    {"id": "D", "text": "Hesitate visibly while second-guessing earlier decisions.", "score": 0.10}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Agreeableness",
                "role_focus": None,
                "prompt": "Two squad leads disagree on fuel rationing at the staging point.",
                "options": [
                    {"id": "A", "text": "Listen briefly to both assessments, unify around unit readiness, and keep cohesion.", "score": 0.92},
                    {"id": "B", "text": "Overrule both sharply without explaining the operational rationale.", "score": 0.40},
                    {"id": "C", "text": "Let the leads argue until one concedes.", "score": 0.20},
                    {"id": "D", "text": "Reprimand both publicly in front of the convoy.", "score": 0.10}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Extraversion",
                "role_focus": None,
                "prompt": "You arrive at an unfamiliar forward staging base needing rapid local coordination.",
                "options": [
                    {"id": "A", "text": "Proactively brief the base duty officer, rally support crews, and align timelines.", "score": 0.92},
                    {"id": "B", "text": "Send a written message through a runner and wait at your vehicle.", "score": 0.50},
                    {"id": "C", "text": "Handle only minimal verbal check-ins and keep your crew isolated.", "score": 0.30},
                    {"id": "D", "text": "Avoid initiating contact until approached.", "score": 0.12}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Openness",
                "role_focus": None,
                "prompt": "A specialist proposes using an improvised drone relay to restore local mesh telemetry.",
                "options": [
                    {"id": "A", "text": "Assess signal-security risk rapidly and trial the improvised relay.", "score": 0.92},
                    {"id": "B", "text": "Note the concept for post-mission review and stick to manual runners.", "score": 0.55},
                    {"id": "C", "text": "Reject any non-standard improvisation even when standard comms are down.", "score": 0.25},
                    {"id": "D", "text": "Dismiss the specialist's input without evaluation.", "score": 0.10}
                ]
            }
        ]
    },
    {
        "title": "Joint Command Readiness Audit",
        "domain": "military",
        "narrative": (
            "An unannounced readiness inspection uncovers incomplete calibration logs in an allied detachment "
            "hours before a joint field exercise."
        ),
        "items": [
            {
                "item_type": "sjt",
                "target_trait": "Conscientiousness",
                "role_focus": None,
                "prompt": "How do you address the incomplete calibration logs?",
                "options": [
                    {"id": "A", "text": "Audit every safety-critical instrument systematically and document remediation.", "score": 0.95},
                    {"id": "B", "text": "Spot-check two items and sign off the remaining logs.", "score": 0.35},
                    {"id": "C", "text": "Backfill estimated readings so inspection paperwork looks complete.", "score": 0.10},
                    {"id": "D", "text": "Defer calibration until after the exercise concludes.", "score": 0.20}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Emotional Stability",
                "role_focus": None,
                "prompt": "The inspecting officer challenges your detachment's preparedness sharply. How do you react?",
                "options": [
                    {"id": "A", "text": "Respond factually, own the gap calmly, and present the corrective timeline.", "score": 0.95},
                    {"id": "B", "text": "Argue defensively about tight preparation schedules.", "score": 0.30},
                    {"id": "C", "text": "Freeze up and deflect questions to subordinates.", "score": 0.15},
                    {"id": "D", "text": "Minimize the discrepancy hoping it goes unnoticed.", "score": 0.25}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Agreeableness",
                "role_focus": None,
                "prompt": "An allied officer asks for spare technicians despite their own unit's oversight.",
                "options": [
                    {"id": "A", "text": "Share spare capacity once core unit readiness is secured to ensure joint success.", "score": 0.92},
                    {"id": "B", "text": "Decline politely without exploring shared scheduling.", "score": 0.50},
                    {"id": "C", "text": "Refuse abruptly and cite their unit's lack of discipline.", "score": 0.20},
                    {"id": "D", "text": "Complain about them in the command channel.", "score": 0.10}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Extraversion",
                "role_focus": None,
                "prompt": "How do you run the pre-exercise joint briefing across three detachments?",
                "options": [
                    {"id": "A", "text": "Lead an energetic, clear briefing that engages all detachment leads actively.", "score": 0.92},
                    {"id": "B", "text": "Read the directive verbatim and close immediately for questions.", "score": 0.55},
                    {"id": "C", "text": "Distribute printed briefs and skip a live group huddle.", "score": 0.25},
                    {"id": "D", "text": "Delegate the briefing entirely to avoid speaking to the group.", "score": 0.15}
                ]
            },
            {
                "item_type": "sjt",
                "target_trait": "Openness",
                "role_focus": None,
                "prompt": "An allied unit uses an unfamiliar digital fault-triage workflow that runs twice as fast.",
                "options": [
                    {"id": "A", "text": "Observe their workflow closely and pilot it alongside standard checks.", "score": 0.92},
                    {"id": "B", "text": "Acknowledge it works for them while keeping your unit unchanged.", "score": 0.55},
                    {"id": "C", "text": "Insist they switch to your traditional paper checklist.", "score": 0.25},
                    {"id": "D", "text": "Dismiss new workflows as unreliable without inspecting results.", "score": 0.10}
                ]
            }
        ]
    }
]

# 10 BFI-10-style self-report Likert items arranged in non-alternating polarity order:
# 1 positive -> 3 consecutive negatives -> 2 positives -> 2 consecutive negatives -> 2 positives
SELF_REPORT_ITEMS = [
    {"trait": "Extraversion", "prompt": "I feel energized when leading discussions or engaging actively with new groups.", "reverse": False},
    {"trait": "Agreeableness", "prompt": "I tend to challenge others quickly and point out flaws before building rapport.", "reverse": True},
    {"trait": "Conscientiousness", "prompt": "I sometimes leave minor details undocumented when moving quickly between tasks.", "reverse": True},
    {"trait": "Emotional Stability", "prompt": "Unexpected setbacks or sharp criticism tend to unsettle me for a while.", "reverse": True},
    {"trait": "Openness", "prompt": "I enjoy experimenting with unfamiliar methods and rethinking established workflows.", "reverse": False},
    {"trait": "Conscientiousness", "prompt": "I organize my work methodically and verify deliverables thoroughly before handoff.", "reverse": False},
    {"trait": "Extraversion", "prompt": "I prefer quiet solo work over frequent group meetings and public presentations.", "reverse": True},
    {"trait": "Openness", "prompt": "I prefer proven routine procedures over untested creative approaches.", "reverse": True},
    {"trait": "Agreeableness", "prompt": "I stay cooperative under disagreement and work to keep team relationships constructive.", "reverse": False},
    {"trait": "Emotional Stability", "prompt": "I remain composed and focused even when deadlines tighten unexpectedly.", "reverse": False},
]

# 8 Forced-Choice Pairs (5 trait pairs + 3 role-orientation pairs contrasting SE vs DA vs PM)
FORCED_CHOICE_ITEMS = [
    {
        "role_focus": None,
        "prompt": "When starting a complex project, which statement describes your stronger habit?",
        "options": [
            {"id": "A", "text": "Building a structured checklist and verifying milestones early.", "trait": "Conscientiousness", "score": 0.9},
            {"id": "B", "text": "Brainstorming unconventional angles and reframing the problem.", "trait": "Openness", "score": 0.9}
        ]
    },
    {
        "role_focus": None,
        "prompt": "During high-stakes team disagreement, which response comes more naturally to you?",
        "options": [
            {"id": "A", "text": "Staying composed and anchoring the conversation on objective facts.", "trait": "Emotional Stability", "score": 0.9},
            {"id": "B", "text": "Checking that every teammate feels heard and preserving group harmony.", "trait": "Agreeableness", "score": 0.9}
        ]
    },
    {
        "role_focus": None,
        "prompt": "In an unfamiliar cross-functional room, which behavior reflects you better?",
        "options": [
            {"id": "A", "text": "Initiating introductions and energizing the group discussion.", "trait": "Extraversion", "score": 0.9},
            {"id": "B", "text": "Listening carefully to map constraints before proposing a plan.", "trait": "Conscientiousness", "score": 0.9}
        ]
    },
    {
        "role_focus": None,
        "prompt": "When an established workflow suddenly breaks, what do you lean toward first?",
        "options": [
            {"id": "A", "text": "Experimenting with an untested workaround to restore momentum.", "trait": "Openness", "score": 0.9},
            {"id": "B", "text": "Keeping calm under pressure while isolating the exact failure step.", "trait": "Emotional Stability", "score": 0.9}
        ]
    },
    {
        "role_focus": None,
        "prompt": "When mentoring a struggling peer before a deadline, what takes precedence?",
        "options": [
            {"id": "A", "text": "Offering patient, empathetic support so they regain confidence.", "trait": "Agreeableness", "score": 0.9},
            {"id": "B", "text": "Leading an active huddle to rally momentum and unblock delivery.", "trait": "Extraversion", "score": 0.9}
        ]
    },
    # 3 Role-differentiating pairs
    {
        "role_focus": "role_differentiator",
        "prompt": "Which weekly work block gives you the greatest professional satisfaction?",
        "options": [
            {"id": "A", "text": "Writing resilient production code, debugging edge cases, and refining system architecture.", "trait": "Openness", "score": 0.9, "role_affinity": "Software Engineer"},
            {"id": "B", "text": "Auditing datasets, running statistical tests, and uncovering hidden behavioral patterns.", "trait": "Conscientiousness", "score": 0.9, "role_affinity": "Data Analyst"}
        ]
    },
    {
        "role_focus": "role_differentiator",
        "prompt": "In a cross-functional initiative, which responsibility would you rather own?",
        "options": [
            {"id": "A", "text": "Aligning stakeholders, balancing scope vs. timeline, and unblocking delivery teams.", "trait": "Extraversion", "score": 0.9, "role_affinity": "Project Manager"},
            {"id": "B", "text": "Building the core technical service, API contracts, and automated test suite.", "trait": "Openness", "score": 0.9, "role_affinity": "Software Engineer"}
        ]
    },
    {
        "role_focus": "role_differentiator",
        "prompt": "When leadership asks whether a new product bet is working, how do you prefer to contribute?",
        "options": [
            {"id": "A", "text": "Build an experiment readout with cohort metrics, bias checks, and confidence intervals.", "trait": "Conscientiousness", "score": 0.9, "role_affinity": "Data Analyst"},
            {"id": "B", "text": "Facilitate the executive decision meeting and translate trade-offs into next-sprint commitments.", "trait": "Agreeableness", "score": 0.9, "role_affinity": "Project Manager"}
        ]
    }
]


def ensure_sample_items_seeded(db: Session) -> int:
    """
    Idempotently seeds or upgrades the SJT bank (14 corporate + 10 military),
    10 non-alternating BFI-10 self-report Likert items, and 8 forced-choice pairs.
    """
    created = 0
    existing_titles = {s.title for s in db.query(Scenario).all()}

    for scen_data in CORPORATE_SCENARIOS + MILITARY_SCENARIOS:
        if scen_data["title"] in existing_titles:
            scen = db.query(Scenario).filter(Scenario.title == scen_data["title"]).first()
            existing_prompts = {i.prompt for i in db.query(Item).filter(Item.scenario_id == scen.id).all()}
            existing_traits = {i.target_trait for i in db.query(Item).filter(Item.scenario_id == scen.id).all()}
        else:
            scen = Scenario(
                title=scen_data["title"],
                narrative=scen_data["narrative"],
                domain=scen_data["domain"]
            )
            db.add(scen)
            db.flush()
            existing_prompts = set()
            existing_traits = set()

        for itm in scen_data["items"]:
            # For role-differentiator items, match by prompt; for core items, avoid duplicating trait per scenario
            is_diff = itm.get("role_focus") == "role_differentiator"
            already_present = (itm["prompt"] in existing_prompts) if is_diff else (itm["target_trait"] in existing_traits)
            if not already_present:
                db.add(Item(
                    scenario_id=scen.id,
                    item_type=itm["item_type"],
                    prompt=itm["prompt"],
                    target_trait=itm["target_trait"],
                    role_focus=itm.get("role_focus"),
                    options_json=itm["options"]
                ))
                created += 1

    # Sync Likert items to exact non-alternating sequence if unchanged/unreferenced or missing
    likert_options_fwd = [
        {"id": "1", "text": "Strongly Disagree", "score": 0.0},
        {"id": "2", "text": "Disagree", "score": 0.25},
        {"id": "3", "text": "Neutral", "score": 0.50},
        {"id": "4", "text": "Agree", "score": 0.75},
        {"id": "5", "text": "Strongly Agree", "score": 1.0},
    ]
    likert_options_rev = [
        {"id": "1", "text": "Strongly Disagree", "score": 1.0},
        {"id": "2", "text": "Disagree", "score": 0.75},
        {"id": "3", "text": "Neutral", "score": 0.50},
        {"id": "4", "text": "Agree", "score": 0.25},
        {"id": "5", "text": "Strongly Agree", "score": 0.0},
    ]

    existing_likert = db.query(Item).filter(Item.item_type == "likert").all()
    if len(existing_likert) == 0:
        for sr in SELF_REPORT_ITEMS:
            db.add(Item(
                scenario_id=None,
                item_type="likert",
                prompt=sr["prompt"],
                target_trait=sr["trait"],
                role_focus="reverse" if sr["reverse"] else "positive",
                options_json=likert_options_rev if sr["reverse"] else likert_options_fwd
            ))
            created += 1
    elif len(existing_likert) == len(SELF_REPORT_ITEMS):
        # Update order/prompts in place so existing DB gets the non-alternating polarity order
        for db_item, sr in zip(existing_likert, SELF_REPORT_ITEMS):
            db_item.prompt = sr["prompt"]
            db_item.target_trait = sr["trait"]
            db_item.role_focus = "reverse" if sr["reverse"] else "positive"
            db_item.options_json = likert_options_rev if sr["reverse"] else likert_options_fwd

    existing_fc_prompts = {i.prompt for i in db.query(Item).filter(Item.item_type == "forced_choice").all()}
    for fc in FORCED_CHOICE_ITEMS:
        if fc["prompt"] not in existing_fc_prompts:
            db.add(Item(
                scenario_id=None,
                item_type="forced_choice",
                prompt=fc["prompt"],
                target_trait=f"{fc['options'][0]['trait']}/{fc['options'][1]['trait']}",
                role_focus=fc.get("role_focus"),
                options_json=fc["options"]
            ))
            created += 1

    db.commit()
    return created
