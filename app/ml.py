from __future__ import annotations

from dataclasses import dataclass

import joblib

from pathlib import Path

from app.config import get_settings
from app.preprocessing import extract_keywords


@dataclass
class PredictionResult:
    label: str
    category: str
    severity: float
    confidence: float


class ModelService:
    def __init__(self) -> None:
        self.bundle = None
        self.version = "v0.1.0"
        settings = get_settings()
        self.model_file = Path(settings.model_dir) / "logwise_model.joblib"
        self.model_version_file = Path(settings.model_dir) / "model_version.txt"
        self._load()

    def _load(self) -> None:
        if self.model_file.exists():
            self.bundle = joblib.load(self.model_file)
        if self.model_version_file.exists():
            self.version = self.model_version_file.read_text(encoding="utf-8").strip()

    def reload(self) -> None:
        self._load()

    def predict(self, cleaned_log: str) -> PredictionResult:
        if self.bundle is not None:
            clf = self.bundle["label_model"]
            cat_model = self.bundle["category_model"]
            vectorizer = self.bundle["vectorizer"]
            X = vectorizer.transform([cleaned_log])
            label = clf.predict(X)[0]
            category = cat_model.predict(X)[0]
            if hasattr(clf, "predict_proba"):
                probs = clf.predict_proba(X)[0]
                confidence = float(max(probs))
            else:
                confidence = 0.75
            severity = self._severity_from_text(cleaned_log, label, confidence)
            return PredictionResult(label=label, category=category, severity=severity, confidence=confidence)

        return self._heuristic_predict(cleaned_log)

    def _heuristic_predict(self, text: str) -> PredictionResult:
        keywords = extract_keywords(text)
        label = "anomaly" if any(x in keywords for x in ["error", "failed", "warning", "timeout", "cpu", "memory"]) else "normal"

        if "database" in text or "timeout" in text:
            category = "database_issue"
        elif "network" in text:
            category = "network_issue"
        elif "memory" in text:
            category = "memory_issue"
        elif "auth" in text or "login" in text:
            category = "authentication_issue"
        elif "cpu" in text or "pod" in text or "node" in text:
            category = "infrastructure_issue"
        else:
            category = "unknown"

        confidence = 0.55 if label == "anomaly" else 0.8
        severity = self._severity_from_text(text, label, confidence)
        return PredictionResult(label=label, category=category, severity=severity, confidence=confidence)

    @staticmethod
    def _severity_from_text(text: str, label: str, confidence: float) -> float:
        if label == "normal":
            return round(0.1 * confidence, 3)
        boost = 0.25 if any(k in text for k in ["critical", "panic", "outage"]) else 0.0
        return round(min(1.0, confidence + boost), 3)
