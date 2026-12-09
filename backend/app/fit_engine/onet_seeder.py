from sqlalchemy.orm import Session
from backend.app.models.entities import Role, RoleRequirement

SEED_ROLES = [
    {
        "title": "Software Engineer",
        "onet_code": "15-1252.00",
        "description": "Develops, tests, and maintains computer applications and software systems requiring structured problem solving, architectural rigor, and deep technical focus.",
        "requirements": [
            {"trait_name": "Conscientiousness", "target_level": 0.86, "weight": 1.2, "source": "ONET"},
            {"trait_name": "Openness", "target_level": 0.88, "weight": 1.3, "source": "ONET"},
            {"trait_name": "Emotional Stability", "target_level": 0.76, "weight": 1.0, "source": "ONET"},
            {"trait_name": "Agreeableness", "target_level": 0.62, "weight": 0.8, "source": "LITERATURE"},
            {"trait_name": "Extraversion", "target_level": 0.45, "weight": 0.8, "source": "LITERATURE"}
        ]
    },
    {
        "title": "Data Analyst",
        "onet_code": "15-2051.00",
        "description": "Analyzes complex datasets to identify trends, validate statistical hypotheses, and build quantitative models demanding precision and data hygiene.",
        "requirements": [
            {"trait_name": "Conscientiousness", "target_level": 0.92, "weight": 1.4, "source": "ONET"},
            {"trait_name": "Openness", "target_level": 0.78, "weight": 1.1, "source": "ONET"},
            {"trait_name": "Emotional Stability", "target_level": 0.78, "weight": 1.0, "source": "ONET"},
            {"trait_name": "Agreeableness", "target_level": 0.58, "weight": 0.7, "source": "EXPERT"},
            {"trait_name": "Extraversion", "target_level": 0.48, "weight": 0.7, "source": "EXPERT"}
        ]
    },
    {
        "title": "Project Manager",
        "onet_code": "11-9199.00",
        "description": "Leads cross-functional project teams, coordinates resources, aligns stakeholders, and mitigates delivery risks under operational pressure.",
        "requirements": [
            {"trait_name": "Extraversion", "target_level": 0.88, "weight": 1.4, "source": "ONET"},
            {"trait_name": "Conscientiousness", "target_level": 0.82, "weight": 1.1, "source": "ONET"},
            {"trait_name": "Agreeableness", "target_level": 0.85, "weight": 1.3, "source": "ONET"},
            {"trait_name": "Emotional Stability", "target_level": 0.86, "weight": 1.2, "source": "ONET"},
            {"trait_name": "Openness", "target_level": 0.68, "weight": 0.7, "source": "LITERATURE"}
        ]
    },
    {
        "title": "Defence Operations Officer",
        "onet_code": "55-1019.00",
        "description": "Coordinates tactical mission readiness, leads high-stakes operational teams under uncertainty, and enforces disciplined execution protocols.",
        "requirements": [
            {"trait_name": "Conscientiousness", "target_level": 0.90, "weight": 1.3, "source": "ONET"},
            {"trait_name": "Emotional Stability", "target_level": 0.90, "weight": 1.3, "source": "EXPERT"},
            {"trait_name": "Extraversion", "target_level": 0.80, "weight": 1.0, "source": "EXPERT"},
            {"trait_name": "Agreeableness", "target_level": 0.72, "weight": 0.9, "source": "LITERATURE"},
            {"trait_name": "Openness", "target_level": 0.68, "weight": 0.8, "source": "LITERATURE"}
        ]
    }
]

def seed_onet_roles(db: Session):
    """Seeds or refreshes the O*NET role profiles in the database."""
    seeded_count = 0
    for role_data in SEED_ROLES:
        existing = db.query(Role).filter(Role.title == role_data["title"]).first()
        if not existing:
            role = Role(
                title=role_data["title"],
                onet_code=role_data["onet_code"],
                description=role_data["description"]
            )
            db.add(role)
            db.flush()

            for req in role_data["requirements"]:
                requirement = RoleRequirement(
                    role_id=role.id,
                    trait_name=req["trait_name"],
                    target_level=req["target_level"],
                    weight=req["weight"],
                    source=req["source"]
                )
                db.add(requirement)
            seeded_count += 1
        else:
            existing.description = role_data["description"]
            req_map = {r.trait_name: r for r in existing.requirements}
            for req in role_data["requirements"]:
                if req["trait_name"] in req_map:
                    req_map[req["trait_name"]].target_level = req["target_level"]
                    req_map[req["trait_name"]].weight = req["weight"]
                    req_map[req["trait_name"]].source = req["source"]
                else:
                    db.add(RoleRequirement(
                        role_id=existing.id,
                        trait_name=req["trait_name"],
                        target_level=req["target_level"],
                        weight=req["weight"],
                        source=req["source"]
                    ))

    db.commit()
    return seeded_count
