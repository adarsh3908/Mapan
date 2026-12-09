import datetime
import json
import random
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response as FastAPIResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from backend.app.db.session import get_db
from backend.app.models.entities import (
    Candidate, Assessment, Scenario, Item, Response, ResponseTime,
    TraitScore, Role, FitScore, FairnessAudit, AuditLog
)
from backend.app.fusion.ablation_runner import AblationEngine
from backend.app.fit_engine.matcher import FitEngine
from backend.app.fit_engine.onet_seeder import seed_onet_roles
from backend.app.fit_engine.item_seeder import ensure_sample_items_seeded
from backend.app.fit_engine.cohort_seeder import seed_reference_cohort
from backend.app.anti_gaming.harness import AntiGamingHarness
from backend.app.fairness.audit import FairnessAuditGate
from backend.app.explainability.tracer import ExplainabilityTracer
from backend.app.explainability.exporter import generate_pdf_report
from backend.app.psychometrics.ctt import compute_forced_choice_consistency

router = APIRouter()

ablation_engine = AblationEngine()
fit_engine = FitEngine()
anti_gaming_harness = AntiGamingHarness()
fairness_gate = FairnessAuditGate()
explainability_tracer = ExplainabilityTracer()


# --- Pydantic Schemas ---
class CandidateStartRequest(BaseModel):
    full_name: str
    consent_given: bool
    domain_variant: str = "corporate"
    age: int
    gender: str
    region: str


class ResponseSubmission(BaseModel):
    item_id: str
    selected_option: str
    latency_ms: float
    answer_change_count: int = 0
    free_text_justification: Optional[str] = None


class AssessmentSubmitRequest(BaseModel):
    assessment_id: str
    responses: List[ResponseSubmission]
    self_report_proxy: Optional[Dict[str, float]] = None


def _bootstrap_db(db: Session):
    seed_onet_roles(db)
    ensure_sample_items_seeded(db)
    seed_reference_cohort(db)


