"""Deterministic and model-backed tools exposed to the GlucoSense AI StateGraph."""
from __future__ import annotations

from typing import Any

from backend.app.clinical.rules import classify_lab
from backend.app.clinical.screening import screen_risk
from backend.app.database.demo_store import get_history, get_profile
from backend.app.ml.predict import risk_model
from backend.app.rag.retriever import knowledge_base
from kb_graph import knowledge_graph


def calculate_bmi(weight_kg: float, height_cm: float) -> dict[str, Any]:
    if weight_kg <= 0 or height_cm <= 0:
        return {"status": "INVALID_INPUT", "message": "Cân nặng và chiều cao phải lớn hơn 0."}
    height_m = height_cm / 100.0
    bmi_val = round(weight_kg / (height_m * height_m), 2)
    if bmi_val < 18.5:
        asian_cat = "Thiếu cân (< 18,5 kg/m²)"
    elif bmi_val < 23.0:
        asian_cat = "Bình thường (18,5 - 22,9 kg/m² theo chuẩn Châu Á)"
    elif bmi_val < 25.0:
        asian_cat = "Thừa cân (23,0 - 24,9 kg/m² theo chuẩn Châu Á)"
    elif bmi_val < 30.0:
        asian_cat = "Béo phì độ I (25,0 - 29,9 kg/m² theo chuẩn Châu Á)"
    else:
        asian_cat = "Béo phì độ II (>= 30,0 kg/m²)"
    return {
        "status": "OK",
        "bmi": bmi_val,
        "unit": "kg/m2",
        "category_asian": asian_cat,
    }


def predict_risk(features: dict[str, Any], include_explanation: bool = False) -> dict[str, Any]:
    result = risk_model.predict(features)
    if include_explanation and result.get("status") == "OK":
        result["explanation"] = risk_model.explain(features)
    return result


def search_kb(query: str, topic: str | None = None, top_k: int = 5) -> dict[str, Any]:
    return knowledge_base.search(query=query, topic=topic, top_k=top_k)


def query_kb_graph(query: str, top_k: int = 5) -> dict[str, Any]:
    return knowledge_graph.search_graph(query=query, top_k=top_k)


def tool_get_history(db: Any, profile_id: str | None) -> dict[str, Any]:
    return get_history(db, profile_id)


def profile_features(db: Any, profile_id: str | None) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    profile = get_profile(db, profile_id)
    if profile is None:
        return None, None
    features = {
        "age": profile.get("age"),
        "gender": profile.get("gender"),
        "bmi": profile.get("bmi"),
        "hypertension": profile.get("hypertension"),
        "heart_disease": profile.get("heart_disease"),
        "smoking_history": profile.get("smoking_history"),
    }
    return profile, features


__all__ = [
    "calculate_bmi",
    "classify_lab",
    "predict_risk",
    "profile_features",
    "query_kb_graph",
    "screen_risk",
    "search_kb",
    "tool_get_history",
]
