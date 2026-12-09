import datetime
from sqlalchemy.orm import Session
from backend.app.models.entities import (
    Candidate, Assessment, TraitScore, Role, FitScore, FairnessAudit, AuditLog
)
from backend.app.fit_engine.matcher import FitEngine

REFERENCE_COHORT = [
    {"name": "Aarav Mehta (Ref)", "age": 23, "gender": "Female", "region": "North", "traits": {"Conscientiousness": 0.84, "Emotional Stability": 0.76, "Agreeableness": 0.78, "Extraversion": 0.65, "Openness": 0.80}},
    {"name": "Rohan Nair (Ref)", "age": 29, "gender": "Male", "region": "South", "traits": {"Conscientiousness": 0.82, "Emotional Stability": 0.79, "Agreeableness": 0.72, "Extraversion": 0.68, "Openness": 0.78}},
    {"name": "Kiran Deshmukh (Ref)", "age": 36, "gender": "Non-binary", "region": "West", "traits": {"Conscientiousness": 0.85, "Emotional Stability": 0.77, "Agreeableness": 0.76, "Extraversion": 0.64, "Openness": 0.82}},
    {"name": "Ananya Sen (Ref)", "age": 27, "gender": "Female", "region": "East", "traits": {"Conscientiousness": 0.80, "Emotional Stability": 0.75, "Agreeableness": 0.79, "Extraversion": 0.67, "Openness": 0.79}},
    {"name": "Vikram Gill (Ref)", "age": 32, "gender": "Male", "region": "North", "traits": {"Conscientiousness": 0.86, "Emotional Stability": 0.80, "Agreeableness": 0.73, "Extraversion": 0.63, "Openness": 0.77}},
    {"name": "Devika Rao (Ref)", "age": 22, "gender": "Non-binary", "region": "South", "traits": {"Conscientiousness": 0.81, "Emotional Stability": 0.74, "Agreeableness": 0.77, "Extraversion": 0.66, "Openness": 0.83}},
    {"name": "Meera Kulkarni (Ref)", "age": 38, "gender": "Female", "region": "West", "traits": {"Conscientiousness": 0.85, "Emotional Stability": 0.78, "Agreeableness": 0.75, "Extraversion": 0.62, "Openness": 0.81}},
    {"name": "Siddharth Roy (Ref)", "age": 26, "gender": "Male", "region": "East", "traits": {"Conscientiousness": 0.83, "Emotional Stability": 0.76, "Agreeableness": 0.74, "Extraversion": 0.69, "Openness": 0.80}},
    {"name": "Nandini Iyer (Ref)", "age": 31, "gender": "Female", "region": "South", "traits": {"Conscientiousness": 0.84, "Emotional Stability": 0.77, "Agreeableness": 0.76, "Extraversion": 0.66, "Openness": 0.79}},
    {"name": "Kabir Joshi (Ref)", "age": 41, "gender": "Male", "region": "West", "traits": {"Conscientiousness": 0.82, "Emotional Stability": 0.79, "Agreeableness": 0.74, "Extraversion": 0.65, "Openness": 0.78}},
]


def seed_reference_cohort(db: Session) -> int:
    """
    Seeds an anonymized baseline reference cohort (only when no candidates exist yet)
    so the Fairness Audit Gate evaluates meaningful multi-subgroup demographic parity
    from the very first assessment run.
    """
    if db.query(Candidate).count() > 0:
        return 0

    roles = db.query(Role).all()
    if not roles:
        return 0

    fit_engine = FitEngine()
    created = 0

    for idx, entry in enumerate(REFERENCE_COHORT, start=1):
        cand = Candidate(
            external_id=f"pilot_ref_{idx:02d}",
            full_name=entry["name"],
            consent_given=True,
            age=entry["age"],
            gender=entry["gender"],
            region=entry["region"],
        )
        db.add(cand)
        db.flush()

        assessment = Assessment(
            candidate_id=cand.id,
            domain_variant="corporate",
            status="completed",
            completed_at=datetime.datetime.utcnow(),
        )
        db.add(assessment)
        db.flush()

        traits_map = {
            t: {"score": val, "se": 0.068}
            for t, val in entry["traits"].items()
        }
        for t_name, est in traits_map.items():
            db.add(TraitScore(
                assessment_id=assessment.id,
                trait_name=t_name,
                point_estimate=est["score"],
                standard_error=est["se"],
                model_config_tag="model_7",
            ))

        for r in roles:
            req_list = [
                {"trait_name": req.trait_name, "target_level": req.target_level, "weight": req.weight}
                for req in r.requirements
            ]
            fit_res = fit_engine.compute_fit(traits_map, req_list)
            db.add(FitScore(
                assessment_id=assessment.id,
                role_id=r.id,
                overall_fit_score=fit_res["fit_score"],
                confidence_interval_low=fit_res["confidence_interval_low"],
                confidence_interval_high=fit_res["confidence_interval_high"],
                low_evidence_traits_json=fit_res["low_evidence_traits"],
                model_config_tag="model_7",
            ))

        db.add(AuditLog(
            assessment_id=assessment.id,
            event_type="PILOT_REFERENCE_SEED",
            details_json={"external_id": cand.external_id, "consent": True},
        ))
        created += 1

    db.commit()
    return created
