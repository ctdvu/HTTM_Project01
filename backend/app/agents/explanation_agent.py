"""Explanation Agent (A_exp): Produces structured, evidence-grounded Decision-Support Reports."""
from __future__ import annotations

from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent

EDUCATIONAL_DISCLAIMER = (
    "TUYÊN BỐ GIỚI HẠN (EDUCATIONAL & RESEARCH PROTOTYPE): Hệ thống này chỉ phục vụ mục đích học thuật và "
    "hỗ trợ tham khảo, KHÔNG phải là công cụ chẩn đoán hay điều trị lâm sàng đã được kiểm định. "
    "Không tự ý kê đơn, thay đổi liều thuốc hoặc trì hoãn thăm khám bác sĩ dựa trên kết quả của hệ thống."
)


class ExplanationAgent(BaseAgent):
    """Synthesizes a structured Decision-Support Report separating Prediction, Rules, Evidence, and Limitations."""

    agent_id = "explanation_agent"
    name = "Explanation Agent"
    agent_type = AgentType.EXPLANATION
    version = "1.0.0"
    role = "Tạo báo cáo hỗ trợ quyết định có cấu trúc (Dự đoán DL/ML + Luật lâm sàng + Bằng chứng KG/RAG + Cờ kiểm duyệt + Giới hạn)"
    capabilities = (
        "structured_decision_support_report",
        "source_separated_aggregation",
        "conflict_and_uncertainty_highlighting",
        "safety_disclaimer_enforcement",
    )

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        request_id = str(context.get("request_id") or "")
        validation = dict(context.get("validation") or {})
        dl_prediction = dict(context.get("dl_prediction") or {})
        ml_prediction = dict(context.get("ml_prediction") or {})
        rule_engine = dict(context.get("rule_engine") or {})
        evidence = list(context.get("evidence") or [])
        citations = list(context.get("citations") or [])
        kb_graph = dict(context.get("kb_graph") or {})
        q_learning = dict(context.get("q_learning") or {})
        llm_summary = str(context.get("llm_summary") or "").strip()

        fired_rules = list(rule_engine.get("fired_rules") or [])
        review_flags = list(rule_engine.get("review_flags") or [])
        graph_facts = list(kb_graph.get("facts") or [])

        limitations: list[str] = [
            "Mô hình Deep Learning / Machine Learning chỉ được huấn luyện trên tập dữ liệu nghiên cứu cắt ngang (không phải xác suất mắc bệnh tương lai và chưa được kiểm định lâm sàng).",
            "Các luật lâm sàng cần được bác sĩ chuyên khoa thẩm định trước bất kỳ ứng dụng thực tế nào.",
            "Hệ thống tuyệt đối không kê đơn thuốc, không tính/điều chỉnh liều insulin hay thuốc hạ đường huyết.",
        ]
        if q_learning.get("plan"):
            limitations.append(
                "Lộ trình từ tác tử Học tăng cường (RL/Q-Learning) chỉ được huấn luyện trong môi trường mô phỏng tổng hợp (simulation-only), mang tính giáo dục lối sống."
            )
        if review_flags:
            limitations.append(
                "Phát hiện kết quả không chắc chắn hoặc xung đột giữa các tác tử — bắt buộc chuyển nhân viên y tế có chuyên môn xem xét."
            )

        sections: list[str] = []

        # 1. Prediction summary (explicitly separated from diagnosis)
        if dl_prediction.get("status") == "OK":
            sections.append(
                f"1) Dự đoán Deep Learning ({dl_prediction.get('model_version')}): "
                f"Nhãn={dl_prediction.get('prediction')} | Điểm={dl_prediction.get('score')} "
                f"(ngưỡng={dl_prediction.get('decision_threshold')}) -> {dl_prediction.get('risk_band')}."
            )
        if ml_prediction.get("status") == "OK":
            sections.append(
                f"   Đối chiếu ML ({ml_prediction.get('selected_candidate')}): "
                f"Nhãn={ml_prediction.get('predicted_label')} | Điểm={ml_prediction.get('score')} "
                f"(ngưỡng={ml_prediction.get('decision_threshold')}) -> {ml_prediction.get('risk_band')}."
            )

        # 2. Rule-Based reasoning & review flags
        if fired_rules:
            rule_summary = "; ".join(
                f"[{r['rule_id']}] {r.get('conclusion', '')}" for r in fired_rules[:4] if r.get("conclusion")
            )
            sections.append(f"2) Suy luận Luật lâm sàng ({len(fired_rules)} luật kích hoạt): {rule_summary}")
        if review_flags:
            flag_summary = "; ".join(f"[{f['flag']}] {f['reason']}" for f in review_flags)
            sections.append(f"   ⚠️ Cờ kiểm duyệt chuyên môn (Human Review Required): {flag_summary}")

        # 3. Grounded KG/RAG evidence
        if evidence or graph_facts:
            ev_bits: list[str] = []
            if evidence:
                e0 = evidence[0]
                ev_bits.append(f"[{e0['doc_id']} - {e0['title']}, tr. {e0['page']}]: {e0['excerpt'][:220]}")
            if graph_facts:
                g0 = graph_facts[0]
                srcs = ", ".join(g0.get("source_docs", []))
                ev_bits.append(f"[Neo4j kb_graph ({g0.get('category')})]: {g0.get('entity')} — {g0.get('summary')} (Nguồn: {srcs})")
            sections.append("3) Bằng chứng tri thức (KG/RAG): " + " | ".join(ev_bits))

        # 4. Optional RL simulation educational pathway
        if q_learning.get("plan"):
            rl_steps = " → ".join(f"{p['label']} [{p['source_doc']}]" for p in q_learning["plan"][:3])
            sections.append(f"4) Mô phỏng lộ trình giáo dục (RL/Q-Learning simulation-only): {rl_steps}.")

        if llm_summary:
            sections.append(f"5) Diễn giải tổng hợp ngôn ngữ tự nhiên:\n{llm_summary}")

        sections.append(f"Giới hạn & Khuyến cáo: {EDUCATIONAL_DISCLAIMER}")

        narrative = "\n\n".join(sections)
        report: dict[str, Any] = {
            "request_id": request_id,
            "report_type": "diabetes_decision_support_report",
            "requires_human_review": len(review_flags) > 0,
            "patient_validation": {
                "valid": validation.get("valid", True),
                "validated_features": validation.get("validated_features", {}),
                "warnings": validation.get("warnings", []),
            },
            "prediction": {
                "dl_model": dl_prediction if dl_prediction else None,
                "ml_model": ml_prediction if ml_prediction else None,
                "what_if_scenarios": (dl_prediction.get("what_if") or {}).get("scenarios", []) if dl_prediction else [],
                "is_clinical_diagnosis": False,
            },
            "rule_results": {
                "fired_count": len(fired_rules),
                "fired_rules": fired_rules,
                "review_flags": review_flags,
            },
            "retrieved_evidence": {
                "rag_evidence_count": len(evidence),
                "citations": citations,
                "neo4j_graph_facts_count": len(graph_facts),
                "neo4j_graph_facts": graph_facts[:5],
            },
            "rl_simulation": {
                "simulation_only": True,
                "start_state": q_learning.get("start_state"),
                "plan": q_learning.get("plan", []),
            }
            if q_learning.get("plan")
            else None,
            "limitations": limitations,
            "disclaimer": EDUCATIONAL_DISCLAIMER,
            "narrative": narrative,
        }

        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status="OK",
            summary=narrative,
            data=report,
            evidence=evidence,
            citations=citations,
            confidence=0.95 if (evidence or fired_rules or dl_prediction.get("status") == "OK") else 0.75,
            actions_taken=[
                "build_decision_support_report",
                f"review_flags:{len(review_flags)}",
                f"citations:{len(citations)}",
            ],
            metadata={"requires_human_review": len(review_flags) > 0},
        )
