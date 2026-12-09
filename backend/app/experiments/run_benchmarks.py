"""
Offline Reproducible Benchmark & Experiment Runner for Project Mapan (Node A).
Executes:
1. Item-bank psychometric consistency check (Cronbach alpha, McDonald omega, convergent r)
2. 7-Model Ablation comparison (mean trait SE across N=100 seeded profiles)
3. Anti-Gaming synthetic faking-shift benchmark (Models 1..7)
4. Cohort Fairness Audit verification
Saves structured JSON results to backend/app/experiments/benchmark_results.json.
"""
import argparse
import json
import os
import datetime
import numpy as np

from backend.app.fusion.ablation_runner import AblationEngine, DEFAULT_TRAITS
from backend.app.anti_gaming.harness import AntiGamingHarness
from backend.app.fit_engine.matcher import FitEngine
from backend.app.fit_engine.onet_seeder import SEED_ROLES
from backend.app.fairness.audit import FairnessAuditGate
from backend.app.psychometrics.ctt import calculate_cronbach_alpha, calculate_mcdonald_omega


def run_benchmark(seed: int = 42, n_samples: int = 100, use_mlflow: bool = False) -> dict:
    rng = np.random.RandomState(seed)
    ablation = AblationEngine()
    harness = AntiGamingHarness()
    fit_engine = FitEngine()
    fairness = FairnessAuditGate(max_allowable_gap=5.0)

    # 1. Simulate calibrated SJT item-response matrix (N x 10 dichotomous-equivalent mastery)
    latent = rng.normal(0.0, 1.0, size=(n_samples, 1))
    loadings = np.full((1, 10), 0.72)
    noise = rng.normal(0.0, 0.45, size=(n_samples, 10))
    continuous_resp = latent * loadings + noise
    binary_matrix = (continuous_resp > np.median(continuous_resp)).astype(int)

    alpha = calculate_cronbach_alpha(binary_matrix)
    omega = calculate_mcdonald_omega(binary_matrix)

    # 2. Run 7-model ablation & anti-gaming over N=100 diverse candidate profiles
    model_ses = {f"model_{i}": [] for i in range(1, 8)}
    model_shifts = {f"model_{i}": [] for i in range(1, 8)}
    sjt_means_for_corr = []
    sr_means_for_corr = []

    justifications_pool = [
        "I verified regression test logs, documented root cause, and followed the checklist.",
        "I remained calm under pressure and communicated a steady recovery plan.",
        "I mediated the conflict fairly and supported overloaded teammates.",
        "I prototyped the novel metric side-by-side to test bounded risk.",
        "I led an active huddle to align timelines across departments.",
    ]
    genders = ["Female", "Male", "Non-binary"]
    regions = ["North", "South", "East", "West"]
    fairness_records = []

    sw_reqs = SEED_ROLES[0]["requirements"]

    for i in range(n_samples):
        base = np.clip(rng.normal(0.72, 0.10, size=5), 0.25, 0.96)
        sr = {t: round(float(np.clip(base[idx] + rng.normal(0.0, 0.06), 0.15, 0.98)), 4) for idx, t in enumerate(DEFAULT_TRAITS)}
        sjt = {
            t: [round(float(np.clip(base[idx] + rng.normal(0.0, 0.05), 0.10, 0.98)), 4) for _ in range(2)]
            for idx, t in enumerate(DEFAULT_TRAITS)
        }
        sjt_means_for_corr.append(np.mean([np.mean(v) for v in sjt.values()]))
        sr_means_for_corr.append(np.mean(list(sr.values())))

        payload = {
            "self_report_scores": sr,
            "sjt_item_scores": sjt,
            "response_latencies_ms": {"item_1": float(rng.uniform(2600, 5800)), "item_2": float(rng.uniform(2600, 5800))},
            "forced_choice_consistency": float(rng.uniform(0.78, 0.95)),
            "free_text_justifications": [justifications_pool[i % len(justifications_pool)]],
        }

        all_models = ablation.run_all_models(payload)
        for m_tag, traits_out in all_models.items():
            model_ses[m_tag].append(np.mean([v["se"] for v in traits_out.values()]))

        ag = harness.evaluate_faking_robustness(payload)
        for m_tag, ag_out in ag.items():
            model_shifts[m_tag].append(ag_out["mean_faking_shift"])

        fit_res = fit_engine.compute_fit(all_models["model_7"], sw_reqs)
        fairness_records.append({
            "demographics": {
                "gender": genders[i % len(genders)],
                "age": int(22 + (i % 20)),
                "region": regions[i % len(regions)],
            },
            "fit_score": fit_res["fit_score"],
        })

    convergent_r = float(np.corrcoef(sjt_means_for_corr, sr_means_for_corr)[0, 1])
    fairness_summary = fairness.run_subgroup_audit(fairness_records)

    m1_shift = float(np.mean(model_shifts["model_1"]))
    m7_shift = float(np.mean(model_shifts["model_7"]))
    faking_reduction_pct = ((m1_shift - m7_shift) / m1_shift * 100.0) if m1_shift > 0 else 0.0

    results = {
        "timestamp_utc": datetime.datetime.utcnow().isoformat(),
        "seed": seed,
        "n_samples": n_samples,
        "psychometrics": {
            "cronbach_alpha": round(alpha, 4),
            "mcdonald_omega": round(omega, 4),
            "convergent_validity_r": round(convergent_r, 4),
        },
        "ablation_summary": {
            m_tag: {
                "mean_se": round(float(np.mean(model_ses[m_tag])), 4),
                "mean_faking_shift": round(float(np.mean(model_shifts[m_tag])), 4),
            }
            for m_tag in [f"model_{i}" for i in range(1, 8)]
        },
        "faking_reduction_m1_to_m7_pct": round(faking_reduction_pct, 2),
        "fairness_audit": fairness_summary,
    }

    out_path = os.path.join(os.path.dirname(__file__), "benchmark_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    if use_mlflow:
        import mlflow
        mlflow.set_tracking_uri("file:./mlruns")
        mlflow.set_experiment("mapan_ablation_benchmarks")
        with mlflow.start_run(run_name=f"benchmark_seed_{seed}"):
            mlflow.log_params({"seed": seed, "n_samples": n_samples})
            mlflow.log_metrics({
                "cronbach_alpha": results["psychometrics"]["cronbach_alpha"],
                "mcdonald_omega": results["psychometrics"]["mcdonald_omega"],
                "convergent_r": results["psychometrics"]["convergent_validity_r"],
                "m1_mean_se": results["ablation_summary"]["model_1"]["mean_se"],
                "m7_mean_se": results["ablation_summary"]["model_7"]["mean_se"],
                "faking_reduction_pct": results["faking_reduction_m1_to_m7_pct"],
            })
            mlflow.log_artifact(out_path)

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Mapan benchmark suite")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--mlflow", action="store_true")
    args = parser.parse_args()
    res = run_benchmark(seed=args.seed, n_samples=args.n, use_mlflow=args.mlflow)
    print(json.dumps(res, indent=2))
