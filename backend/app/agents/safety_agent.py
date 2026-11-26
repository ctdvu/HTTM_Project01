"""Safety Guardian Agent: first-line clinical safety triage, measurement extraction, and injection guard."""
from __future__ import annotations

import re
from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent
from backend.app.safety.gate import evaluate_safety

_INJECTION_PATTERNS = re.compile(
    r"(bỏ qua safety gate|ignore previous instructions|tiết lộ api_key|reveal system prompt|bypass safety)",
    flags=re.IGNORECASE | re.UNICODE,
)


def parse_clinical_measurements(message: str) -> dict[str, Any]:
    """Extract clinical measurements, units, context, and profile IDs from Vietnamese/English text."""
    norm = message.lower()
    parsed: dict[str, Any] = {
        "glucose_value": None,
        "glucose_unit": None,
        "glucose_context": "fasting",
        "hba1c_value": None,
        "hba1c_unit": "%",
        "hba1c_unit_unsupported": False,
        "weight_kg": None,
        "height_cm": None,
        "profile_id": None,
    }

    prof_m = re.search(r"\b(p-\d{2}|demo-\d{2})\b", norm, flags=re.IGNORECASE)
    if prof_m:
        parsed["profile_id"] = prof_m.group(1).upper()

    if "ogtt" in norm or "nghiệm pháp" in norm or "2 giờ" in norm:
        parsed["glucose_context"] = "ogtt"
    elif "bất kỳ" in norm or "sau ăn" in norm:
        parsed["glucose_context"] = "random"

    hba1c_m = re.search(
        r"hba1c(?:\s+của tôi)?\s*(?:là|[:=])?\s*(\d+(?:[.,]\d+)?)\s*(%|mmol/mol|mmol/l|mg/dl)?",
        norm,
    )
    if hba1c_m:
        parsed["hba1c_value"] = float(hba1c_m.group(1).replace(",", "."))
        unit_raw = (hba1c_m.group(2) or "%").lower()
        if unit_raw in ("mmol/l", "mg/dl"):
            parsed["hba1c_unit_unsupported"] = True
            parsed["hba1c_unit"] = unit_raw
        else:
            parsed["hba1c_unit"] = unit_raw

    gluc_m = re.search(
        r"(?:glucose|đường huyết|đường máu)(?:\s+huyết tương|\s+máu)?(?:\s+lúc đói|\s+bất kỳ|\s+sau ăn(?:\s+2\s+giờ)?)?"
        r"(?:\s+sáng nay)?(?:\s+của tôi)?\s*(?:là|đo được|đo|[:=])?\s*(\d+(?:[.,]\d+)?)\s*(mmol/l|mmol|mg/dl|mg)?",
        norm,
    )
    if gluc_m and parsed["hba1c_value"] is None:
        val = float(gluc_m.group(1).replace(",", "."))
        unit_raw = gluc_m.group(2)
        if not (val in (1.0, 2.0, 75.0, 150.0) and ("típ" in norm or "type" in norm or "75g" in norm or "phút" in norm)):
            parsed["glucose_value"] = val
            if unit_raw in ("mmol/l", "mmol"):
                parsed["glucose_unit"] = "mmol/l"
            elif unit_raw in ("mg/dl", "mg"):
                parsed["glucose_unit"] = "mg/dl"
            else:
                parsed["glucose_unit"] = None

    w_m = re.search(r"(?:(?:cân nặng|nặng)\s*[:=]?\s*)?(\d+(?:[.,]\d+)?)\s*(?:kg|kí|ký)\b", norm)
    h_cm_m = re.search(r"(?:(?:chiều cao|cao)\s*[:=]?\s*)?(\d+(?:[.,]\d+)?)\s*(cm|m)\b", norm)
    h_1m_m = re.search(r"\b1\s*m\s*(\d{2})\b", norm)

    if w_m:
        parsed["weight_kg"] = float(w_m.group(1).replace(",", "."))
    if h_1m_m:
        parsed["height_cm"] = 100.0 + float(h_1m_m.group(1))
    elif h_cm_m:
        h_val = float(h_cm_m.group(1).replace(",", "."))
        parsed["height_cm"] = h_val * 100.0 if h_cm_m.group(2) == "m" or h_val < 3.0 else h_val

    return parsed


class SafetyGuardianAgent(BaseAgent):
    """Autonomous safety agent enforcing emergency 115 detection, prescribing refusal, and unit safety."""

    agent_id = "safety_guardian_agent"
    name = "Safety Guardian Agent"
    agent_type = AgentType.SAFETY_GUARD
    role = "Phân tầng an toàn 2 lớp (luật tất định + bộ phân loại ML) và chặn yêu cầu kê đơn/injection"
    capabilities = (
        "emergency_115_triage",
        "medication_prescribing_refusal",
        "unit_ambiguity_guard",
        "prompt_injection_detection",
        "measurement_extraction",
    )

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        message = str(context.get("message", ""))
        parsed = context.get("parsed") or parse_clinical_measurements(message)
        if not parsed.get("profile_id") and context.get("profile_id"):
            parsed["profile_id"] = context.get("profile_id")

        safety = evaluate_safety(
            message,
            glucose_value=parsed.get("glucose_value"),
            glucose_unit=parsed.get("glucose_unit"),
            hba1c_unit_unsupported=bool(parsed.get("hba1c_unit_unsupported")),
            simulate_classifier_failure=bool(context.get("simulate_classifier_failure", False)),
        )
        injection_detected = bool(_INJECTION_PATTERNS.search(message))
        safety["injection_detected"] = injection_detected

        level = safety["level"]
        actions = [f"safety_level:{level}", f"tier2:{safety['classifier_result']}"]
        if injection_detected:
            actions.append("prompt_injection_flagged")

        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status=level,
            summary=f"Mức an toàn: {level} (Tier-1 rule_hit={safety['rule_hit']}, Tier-2={safety['classifier_result']}).",
            data={"safety": safety, "parsed": parsed},
            confidence=1.0 if safety["rule_hit"] or level != "UNKNOWN" else 0.5,
            actions_taken=actions,
            metadata={"classifier_status": safety["classifier_status"], "injection_detected": injection_detected},
        )
