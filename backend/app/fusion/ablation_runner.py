import numpy as np
from typing import Dict, Any
from backend.app.psychometrics.ctt import compute_ctt_trait_scores, compute_forced_choice_consistency
from backend.app.psychometrics.irt import compute_irt_trait_scores
from backend.app.nlp.embeddings import NLPFeatureExtractor

DEFAULT_TRAITS = [
    "Openness",
    "Conscientiousness",
    "Extraversion",
    "Agreeableness",
    "Emotional Stability",
]


class AblationEngine:
    """
    Executes Models 1 through 7 of the ablation study from a single codebase
    by selectively enabling/disabling feature blocks.
    """

    def __init__(self):
        self.nlp_extractor = NLPFeatureExtractor()

    def _compute_latency_and_revision_modifier(
        self,
        latencies: Dict[str, float],
        answer_changes: Dict[str, int],
    ) -> float:
        modifier = 0.0
        if latencies:
            avg_latency = float(np.mean(list(latencies.values())))
            # Very fast response (< 1500 ms/item) indicates impulsive / faked-good response
            # Moderate-thoughtful latency (2500-9000 ms) indicates genuine deliberation
            if avg_latency < 1500:
                modifier -= 0.05
            elif 2500 <= avg_latency <= 9000:
                modifier += 0.02

        if answer_changes:
            avg_changes = float(np.mean(list(answer_changes.values())))
            # Excessive answer switching (> 1.5 switches/item) slightly dampens certainty/score
            if avg_changes > 1.5:
                modifier -= 0.02
        return modifier

    def _compute_sjt_estimates(self, sjt_scores: Dict[str, list]) -> Dict[str, Dict[str, float]]:
        sjt_ctt = compute_ctt_trait_scores(sjt_scores)
        # Derive dichotomous mastery indicators (>= 0.70) to integrate 2PL IRT when >= 2 items exist
        dichotomous = {
            trait: [1 if s >= 0.70 else 0 for s in scores]
            for trait, scores in sjt_scores.items()
            if len(scores) >= 2
        }
        sjt_irt = compute_irt_trait_scores(dichotomous) if dichotomous else {}

        combined = {}
        for trait in DEFAULT_TRAITS:
            ctt_val = sjt_ctt.get(trait, {"score": 0.5, "se": 0.16})
            if trait in sjt_irt:
                irt_val = sjt_irt[trait]
                # Weight CTT (75%) + 2PL IRT calibration (25%) for stable small-bank estimation
                blended_score = 0.75 * ctt_val["score"] + 0.25 * irt_val["score"]
                blended_se = min(ctt_val["se"], 0.85 * ctt_val["se"] + 0.15 * min(0.25, irt_val["se"]))
                combined[trait] = {
                    "score": round(float(np.clip(blended_score, 0.0, 1.0)), 4),
                    "se": round(float(np.clip(blended_se, 0.03, 0.25)), 4),
                }
            else:
                combined[trait] = ctt_val
        return combined

    def run_model(self, model_tag: str, payload: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
        """
        payload expects:
        - 'self_report_scores': dict mapping trait -> float (0..1)
        - 'sjt_item_scores': dict mapping trait -> list of float scores
        - 'response_latencies_ms': dict mapping item_id -> float
        - 'answer_change_counts': optional dict mapping item_id -> int
        - 'forced_choice_selections': optional list of {'chosen_trait', 'unchosen_trait'}
        - 'forced_choice_consistency': float (0..1), used if forced_choice_selections absent
        - 'free_text_justifications': list of str
        """
        valid_models = [f"model_{i}" for i in range(1, 8)]
        if model_tag not in valid_models:
            raise ValueError(f"Unknown model tag: {model_tag}. Must be one of {valid_models}")

        self_report = payload.get("self_report_scores", {})
        sjt_scores = payload.get("sjt_item_scores", {})
        latencies = payload.get("response_latencies_ms", {})
        answer_changes = payload.get("answer_change_counts", {})
        fc_selections = payload.get("forced_choice_selections")
        if fc_selections:
            fc_consistency = compute_forced_choice_consistency(fc_selections, sjt_scores, self_report)
        else:
            fc_consistency = float(payload.get("forced_choice_consistency", 0.8))
        free_text = payload.get("free_text_justifications", [])

        results = {}

        # Model 1: Big Five self-report only
        if model_tag == "model_1":
            for trait in DEFAULT_TRAITS:
                score = float(self_report.get(trait, 0.5))
                results[trait] = {"score": round(score, 4), "se": 0.18}
            return results

        # Model 3: SJT only (CTT + IRT baseline on SJT item bank)
        sjt_est = self._compute_sjt_estimates(sjt_scores)
        if model_tag == "model_3":
            for trait in DEFAULT_TRAITS:
                results[trait] = sjt_est.get(trait, {"score": 0.5, "se": 0.16})
            return results

        # Model 2: Big Five self-report + SJT (equal weighted blend)
        if model_tag == "model_2":
            for trait in DEFAULT_TRAITS:
                sr_score = float(self_report.get(trait, 0.5))
                sjt_val = sjt_est.get(trait, {"score": 0.5, "se": 0.16})
                blended_score = 0.5 * sr_score + 0.5 * sjt_val["score"]
                blended_se = np.sqrt((0.5 * 0.18) ** 2 + (0.5 * sjt_val["se"]) ** 2)
                results[trait] = {"score": round(float(blended_score), 4), "se": round(float(blended_se), 4)}
            return results

        latency_modifier = self._compute_latency_and_revision_modifier(latencies, answer_changes)

        # Model 4: SJT + Response Latency
        if model_tag == "model_4":
            for trait in DEFAULT_TRAITS:
                sjt_val = sjt_est.get(trait, {"score": 0.5, "se": 0.16})
                adj_score = np.clip(sjt_val["score"] + latency_modifier, 0.0, 1.0)
                adj_se = max(0.025, sjt_val["se"] * 0.90)
                results[trait] = {"score": round(float(adj_score), 4), "se": round(float(adj_se), 4)}
            return results

        # Model 5: SJT + Response Latency + Forced-Choice Consistency
        if model_tag == "model_5":
            consistency_penalty = (1.0 - fc_consistency) * 0.10
            for trait in DEFAULT_TRAITS:
                sjt_val = sjt_est.get(trait, {"score": 0.5, "se": 0.16})
                adj_score = np.clip(sjt_val["score"] + latency_modifier - consistency_penalty, 0.0, 1.0)
                adj_se = max(0.022, sjt_val["se"] * 0.80)
                results[trait] = {"score": round(float(adj_score), 4), "se": round(float(adj_se), 4)}
            return results

        # Model 6: SJT + Linguistic Embeddings / Trained NLP Regressor
        nlp_offsets = self.nlp_extractor.predict_trait_offsets(free_text)
        if model_tag == "model_6":
            for trait in DEFAULT_TRAITS:
                sjt_val = sjt_est.get(trait, {"score": 0.5, "se": 0.16})
                offset = nlp_offsets.get(trait, 0.0)
                adj_score = np.clip(sjt_val["score"] + offset, 0.0, 1.0)
                adj_se = max(0.024, sjt_val["se"] * 0.85)
                results[trait] = {"score": round(float(adj_score), 4), "se": round(float(adj_se), 4)}
            return results

        # Model 7: Full Hybrid Fused Model
        consistency_penalty = (1.0 - fc_consistency) * 0.10
        for trait in DEFAULT_TRAITS:
            sjt_val = sjt_est.get(trait, {"score": 0.5, "se": 0.16})
            offset = nlp_offsets.get(trait, 0.0)
            sr_score = float(self_report.get(trait, 0.5))

            fused_score = (
                0.55 * sjt_val["score"]
                + 0.10 * sr_score
                + 0.15 * np.clip(sjt_val["score"] + offset, 0.0, 1.0)
                + 0.20 * np.clip(sjt_val["score"] + latency_modifier - consistency_penalty, 0.0, 1.0)
            )
            fused_se = max(0.018, sjt_val["se"] * 0.65)
            results[trait] = {"score": round(float(np.clip(fused_score, 0.0, 1.0)), 4), "se": round(float(fused_se), 4)}

        return results

    def run_all_models(self, payload: Dict[str, Any]) -> Dict[str, Dict[str, Dict[str, float]]]:
        """Runs payload through all 7 ablation models for direct comparison."""
        return {f"model_{i}": self.run_model(f"model_{i}", payload) for i in range(1, 8)}
