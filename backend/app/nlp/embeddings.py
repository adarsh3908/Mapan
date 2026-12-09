import os
import re
import numpy as np
from typing import List, Dict
from backend.app.nlp.training_corpus import TRAINING_SAMPLES

TRAITS = ["Openness", "Conscientiousness", "Extraversion", "Agreeableness", "Emotional Stability"]

_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "before", "by", "for", "from",
    "has", "have", "i", "in", "into", "is", "it", "its", "my", "of", "on", "or",
    "that", "the", "their", "then", "this", "to", "was", "were", "when", "who", "with",
}


class NLPFeatureExtractor:
    """
    Lightweight pure-NumPy n-gram TF-IDF + SVD + Ridge regression trait extractor.
    Predicts Big Five trait offset modifiers from free-text justifications without heavy
    runtime ML framework dependencies (serverless-friendly).
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.sbert_model = None
        self.vocab: Dict[str, int] = {}
        self.idf: np.ndarray = np.array([])
        self.svd_vt: np.ndarray = np.array([])
        self.ridge_weights: np.ndarray = np.array([])
        self.ridge_bias: np.ndarray = np.array([])
        self._fit_regressor()
        self._maybe_initialize_sbert()

    def _maybe_initialize_sbert(self):
        if os.getenv("MAPAN_USE_SBERT", "0") != "1":
            return
        try:
            from sentence_transformers import SentenceTransformer
            self.sbert_model = SentenceTransformer(self.model_name, local_files_only=True)
        except Exception:
            self.sbert_model = None

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        words = [w for w in re.findall(r"[a-z]+", text.lower()) if w not in _STOP_WORDS and len(w) > 1]
        bigrams = [f"{words[i]}_{words[i + 1]}" for i in range(len(words) - 1)]
        return words + bigrams

    def _vectorize_tfidf(self, texts: List[str], fit: bool = False) -> np.ndarray:
        tokenized = [self._tokenize(t) for t in texts]
        if fit:
            vocab_set = sorted({tok for doc in tokenized for tok in doc})
            self.vocab = {tok: idx for idx, tok in enumerate(vocab_set)}
            n_docs = len(tokenized)
            df = np.zeros(len(self.vocab), dtype=float)
            for doc in tokenized:
                for tok in set(doc):
                    df[self.vocab[tok]] += 1.0
            self.idf = np.log((1.0 + n_docs) / (1.0 + df)) + 1.0

        X = np.zeros((len(texts), len(self.vocab)), dtype=float)
        for row_idx, doc in enumerate(tokenized):
            if not doc:
                continue
            counts: Dict[int, int] = {}
            for tok in doc:
                idx = self.vocab.get(tok)
                if idx is not None:
                    counts[idx] = counts.get(idx, 0) + 1
            for idx, cnt in counts.items():
                # Sublinear TF * IDF
                X[row_idx, idx] = (1.0 + np.log(cnt)) * self.idf[idx]
            norm = np.linalg.norm(X[row_idx])
            if norm > 0:
                X[row_idx] /= norm
        return X

    def _fit_regressor(self):
        texts = [sample[0] for sample in TRAINING_SAMPLES]
        targets = np.array([[sample[1][t] for t in TRAITS] for sample in TRAINING_SAMPLES], dtype=float)

        X = self._vectorize_tfidf(texts, fit=True)

        # SVD basis for 384-d semantic embedding projection
        _, _, vt = np.linalg.svd(X, full_matrices=False)
        n_comp = min(32, vt.shape[0])
        self.svd_vt = vt[:n_comp]

        # Closed-form Ridge regression with intercept: (X_aug^T X_aug + alpha I) W = X_aug^T Y
        alpha = 0.8
        n_samples, n_features = X.shape
        X_aug = np.hstack([X, np.ones((n_samples, 1))])
        reg = alpha * np.eye(n_features + 1)
        reg[-1, -1] = 0.0  # Do not regularize bias
        W = np.linalg.solve(X_aug.T @ X_aug + reg, X_aug.T @ targets)
        self.ridge_weights = W[:-1]
        self.ridge_bias = W[-1]

    def extract_embedding(self, text: str) -> np.ndarray:
        if not text or not text.strip():
            return np.zeros(384, dtype=float)

        if self.sbert_model is not None:
            try:
                emb = self.sbert_model.encode(text)
                return np.array(emb, dtype=float)
            except Exception:
                pass

        X = self._vectorize_tfidf([text], fit=False)
        dense = (X @ self.svd_vt.T)[0]
        vec = np.zeros(384, dtype=float)
        vec[: len(dense)] = dense
        raw = X[0]
        rem = 384 - len(dense)
        if len(raw) >= rem:
            vec[len(dense):] = raw[:rem]
        else:
            vec[len(dense): len(dense) + len(raw)] = raw
        return vec

    def predict_trait_offsets(self, text_responses: List[str]) -> Dict[str, float]:
        """
        Maps candidate free-text justifications to Big Five trait adjustments (-0.12 to +0.12)
        using the trained n-gram TF-IDF Ridge regressor.
        """
        cleaned = [t.strip() for t in text_responses if t and t.strip()]
        if not cleaned:
            return {trait: 0.0 for trait in TRAITS}

        combined_text = " ".join(cleaned)
        X = self._vectorize_tfidf([combined_text], fit=False)
        if np.sum(np.abs(X)) == 0:
            return {trait: 0.0 for trait in TRAITS}

        preds = (X @ self.ridge_weights + self.ridge_bias)[0]
        clipped = np.clip(preds, -0.12, 0.12)
        return {trait: round(float(clipped[i]), 4) for i, trait in enumerate(TRAITS)}
