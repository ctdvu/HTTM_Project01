"""Patient Data Agent (A_data): Deterministic validation, type checking, normalization & consistency checks."""
from __future__ import annotations

from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent

REQUIRED_MODEL_FEATURES = (
    "age",
    "gender",
    "bmi",
    "hypertension",
    "heart_disease",
    "smoking_history",
)

VALID_SMOKING_VALUES = {
    "never": "never",
    "no info": "No Info",
    "unknown": "No Info",
    "former": "former",
    "current": "current",
    "ever": "ever",
    "not current": "not current",
}


def _to_float(value: Any, field_name: str, errors: list[dict[str, str]]) -> float | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        errors.append(
            {
                "field": field_name,
                "code": "INVALID_TYPE",
                "message": f"Trường '{field_name}' phải là kiểu số hợp lệ (nhận được: {value!r}).",
            }
        )
        return None


def _to_binary_flag(value: Any, field_name: str, errors: list[dict[str, str]]) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)) and value in (0, 1, 0.0, 1.0):
        return int(value)
    norm = str(value).strip().lower()
    if norm in ("1", "true", "yes", "có", "co"):
        return 1
    if norm in ("0", "false", "no", "không", "khong"):
        return 0
    errors.append(
        {
            "field": field_name,
            "code": "INVALID_BINARY_FLAG",
            "message": f"Trường nhị phân '{field_name}' phải là 0/1 hoặc true/false (nhận được: {value!r}).",
        }
    )
    return None


