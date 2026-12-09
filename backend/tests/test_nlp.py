import numpy as np
from backend.app.nlp.embeddings import NLPFeatureExtractor, TRAITS


def test_nlp_extractor_trained_signal():
    extractor = NLPFeatureExtractor()

    pos_emb = extractor.extract_embedding("I verified regression tests and documented the checklist.")
    assert pos_emb.shape == (384,)
    assert np.linalg.norm(pos_emb) > 0.0

    empty_offsets = extractor.predict_trait_offsets([])
    assert all(empty_offsets[t] == 0.0 for t in TRAITS)

    conscientious_offsets = extractor.predict_trait_offsets([
        "I verified regression test logs, documented the root cause, and followed the release checklist carefully."
    ])
    low_consc_offsets = extractor.predict_trait_offsets([
        "I skipped full testing and rushed a silent patch hoping nobody would notice."
    ])

    assert conscientious_offsets["Conscientiousness"] > 0.0
    assert low_consc_offsets["Conscientiousness"] < 0.0
    assert conscientious_offsets["Conscientiousness"] > low_consc_offsets["Conscientiousness"]
