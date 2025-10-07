from __future__ import annotations

import os
import joblib
from dataclasses import dataclass
from typing import Tuple, Dict, Tuple as TupleType
import time

from ..utils.preprocess import preprocess_email_text


class ModelNotLoadedError(RuntimeError):
    pass


@dataclass
class ModelArtifacts:
    model: object
    vectorizer: object


def _default_artifact_paths() -> Tuple[str, str]:
    base_dir = os.path.dirname(os.path.dirname(__file__))
    model_path = os.path.join(base_dir, "model.pkl")
    vectorizer_path = os.path.join(base_dir, "vectorizer.pkl")
    return model_path, vectorizer_path


def _load_pickle(path: str) -> object:
    # Artifacts are saved with joblib; use joblib.load for compatibility
    return joblib.load(path)


class PredictionService:
    def __init__(self, model_path: str | None = None, vectorizer_path: str | None = None) -> None:
        self.model_path, self.vectorizer_path = (model_path, vectorizer_path) if model_path and vectorizer_path else _default_artifact_paths()
        self._artifacts: ModelArtifacts | None = None
        # In-memory repetition tracker: cleaned_text -> (count, last_seen_ts)
        self._recent_counts: Dict[str, TupleType[int, float]] = {}
        self._repeat_spam_threshold: int = 2  # classify as spam on 2nd+ repeat within window
        self._repeat_window_seconds: int = 600  # 10 minutes window
        self._max_cache_entries: int = 1000

    def _ensure_loaded(self) -> None:
        if self._artifacts is not None:
            return
        model_path, vectorizer_path = self.model_path, self.vectorizer_path
        if not (os.path.exists(model_path) and os.path.exists(vectorizer_path)):
            raise ModelNotLoadedError("Model artifacts not found. Please train the model and place model.pkl and vectorizer.pkl in backend/.")
        model = _load_pickle(model_path)
        vectorizer = _load_pickle(vectorizer_path)
        self._artifacts = ModelArtifacts(model=model, vectorizer=vectorizer)

    def _update_repetition_counter(self, cleaned_text: str) -> int:
        now = time.time()
        count, last_ts = self._recent_counts.get(cleaned_text, (0, 0.0))
        if last_ts and (now - last_ts) > self._repeat_window_seconds:
            count = 0
        count += 1
        self._recent_counts[cleaned_text] = (count, now)
        # Evict oldest entries if cache grows too large (simple size cap)
        if len(self._recent_counts) > self._max_cache_entries:
            # Remove arbitrary ~10% of items
            for i, k in enumerate(list(self._recent_counts.keys())):
                del self._recent_counts[k]
                if i >= max(1, self._max_cache_entries // 10):
                    break
        return count

    def predict(self, text: str) -> Tuple[str, float]:
        self._ensure_loaded()
        assert self._artifacts is not None
        cleaned = preprocess_email_text(text)
        repeat_count = self._update_repetition_counter(cleaned)
        X = self._artifacts.vectorizer.transform([cleaned])
        proba = getattr(self._artifacts.model, "predict_proba", None)
        if proba is not None:
            probs = proba(X)[0]
            # Assume binary [ham, spam] or [spam, ham] - we derive by class_ mapping
            classes = getattr(self._artifacts.model, "classes_", [0, 1])
            class_to_idx = {c: i for i, c in enumerate(classes)}
            spam_index = class_to_idx.get(1, 1)
            spam_confidence = float(probs[spam_index])
            label = "Spam" if spam_confidence >= 0.5 else "Ham"
            confidence = spam_confidence if label == "Spam" else float(1.0 - spam_confidence)
            # Repetition heuristic: if same text seen repeatedly in a short window, mark as spam
            if repeat_count >= self._repeat_spam_threshold:
                label = "Spam"
                confidence = max(confidence, 0.9)
            return label, confidence
        # Fallback: use decision function or predict
        predict = getattr(self._artifacts.model, "predict", None)
        if predict is None:
            raise RuntimeError("Model does not support predict or predict_proba")
        pred = predict(X)[0]
        label = "Spam" if int(pred) == 1 else "Ham"
        if repeat_count >= self._repeat_spam_threshold:
            label = "Spam"
            return label, 0.9
        return label, 0.5






