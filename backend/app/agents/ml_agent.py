"""ML Risk Prediction & Glycemic Trend Analytics Agent."""
from __future__ import annotations

from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent
from backend.app.agent.tools import predict_risk, profile_features, tool_get_history
from backend.app.ml.predict import risk_model


def _analyze_glucose_trend(readings: list[dict[str, Any]]) -> dict[str, Any]:
    if not readings:
        return {"count": 0, "trend": "no_data"}
    mg_values: list[float] = []
    for r in readings:
        val = float(r.get("value", 0.0))
        unit = str(r.get("unit", "mg/dL")).lower()
        mg_values.append(round(val * 18.0, 1) if "mmol" in unit else round(val, 1))
    mean_val = round(sum(mg_values) / len(mg_values), 1)
    min_val = min(mg_values)
    max_val = max(mg_values)
    delta = round(mg_values[-1] - mg_values[0], 1) if len(mg_values) >= 2 else 0.0
    if delta >= 10.0:
        trend = "increasing"
        trend_vi = f"Có xu hướng tăng (+{delta} mg/dL qua {len(mg_values)} lần đo)"
    elif delta <= -10.0:
        trend = "decreasing"
        trend_vi = f"Có xu hướng giảm ({delta} mg/dL qua {len(mg_values)} lần đo)"
    else:
        trend = "stable"
        trend_vi = f"Tương đối ổn định (biến thiên {delta:+.1f} mg/dL)"
    return {
        "count": len(mg_values),
        "mean_mg_dl": mean_val,
        "min_mg_dl": min_val,
        "max_mg_dl": max_val,
        "delta_mg_dl": delta,
        "trend": trend,
        "trend_summary": trend_vi,
    }


class MLRiskPredictionAgent(BaseAgent):
    """Predictive ML agent wrapping calibrated GBDT scoring, SHAP proxy attribution, and patient history analytics."""

    agent_id = "ml_risk_prediction_agent"
    name = "ML Risk Prediction & Trend Agent"
    agent_type = AgentType.ML_PREDICTIVE
    role = "Chạy mô hình học máy Calibrated GBDT (SHA-256 verified), giải thích đặc trưng (SHAP proxy) và phân tích xu hướng đường huyết hồ sơ"
    capabilities = (
        "calibrated_gbdt_scoring",
        "permutation_shap_explanation",
        "feature_contract_validation",
        "patient_history_trend_analytics",
    )

    def can_handle(self, context: dict[str, Any]) -> bool:
        norm = str(context.get("message", "")).lower()
        return any(
            k in norm
            for k in (
                "đánh giá hồ sơ",
                "phân tích hồ sơ",
                "dự đoán nguy cơ hồ sơ",
                "mô hình đánh giá",
                "lịch sử chỉ số",
                "xem lịch sử",
                "hồ sơ p-",
                "hồ sơ demo",
            )
        )

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        db = context.get("db")
        parsed = context.get("parsed", {})
        profile_id = parsed.get("profile_id") or context.get("profile_id")
        norm = str(context.get("message", "")).lower()
        wants_ml = any(
            k in norm for k in ("đánh giá hồ sơ", "phân tích hồ sơ", "dự đoán nguy cơ hồ sơ", "mô hình đánh giá", "học máy")
        ) or bool(context.get("force_ml", False))

        history_res = tool_get_history(db, profile_id)
        trend_info = _analyze_glucose_trend(history_res.get("glucose_readings", [])) if history_res.get("status") == "OK" else {}
        actions_taken = [f"get_history:{history_res.get('status', 'UNKNOWN')}"]

        parts: list[str] = []
        if history_res.get("status") == "OK":
            prof = history_res["profile"]
            readings = history_res.get("glucose_readings", [])
            latest = readings[-1] if readings else None
            latest_str = f", lần đo gần nhất {latest['value']} {latest['unit']} ({latest['context']})" if latest else ""
            trend_str = f" | Xu hướng: {trend_info['trend_summary']}" if trend_info.get("trend_summary") else ""
            parts.append(
                f"Hồ sơ mô phỏng {prof['profile_id']} ({prof['full_name']}): Tuổi {prof['age']}, "
                f"Giới tính {prof['gender']}, BMI {prof['bmi']}{latest_str}{trend_str}."
            )
        else:
            parts.append(history_res.get("message", ""))

        ml_res: dict[str, Any] = {}
        status = history_res.get("status", "OK")
        if wants_ml:
            _, feats = profile_features(db, profile_id)
            if feats is None:
                ml_res = {
                    "status": "PROFILE_MISSING",
                    "message": "Vui lòng chọn hồ sơ mô phỏng (P-01..P-05) để chạy mô hình.",
                }
            else:
                ml_res = predict_risk(feats, include_explanation=True)
            actions_taken.append(f"predict_risk:{ml_res.get('status', 'UNKNOWN')}")

            if ml_res.get("status") == "OK":
                top_feats = [
                    f"{item['feature']} ({item['attribution_weight']})"
                    for item in ml_res.get("explanation", {}).get("top_features", [])[:3]
                ]
                parts.append(
                    f"Kết quả mô hình nghiên cứu ({ml_res['selected_candidate']}): Điểm phân loại = {ml_res['score']} "
                    f"(ngưỡng quyết định = {ml_res['decision_threshold']}) -> Nhóm {ml_res['risk_band']}. "
                    f"Đặc trưng đóng góp chính: {', '.join(top_feats)}. Lưu ý: {ml_res['usage_note']}"
                )
            else:
                parts.append(ml_res.get("message", ""))
                status = ml_res.get("status", "DEGRADED")

        confidence = 0.92 if ml_res.get("status") == "OK" else (0.85 if history_res.get("status") == "OK" else 0.3)
        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status=status,
            summary="\n\n".join(p for p in parts if p),
            data={
                "get_history": history_res,
                "predict_risk": ml_res,
                "glucose_trend": trend_info,
            },
            confidence=confidence,
            actions_taken=actions_taken,
            metadata={"model_info": risk_model.health_info()},
        )

    def health_info(self) -> dict[str, Any]:
        info = super().health_info()
        info["ml_model"] = risk_model.health_info()
        return info
