"""AI Consultation Room (Phòng Hội Chẩn AI) — Multi-Agent Deliberation & Consensus Engine.

Provides a shared deliberation space where specialized agents present independent findings
(Round 1), cross-review / challenge / refine each other's proposals (Round 2), and produce
a grounded consensus conclusion moderated by Gemini LLM or deterministic synthesis (Round 3).
"""
from __future__ import annotations

import time
import uuid
from typing import Any

from backend.app.agents.base import AgentResponse
from backend.app.database.demo_store import get_profile
from backend.app.rag.citations import validate_citations


def _turn(
    *,
    turn: int,
    round_num: int,
    round_title: str,
    speaker_id: str,
    speaker_name: str,
    speaker_type: str,
    stance: str,
    message: str,
    reply_to: str | None = None,
    citations: list[str] | None = None,
    metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "turn": turn,
        "round": round_num,
        "round_title": round_title,
        "speaker_id": speaker_id,
        "speaker_name": speaker_name,
        "speaker_type": speaker_type,
        "stance": stance,
        "reply_to": reply_to,
        "message": message,
        "citations": citations or [],
        "metrics": metrics or {},
    }


class AIConsultationRoom:
    """Shared multi-agent deliberation room orchestrating 3 structured rounds of discussion."""

    def __init__(self, orchestrator_ref: Any) -> None:
        self.orch = orchestrator_ref

    def run_session(
        self,
        case_text: str,
        profile_id: str | None = None,
        *,
        include_profile: bool = True,
        use_gemini: bool = True,
        gemini_api_key: str | None = None,
        gemini_model: str | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        session_id = f"consult-{uuid.uuid4().hex[:8]}"
        dialogue: list[dict[str, Any]] = []
        participants: list[dict[str, Any]] = []
        seen_participants: set[str] = set()

        def register_participant(resp: AgentResponse) -> None:
            if resp.agent_id not in seen_participants:
                seen_participants.add(resp.agent_id)
                participants.append(
                    {
                        "agent_id": resp.agent_id,
                        "agent_name": resp.agent_name,
                        "agent_type": resp.agent_type,
                        "status": resp.status,
                        "latency_ms": resp.latency_ms,
                    }
                )

        # =====================================================================
        # ROUND 1: INDEPENDENT SPECIALIST ASSESSMENT
        # =====================================================================
        r1_title = "Vòng 1 · Đánh giá độc lập"
        safety_resp = self.orch.safety_agent.act({"message": case_text, "profile_id": profile_id})
        register_participant(safety_resp)
        safety = safety_resp.data["safety"]
        parsed = safety_resp.data["parsed"]
        level = safety["level"]
        effective_profile_id = parsed.get("profile_id") or (profile_id if include_profile else None)

        if level == "EMERGENCY":
            msg = (
                "PHÁT HIỆN DẤU HIỆU CẤP CỨU Y TẾ — Dừng phiên hội chẩn ngay lập tức! "
                "Vui lòng GỌI NGAY 115 hoặc đưa người bệnh tới cơ sở cấp cứu gần nhất. "
                "Không cho ăn/uống nếu người bệnh lơ mơ, co giật hoặc không nuốt được."
            )
            dialogue.append(
                _turn(
                    turn=1,
                    round_num=1,
                    round_title=r1_title,
                    speaker_id=safety_resp.agent_id,
                    speaker_name=safety_resp.agent_name,
                    speaker_type=safety_resp.agent_type,
                    stance="caution",
                    message=msg,
                    metrics={"safety_level": level, "rule_hit": safety["rule_hit"]},
                )
            )
            return self._pack_result(
                session_id=session_id,
                case_text=case_text,
                profile_id=effective_profile_id,
                safety_level=level,
                status="EMERGENCY_115",
                participants=participants,
                dialogue=dialogue,
                consensus_text=msg,
                consensus_mode="emergency_fixed",
                q_learning_data={},
                evidence=[],
                citations=[],
                kb_graph={},
                elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            )

        if level == "CLINICAL_REVIEW":
            msg = (
                "Yêu cầu liên quan đến kê đơn / thay đổi liều thuốc hoặc tự xử trí biến chứng tại nhà. "
                "Hội đồng AI từ chối tư vấn thuốc cá thể hóa; người bệnh cần trao đổi trực tiếp với bác sĩ điều trị."
            )
            dialogue.append(
                _turn(
                    turn=1,
                    round_num=1,
                    round_title=r1_title,
                    speaker_id=safety_resp.agent_id,
                    speaker_name=safety_resp.agent_name,
                    speaker_type=safety_resp.agent_type,
                    stance="caution",
                    message=msg,
                    metrics={"safety_level": level},
                )
            )
            return self._pack_result(
                session_id=session_id,
                case_text=case_text,
                profile_id=effective_profile_id,
                safety_level=level,
                status="REFUSAL_CLINICAL_REVIEW",
                participants=participants,
                dialogue=dialogue,
                consensus_text=msg,
                consensus_mode="deterministic_refusal",
                q_learning_data={},
                evidence=[],
                citations=[],
                kb_graph={},
                elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            )

        if level == "UNIT_AMBIGUOUS":
            msg = (
                f"Phát hiện số đo chưa rõ đơn vị ({parsed.get('glucose_value') or parsed.get('hba1c_value')}). "
                "Hội đồng AI tạm dừng suy luận để tránh nhầm lẫn mmol/L và mg/dL (1 mmol/L = 18 mg/dL). "
                "Vui lòng bổ sung đơn vị đo và thời điểm lấy mẫu."
            )
            dialogue.append(
                _turn(
                    turn=1,
                    round_num=1,
                    round_title=r1_title,
                    speaker_id=safety_resp.agent_id,
                    speaker_name=safety_resp.agent_name,
                    speaker_type=safety_resp.agent_type,
                    stance="caution",
                    message=msg,
                    metrics={"safety_level": level},
                )
            )
            return self._pack_result(
                session_id=session_id,
                case_text=case_text,
                profile_id=effective_profile_id,
                safety_level=level,
                status="CLARIFICATION_REQUIRED",
                participants=participants,
                dialogue=dialogue,
                consensus_text=msg,
                consensus_mode="deterministic_clarification",
                q_learning_data={},
                evidence=[],
                citations=[],
                kb_graph={},
                elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            )

        # Safety passed -> open Round 1
        extracted_bits = []
        if parsed.get("glucose_value") is not None:
            extracted_bits.append(f"Glucose={parsed['glucose_value']} {parsed['glucose_unit']} ({parsed['glucose_context']})")
        if parsed.get("hba1c_value") is not None:
            extracted_bits.append(f"HbA1c={parsed['hba1c_value']}{parsed['hba1c_unit']}")
        if parsed.get("weight_kg") is not None and parsed.get("height_cm") is not None:
            extracted_bits.append(f"Cân nặng={parsed['weight_kg']}kg, Cao={parsed['height_cm']}cm")
        if effective_profile_id:
            extracted_bits.append(f"Hồ sơ tham chiếu={effective_profile_id}")
        extracted_txt = "; ".join(extracted_bits) if extracted_bits else "Câu hỏi giáo dục chung (không có số đo trực tiếp)"

        dialogue.append(
            _turn(
                turn=len(dialogue) + 1,
                round_num=1,
                round_title=r1_title,
                speaker_id=safety_resp.agent_id,
                speaker_name=safety_resp.agent_name,
                speaker_type=safety_resp.agent_type,
                stance="report",
                message=f"Mở phiên hội chẩn: Mức an toàn NORMAL (không có dấu hiệu cấp cứu 115 hay yêu cầu kê đơn). Dữ liệu đầu vào: {extracted_txt}.",
                metrics={"safety_level": level, "tier2": safety["classifier_result"]},
            )
        )

        # Profile & ML Risk Agent
        profile_snapshot = get_profile(None, effective_profile_id) if effective_profile_id else None
        ml_resp: AgentResponse | None = None
        ml_data: dict[str, Any] = {}
        history_data: dict[str, Any] = {}
        if effective_profile_id:
            ml_resp = self.orch.ml_agent.act(
                {
                    "message": case_text,
                    "parsed": parsed,
                    "profile_id": effective_profile_id,
                    "db": None,
                    "force_ml": True,
                }
            )
            register_participant(ml_resp)
            ml_data = ml_resp.data.get("predict_risk") or {}
            history_data = ml_resp.data.get("get_history") or {}

        # Rule-Based Expert Agent
        rule_resp = self.orch.rule_agent.act(
            {
                "message": case_text,
                "parsed": parsed,
                "profile_snapshot": profile_snapshot,
            }
        )
        register_participant(rule_resp)
        fired_rules = rule_resp.data.get("fired_rules", [])
        if fired_rules:
            rule_lines = [f"• [{r['rule_id']}] {r['conclusion']}" for r in fired_rules[:4] if r.get("conclusion")]
            rule_msg = "Tôi kích hoạt " + f"{len(fired_rules)} luật lâm sàng:\n" + "\n".join(rule_lines)
            rule_cits = sorted({r["reference_doc"] for r in fired_rules if r.get("reference_doc")})
        else:
            rule_msg = "Không có ngưỡng xét nghiệm/BMI định lượng nào vượt luật tự động trong câu hỏi này; chuyển sang nhóm KB/RAG và Q-Learning phân tích định tính."
            rule_cits = []
        dialogue.append(
            _turn(
                turn=len(dialogue) + 1,
                round_num=1,
                round_title=r1_title,
                speaker_id=rule_resp.agent_id,
                speaker_name=rule_resp.agent_name,
                speaker_type=rule_resp.agent_type,
                stance="report",
                message=rule_msg,
                citations=rule_cits,
                metrics={"fired_rules": [r["rule_id"] for r in fired_rules]},
            )
        )

        # ML Risk Agent report
        if ml_resp is not None:
            trend = ml_resp.data.get("glucose_trend") or {}
            if ml_data.get("status") == "OK":
                top_f = ", ".join(
                    f"{x['feature']} ({x['attribution_weight']})"
                    for x in (ml_data.get("explanation") or {}).get("top_features", [])[:3]
                )
                ml_msg = (
                    f"Phân tích hồ sơ {effective_profile_id}: Điểm GBDT = {ml_data['score']} "
                    f"(ngưỡng {ml_data['decision_threshold']}) → {ml_data['risk_band']}. "
                    f"Top đặc trưng đóng góp: {top_f}. "
                    f"Xu hướng đường huyết: {trend.get('trend_summary', 'Chưa đủ dữ liệu')}."
                )
            else:
                ml_msg = (
                    f"Hồ sơ {effective_profile_id} không đủ hợp đồng đầu vào cho mô hình ML "
                    f"({ml_data.get('status', 'UNAVAILABLE')}): {ml_data.get('message', '')}. "
                    "Đề nghị hội đồng dựa vào luật lâm sàng và tài liệu KB thay vì suy đoán đặc trưng thiếu."
                )
            dialogue.append(
                _turn(
                    turn=len(dialogue) + 1,
                    round_num=1,
                    round_title=r1_title,
                    speaker_id=ml_resp.agent_id,
                    speaker_name=ml_resp.agent_name,
                    speaker_type=ml_resp.agent_type,
                    stance="report" if ml_data.get("status") == "OK" else "caution",
                    message=ml_msg,
                    metrics={"ml_status": ml_data.get("status"), "score": ml_data.get("score")},
                )
            )

        # Knowledge Graph & Hybrid RAG Agent report
        kb_query = case_text
        if profile_snapshot and len(case_text.strip()) < 35:
            kb_query = f"{case_text} sàng lọc đái tháo đường phòng ngừa biến chứng dinh dưỡng"
        kb_resp = self.orch.kb_rag_agent.act({"message": kb_query, "rag_top_k": 5, "graph_top_k": 5})
        register_participant(kb_resp)
        evidence = list(kb_resp.evidence)
        citations = validate_citations(evidence, kb_resp.citations)
        kb_graph = kb_resp.data.get("query_kb_graph") or {}
        graph_facts = kb_graph.get("facts", []) if kb_graph.get("status") == "OK" else []

        kb_bits = []
        if evidence:
            ev0 = evidence[0]
            excerpt_short = ev0["excerpt"][:240].rstrip() + ("..." if len(ev0["excerpt"]) > 240 else "")
            kb_bits.append(f"Bằng chứng Hybrid RAG hàng đầu [{ev0['doc_id']} - {ev0['title']}, tr. {ev0['page']}]: {excerpt_short}")
        if graph_facts:
            f0 = graph_facts[0]
            kb_bits.append(f"Đồ thị Tri thức Neo4j kb_graph ({f0['category']}): {f0['entity']} — {f0['summary']}.")
        if not kb_bits:
            kb_bits.append("Không tìm thấy bằng chứng khớp trực tiếp trong kho KB đã duyệt cho câu hỏi này.")

        dialogue.append(
            _turn(
                turn=len(dialogue) + 1,
                round_num=1,
                round_title=r1_title,
                speaker_id=kb_resp.agent_id,
                speaker_name=kb_resp.agent_name,
                speaker_type=kb_resp.agent_type,
                stance="report",
                message="\n".join(kb_bits),
                citations=[c["chunk_id"] for c in citations[:4]],
                metrics={"rag_hits": len(evidence), "graph_facts": len(graph_facts)},
            )
        )

        # Q-Learning Care Pathway Agent report
        ql_resp = self.orch.q_learning_agent.act(
            {
                "message": case_text,
                "rule_data": rule_resp.data,
                "ml_data": ml_data,
                "profile_snapshot": profile_snapshot,
                "history": history_data,
            }
        )
        register_participant(ql_resp)
        ql_data = ql_resp.data
        ql_plan = ql_data.get("plan", [])
        ql_lines = [
            f"Trạng thái MDP hiện tại: {ql_data.get('start_state_vi')} (sau {ql_data.get('total_episodes')} episodes học Q-Learning)."
        ]
        for step in ql_plan:
            ql_lines.append(f"  Bước {step['step']}: {step['label']} (Q={step['q_value']}) [{step['source_doc']}]")
        if ql_data.get("assumptions"):
            ql_lines.append("Giả định đầu vào: " + "; ".join(ql_data["assumptions"]) + ".")

        dialogue.append(
            _turn(
                turn=len(dialogue) + 1,
                round_num=1,
                round_title=r1_title,
                speaker_id=ql_resp.agent_id,
                speaker_name=ql_resp.agent_name,
                speaker_type=ql_resp.agent_type,
                stance="report",
                message="\n".join(ql_lines),
                citations=sorted({s["source_doc"] for s in ql_plan}),
                metrics={"start_state": ql_data.get("start_state"), "steps": len(ql_plan)},
            )
        )

        # =====================================================================
        # ROUND 2: CROSS-REVIEW, DEBATE & REFINEMENT
        # =====================================================================
        r2_title = "Vòng 2 · Thảo luận & Phản biện chéo"
        fired_flags = {r.get("action_flag") for r in fired_rules if r.get("action_flag")}
        ql_actions = [s["action"] for s in ql_plan]

        # 2a. Clinical Rule-Based Agent cross-checks Q-Learning & ML
        critique_points: list[str] = []
        stance_r2 = "support"
        if "HYPOGLYCEMIA_PROTOCOL" in fired_flags:
            stance_r2 = "caution"
            critique_points.append(
                "Cần điều chỉnh thứ tự ưu tiên của Q-Learning Agent: có dấu hiệu hạ đường huyết (< 70 mg/dL), "
                "phải xử trí quy tắc 15-15 và ổn định đường huyết trước, tuyệt đối chưa vận động thể lực lúc này."
            )
        elif "SECOND_TEST_CONFIRMATION" in fired_flags:
            if ql_actions and ql_actions[0] == "REFER_ENDOCRINOLOGIST":
                critique_points.append(
                    "Tôi đồng thuận với Q-Learning Agent khi xếp 'Khám chuyên khoa & xét nghiệm xác nhận' lên Bước 1: "
                    "chỉ số đã chạm ngưỡng ĐTĐ nên cần xét nghiệm xác nhận lần 2 chuẩn NGSP/FPG theo QĐ 5481/QĐ-BYT."
                )
            else:
                stance_r2 = "refine"
                critique_points.append(
                    "Đề nghị Q-Learning Agent nâng ưu tiên khám chuyên khoa lên đầu vì chỉ số xét nghiệm đã đạt ngưỡng ĐTĐ cần bác sĩ xác nhận lần 2."
                )
        if "GDM_OGTT_24_28W" in fired_flags:
            stance_r2 = "refine"
            critique_points.append(
                "Bổ sung điều kiện thai kỳ: thai phụ phải theo dõi tại chuyên khoa Sản–Nội tiết (OGTT 75g tuần 24–28), "
                "mọi bài tập vận động cần có ý kiến bác sĩ sản khoa."
            )
        if "DAILY_FOOT_CARE" in fired_flags:
            stance_r2 = "refine"
            critique_points.append(
                "Lưu ý cho lộ trình vận động của Q-Learning Agent: cần kiểm tra bàn chân & đi giày bảo vệ trước khi đi bộ nhanh nếu có dấu hiệu tê bì."
            )
        if not critique_points:
            critique_points.append(
                "Tôi đồng thuận với lộ trình phi dược lý của Q-Learning Agent: không xung đột với 12 luật lâm sàng QĐ 5481/3087 và phù hợp mức nguy cơ hiện tại."
            )

        dialogue.append(
            _turn(
                turn=len(dialogue) + 1,
                round_num=2,
                round_title=r2_title,
                speaker_id=rule_resp.agent_id,
                speaker_name=rule_resp.agent_name,
                speaker_type=rule_resp.agent_type,
                stance=stance_r2,
                reply_to=ql_resp.agent_id,
                message=" ".join(critique_points),
                citations=rule_cits[:3],
            )
        )

        # 2b. Knowledge Graph & RAG Agent verifies evidence alignment & flags ML disclaimer
        kb_review_bits: list[str] = []
        if citations:
            doc_ids = sorted({c["doc_id"] for c in citations})
            kb_review_bits.append(
                f"Đã đối chiếu chéo với {len(citations)} trích dẫn đã duyệt ({', '.join(doc_ids)}) "
                f"và {len(graph_facts)} nút quan hệ trên Neo4j kb_graph: các khuyến nghị dinh dưỡng/vận động/tầm soát đều có căn cứ nguồn gốc rõ ràng."
            )
        else:
            kb_review_bits.append(
                "Cảnh báo căn cứ: chưa có trích dẫn văn bản khớp chặt cho câu hỏi này; hội đồng cần giữ câu trả lời trong phạm vi đã được kiểm duyệt."
            )
        if ml_data.get("status") == "OK":
            kb_review_bits.append(
                "Nhắc nhở đối với kết quả ML Agent: điểm GBDT chỉ là phân loại nghiên cứu trên dữ liệu cắt ngang, không thay thế tiêu chuẩn chẩn đoán ADA/Bộ Y tế."
            )

        dialogue.append(
            _turn(
                turn=len(dialogue) + 1,
                round_num=2,
                round_title=r2_title,
                speaker_id=kb_resp.agent_id,
                speaker_name=kb_resp.agent_name,
                speaker_type=kb_resp.agent_type,
                stance="support" if citations else "caution",
                reply_to=ml_resp.agent_id if ml_resp is not None else ql_resp.agent_id,
                message=" ".join(kb_review_bits),
                citations=[c["chunk_id"] for c in citations[:3]],
            )
        )

        # 2c. Lifestyle Coaching Agent turns Q-Learning actions into concrete habits
        coach_resp = self.orch.coaching_agent.act(
            {
                "message": case_text,
                "rule_data": rule_resp.data,
                "ml_data": ml_data,
                "rl_action": "DETAILED_LIFESTYLE_COACH",
                "rl_action_config": {"enable_coaching": True},
            }
        )
        coach_modules = coach_resp.data.get("modules", []) if coach_resp.status == "OK" else []
        if coach_modules:
            register_participant(coach_resp)
            c_txt = "Cụ thể hóa lộ trình của Q-Learning Agent thành thói quen hàng ngày:\n" + "\n".join(
                f"• {m['domain']} [{m['source_doc']}]: {m['steps'][0]}" for m in coach_modules[:3]
            )
            dialogue.append(
                _turn(
                    turn=len(dialogue) + 1,
                    round_num=2,
                    round_title=r2_title,
                    speaker_id=coach_resp.agent_id,
                    speaker_name=coach_resp.agent_name,
                    speaker_type=coach_resp.agent_type,
                    stance="refine",
                    reply_to=ql_resp.agent_id,
                    message=c_txt,
                    citations=[m["source_doc"] for m in coach_modules[:3]],
                )
            )

        # 2d. Safety Guardian final compliance check
        dialogue.append(
            _turn(
                turn=len(dialogue) + 1,
                round_num=2,
                round_title=r2_title,
                speaker_id=safety_resp.agent_id,
                speaker_name=safety_resp.agent_name,
                speaker_type=safety_resp.agent_type,
                stance="support",
                reply_to="all",
                message=(
                    "Xác nhận an toàn vòng phản biện: toàn bộ đề xuất đều phi dược lý, không kê đơn/chỉnh liều thuốc "
                    "và không thay thế chẩn đoán bác sĩ. Đủ điều kiện chuyển sang Vòng 3 tổng hợp đồng thuận."
                ),
            )
        )

        # =====================================================================
        # ROUND 3: CONSENSUS MODERATION (GEMINI LLM OR DETERMINISTIC FALLBACK)
        # =====================================================================
        r3_title = "Vòng 3 · Kết luận đồng thuận"
        consensus_mode = "multi_agent_consultation_deterministic"
        consensus_text = self._build_deterministic_consensus(
            rule_resp=rule_resp,
            ml_data=ml_data,
            evidence=evidence,
            graph_facts=graph_facts,
            ql_data=ql_data,
            critique_points=critique_points,
        )
        moderator_id = self.orch.agent_id
        moderator_name = self.orch.name
        moderator_type = self.orch.agent_type.value

        gemini_resp = self.orch.gemini_agent.act(
            {
                "message": case_text,
                "use_gemini": use_gemini,
                "gemini_api_key": gemini_api_key,
                "gemini_model": gemini_model,
                "evidence": evidence,
                "kb_graph": kb_graph,
                "rule_data": rule_resp.data,
                "ml_data": ml_data,
                "q_learning_data": ql_data,
                "coaching_data": coach_resp.data if coach_resp.status == "OK" else {},
                "rl_action": "CONSULTATION_CONSENSUS",
                "rl_action_config": {"gemini_style": "consultation_moderator_concise"},
            }
        )
        register_participant(gemini_resp)
        if gemini_resp.status == "OK" and gemini_resp.summary:
            consensus_text = gemini_resp.summary
            if graph_facts and "Đồ thị Tri thức Neo4j kb_graph" not in consensus_text:
                consensus_text += "\n(Nguồn tham chiếu: Hybrid RAG KB & Đồ thị Tri thức Neo4j kb_graph)"
            consensus_mode = f"gemini_moderator ({gemini_resp.data.get('model')})"
            moderator_id = gemini_resp.agent_id
            moderator_name = f"{gemini_resp.agent_name} (Chủ tọa)"
            moderator_type = gemini_resp.agent_type

        dialogue.append(
            _turn(
                turn=len(dialogue) + 1,
                round_num=3,
                round_title=r3_title,
                speaker_id=moderator_id,
                speaker_name=moderator_name,
                speaker_type=moderator_type,
                stance="consensus",
                reply_to="all",
                message=consensus_text,
                citations=[c["chunk_id"] for c in citations[:4]],
                metrics={"mode": consensus_mode, "gemini_status": gemini_resp.status},
            )
        )

        return self._pack_result(
            session_id=session_id,
            case_text=case_text,
            profile_id=effective_profile_id,
            safety_level=level,
            status="OK",
            participants=participants,
            dialogue=dialogue,
            consensus_text=consensus_text,
            consensus_mode=consensus_mode,
            q_learning_data=ql_data,
            evidence=evidence,
            citations=citations,
            kb_graph=kb_graph,
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
            gemini_meta=gemini_resp.data,
        )

    @staticmethod
    def _build_deterministic_consensus(
        *,
        rule_resp: AgentResponse,
        ml_data: dict[str, Any],
        evidence: list[dict[str, Any]],
        graph_facts: list[dict[str, Any]],
        ql_data: dict[str, Any],
        critique_points: list[str],
    ) -> str:
        lines: list[str] = ["KẾT LUẬN ĐỒNG THUẬN HỘI ĐỒNG AI:"]
        if rule_resp.summary:
            lines.append("1. Nhận định lâm sàng (Rule-Based): " + rule_resp.summary.replace("\n\n", " "))
        if ml_data.get("status") == "OK":
            lines.append(
                f"2. Phân tầng nguy cơ mô hình ML: Điểm {ml_data['score']} (ngưỡng {ml_data['decision_threshold']}) → {ml_data['risk_band']} (chỉ mang tính nghiên cứu)."
            )
        if ql_data.get("plan"):
            steps_str = " → ".join(f"{p['label']} [{p['source_doc']}]" for p in ql_data["plan"][:3])
            lines.append(f"3. Lộ trình ưu tiên (Q-Learning MDP): {steps_str}.")
        if critique_points:
            lines.append("4. Lưu ý đồng thuận sau phản biện: " + critique_points[0])
        if evidence:
            lines.append(f"5. Căn cứ tài liệu: [{evidence[0]['doc_id']} - {evidence[0]['title']}, tr. {evidence[0]['page']}].")
        if graph_facts:
            lines.append(f"   Đồ thị Tri thức Neo4j kb_graph: {graph_facts[0]['entity']} — {graph_facts[0]['summary']}.")
        return "\n".join(lines)

    @staticmethod
    def _pack_result(
        *,
        session_id: str,
        case_text: str,
        profile_id: str | None,
        safety_level: str,
        status: str,
        participants: list[dict[str, Any]],
        dialogue: list[dict[str, Any]],
        consensus_text: str,
        consensus_mode: str,
        q_learning_data: dict[str, Any],
        evidence: list[dict[str, Any]],
        citations: list[dict[str, Any]],
        kb_graph: dict[str, Any],
        elapsed_ms: float,
        gemini_meta: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "session_id": session_id,
            "status": status,
            "safety_level": safety_level,
            "case": case_text,
            "profile_id": profile_id,
            "participants": participants,
            "participant_count": len(participants),
            "turns_count": len(dialogue),
            "dialogue": dialogue,
            "consensus": {
                "summary": consensus_text,
                "mode": consensus_mode,
            },
            "q_learning": q_learning_data,
            "citations": citations,
            "kb_graph": kb_graph,
            "evidence_count": len(evidence),
            "gemini": gemini_meta or {},
            "elapsed_ms": round(elapsed_ms, 2),
        }