class PatientDataAgent(BaseAgent):
    """Deterministic agent validating raw patient features, types, physiological bounds, and unit consistency."""

    agent_id = "patient_data_agent"
    name = "Patient Data Agent"
    agent_type = AgentType.PATIENT_DATA
    version = "1.0.0"
    role = "Kiểm tra kiểu dữ liệu, giá trị thiếu, khoảng sinh lý và chuẩn hóa đặc trưng bệnh nhân trước suy luận DL/ML/Rule"
    capabilities = (
        "schema_type_validation",
        "physiological_range_checks",
        "bmi_auto_derivation",
        "glucose_unit_normalization",
        "missing_feature_reporting",
    )

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        raw_features = dict(context.get("features") or {})
        parsed = dict(context.get("parsed") or {})
        profile = dict(context.get("profile_snapshot") or {})
        require_model_contract = bool(context.get("require_model_contract", False))

        # Merge raw features with profile snapshot and parsed text measurements (explicit features take priority)
        merged: dict[str, Any] = {}
        merged.update(profile)
        for k in ("weight_kg", "height_cm", "glucose_value", "glucose_unit", "glucose_context", "hba1c_value", "hba1c_unit"):
            if parsed.get(k) is not None and merged.get(k) is None:
                merged[k] = parsed[k]
        for k, v in raw_features.items():
            if v is not None and str(v).strip() != "":
                merged[k] = v

        errors: list[dict[str, str]] = []
        warnings: list[str] = []
        normalized: dict[str, Any] = {}

        # 1. Numeric demographics & anthropometrics
        age = _to_float(merged.get("age"), "age", errors)
        if age is not None:
            if age < 0 or age > 120:
                errors.append({"field": "age", "code": "OUT_OF_RANGE", "message": f"Tuổi ({age}) nằm ngoài khoảng sinh lý [0, 120]."})
            elif require_model_contract and age < 18:
                errors.append({"field": "age", "code": "OUT_OF_ADULT_CONTRACT", "message": f"Mô hình DL/ML chỉ áp dụng cho người trưởng thành (>= 18 tuổi, nhận được: {age})."})
            else:
                normalized["age"] = round(age, 1)

        height_cm = _to_float(merged.get("height_cm"), "height_cm", errors)
        if height_cm is not None:
            if not (80.0 <= height_cm <= 250.0):
                errors.append({"field": "height_cm", "code": "OUT_OF_RANGE", "message": f"Chiều cao ({height_cm} cm) nằm ngoài khoảng hợp lệ [80, 250] cm."})
            else:
                normalized["height_cm"] = round(height_cm, 2)

        weight_kg = _to_float(merged.get("weight_kg"), "weight_kg", errors)
        if weight_kg is not None:
            if not (20.0 <= weight_kg <= 300.0):
                errors.append({"field": "weight_kg", "code": "OUT_OF_RANGE", "message": f"Cân nặng ({weight_kg} kg) nằm ngoài khoảng hợp lệ [20, 300] kg."})
            else:
                normalized["weight_kg"] = round(weight_kg, 2)

        bmi = _to_float(merged.get("bmi"), "bmi", errors)
        if bmi is None and normalized.get("weight_kg") is not None and normalized.get("height_cm") is not None:
            h_m = normalized["height_cm"] / 100.0
            bmi = round(normalized["weight_kg"] / (h_m * h_m), 2)
            warnings.append(f"Tự động tính BMI = {bmi} kg/m² từ cân nặng và chiều cao.")
        if bmi is not None:
            if not (10.0 <= bmi <= 80.0):
                errors.append({"field": "bmi", "code": "OUT_OF_RANGE", "message": f"BMI ({bmi}) nằm ngoài khoảng sinh lý [10, 80] kg/m²."})
            else:
                normalized["bmi"] = round(bmi, 2)
                if normalized.get("weight_kg") and normalized.get("height_cm"):
                    derived_bmi = round(normalized["weight_kg"] / ((normalized["height_cm"] / 100.0) ** 2), 2)
                    if abs(derived_bmi - normalized["bmi"]) > 2.5:
                        warnings.append(
                            f"BMI nhập ({normalized['bmi']}) lệch đáng kể so với BMI tính từ chiều cao/cân nặng ({derived_bmi})."
                        )

        # 2. Categorical & binary features
        gender_raw = merged.get("gender")
        if gender_raw is not None and str(gender_raw).strip() != "":
            g_norm = str(gender_raw).strip().lower()
            if g_norm in ("male", "nam", "m"):
                normalized["gender"] = "Male"
            elif g_norm in ("female", "nữ", "nu", "f"):
                normalized["gender"] = "Female"
            elif g_norm in ("other", "khác", "khac"):
                normalized["gender"] = "Other"
            else:
                errors.append({"field": "gender", "code": "INVALID_CATEGORY", "message": f"Giới tính không hợp lệ: {gender_raw!r}."})

        htn = _to_binary_flag(merged.get("hypertension"), "hypertension", errors)
        if htn is not None:
            normalized["hypertension"] = htn

        heart = _to_binary_flag(merged.get("heart_disease"), "heart_disease", errors)
        if heart is not None:
            normalized["heart_disease"] = heart

        smoke_raw = merged.get("smoking_history")
        if smoke_raw is not None and str(smoke_raw).strip() != "":
            s_key = str(smoke_raw).strip().lower()
            if s_key in VALID_SMOKING_VALUES:
                normalized["smoking_history"] = VALID_SMOKING_VALUES[s_key]
            else:
                warnings.append(f"Giá trị smoking_history='{smoke_raw}' không chuẩn, ánh xạ về 'No Info'.")
                normalized["smoking_history"] = "No Info"

        # 3. Optional lab measurements (Glucose & HbA1c)
        glucose_val = _to_float(merged.get("glucose_value"), "glucose_value", errors)
        glucose_unit = merged.get("glucose_unit")
        if glucose_val is not None:
            if not glucose_unit:
                errors.append(
                    {
                        "field": "glucose_unit",
                        "code": "MISSING_UNIT",
                        "message": "Đã nhập giá trị đường huyết nhưng thiếu đơn vị (mmol/L hoặc mg/dL).",
                    }
                )
            else:
                u_norm = str(glucose_unit).strip().lower()
                if u_norm in ("mmol/l", "mmol"):
                    mg_dl = round(glucose_val * 18.0, 1)
                    mmol_l = round(glucose_val, 2)
                elif u_norm in ("mg/dl", "mg"):
                    mg_dl = round(glucose_val, 1)
                    mmol_l = round(glucose_val / 18.0, 2)
                else:
                    mg_dl = None
                    mmol_l = None
                    errors.append(
                        {
                            "field": "glucose_unit",
                            "code": "UNSUPPORTED_UNIT",
                            "message": f"Đơn vị đường huyết không được hỗ trợ: {glucose_unit!r} (chỉ hỗ trợ mmol/L hoặc mg/dL).",
                        }
                    )
                if mg_dl is not None:
                    if not (20.0 <= mg_dl <= 1000.0):
                        errors.append(
                            {
                                "field": "glucose_value",
                                "code": "OUT_OF_RANGE",
                                "message": f"Giá trị đường huyết ({mg_dl} mg/dL) ngoài khoảng sinh lý [20, 1000] mg/dL.",
                            }
                        )
                    else:
                        normalized["glucose_value"] = glucose_val
                        normalized["glucose_unit"] = "mmol/l" if "mmol" in u_norm else "mg/dl"
                        normalized["glucose_mg_dl"] = mg_dl
                        normalized["glucose_mmol_l"] = mmol_l
                        normalized["glucose_context"] = str(merged.get("glucose_context") or "fasting").lower()

        hba1c_val = _to_float(merged.get("hba1c_value"), "hba1c_value", errors)
        if hba1c_val is not None:
            hba1c_unit = str(merged.get("hba1c_unit") or "%").strip().lower()
            if hba1c_unit not in ("%", "mmol/mol"):
                errors.append(
                    {
                        "field": "hba1c_unit",
                        "code": "UNSUPPORTED_UNIT",
                        "message": f"Đơn vị HbA1c không được hỗ trợ: {hba1c_unit!r} (chỉ hỗ trợ % hoặc mmol/mol).",
                    }
                )
            elif hba1c_unit == "%" and not (3.0 <= hba1c_val <= 20.0):
                errors.append(
                    {
                        "field": "hba1c_value",
                        "code": "OUT_OF_RANGE",
                        "message": f"HbA1c ({hba1c_val}%) nằm ngoài khoảng sinh lý [3.0, 20.0]%.",
                    }
                )
            elif hba1c_unit == "mmol/mol" and not (9.0 <= hba1c_val <= 200.0):
                errors.append(
                    {
                        "field": "hba1c_value",
                        "code": "OUT_OF_RANGE",
                        "message": f"HbA1c ({hba1c_val} mmol/mol) nằm ngoài khoảng sinh lý [9, 200] mmol/mol.",
                    }
                )
            else:
                normalized["hba1c_value"] = round(hba1c_val, 2)
                normalized["hba1c_unit"] = hba1c_unit

        # 4. Model contract completeness check
        missing_model_features = [col for col in REQUIRED_MODEL_FEATURES if normalized.get(col) is None]
        if require_model_contract and missing_model_features:
            errors.append(
                {
                    "field": "features",
                    "code": "MISSING_REQUIRED_FEATURES",
                    "message": f"Thiếu đặc trưng bắt buộc cho mô hình dự đoán DL/ML: {', '.join(missing_model_features)}.",
                }
            )

        is_valid = len(errors) == 0
        status = "OK" if is_valid else "VALIDATION_ERROR"
        actions = [
            f"validated_fields:{len(normalized)}",
            f"errors:{len(errors)}",
            f"missing_model_features:{len(missing_model_features)}",
        ]
        summary = (
            f"Dữ liệu bệnh nhân hợp lệ ({len(normalized)} trường chuẩn hóa; sẵn sàng suy luận DL/ML={len(missing_model_features) == 0})."
            if is_valid
            else "Kiểm tra dữ liệu không đạt: " + "; ".join(e["message"] for e in errors)
        )
        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status=status,
            summary=summary,
            data={
                "valid": is_valid,
                "model_contract_ready": is_valid and len(missing_model_features) == 0,
                "validated_features": normalized,
                "missing_features": missing_model_features,
                "errors": errors,
                "warnings": warnings,
            },
            confidence=1.0 if is_valid else 0.0,
            actions_taken=actions,
            metadata={"required_model_features": list(REQUIRED_MODEL_FEATURES)},
        )
