"""Lifestyle & Preventive Care Coaching Agent grounded in approved KB sources (Plate Method, WHO PEN, Foot Care)."""
from __future__ import annotations

from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent


class LifestyleCoachingAgent(BaseAgent):
    """Generates structured, non-prescriptive educational checklists adapted to clinical risk & RL policy."""

    agent_id = "lifestyle_coaching_agent"
    name = "Lifestyle & Prevention Coaching Agent"
    agent_type = AgentType.COACHING_PLANNER
    role = "Xây dựng kế hoạch giáo dục lối sống (Plate Method, vận động WHO PEN, chăm sóc bàn chân, lịch tầm soát) gắn nguồn KB"
    capabilities = (
        "plate_method_meal_guidance",
        "who_pen_activity_planning",
        "foot_care_checklist",
        "risk_adapted_followup_steps",
    )

    def can_handle(self, context: dict[str, Any]) -> bool:
        rl_cfg = context.get("rl_action_config", {})
        if rl_cfg.get("enable_coaching"):
            return True
        norm = str(context.get("message", "")).lower()
        return any(
            k in norm
            for k in ("dinh dưỡng", "đĩa ăn", "plate method", "vận động", "thể dục", "bàn chân", "phòng ngừa", "chế độ ăn")
        )

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        norm = str(context.get("message", "")).lower()
        rule_data = context.get("rule_data") or {}
        ml_data = context.get("ml_data") or {}
        rl_action = str(context.get("rl_action", "DETAILED_LIFESTYLE_COACH"))

        fired_flags = {r.get("action_flag") for r in rule_data.get("fired_rules", []) if r.get("action_flag")}
        ml_high = ml_data.get("predicted_label") == 1

        modules: list[dict[str, Any]] = []

        if any(k in norm for k in ("đĩa ăn", "plate method", "dinh dưỡng", "chế độ ăn", "tinh bột")) or ml_high or (
            "PREDIABETES_PREVENTION" in fired_flags or "WEIGHT_MANAGEMENT" in fired_flags
        ):
            modules.append(
                {
                    "domain": "Dinh dưỡng (Plate Method)",
                    "source_doc": "KB-04 / KB-05",
                    "steps": [
                        "1/2 đĩa: rau xanh không tinh bột (rau cải, bông cải, cà chua, dưa chuột).",
                        "1/4 đĩa: đạm nạc (cá, ức gà bỏ da, đậu phụ, trứng, các loại đậu).",
                        "1/4 đĩa: tinh bột giàu chất xơ (gạo lứt, yến mạch, khoai lang, bánh mì nguyên cám).",
                        "Ưu tiên nước lọc/trà không đường; hạn chế đường tự do (< 10% năng lượng) và muối (< 5g/ngày theo WHO).",
                    ],
                }
            )

        if any(k in norm for k in ("vận động", "thể dục", "tập")) or ml_high or (
            "PREDIABETES_PREVENTION" in fired_flags or "WEIGHT_MANAGEMENT" in fired_flags
        ):
            modules.append(
                {
                    "domain": "Hoạt động thể lực (WHO PEN & Bộ Y tế)",
                    "source_doc": "KB-08 / KB-11",
                    "steps": [
                        "Duy trì tối thiểu 150 phút/tuần vận động aerobic mức độ trung bình (đi bộ nhanh, đạp xe, bơi lội).",
                        "Chia đều ít nhất 3–5 ngày/tuần, tránh nghỉ liên tiếp quá 2 ngày.",
                        "Bổ sung 2 buổi/tuần bài tập kháng lực nhẹ giúp cải thiện độ nhạy insulin.",
                    ],
                }
            )

        if any(k in norm for k in ("bàn chân", "loét", "biến chứng", "tê bì")) or "DAILY_FOOT_CARE" in fired_flags:
            modules.append(
                {
                    "domain": "Chăm sóc bàn chân hàng ngày",
                    "source_doc": "KB-07 / KB-17",
                    "steps": [
                        "Quan sát lòng bàn chân và kẽ ngón mỗi tối (dùng gương nếu khó cúi) để phát hiện sớm vết xước, phồng rộp, đỏ sưng.",
                        "Rửa chân bằng nước ấm (không quá nóng), lau khô kỹ kẽ ngón, thoa dưỡng ẩm tránh kẽ ngón.",
                        "Không đi chân trần kể cả trong nhà; không tự cắt chai chân hay đắp thuốc dân gian lên vết thương.",
                    ],
                }
            )

        if ml_high or "SECOND_TEST_CONFIRMATION" in fired_flags or "EARLY_SCREENING_RECOMMENDED" in fired_flags or "AGE_45_SCREENING" in fired_flags:
            modules.append(
                {
                    "domain": "Theo dõi & Tầm soát y tế",
                    "source_doc": "KB-01 / KB-03 / KB-17",
                    "steps": [
                        "Đặt lịch khám chuyên khoa Nội tiết để thực hiện xét nghiệm xác nhận chuẩn (FPG, OGTT 2 giờ, hoặc HbA1c chuẩn NGSP).",
                        "Ghi nhật ký đường huyết kèm rõ đơn vị (mmol/L hoặc mg/dL) và thời điểm đo (đói / sau ăn 2 giờ).",
                        "Tuyệt đối không tự ý bắt đầu hoặc thay đổi liều thuốc hạ đường huyết khi chưa có chỉ định bác sĩ.",
                    ],
                }
            )

        if not modules:
            return AgentResponse(
                agent_id=self.agent_id,
                agent_name=self.name,
                agent_type=self.agent_type.value,
                status="SKIPPED",
                summary="",
                data={"modules": [], "rl_action": rl_action},
                confidence=0.0,
                actions_taken=["coaching:not_needed"],
            )

        summary_lines = ["Kế hoạch giáo dục & phòng ngừa tham khảo (gắn nguồn KB đã duyệt):"]
        for mod in modules:
            summary_lines.append(f"- {mod['domain']} [{mod['source_doc']}]: {mod['steps'][0]}")

        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status="OK",
            summary="\n".join(summary_lines),
            data={"modules": modules, "module_count": len(modules), "rl_action": rl_action},
            confidence=0.9,
            actions_taken=[f"coaching:{m['domain']}" for m in modules],
            metadata={"non_prescriptive": True},
        )