def _shuffled_options(options: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cloned = [dict(opt) for opt in options]
    random.shuffle(cloned)
    return cloned


def _compute_role_affinities(role_choices: List[str]) -> Dict[str, float]:
    """
    Converts selected role-affinity tags from role-differentiating SJT & forced-choice items
    into normalized [0.20, 1.00] alignment scores per corporate role.
    """
    if not role_choices:
        return {}
    counts = {"Software Engineer": 0, "Data Analyst": 0, "Project Manager": 0}
    valid_total = 0
    for r in role_choices:
        if r in counts:
            counts[r] += 1
            valid_total += 1
    if valid_total == 0:
        return {}
    return {
        role: round(0.25 + 0.75 * (cnt / valid_total), 4)
        for role, cnt in counts.items()
    }


def _compute_cohort_fairness(db: Session, primary_role_title: str = "Software Engineer") -> Dict[str, Any]:
    completed = db.query(Assessment).filter(Assessment.status == "completed").all()
    records = []
    target_role = db.query(Role).filter(Role.title == primary_role_title).first()

    for assmt in completed:
        cand = db.query(Candidate).filter(Candidate.id == assmt.candidate_id).first()
        if not cand:
            continue
        fit_row = None
        if target_role:
            fit_row = (
                db.query(FitScore)
                .filter(FitScore.assessment_id == assmt.id, FitScore.role_id == target_role.id)
                .first()
            )
        if not fit_row:
            fit_row = db.query(FitScore).filter(FitScore.assessment_id == assmt.id).first()
        if not fit_row:
            continue

        records.append({
            "demographics": {
                "gender": cand.gender or "Unspecified",
                "age": cand.age,
                "region": cand.region or "Unspecified",
            },
            "fit_score": fit_row.overall_fit_score,
        })

    audit = fairness_gate.run_subgroup_audit(records)
    audit["cohort_size"] = len(records)
    audit["reference_role"] = target_role.title if target_role else primary_role_title
    return audit


def _build_fusion_payload_from_db(db: Session, assessment_id: str) -> Dict[str, Any]:
    db_responses = db.query(Response).filter(Response.assessment_id == assessment_id).all()

    sjt_scores: Dict[str, List[float]] = {}
    likert_scores: Dict[str, List[float]] = {}
    fc_selections: List[Dict[str, str]] = []
    latencies: Dict[str, float] = {}
    answer_changes: Dict[str, int] = {}
    free_texts: List[str] = []

    for r in db_responses:
        itm = db.query(Item).filter(Item.id == r.item_id).first()
        if not itm:
            continue
        rt = db.query(ResponseTime).filter(ResponseTime.response_id == r.id).first()
        if rt:
            latencies[itm.id] = rt.latency_ms
            answer_changes[itm.id] = rt.answer_change_count

        if r.free_text_justification and r.free_text_justification.strip():
            free_texts.append(r.free_text_justification.strip())

        if itm.item_type == "sjt":
            opt_score = 0.5
            for opt in itm.options_json:
                if opt["id"] == r.selected_option:
                    opt_score = float(opt.get("score", 0.5))
                    break
            sjt_scores.setdefault(itm.target_trait, []).append(opt_score)
        elif itm.item_type == "likert":
            opt_score = 0.5
            for opt in itm.options_json:
                if opt["id"] == r.selected_option:
                    opt_score = float(opt.get("score", 0.5))
                    break
            likert_scores.setdefault(itm.target_trait, []).append(opt_score)
        elif itm.item_type == "forced_choice":
            chosen_trait = None
            unchosen_trait = None
            for opt in itm.options_json:
                if opt["id"] == r.selected_option:
                    chosen_trait = opt.get("trait")
                else:
                    unchosen_trait = opt.get("trait")
            if chosen_trait and unchosen_trait:
                fc_selections.append({"chosen_trait": chosen_trait, "unchosen_trait": unchosen_trait})

    m1_rows = (
        db.query(TraitScore)
        .filter(TraitScore.assessment_id == assessment_id, TraitScore.model_config_tag == "model_1")
        .all()
    )
    if likert_scores:
        self_report_scores = {t: round(sum(v) / len(v), 4) for t, v in likert_scores.items()}
    elif m1_rows:
        self_report_scores = {row.trait_name: row.point_estimate for row in m1_rows}
    else:
        self_report_scores = {
            "Conscientiousness": 0.7,
            "Emotional Stability": 0.7,
            "Agreeableness": 0.7,
            "Extraversion": 0.7,
            "Openness": 0.7,
        }

    fc_consistency = compute_forced_choice_consistency(fc_selections, sjt_scores, self_report_scores)

    return {
        "self_report_scores": self_report_scores,
        "sjt_item_scores": sjt_scores,
        "response_latencies_ms": latencies,
        "answer_change_counts": answer_changes,
        "forced_choice_selections": fc_selections,
        "forced_choice_consistency": fc_consistency,
        "free_text_justifications": free_texts,
    }


# --- Endpoints ---

@router.get("/health")
def health_check():
    return {"status": "ok", "project": "Mapan", "version": "1.0.0"}


@router.get("/roles")
def get_roles(db: Session = Depends(get_db)):
    _bootstrap_db(db)
    roles = db.query(Role).all()
    out = []
    for r in roles:
        out.append({
            "id": r.id,
            "title": r.title,
            "onet_code": r.onet_code,
            "description": r.description,
            "requirements": [
                {"trait": req.trait_name, "target": req.target_level, "weight": req.weight, "source": req.source}
                for req in r.requirements
            ],
        })
    return out


@router.post("/assessment/start")
def start_assessment(payload: CandidateStartRequest, db: Session = Depends(get_db)):
    if not payload.consent_given:
        raise HTTPException(status_code=400, detail="Informed consent is required.")
    if not payload.full_name or len(payload.full_name.strip()) < 2:
        raise HTTPException(status_code=400, detail="Full name is required.")
    if payload.age < 16 or payload.age > 90:
        raise HTTPException(status_code=400, detail="Valid age between 16 and 90 is required.")
    if not payload.gender or not payload.gender.strip():
        raise HTTPException(status_code=400, detail="Gender selection is required.")
    if not payload.region or not payload.region.strip():
        raise HTTPException(status_code=400, detail="Region selection is required.")

    domain = payload.domain_variant.lower().strip()
    if domain not in ("corporate", "military"):
        raise HTTPException(status_code=400, detail="domain_variant must be 'corporate' or 'military'.")

    _bootstrap_db(db)

    candidate = Candidate(
        full_name=payload.full_name.strip(),
        consent_given=True,
        age=payload.age,
        gender=payload.gender.strip(),
        region=payload.region.strip(),
    )
    db.add(candidate)
    db.flush()

    assessment = Assessment(
        candidate_id=candidate.id,
        domain_variant=domain,
        status="in_progress",
    )
    db.add(assessment)
    db.flush()

    db.add(AuditLog(
        assessment_id=assessment.id,
        event_type="SESSION_START",
        details_json={"full_name": candidate.full_name, "domain_variant": domain, "consent": True},
    ))
    db.commit()

    return {
        "assessment_id": assessment.id,
        "candidate_id": candidate.id,
        "full_name": candidate.full_name,
        "domain_variant": assessment.domain_variant,
        "status": assessment.status,
    }


@router.get("/assessment/items")
def get_assessment_items(
    domain_variant: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    _bootstrap_db(db)
    items = db.query(Item).filter(Item.item_type == "sjt").all()
    result = []
    for itm in items:
        scen = db.query(Scenario).filter(Scenario.id == itm.scenario_id).first()
        if domain_variant and scen and scen.domain != domain_variant:
            continue
        result.append({
            "id": itm.id,
            "item_type": itm.item_type,
            "domain": scen.domain if scen else "corporate",
            "scenario_title": scen.title if scen else "Scenario",
            "scenario_narrative": scen.narrative if scen else "",
            "prompt": itm.prompt,
            "target_trait": itm.target_trait,
            "options": _shuffled_options(itm.options_json),
        })
    return result


@router.get("/assessment/battery")
def get_assessment_battery(
    domain_variant: str = Query(default="corporate"),
    db: Session = Depends(get_db),
):
    """Returns the complete 3-part assessment battery with shuffled Part 2 & Part 3 options."""
    _bootstrap_db(db)
    domain = domain_variant.lower()
    if domain not in ("corporate", "military"):
        raise HTTPException(status_code=400, detail="domain_variant must be 'corporate' or 'military'.")

    sjt_items = []
    for itm in db.query(Item).filter(Item.item_type == "sjt").all():
        scen = db.query(Scenario).filter(Scenario.id == itm.scenario_id).first()
        if scen and scen.domain == domain:
            sjt_items.append({
                "id": itm.id,
                "item_type": itm.item_type,
                "domain": scen.domain,
                "scenario_title": scen.title,
                "scenario_narrative": scen.narrative,
                "prompt": itm.prompt,
                "target_trait": itm.target_trait,
                "options": _shuffled_options(itm.options_json),
            })

    # Keep Part 1 in the irregular polarity order (1 pos, 3 neg, 2 pos, 2 neg, 2 pos)
    self_report_items = [
        {
            "id": itm.id,
            "item_type": itm.item_type,
            "prompt": itm.prompt,
            "target_trait": itm.target_trait,
            "options": itm.options_json,
        }
        for itm in db.query(Item).filter(Item.item_type == "likert").all()
    ]

    forced_choice_items = [
        {
            "id": itm.id,
            "item_type": itm.item_type,
            "prompt": itm.prompt,
            "target_trait": itm.target_trait,
            "options": _shuffled_options(itm.options_json),
        }
        for itm in db.query(Item).filter(Item.item_type == "forced_choice").all()
    ]

    return {
        "domain_variant": domain,
        "self_report_items": self_report_items,
        "sjt_items": sjt_items,
        "forced_choice_items": forced_choice_items,
    }


@router.post("/assessment/submit")
def submit_assessment(payload: AssessmentSubmitRequest, db: Session = Depends(get_db)):
    assessment = db.query(Assessment).filter(Assessment.id == payload.assessment_id).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    cand = db.query(Candidate).filter(Candidate.id == assessment.candidate_id).first()

    sjt_scores: Dict[str, List[float]] = {}
    likert_scores: Dict[str, List[float]] = {}
    fc_selections: List[Dict[str, str]] = []
    role_choices: List[str] = []
    latencies: Dict[str, float] = {}
    answer_changes: Dict[str, int] = {}
    free_texts: List[str] = []

    for resp_data in payload.responses:
        itm = db.query(Item).filter(Item.id == resp_data.item_id).first()
        if not itm:
            continue

        if itm.item_type == "sjt":
            justif = (resp_data.free_text_justification or "").strip()
            if len(justif) < 3:
                raise HTTPException(
                    status_code=400,
                    detail="Free-text justification is required for all scenario questions.",
                )

        resp = Response(
            assessment_id=assessment.id,
            item_id=itm.id,
            selected_option=resp_data.selected_option,
            free_text_justification=resp_data.free_text_justification,
        )
        db.add(resp)
        db.flush()

        db.add(ResponseTime(
            response_id=resp.id,
            latency_ms=resp_data.latency_ms,
            answer_change_count=resp_data.answer_change_count,
        ))

        latencies[itm.id] = resp_data.latency_ms
        answer_changes[itm.id] = resp_data.answer_change_count
        if resp_data.free_text_justification and resp_data.free_text_justification.strip():
            free_texts.append(resp_data.free_text_justification.strip())

        if itm.item_type == "sjt":
            opt_score = 0.5
            for opt in itm.options_json:
                if opt["id"] == resp_data.selected_option:
                    opt_score = float(opt.get("score", 0.5))
                    if opt.get("role_affinity") and opt.get("role_affinity") != "None":
                        role_choices.append(opt["role_affinity"])
                    break
            sjt_scores.setdefault(itm.target_trait, []).append(opt_score)
        elif itm.item_type == "likert":
            opt_score = 0.5
            for opt in itm.options_json:
                if opt["id"] == resp_data.selected_option:
                    opt_score = float(opt.get("score", 0.5))
                    break
            likert_scores.setdefault(itm.target_trait, []).append(opt_score)
        elif itm.item_type == "forced_choice":
            chosen_trait = None
            unchosen_trait = None
            for opt in itm.options_json:
                if opt["id"] == resp_data.selected_option:
                    chosen_trait = opt.get("trait")
                    if opt.get("role_affinity") and opt.get("role_affinity") != "None":
                        role_choices.append(opt["role_affinity"])
                else:
                    unchosen_trait = opt.get("trait")
            if chosen_trait and unchosen_trait:
                fc_selections.append({"chosen_trait": chosen_trait, "unchosen_trait": unchosen_trait})

    if likert_scores:
        self_report_scores = {t: round(sum(v) / len(v), 4) for t, v in likert_scores.items()}
    else:
        self_report_scores = payload.self_report_proxy or {
            "Conscientiousness": 0.7,
            "Emotional Stability": 0.7,
            "Agreeableness": 0.7,
            "Extraversion": 0.7,
            "Openness": 0.7,
        }

    fc_consistency = compute_forced_choice_consistency(fc_selections, sjt_scores, self_report_scores)

    fusion_payload = {
        "self_report_scores": self_report_scores,
        "sjt_item_scores": sjt_scores,
        "response_latencies_ms": latencies,
        "answer_change_counts": answer_changes,
        "forced_choice_selections": fc_selections,
        "forced_choice_consistency": fc_consistency,
        "free_text_justifications": free_texts,
    }

    all_model_estimates = ablation_engine.run_all_models(fusion_payload)
    for model_tag, estimates in all_model_estimates.items():
        for trait_name, est in estimates.items():
            db.add(TraitScore(
                assessment_id=assessment.id,
                trait_name=trait_name,
                point_estimate=est["score"],
                standard_error=est["se"],
                model_config_tag=model_tag,
            ))

    trait_estimates = all_model_estimates["model_7"]
    role_affinities = _compute_role_affinities(role_choices)

    roles = db.query(Role).all()
    fit_outputs = {}

    for r in roles:
        req_list = [
            {"trait_name": req.trait_name, "target_level": req.target_level, "weight": req.weight}
            for req in r.requirements
        ]
        affinity = role_affinities.get(r.title) if role_affinities else None
        fit_res = fit_engine.compute_fit(trait_estimates, req_list, role_affinity_score=affinity)
        db.add(FitScore(
            assessment_id=assessment.id,
            role_id=r.id,
            overall_fit_score=fit_res["fit_score"],
            confidence_interval_low=fit_res["confidence_interval_low"],
            confidence_interval_high=fit_res["confidence_interval_high"],
            low_evidence_traits_json=fit_res["low_evidence_traits"],
            model_config_tag="model_7",
        ))
        fit_outputs[r.title] = fit_res

    assessment.status = "completed"
    assessment.completed_at = datetime.datetime.utcnow()
    db.flush()

    audit_res = _compute_cohort_fairness(db)
    for dim, stats in audit_res.get("subgroup_breakdown", {}).items():
        db.add(FairnessAudit(
            assessment_id=assessment.id,
            subgroup_key=dim,
            subgroup_value=f"cohort_n={audit_res.get('cohort_size', 1)}",
            metric_name="max_score_gap",
            metric_value=stats.get("max_score_gap", 0.0),
            threshold=stats.get("threshold", 5.0),
            passed=stats.get("passed", True),
        ))

    db.add(AuditLog(
        assessment_id=assessment.id,
        event_type="SUBMISSION",
        details_json={
            "candidate_name": cand.full_name if cand else None,
            "response_count": len(payload.responses),
            "fc_consistency": fc_consistency,
            "free_text_count": len(free_texts),
            "role_affinities": role_affinities,
        },
    ))
    db.add(AuditLog(
        assessment_id=assessment.id,
        event_type="FAIRNESS_CHECK",
        details_json={
            "cohort_size": audit_res.get("cohort_size", 1),
            "overall_fairness_passed": audit_res.get("overall_fairness_passed", True),
        },
    ))
    db.commit()

    return {
        "assessment_id": assessment.id,
        "candidate_name": cand.full_name if cand else "Candidate",
        "status": "completed",
        "trait_estimates": trait_estimates,
        "ablation_comparison": all_model_estimates,
        "fit_scores": fit_outputs,
        "fairness_passed": audit_res.get("overall_fairness_passed", True),
        "fairness_cohort_audit": audit_res,
    }


@router.post("/eval/ablation")
def run_ablation_eval(payload: Dict[str, Any]):
    return ablation_engine.run_all_models(payload)


@router.post("/eval/anti-gaming")
def run_anti_gaming_eval(payload: Dict[str, Any]):
    return anti_gaming_harness.evaluate_faking_robustness(payload)


@router.get("/fairness/cohort")
def get_cohort_fairness(
    role_title: str = Query(default="Software Engineer"),
    db: Session = Depends(get_db),
):
    _bootstrap_db(db)
    return _compute_cohort_fairness(db, primary_role_title=role_title)


@router.get("/assessments")
def list_assessments(db: Session = Depends(get_db)):
    _bootstrap_db(db)
    assessments = (
        db.query(Assessment)
        .filter(Assessment.status == "completed")
        .order_by(Assessment.created_at.desc())
        .limit(100)
        .all()
    )
    out = []
    for a in assessments:
        cand = db.query(Candidate).filter(Candidate.id == a.candidate_id).first()
        fits = db.query(FitScore).filter(FitScore.assessment_id == a.id).all()
        role_fit_map = {}
        top_role = None
        top_score = -1.0
        for fs in fits:
            role = db.query(Role).filter(Role.id == fs.role_id).first()
            if role:
                role_fit_map[role.title] = round(fs.overall_fit_score, 1)
                if fs.overall_fit_score > top_score:
                    top_score = fs.overall_fit_score
                    top_role = role.title

        out.append({
            "assessment_id": a.id,
            "candidate_name": (cand.full_name or cand.external_id or f"Candidate {a.id[:6]}") if cand else f"Candidate {a.id[:6]}",
            "is_reference": bool(cand and cand.external_id and cand.external_id.startswith("pilot_ref_")),
            "domain_variant": a.domain_variant,
            "status": a.status,
            "external_id": cand.external_id if cand else None,
            "gender": cand.gender if cand else None,
            "age": cand.age if cand else None,
            "region": cand.region if cand else None,
            "top_role": top_role,
            "top_fit_score": round(top_score, 1) if top_score >= 0 else None,
            "role_fit_map": role_fit_map,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        })
    return out


def _assemble_report(db: Session, assessment_id: str) -> Dict[str, Any]:
    assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment report not found")

    cand = db.query(Candidate).filter(Candidate.id == assessment.candidate_id).first()

    all_trait_rows = db.query(TraitScore).filter(TraitScore.assessment_id == assessment_id).all()
    m7_rows = [t for t in all_trait_rows if t.model_config_tag == "model_7"]
    traits_map = {t.trait_name: {"score": t.point_estimate, "se": t.standard_error} for t in m7_rows}

    ablation_comparison: Dict[str, Dict[str, Dict[str, float]]] = {}
    for row in all_trait_rows:
        ablation_comparison.setdefault(row.model_config_tag, {})[row.trait_name] = {
            "score": row.point_estimate,
            "se": row.standard_error,
        }

    fusion_payload = _build_fusion_payload_from_db(db, assessment_id)
    if len(ablation_comparison) < 7:
        if fusion_payload["sjt_item_scores"]:
            ablation_comparison = ablation_engine.run_all_models(fusion_payload)
        else:
            synth_payload = {
                "self_report_scores": {t: round(min(1.0, v["score"] + 0.03), 4) for t, v in traits_map.items()},
                "sjt_item_scores": {t: [v["score"], v["score"]] for t, v in traits_map.items()},
                "response_latencies_ms": {"ref_1": 3600.0},
                "forced_choice_consistency": 0.88,
                "free_text_justifications": [],
            }
            ablation_comparison = ablation_engine.run_all_models(synth_payload)
            fusion_payload = synth_payload

    anti_gaming_report = anti_gaming_harness.evaluate_faking_robustness(fusion_payload)

    fit_scores = db.query(FitScore).filter(FitScore.assessment_id == assessment_id).all()
    audits = db.query(FairnessAudit).filter(FairnessAudit.assessment_id == assessment_id).all()
    db_responses = db.query(Response).filter(Response.assessment_id == assessment_id).all()

    fit_report = []
    for fs in fit_scores:
        role = db.query(Role).filter(Role.id == fs.role_id).first()
        role_title = role.title if role else "Role"
        req_list = [
            {"trait_name": req.trait_name, "target_level": req.target_level, "weight": req.weight}
            for req in (role.requirements if role else [])
        ]
        fit_res = {
            "fit_score": fs.overall_fit_score,
            "confidence_interval_low": fs.confidence_interval_low,
            "confidence_interval_high": fs.confidence_interval_high,
            "low_evidence_traits": fs.low_evidence_traits_json or [],
            "trait_breakdown": fit_engine.compute_fit(traits_map, req_list)["trait_breakdown"],
        }
        explanation = explainability_tracer.generate_explanation(
            role_title, fit_res, traits_map, [{"id": r.id} for r in db_responses]
        )
        fit_report.append({
            "role_title": role_title,
            "onet_code": role.onet_code if role else None,
            "fit_score": fs.overall_fit_score,
            "ci_low": fs.confidence_interval_low,
            "ci_high": fs.confidence_interval_high,
            "low_evidence_traits": fs.low_evidence_traits_json or [],
            "trait_breakdown": fit_res["trait_breakdown"],
            "explanation": explanation,
        })

    fit_report.sort(key=lambda x: x["fit_score"], reverse=True)
    cohort_audit = _compute_cohort_fairness(db)
    lat_vals = list(fusion_payload["response_latencies_ms"].values())
    chg_vals = list(fusion_payload.get("answer_change_counts", {}).values())

    return {
        "assessment_id": assessment.id,
        "candidate_name": (cand.full_name or cand.external_id or "Candidate") if cand else "Candidate",
        "demographics": {
            "age": cand.age if cand else None,
            "gender": cand.gender if cand else None,
            "region": cand.region if cand else None,
        },
        "domain_variant": assessment.domain_variant,
        "status": assessment.status,
        "traits": traits_map,
        "ablation_comparison": ablation_comparison,
        "anti_gaming_report": anti_gaming_report,
        "role_fits": fit_report,
        "fairness_audits": [
            {"subgroup": a.subgroup_key, "val": a.subgroup_value, "gap": a.metric_value, "passed": a.passed}
            for a in audits
        ],
        "fairness_cohort_audit": cohort_audit,
        "telemetry_summary": {
            "total_responses": len(db_responses),
            "avg_latency_ms": round(sum(lat_vals) / len(lat_vals), 1) if lat_vals else 0.0,
            "total_answer_changes": sum(chg_vals) if chg_vals else 0,
            "forced_choice_consistency": fusion_payload.get("forced_choice_consistency", 0.85),
            "free_text_count": len(fusion_payload.get("free_text_justifications", [])),
        },
    }


@router.get("/reports/{assessment_id}")
def get_assessment_report(assessment_id: str, db: Session = Depends(get_db)):
    return _assemble_report(db, assessment_id)


@router.get("/reports/{assessment_id}/export")
def export_assessment_report(
    assessment_id: str,
    format: str = Query(default="json", pattern="^(json|pdf)$"),
    db: Session = Depends(get_db),
):
    report_data = _assemble_report(db, assessment_id)
    if format == "pdf":
        pdf_bytes = generate_pdf_report(report_data)
        return FastAPIResponse(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="mapan_report_{assessment_id[:8]}.pdf"'},
        )

    return FastAPIResponse(
        content=json.dumps(report_data, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="mapan_report_{assessment_id[:8]}.json"'},
    )
