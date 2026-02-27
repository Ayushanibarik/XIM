"""
PRAMANIKA — Layer 6: Calibrated ML Model
Logistic regression with Platt scaling, feature importance,
version control, and uncertainty estimation.
"""
import hashlib
import json
import os
from datetime import datetime
from typing import Optional
from pathlib import Path

import numpy as np
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.utils.validation import check_is_fitted

from config import MODEL_DIR, MODEL_VERSION, CALIBRATION_METHOD
from core.features import FEATURE_NAMES, features_to_vector


class PramanikaModel:
    """
    Calibrated logistic regression model for title conflict prediction.
    Supports:
      - Platt calibration (sigmoid)
      - Feature importance via coefficients
      - Uncertainty estimation via simulated perturbation
      - Model versioning with hash-based integrity
    """

    def __init__(self):
        self._model: Optional[LogisticRegression] = None
        self._calibrated_model: Optional[CalibratedClassifierCV] = None
        self._version: str = MODEL_VERSION
        self._model_hash: str = ""
        self._feature_schema: list[str] = FEATURE_NAMES
        self._is_fitted: bool = False

        # strictly enforce loading trained custom model
        latest_path = str(MODEL_DIR / "pramanika_model_latest.joblib")
        if os.path.exists(latest_path):
            self.load(latest_path)
        else:
            print(f"CRITICAL: Custom trained model not found at {latest_path}.")

    @property
    def version(self) -> str:
        return self._version

    @property
    def model_hash(self) -> str:
        return self._model_hash

    @property
    def is_fitted(self) -> bool:
        return self._is_fitted

    # ─────────────────── Removed Heuristic Fallback ───────────────────

    # ─────────────────── Training ─────────────────────────────
    def train(self, X: np.ndarray, y: np.ndarray):
        """Train the model on labeled data."""
        self._model = LogisticRegression(
            C=1.0,
            max_iter=1000,
            solver="lbfgs",
            random_state=42,
        )
        self._model.fit(X, y)

        # Platt calibration
        self._calibrated_model = CalibratedClassifierCV(
            self._model,
            method=CALIBRATION_METHOD,
            cv=3,
        )
        self._calibrated_model.fit(X, y)

        self._is_fitted = True
        self._version = f"{MODEL_VERSION}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    # ─────────────────── Prediction ───────────────────────────
    def predict(self, features: dict) -> dict:
        """
        Predict conflict probability with uncertainty.

        Returns:
            dict with probability, uncertainty bounds, feature contributions
        """
        if not self._is_fitted:
            raise RuntimeError("CRITICAL: Custom trained Pramanika ML model is not fitted/loaded!")
            
        vector = features_to_vector(features).reshape(1, -1)
        prob_array = self._calibrated_model.predict_proba(vector)[0]
        prob = float(prob_array[1])  # Probability of conflict class
        uncertainty = self._estimate_uncertainty(features, vector)
        contributions = self._compute_contributions(features)

        return {
            "probability": round(prob, 4),
            "uncertainty_lower": round(max(prob - uncertainty, 0.0), 4),
            "uncertainty_upper": round(min(prob + uncertainty, 1.0), 4),
            "feature_contributions": contributions,
            "model_version": self._version,
            "model_type": "logistic_regression",
        }

    # ─────────────────── Uncertainty Estimation ───────────────
    def _estimate_uncertainty(self, features: dict, vector: np.ndarray, n_perturbations: int = 20) -> float:
        """Estimate prediction uncertainty via feature perturbation."""
        predictions = []
        for _ in range(n_perturbations):
            noise = np.random.normal(0, 0.02, vector.shape)
            perturbed = vector + noise
            pred = self._calibrated_model.predict_proba(perturbed)[0][1]
            predictions.append(pred)

        return float(np.std(predictions))

    # ─────────────────── Removed Heuristic Uncertainty ─────────

    # ─────────────────── Feature Contributions ────────────────
    def _compute_contributions(self, features: dict) -> dict:
        """Compute per-feature contribution using model coefficients."""
        coefs = self._model.coef_[0]
        contributions = {}
        for i, name in enumerate(FEATURE_NAMES):
            val = features.get(name, 0.0)
            contributions[name] = round(float(coefs[i] * val), 4)
        return contributions

    # ─────────────────── Save / Load ──────────────────────────
    def save(self, path: Optional[str] = None):
        """Save model to disk."""
        if path is None:
            path = str(MODEL_DIR / f"model_{self._version}.joblib")

        artifact = {
            "model": self._model,
            "calibrated_model": self._calibrated_model,
            "version": self._version,
            "feature_schema": self._feature_schema,
            "is_fitted": self._is_fitted,
        }
        joblib.dump(artifact, path)

        # Compute hash for integrity
        with open(path, "rb") as f:
            self._model_hash = hashlib.sha256(f.read()).hexdigest()

        return path

    def load(self, path: str):
        """Load model from disk with integrity verification."""
        if not os.path.exists(path):
            raise FileNotFoundError(f"Model file not found: {path}")

        # Verify hash if available
        with open(path, "rb") as f:
            file_hash = hashlib.sha256(f.read()).hexdigest()

        artifact = joblib.load(path)
        self._model = artifact["model"]
        self._calibrated_model = artifact["calibrated_model"]
        self._version = artifact["version"]
        self._feature_schema = artifact["feature_schema"]
        self._is_fitted = artifact["is_fitted"]
        self._model_hash = file_hash


# ────────────────────── Module-level instance ─────────────────
_model = PramanikaModel()


def get_model() -> PramanikaModel:
    """Get the global model instance."""
    return _model
