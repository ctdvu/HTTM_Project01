"""Deep Learning Prediction Agent (A_DL) wrapping the calibrated MLP neural network service."""
from __future__ import annotations

from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent
from backend.app.ml.dl_predict import dl_risk_model


class DLPredictionAgent(BaseAgent):
    """Autonomous Deep Learning inference agent adhering to Section 6.2 & Section 7.1 contracts."""

    agent_id = "dl_prediction_agent"
    name = "DiabetesPredictionAgent"
    agent_type = AgentType.DL_PREDICTIVE
    version = "diabetes_dl_v1"
    role = "Chạy mô hình Deep Learning (Calibrated MLP 128-64-32, SHA-256 verified) dự đoán nguy cơ đái tháo đường và giải thích đặc trưng"
    capabilities = (
        "calibrated_deep_mlp_inference",
        "sha256_artifact_verification",
        "feature_attribution_explanation",
        "non_diagnostic_research_scoring",
    )

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        features = dict(context.get("validated_features") or context.get("features") or {})
        include_explanation = bool(context.get("include_explanation", True))

        pred = dl_risk_model.predict(features)
        status = str(pred.get("status", "UNAVAILABLE"))
        if status == "OK" and include_explanation:
            pred["explanation"] = dl_risk_model.explain(features)
            pred["what_if"] = dl_risk_model.simulate_what_if(features)

        model_version = str(pred.get("model_version") or dl_risk_model.model_version)
        if status == "OK":
            top_feats = [
                f"{item['feature']} ({item['attribution_weight']})"
                for item in (pred.get("explanation") or {}).get("top_features", [])[:3]
            ]
            summary = (
                f"Dự đoán Deep Learning ({pred['selected_candidate']}): prediction={pred['prediction']}, "
                f"score={pred['score']} (ngưỡng={pred['decision_threshold']}) -> {pred['risk_band']}. "
                f"Đặc trưng đóng góp chính: {', '.join(top_feats)}."
            )
            confidence = 0.90
        else:
            summary = str(pred.get("message") or "Mô hình Deep Learning không thể thực thi.")
            confidence = 0.0

        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status=status,
            summary=summary,
            data=pred,
            evidence=[],
            confidence=confidence,
            actions_taken=[f"dl_predict:{status}", f"model_version:{model_version}"],
            metadata={
                "model_version": model_version,
                "clinical_validation": False,
                "architecture": pred.get("architecture", {}),
            },
            version=model_version,
        )

    def health_info(self) -> dict[str, Any]:
        info = super().health_info()
        info["dl_model"] = dl_risk_model.health_info()
        info["version"] = dl_risk_model.model_version
        return info
