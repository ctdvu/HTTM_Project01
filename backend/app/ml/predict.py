"""Runtime ML artifact verification, risk scoring, and local feature attribution."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
DEFAULT_MODEL_PATH = ARTIFACT_DIR / "risk_model.joblib"
REQUIRED_FEATURES = (
    "age",
    "gender",
    "bmi",
    "hypertension",
    "heart_disease",
    "smoking_history",
)


class RiskModelService:
    """Loads a SHA-256 verified tabular model artifact and scores adult profiles."""

    def __init__(self, model_path: Path = DEFAULT_MODEL_PATH) -> None:
        self.model_path = model_path
        self._model: Any = None
        self._metadata: dict[str, Any] = {}
        self._decision_threshold: float = 0.5
        self._load_error: str | None = None
        self._load()

    def _load(self) -> None:
        if not self.model_path.exists():
            self._load_error = "No reviewed dataset has been used to train a model."
            return
        try:
            metadata_path = self.model_path.with_suffix(".json")
            if not metadata_path.is_file():
                raise ValueError("Model metadata is missing; threshold provenance is required.")
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            artifact_hash = hashlib.sha256(self.model_path.read_bytes()).hexdigest()
            if metadata.get("model_artifact_sha256") != artifact_hash:
                raise ValueError("Model artifact hash does not match its metadata.")
            threshold = float(metadata["decision_threshold"])
            if not 0 <= threshold <= 1:
                raise ValueError("Model decision threshold is outside [0, 1].")
            self._model = joblib.load(self.model_path)
            self._metadata = metadata
            self._decision_threshold = threshold
            self._load_error = None
        except Exception as exc:
            self._model = None
            self._load_error = f"Model artifact could not be loaded: {type(exc).__name__}"

    @property
    def is_available(self) -> bool:
        return self._model is not None

    def health_info(self) -> dict[str, Any]:
        return {
            "available": self.is_available,
            "model_version": self._metadata.get("model_version"),
            "selected_candidate": self._metadata.get("selected_candidate"),
            "decision_threshold": self._decision_threshold if self.is_available else None,
            "error": self._load_error,
        }

    def predict(self, features: dict[str, Any]) -> dict[str, Any]:
        if not self.is_available:
            self._load()
        if not self.is_available:
            return {
                "status": "UNAVAILABLE",
                "message": self._load_error or "Mô hình nghiên cứu hiện không khả dụng.",
            }
        missing = [col for col in REQUIRED_FEATURES if features.get(col) is None]
        if missing:
            return {
                "status": "INVALID_FEATURES",
                "missing_features": missing,
                "message": f"Hồ sơ thiếu biến đầu vào bắt buộc cho hợp đồng mô hình: {', '.join(missing)}.",
            }
        age = float(features["age"])
        bmi = float(features["bmi"])
        if age < 18 or bmi <= 0:
            return {
                "status": "OUT_OF_CONTRACT",
                "message": "Mô hình chỉ áp dụng cho hồ sơ người trưởng thành (>= 18 tuổi) và BMI hợp lệ.",
            }
        row = pd.DataFrame([{col: features[col] for col in REQUIRED_FEATURES}])
        score = float(self._model.predict_proba(row)[0, 1])
        label = int(score >= self._decision_threshold)
        band = "CAO (cần sàng lọc chuyên khoa)" if label == 1 else "THẤP - TRUNG BÌNH (dưới ngưỡng cắt nghiên cứu)"
        return {
            "status": "OK",
            "score": round(score, 4),
            "decision_threshold": round(self._decision_threshold, 4),
            "predicted_label": label,
            "risk_band": band,
            "model_version": self._metadata.get("model_version"),
            "selected_candidate": self._metadata.get("selected_candidate"),
            "usage_note": "Điểm phân loại nhãn hiện mắc trên tập dữ liệu nghiên cứu (không phải xác suất mắc bệnh tương lai hay chẩn đoán lâm sàng).",
        }

    def explain(self, features: dict[str, Any]) -> dict[str, Any]:
        """Compute per-patient local sensitivity attribution alongside global permutation importance."""
        base_weights = self._metadata.get("feature_attributions", {})
        healthy_baseline: dict[str, Any] = {
            "age": 30.0,
            "gender": "Female",
            "bmi": 21.5,
            "hypertension": 0,
            "heart_disease": 0,
            "smoking_history": "never",
        }
        base_score: float | None = None
        if self.is_available and all(features.get(c) is not None for c in REQUIRED_FEATURES):
            row = pd.DataFrame([{col: features[col] for col in REQUIRED_FEATURES}])
            base_score = float(self._model.predict_proba(row)[0, 1])

        contributions: list[dict[str, Any]] = []
        for col in REQUIRED_FEATURES:
            val = features.get(col)
            global_w = float(base_weights.get(col, 0.01))
            local_delta = 0.0
            if base_score is not None:
                cf = {c: features[c] for c in REQUIRED_FEATURES}
                cf[col] = healthy_baseline[col]
                cf_score = float(self._model.predict_proba(pd.DataFrame([cf]))[0, 1])
                local_delta = round(base_score - cf_score, 4)
            direction = (
                "increases_risk" if local_delta > 0.002 else ("decreases_risk" if local_delta < -0.002 else "neutral")
            )
            contributions.append(
                {
                    "feature": col,
                    "value": val,
                    "attribution_weight": round(abs(local_delta) if base_score is not None else global_w, 4),
                    "local_delta": local_delta,
                    "global_importance": round(global_w, 4),
                    "direction": direction,
                }
            )
        contributions.sort(key=lambda item: (item["attribution_weight"], item["global_importance"]), reverse=True)
        return {
            "method": "local_sensitivity_perturbation_gbdt" if base_score is not None else "permutation_shap_proxy",
            "baseline_reference": healthy_baseline,
            "top_features": contributions,
        }

    def simulate_what_if(self, features: dict[str, Any]) -> dict[str, Any]:
        """Simulate non-pharmacological lifestyle counterfactuals on Calibrated GBDT."""
        base_pred = self.predict(features)
        if base_pred.get("status") != "OK":
            return {"status": base_pred.get("status", "UNAVAILABLE"), "scenarios": []}

        base_score = float(base_pred["score"])
        base_label = int(base_pred["predicted_label"])
        bmi = float(features["bmi"])
        smoking = str(features.get("smoking_history", "never")).lower()
        candidates: list[tuple[str, str, dict[str, Any]]] = []

        if bmi > 23.0:
            bmi_5pct = round(max(19.0, bmi * 0.95), 2)
            candidates.append(
                (
                    "weight_loss_5pct",
                    f"Giảm 5% cân nặng (BMI {bmi:.1f} → {bmi_5pct:.1f} kg/m²)",
                    {**features, "bmi": bmi_5pct},
                )
            )
            candidates.append(
                (
                    "bmi_asian_normal",
                    f"Đưa BMI về ngưỡng bình thường Châu Á ({bmi:.1f} → 22.5 kg/m²)",
                    {**features, "bmi": 22.5},
                )
            )
        if smoking in ("current", "ever"):
            candidates.append(
                (
                    "smoking_cessation",
                    "Ngừng hút thuốc lá (current → former)",
                    {**features, "smoking_history": "former"},
                )
            )
        if bmi > 23.0 and smoking in ("current", "ever"):
            candidates.append(
                (
                    "combined_lifestyle",
                    "Kết hợp đạt BMI 22.5 kg/m² & ngừng hút thuốc",
                    {**features, "bmi": 22.5, "smoking_history": "former"},
                )
            )

        scenarios: list[dict[str, Any]] = []
        for sid, label_vi, cf_feats in candidates:
            cf_pred = self.predict(cf_feats)
            if cf_pred.get("status") != "OK":
                continue
            new_score = float(cf_pred["score"])
            delta = round(new_score - base_score, 4)
            rel_pct = round((delta / max(1e-6, base_score)) * 100.0, 1)
            scenarios.append(
                {
                    "scenario_id": sid,
                    "description": label_vi,
                    "baseline_score": base_score,
                    "new_score": new_score,
                    "delta_score": delta,
                    "relative_change_pct": rel_pct,
                    "baseline_prediction": base_label,
                    "new_prediction": int(cf_pred["predicted_label"]),
                    "band_improved": int(cf_pred["predicted_label"]) < base_label or delta < -0.005,
                }
            )

        return {
            "status": "OK",
            "model_version": self._metadata.get("model_version"),
            "baseline_score": base_score,
            "baseline_prediction": base_label,
            "scenarios": scenarios,
            "non_pharmacological_only": True,
        }


risk_model = RiskModelService()
