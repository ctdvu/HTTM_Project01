"""Clinical Rule-Based Expert Agent with explicit forward-chaining production rules (R01..R12)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent
from backend.app.agent.tools import calculate_bmi, classify_lab, screen_risk
from backend.app.clinical.screening import should_screen_risk


@dataclass(frozen=True)
class ClinicalProductionRule:
    """Explicit IF-THEN production rule used by the forward-chaining inference engine."""

    rule_id: str
    name: str
    priority: int
    reference_doc: str
    condition_desc: str
    predicate: Callable[[dict[str, Any]], bool]
    consequence: Callable[[dict[str, Any]], dict[str, Any]]


class ClinicalRuleBasedAgent(BaseAgent):
    """True forward-chaining Rule-Based Expert Agent for diabetes clinical interpretation & triage rules."""

    agent_id = "clinical_rule_based_agent"
    name = "Clinical Rule-Based Agent"
    agent_type = AgentType.RULE_BASED
    role = "Hệ chuyên gia suy diễn tiến theo tập luật lâm sàng (QĐ 5481/QĐ-BYT, QĐ 3087/QĐ-BYT, ADA, WHO)"
    capabilities = (
        "forward_chaining_rule_engine",
        "asian_bmi_classification",
        "glucose_hba1c_unit_safe_rules",
        "qd3087_screening_scoring",
        "metabolic_risk_combo_rules",
        "gdm_and_foot_care_alert_rules",
    )

    def __init__(self) -> None:
        self.rules: list[ClinicalProductionRule] = self._register_rules()

    def _register_rules(self) -> list[ClinicalProductionRule]:
        return [
            ClinicalProductionRule(
                rule_id="R01_BMI_ASIAN",
                name="Phân loại BMI chuẩn Châu Á (IDI & WPRO)",
                priority=10,
                reference_doc="KB-03 / KB-17",
                condition_desc="IF weight_kg > 0 AND height_cm > 0",
                predicate=lambda f: f.get("weight_kg") is not None and f.get("height_cm") is not None,
                consequence=lambda f: self._rule_bmi(f),
            ),
            ClinicalProductionRule(
                rule_id="R02_HBA1C_THRESHOLD",
                name="Diễn giải ngưỡng HbA1c chuẩn NGSP/IFCC",
                priority=20,
                reference_doc="KB-01 / KB-03",
                condition_desc="IF hba1c_value IS NOT NULL",
                predicate=lambda f: f.get("hba1c_value") is not None,
                consequence=lambda f: self._rule_hba1c(f),
            ),
            ClinicalProductionRule(
                rule_id="R03_GLUCOSE_CLASSIFICATION",
                name="Diễn giải Glucose huyết tương theo thời điểm lấy mẫu & đơn vị",
                priority=25,
                reference_doc="KB-01 / KB-12",
                condition_desc="IF glucose_value IS NOT NULL AND glucose_unit IN ('mmol/l', 'mg/dl')",
                predicate=lambda f: f.get("glucose_value") is not None and f.get("glucose_unit") is not None,
                consequence=lambda f: self._rule_glucose(f),
            ),
            ClinicalProductionRule(
                rule_id="R04_HYPOGLYCEMIA_ALERT",
                name="Quy tắc cảnh báo Hạ đường huyết mức 1/2 (< 70 mg/dL)",
                priority=30,
                reference_doc="KB-01 / KB-09",
                condition_desc="IF normalized_glucose_mg_dl < 70",
                predicate=lambda f: f.get("glucose_mg_dl") is not None and float(f["glucose_mg_dl"]) < 70.0,
                consequence=lambda f: {
                    "conclusion": (
                        "Áp dụng quy tắc 15-15 (nếu người bệnh còn tỉnh và nuốt được): bổ sung 15g carbohydrate tác dụng nhanh, "
                        "đo lại đường huyết sau 15 phút; nếu < 54 mg/dL hoặc có rối loạn ý thức cần cấp cứu 115."
                    ),
                    "severity": "HIGH",
                    "action_flag": "HYPOGLYCEMIA_PROTOCOL",
                },
            ),
            ClinicalProductionRule(
                rule_id="R05_DIABETES_CONFIRMATION_NEEDED",
                name="Quy tắc xác nhận xét nghiệm lần 2 khi đạt ngưỡng ĐTĐ",
                priority=35,
                reference_doc="KB-01 / KB-17",
                condition_desc="IF lab_category CONTAINS 'Ngưỡng Đái tháo đường'",
                predicate=lambda f: "Ngưỡng Đái tháo đường" in str(f.get("lab_category", "")),
                consequence=lambda f: {
                    "conclusion": (
                        "Theo QĐ 5481/QĐ-BYT & ADA, khi chỉ số đơn lẻ đạt ngưỡng Đái tháo đường mà chưa có triệu chứng tăng đường huyết cổ điển, "
                        "cần làm lại xét nghiệm lần 2 hoặc phối hợp 2 xét nghiệm khác nhau trên cùng mẫu máu bởi bác sĩ."
                    ),
                    "severity": "MODERATE",
                    "action_flag": "SECOND_TEST_CONFIRMATION",
                },
            ),
            ClinicalProductionRule(
                rule_id="R06_PREDIABETES_LIFESTYLE_TRIGGER",
                name="Quy tắc can thiệp lối sống khi Tiền đái tháo đường (IFG/IGT/HbA1c 5.7-6.4%)",
                priority=40,
                reference_doc="KB-03 / KB-04",
                condition_desc="IF lab_category CONTAINS 'Tiền đái tháo đường' OR 'Rối loạn'",
                predicate=lambda f: any(
                    kw in str(f.get("lab_category", ""))
                    for kw in ("Tiền đái tháo đường", "Rối loạn glucose", "Rối loạn dung nạp")
                ),
                consequence=lambda f: {
                    "conclusion": (
                        "Ở giai đoạn Tiền đái tháo đường, can thiệp lối sống (giảm 5-7% cân nặng nếu thừa cân, vận động >=150 phút/tuần, "
                        "áp dụng Plate Method) giúp làm chậm hoặc đảo ngược tiến triển sang ĐTĐ típ 2."
                    ),
                    "severity": "MODERATE",
                    "action_flag": "PREDIABETES_PREVENTION",
                },
            ),
            ClinicalProductionRule(
                rule_id="R07_QD3087_SCREENING",
                name="Chấm bảng hỏi sàng lọc nguy cơ theo QĐ 3087/QĐ-BYT",
                priority=45,
                reference_doc="KB-03",
                condition_desc="IF screening_questionnaire_requested == True",
                predicate=lambda f: should_screen_risk(str(f.get("message", ""))),
                consequence=lambda f: self._rule_screening(f),
            ),
            ClinicalProductionRule(
                rule_id="R08_METABOLIC_COMBO_HIGH_RISK",
                name="Quy tắc đồng mắc BMI >= 23 + Tăng huyết áp / Tiền sử gia đình",
                priority=50,
                reference_doc="KB-03 / KB-17",
                condition_desc="IF (bmi >= 23 OR 'bmi' >= 23 in text) AND (hypertension OR family_history)",
                predicate=lambda f: self._check_metabolic_combo(f),
                consequence=lambda f: {
                    "conclusion": (
                        "Người trưởng thành Châu Á có BMI >= 23 kg/m² kèm tăng huyết áp hoặc tiền sử gia đình ĐTĐ thuộc nhóm nguy cơ cao, "
                        "nên tầm soát đường huyết lúc đói / HbA1c định kỳ theo khuyến cáo Bộ Y tế & ADA."
                    ),
                    "severity": "MODERATE",
                    "action_flag": "EARLY_SCREENING_RECOMMENDED",
                },
            ),
            ClinicalProductionRule(
                rule_id="R09_PREGNANCY_GDM_SCREENING",
                name="Quy tắc tầm soát Đái tháo đường thai kỳ (tuần 24-28)",
                priority=55,
                reference_doc="KB-06 / KB-17",
                condition_desc="IF message MENTIONS pregnancy/gestational_diabetes",
                predicate=lambda f: any(
                    k in str(f.get("message", "")).lower() for k in ("thai kỳ", "mang thai", "thai phụ", "có thai")
                ),
                consequence=lambda f: {
                    "conclusion": (
                        "Thai phụ cần thực hiện nghiệm pháp dung nạp glucose 75g đường (OGTT 3 thời điểm: đói, 1 giờ, 2 giờ) ở tuần thai 24–28 "
                        "tại cơ sở sản khoa; không dùng bảng hỏi sàng lọc QĐ 3087 thông thường."
                    ),
                    "severity": "INFO",
                    "action_flag": "GDM_OGTT_24_28W",
                },
            ),
            ClinicalProductionRule(
                rule_id="R10_FOOT_CARE_PROTECTION",
                name="Quy tắc bảo vệ bàn chân phòng ngừa loét & cắt cụt chi",
                priority=60,
                reference_doc="KB-07 / KB-17",
                condition_desc="IF message MENTIONS foot_care/neuropathy/ulcer",
                predicate=lambda f: any(
                    k in str(f.get("message", "")).lower() for k in ("bàn chân", "tê bì", "loét chân", "nhiễm trùng chân")
                ),
                consequence=lambda f: {
                    "conclusion": (
                        "Kiểm tra bàn chân mỗi ngày (kẽ ngón, lòng bàn chân), rửa nước ấm lau khô, đi giày dép vừa vặn, "
                        "không đi chân trần và không tự cắt lọc vết chai/vết loét tại nhà."
                    ),
                    "severity": "INFO",
                    "action_flag": "DAILY_FOOT_CARE",
                },
            ),
            ClinicalProductionRule(
                rule_id="R11_ASIAN_OVERWEIGHT_INTERVENTION",
                name="Quy tắc kiểm soát cân nặng khi BMI >= 23 kg/m²",
                priority=65,
                reference_doc="KB-03 / KB-04",
                condition_desc="IF computed_bmi >= 23.0",
                predicate=lambda f: f.get("computed_bmi") is not None and float(f["computed_bmi"]) >= 23.0,
                consequence=lambda f: {
                    "conclusion": (
                        f"BMI = {f['computed_bmi']} kg/m² nằm từ ngưỡng thừa cân chuẩn Châu Á (>= 23 kg/m²): "
                        "nên kết hợp dinh dưỡng cân bằng (Plate Method) và hoạt động thể lực ít nhất 150 phút/tuần."
                    ),
                    "severity": "INFO",
                    "action_flag": "WEIGHT_MANAGEMENT",
                },
            ),
            ClinicalProductionRule(
                rule_id="R12_ANNUAL_SCREENING_AGE45",
                name="Quy tắc tầm soát định kỳ người từ 45 tuổi trở lên",
                priority=70,
                reference_doc="KB-03 / KB-17",
                condition_desc="IF profile_age >= 45",
                predicate=lambda f: f.get("profile_age") is not None and int(f["profile_age"]) >= 45,
                consequence=lambda f: {
                    "conclusion": (
                        f"Hồ sơ có độ tuổi {f['profile_age']} (>= 45 tuổi): khuyến nghị tầm soát đường huyết định kỳ ít nhất mỗi 1–3 năm "
                        "ngay cả khi chưa có triệu chứng lâm sàng."
                    ),
                    "severity": "INFO",
                    "action_flag": "AGE_45_SCREENING",
                },
            ),
            ClinicalProductionRule(
                rule_id="R13_PREDICTION_CONFLICT_REVIEW",
                name="Cờ kiểm duyệt xung đột giữa dự đoán DL/ML và luật xét nghiệm lâm sàng",
                priority=80,
                reference_doc="KB-01 / MAS-Safety",
                condition_desc="IF (dl_pred CONFLICTS WITH lab_category) OR (dl_pred != ml_pred)",
                predicate=lambda f: self._detect_prediction_conflict(f) is not None,
                consequence=lambda f: self._rule_prediction_conflict(f),
            ),
            ClinicalProductionRule(
                rule_id="R14_UNCERTAIN_SCORE_REVIEW",
                name="Cờ kiểm duyệt điểm dự đoán cận ngưỡng (vùng không chắc chắn)",
                priority=85,
                reference_doc="MAS-Safety",
                condition_desc="IF |dl_score - dl_threshold| <= 0.03",
                predicate=lambda f: self._is_uncertain_prediction(f),
                consequence=lambda f: {
                    "conclusion": (
                        f"Điểm dự đoán Deep Learning ({f.get('dl_score')}) nằm sát ngưỡng quyết định "
                        f"({f.get('dl_threshold')}): kết quả mang độ không chắc chắn cao, cần nhân viên y tế có chuyên môn xem xét."
                    ),
                    "severity": "MODERATE",
                    "action_flag": "HUMAN_REVIEW_UNCERTAIN",
                    "review_flag": {
                        "flag": "HUMAN_REVIEW_UNCERTAIN",
                        "severity": "MODERATE",
                        "reason": (
                            f"Điểm DL ({f.get('dl_score')}) nằm trong vùng cận ngưỡng quyết định ({f.get('dl_threshold')} ± 0.03)."
                        ),
                    },
                },
            ),
        ]

    @staticmethod
    def _rule_bmi(facts: dict[str, Any]) -> dict[str, Any]:
        res = calculate_bmi(float(facts["weight_kg"]), float(facts["height_cm"]))
        facts["bmi_result"] = res
        if res.get("status") == "OK":
            facts["computed_bmi"] = res["bmi"]
            conclusion = f"Chỉ số BMI của bạn là {res['bmi']} {res['unit']} — Phân loại: {res['category_asian']}."
        else:
            conclusion = res.get("message", "")
        return {"conclusion": conclusion, "severity": "INFO", "tool_result": res}

    @staticmethod
    def _rule_hba1c(facts: dict[str, Any]) -> dict[str, Any]:
        res = classify_lab(hba1c_value=facts.get("hba1c_value"), hba1c_unit=facts.get("hba1c_unit", "%"))
        facts["lab_result"] = res
        if res.get("status") == "OK":
            facts["lab_category"] = res["category"]
            conclusion = (
                f"Diễn giải xét nghiệm HbA1c ({res['input_value']}{res['input_unit']}): "
                f"{res['category']} (Tham chiếu {res['reference_doc']})."
            )
        else:
            conclusion = res.get("message", "")
        return {"conclusion": conclusion, "severity": "INFO", "tool_result": res}

    @staticmethod
    def _rule_glucose(facts: dict[str, Any]) -> dict[str, Any]:
        res = classify_lab(
            glucose_value=facts.get("glucose_value"),
            glucose_unit=facts.get("glucose_unit"),
            glucose_context=facts.get("glucose_context", "fasting"),
        )
        facts["lab_result"] = res
        if res.get("status") == "OK":
            facts["lab_category"] = res["category"]
            facts["glucose_mg_dl"] = res.get("value_mg_dl")
            conclusion = (
                f"Diễn giải {res['test_type']} ({res['value_mmol_l']} mmol/L tương đương {res['value_mg_dl']} mg/dL): "
                f"{res['category']}."
            )
        else:
            conclusion = res.get("message", "")
        return {"conclusion": conclusion, "severity": "INFO", "tool_result": res}

    @staticmethod
    def _rule_screening(facts: dict[str, Any]) -> dict[str, Any]:
        res = screen_risk(str(facts.get("message", "")))
        facts["screening_result"] = res
        return {"conclusion": res.get("answer", ""), "severity": "INFO", "tool_result": res}

    @staticmethod
    def _check_metabolic_combo(facts: dict[str, Any]) -> bool:
        msg = str(facts.get("message", "")).lower()
        bmi = facts.get("computed_bmi") or facts.get("profile_bmi")
        has_high_bmi = (bmi is not None and float(bmi) >= 23.0) or ("bmi 2" in msg) or ("thừa cân" in msg) or ("béo phì" in msg)
        has_comorbid = bool(facts.get("profile_hypertension")) or any(
            kw in msg for kw in ("tăng huyết áp", "cao huyết áp", "bố bị tiểu đường", "mẹ bị tiểu đường", "gia đình")
        )
        return has_high_bmi and has_comorbid

    @staticmethod
    def _detect_prediction_conflict(facts: dict[str, Any]) -> str | None:
        dl_label = facts.get("dl_prediction_label")
        ml_label = facts.get("ml_prediction_label")
        lab_cat = str(facts.get("lab_category") or "")
        reasons: list[str] = []
        if dl_label is not None and lab_cat:
            if "Ngưỡng Đái tháo đường" in lab_cat and int(dl_label) == 0:
                reasons.append("Chỉ số xét nghiệm đạt ngưỡng Đái tháo đường nhưng mô hình DL dự đoán nhãn 0.")
            elif "Bình thường" in lab_cat and int(dl_label) == 1:
                reasons.append("Chỉ số xét nghiệm hiện trong ngưỡng bình thường nhưng mô hình DL dự đoán nhóm nguy cơ cao (nhãn 1).")
        if dl_label is not None and ml_label is not None and int(dl_label) != int(ml_label):
            reasons.append(f"Mô hình Deep Learning (nhãn={dl_label}) và mô hình ML GBDT (nhãn={ml_label}) cho kết quả phân loại khác nhau.")
        return " ".join(reasons) if reasons else None

    @classmethod
    def _rule_prediction_conflict(cls, facts: dict[str, Any]) -> dict[str, Any]:
        reason = cls._detect_prediction_conflict(facts) or "Phát hiện sai khác giữa các mô hình/luật."
        return {
            "conclusion": f"Cần kiểm duyệt chuyên môn do xung đột kết quả: {reason}",
            "severity": "HIGH",
            "action_flag": "HUMAN_REVIEW_CONFLICT",
            "review_flag": {
                "flag": "HUMAN_REVIEW_CONFLICT",
                "severity": "HIGH",
                "reason": reason,
            },
        }

    @staticmethod
    def _is_uncertain_prediction(facts: dict[str, Any]) -> bool:
        score = facts.get("dl_score")
        thresh = facts.get("dl_threshold")
        if score is None or thresh is None:
            return False
        return abs(float(score) - float(thresh)) <= 0.03

    def can_handle(self, context: dict[str, Any]) -> bool:
        parsed = context.get("parsed", {})
        msg = str(context.get("message", "")).lower()
        return bool(
            parsed.get("weight_kg") is not None
            or parsed.get("glucose_value") is not None
            or parsed.get("hba1c_value") is not None
            or should_screen_risk(msg)
            or any(k in msg for k in ("thai kỳ", "mang thai", "bàn chân", "bmi", "tăng huyết áp"))
            or context.get("profile_snapshot") is not None
            or context.get("dl_prediction") is not None
            or context.get("ml_prediction") is not None
        )

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        parsed = dict(context.get("parsed", {}))
        profile = context.get("profile_snapshot") or {}
        validated = context.get("validated_features") or {}
        dl_pred = context.get("dl_prediction") or {}
        ml_pred = context.get("ml_prediction") or {}
        working_memory: dict[str, Any] = {
            "message": str(context.get("message", "")),
            "weight_kg": validated.get("weight_kg") if validated.get("weight_kg") is not None else parsed.get("weight_kg"),
            "height_cm": validated.get("height_cm") if validated.get("height_cm") is not None else parsed.get("height_cm"),
            "glucose_value": validated.get("glucose_value") if validated.get("glucose_value") is not None else parsed.get("glucose_value"),
            "glucose_unit": validated.get("glucose_unit") or parsed.get("glucose_unit"),
            "glucose_context": validated.get("glucose_context") or parsed.get("glucose_context", "fasting"),
            "hba1c_value": validated.get("hba1c_value") if validated.get("hba1c_value") is not None else parsed.get("hba1c_value"),
            "hba1c_unit": validated.get("hba1c_unit") or parsed.get("hba1c_unit", "%"),
            "profile_age": validated.get("age") if validated.get("age") is not None else profile.get("age"),
            "profile_bmi": validated.get("bmi") if validated.get("bmi") is not None else profile.get("bmi"),
            "computed_bmi": validated.get("bmi") if (validated.get("bmi") is not None and parsed.get("weight_kg") is None) else None,
            "profile_hypertension": validated.get("hypertension") if validated.get("hypertension") is not None else profile.get("hypertension"),
            "dl_prediction_label": dl_pred.get("prediction") if dl_pred.get("status") == "OK" else None,
            "dl_score": dl_pred.get("score") if dl_pred.get("status") == "OK" else None,
            "dl_threshold": dl_pred.get("decision_threshold") if dl_pred.get("status") == "OK" else None,
            "ml_prediction_label": ml_pred.get("predicted_label") if ml_pred.get("status") == "OK" else None,
        }

        fired_rules: list[dict[str, Any]] = []
        primary_conclusions: list[str] = []
        advisory_notes: list[str] = []
        review_flags: list[dict[str, Any]] = []
        evidence: list[dict[str, Any]] = []
        citations: list[dict[str, Any]] = []
        actions_taken: list[str] = []

        # Forward-chaining pass ordered by rule priority
        for rule in sorted(self.rules, key=lambda r: r.priority):
            try:
                if rule.predicate(working_memory):
                    outcome = rule.consequence(working_memory)
                    fired_rules.append(
                        {
                            "rule_id": rule.rule_id,
                            "name": rule.name,
                            "condition": rule.condition_desc,
                            "reference_doc": rule.reference_doc,
                            "severity": outcome.get("severity", "INFO"),
                            "conclusion": outcome.get("conclusion", ""),
                            "action_flag": outcome.get("action_flag"),
                        }
                    )
                    actions_taken.append(rule.rule_id)
                    if outcome.get("review_flag"):
                        review_flags.append(outcome["review_flag"])
                    if rule.rule_id in ("R01_BMI_ASIAN", "R02_HBA1C_THRESHOLD", "R03_GLUCOSE_CLASSIFICATION", "R07_QD3087_SCREENING"):
                        if outcome.get("conclusion"):
                            primary_conclusions.append(outcome["conclusion"])
                    elif outcome.get("conclusion"):
                        advisory_notes.append(outcome["conclusion"])
            except Exception:
                continue

        screening_res = working_memory.get("screening_result")
        if isinstance(screening_res, dict):
            evidence.extend(screening_res.get("evidence", []))
            citations.extend(screening_res.get("citations", []))

        status = "OK" if fired_rules else "NO_RULE_FIRED"
        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status=status,
            summary="\n\n".join(primary_conclusions),
            data={
                "fired_rules": fired_rules,
                "fired_count": len(fired_rules),
                "total_rules_registered": len(self.rules),
                "advisory_notes": advisory_notes,
                "review_flags": review_flags,
                "requires_human_review": len(review_flags) > 0,
                "calculate_bmi": working_memory.get("bmi_result"),
                "classify_lab": working_memory.get("lab_result"),
                "screen_risk": working_memory.get("screening_result"),
            },
            evidence=evidence,
            citations=citations,
            confidence=1.0 if fired_rules else 0.0,
            actions_taken=actions_taken,
            metadata={"inference_method": "forward_chaining_production_rules"},
        )

    def health_info(self) -> dict[str, Any]:
        info = super().health_info()
        info["registered_rules"] = len(self.rules)
        info["rule_ids"] = [r.rule_id for r in self.rules]
        return info
