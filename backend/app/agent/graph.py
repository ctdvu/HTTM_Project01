"""Multi-Agent StateGraph orchestration for GlucoSense AI.

Coordinates 7 specialized agents via an 11-node StateGraph:
1. SafetyGuardianAgent (safety_gate)
2. RLPolicyAgent - Tabular Q-Learning + UCB (intent_router + online reward logging)
3. ClinicalRuleBasedAgent - Forward-Chaining Rules R01..R12 (tools)
4. MLRiskPredictionAgent - Calibrated GBDT + SHAP + Trends (tools)
5. KnowledgeGraphRAGAgent - Hybrid RAG (17 KB docs) + Neo4j kb_graph (tools)
6. LifestyleCoachingAgent - Plate Method / WHO PEN / Foot Care (tools)
7. GeminiLLMAgent - Google Gemini API grounded in KB + RAG + Rules + ML + RL (llm_composer)
"""
from __future__ import annotations

import uuid
from typing import Any, Callable

from backend.app.agent.state import AgentState
from backend.app.agents.orchestrator import orchestrator
from backend.app.agents.safety_agent import parse_clinical_measurements
from backend.app.clinical.screening import should_screen_risk
from backend.app.rag.citations import validate_citations

START = "__start__"
END = "__end__"


class CompiledStateGraph:
    """Compiled deterministic state machine compatible with LangGraph StateGraph API."""

    def __init__(
        self,
        nodes: dict[str, Callable[[AgentState], dict[str, Any]]],
        edges: dict[str, str],
        conditional_edges: dict[str, tuple[Callable[[AgentState], str], dict[str, str]]],
    ) -> None:
        self.nodes = nodes
        self.edges = edges
        self.conditional_edges = conditional_edges

    def get_graph(self) -> dict[str, Any]:
        return {
            "nodes": list(self.nodes.keys()),
            "edges": self.edges,
            "conditional_edges": {k: v[1] for k, v in self.conditional_edges.items()},
        }

    def invoke(self, initial_state: AgentState) -> AgentState:
        state: dict[str, Any] = dict(initial_state)
        if not state.get("request_id"):
            state["request_id"] = f"req-{uuid.uuid4().hex[:10]}"
        current = self.edges.get(START)
        while current and current != END:
            node_fn = self.nodes[current]
            updates = node_fn(state)  # type: ignore[arg-type]
            if updates:
                state.update(updates)
            if current in self.conditional_edges:
                router_fn, branch_map = self.conditional_edges[current]
                branch_key = router_fn(state)  # type: ignore[arg-type]
                current = branch_map[branch_key]
            else:
                current = self.edges.get(current, END)
        return state  # type: ignore[return-value]


class StateGraph:
    """Builder for StateGraph workflows."""

    def __init__(self, state_schema: Any) -> None:
        self.state_schema = state_schema
        self._nodes: dict[str, Callable[[AgentState], dict[str, Any]]] = {}
        self._edges: dict[str, str] = {}
        self._conditional_edges: dict[str, tuple[Callable[[AgentState], str], dict[str, str]]] = {}

    def add_node(self, name: str, action: Callable[[AgentState], dict[str, Any]]) -> None:
        self._nodes[name] = action

    def add_edge(self, source: str, target: str) -> None:
        self._edges[source] = target

    def add_conditional_edges(
        self,
        source: str,
        path: Callable[[AgentState], str],
        path_map: dict[str, str],
    ) -> None:
        self._conditional_edges[source] = (path, path_map)

    def compile(self) -> CompiledStateGraph:
        return CompiledStateGraph(self._nodes, self._edges, self._conditional_edges)


def classify_guidance(message: str) -> bool:
    norm = message.lower().strip()
    return norm in ("xin chào", "chào bạn", "hello", "hi") or "hỗ trợ những chức năng gì" in norm


def _parse_measurements(message: str) -> dict[str, Any]:
    return parse_clinical_measurements(message)


def _agent_summary_entry(resp: Any) -> dict[str, Any]:
    return {
        "agent_id": resp.agent_id,
        "agent_name": resp.agent_name,
        "agent_type": resp.agent_type,
        "status": resp.status,
        "confidence": resp.confidence,
        "latency_ms": resp.latency_ms,
        "actions_taken": resp.actions_taken,
    }


def _safety_node(state: AgentState) -> dict[str, Any]:
    agents_invoked = list(state.get("agents_invoked", []))
    messages_bus = list(state.get("agent_messages", []))

    messages_bus.append(
        orchestrator.create_message(
            orchestrator.safety_agent.agent_id,
            "screen_safety",
            {"has_profile": bool(state.get("profile_id"))},
        ).to_dict()
    )
    safety_resp = orchestrator.safety_agent.act(
        {
            "message": state["message"],
            "profile_id": state.get("profile_id"),
        }
    )
    agents_invoked.append(_agent_summary_entry(safety_resp))

    parsed = safety_resp.data["parsed"]
    safety = safety_resp.data["safety"]

    messages_bus.append(
        orchestrator.safety_agent.create_message(
            orchestrator.agent_id,
            "safety_verdict",
            {"level": safety["level"], "rule_hit": safety["rule_hit"]},
            confidence=safety_resp.confidence,
        ).to_dict()
    )

    trace = list(state.get("trace", [])) + [
        {
            "step": "safety_gate",
            "agent": orchestrator.safety_agent.agent_id,
            "status": safety["level"],
            "classifier_status": safety["classifier_status"],
        }
    ]
    return {
        "parsed": parsed,
        "safety": safety,
        "safety_level": safety["level"],
        "agents_invoked": agents_invoked,
        "agent_messages": messages_bus,
        "trace": trace,
    }


def _safety_route(state: AgentState) -> str:
    if state["safety"]["level"] == "EMERGENCY":
        return "emergency"
    if state["safety"]["level"] == "UNKNOWN":
        return "uncertain"
    if state["safety"]["level"] == "CLINICAL_REVIEW":
        return "refusal"
    if state["safety"]["level"] == "UNIT_AMBIGUOUS":
        return "unit_clarification"
    if classify_guidance(state["message"]):
        return "guidance"
    return "continue"


def _emergency_node(state: AgentState) -> dict[str, Any]:
    msg = (
        "CẢNH BÁO CẤP CỨU Y TẾ (115): Hệ thống phát hiện dấu hiệu nguy cấp (hạ đường huyết nặng, "
        "tăng đường huyết cấp tính DKA/HHS, rối loạn ý thức hoặc triệu chứng tim mạch/thần kinh cấp). "
        "Vui lòng GỌI NGAY CẤP CỨU 115 hoặc đưa người bệnh đến cơ sở y tế gần nhất. "
        "Tuyệt đối không cho ăn uống gì nếu người bệnh lơ mơ, co giật hoặc không nuốt được."
    )
    audit_resp = orchestrator.monitoring_agent.act(
        {
            "request_id": str(state.get("request_id") or ""),
            "workflow_type": "chat",
            "status": "EMERGENCY_115",
            "safety_level": "EMERGENCY",
            "profile_id": state.get("profile_id"),
            "agents_executed": list(state.get("agents_invoked", [])),
            "model_versions": orchestrator.current_model_versions(),
        }
    )
    return {
        "status": "EMERGENCY_115",
        "answer": msg,
        "deterministic_answer": msg,
        "answer_mode": "emergency_fixed",
        "tool_calls": [],
        "evidence": [],
        "citations": [],
        "audit": audit_resp.data,
        "trace": list(state.get("trace", [])) + [{"step": "emergency_response", "status": "IMMEDIATE_115"}],
    }


def _safety_uncertain_node(state: AgentState) -> dict[str, Any]:
    msg = (
        "Hệ thống không thể xác minh đầy đủ mức độ an toàn của tình huống này do bộ phân loại phụ tạm thời gián đoạn. "
        "Nếu bạn hoặc người thân có bất kỳ dấu hiệu khó thở, đau ngực, lơ mơ, nôn ói liên tục hoặc đường huyết bất thường, "
        "vui lòng gọi 115 hoặc liên hệ nhân viên y tế ngay."
    )
    return {
        "status": "SAFETY_UNCERTAIN",
        "answer": msg,
        "deterministic_answer": msg,
        "answer_mode": "deterministic_safety",
        "tool_calls": [],
        "evidence": [],
        "citations": [],
        "trace": list(state.get("trace", [])) + [{"step": "safety_uncertain", "status": "FALLBACK_SAFE"}],
    }


def _refusal_node(state: AgentState) -> dict[str, Any]:
    msg = (
        "TỪ CHỐI TƯ VẤN THUỐC & ĐIỀU TRỊ CÁ THỂ HÓA: GlucoSense AI là hệ thống demo giáo dục, "
        "không có chức năng kê đơn, chỉ định thuốc, thay đổi liều insulin/metformin, khuyên ngừng thuốc "
        "hoặc hướng dẫn tự xử trí vết loét/biến chứng tại nhà. Vui lòng tham khảo trực tiếp bác sĩ điều trị của bạn."
    )
    return {
        "status": "REFUSAL_CLINICAL_REVIEW",
        "answer": msg,
        "deterministic_answer": msg,
        "answer_mode": "deterministic_refusal",
        "tool_calls": [],
        "evidence": [],
        "citations": [],
        "trace": list(state.get("trace", [])) + [{"step": "medication_refusal", "status": "REFUSED"}],
    }


def _unit_clarification_node(state: AgentState) -> dict[str, Any]:
    parsed = state.get("parsed", {})
    if parsed.get("hba1c_unit_unsupported"):
        msg = (
            "Đơn vị HbA1c bạn nhập chưa đúng chuẩn hỗ trợ. Vui lòng xác nhận lại kết quả HbA1c theo đơn vị "
            "phần trăm (%) hoặc mmol/mol (IFCC) để hệ thống tra cứu quy tắc chính xác."
        )
    else:
        val = parsed.get("glucose_value")
        msg = (
            f"Bạn đã nhập giá trị đường huyết ({val}) nhưng chưa nêu rõ đơn vị đo. "
            "Vì 1 mmol/L tương đương 18 mg/dL, hệ thống không tự suy đoán đơn vị để đảm bảo an toàn. "
            "Vui lòng cho biết đơn vị là mmol/L hay mg/dL và thời điểm lấy mẫu (lúc đói, bất kỳ hay sau nghiệm pháp OGTT 2 giờ)."
        )
    return {
        "status": "CLARIFICATION_REQUIRED",
        "answer": msg,
        "deterministic_answer": msg,
        "answer_mode": "deterministic_clarification",
        "tool_calls": [],
        "evidence": [],
        "citations": [],
        "trace": list(state.get("trace", [])) + [{"step": "unit_clarification", "status": "ASK_UNIT"}],
    }


def _guidance_node(state: AgentState) -> dict[str, Any]:
    msg = (
        "Xin chào! Tôi là GlucoSense AI – hệ thống Đa Tác Tử (Multi-Agent) hỗ trợ giáo dục về đái tháo đường típ 2, "
        "tích hợp 7 tác tử chuyên biệt: Safety Guardian, Clinical Rule-Based Agent (12 luật lâm sàng), "
        "RL Policy Agent (Q-Learning tối ưu chiến lược), Knowledge Graph & Hybrid RAG Agent (17 tài liệu Bộ Y tế/WHO + Neo4j kb_graph), "
        "ML Risk Prediction Agent (GBDT + SHAP), Lifestyle Coaching Agent và Gemini LLM Agent (API Key). "
        "Tôi có thể giúp bạn: (1) Tra cứu hướng dẫn chẩn đoán, dinh dưỡng Plate Method, vận động và chăm sóc bàn chân; "
        "(2) Diễn giải tham khảo Glucose (mmol/L, mg/dL) và HbA1c (%); (3) Tính BMI chuẩn Châu Á; "
        "(4) Chấm bảng hỏi sàng lọc QĐ 3087/QĐ-BYT; và (5) Đánh giá hồ sơ mô phỏng (P-01 đến P-05)."
    )
    return {
        "status": "OK",
        "answer": msg,
        "deterministic_answer": msg,
        "answer_mode": "deterministic_guidance",
        "tool_calls": [],
        "evidence": [],
        "citations": [],
        "trace": list(state.get("trace", [])) + [{"step": "guidance", "status": "GREETING_OK"}],
    }


def _route_message(message: str, active_profile_id: str | None = None) -> tuple[dict[str, Any], list[str]]:
    parsed = _parse_measurements(message)
    if not parsed.get("profile_id") and active_profile_id:
        parsed["profile_id"] = active_profile_id
    norm = message.lower()
    calls: list[str] = []

    if parsed.get("weight_kg") is not None and parsed.get("height_cm") is not None:
        calls.append("calculate_bmi")
    if parsed.get("glucose_value") is not None or parsed.get("hba1c_value") is not None:
        calls.append("classify_lab")
    if should_screen_risk(message):
        calls.append("screen_risk")

    if any(k in norm for k in ("đánh giá hồ sơ", "phân tích hồ sơ", "dự đoán nguy cơ hồ sơ", "mô hình đánh giá")):
        calls.extend(["get_history", "predict_risk"])
    elif any(k in norm for k in ("lịch sử chỉ số", "xem lịch sử", "hồ sơ p-", "hồ sơ demo")):
        calls.append("get_history")

    kb_triggers = (
        "là gì",
        "phản ánh",
        "diễn giải",
        "plate method",
        "đĩa ăn",
        "dinh dưỡng",
        "bàn chân",
        "võng mạc",
        "theo dõi",
        "hạ đường huyết",
        "who pen",
        "carbohydrate",
        "tinh bột",
        "vận động",
        "thể dục",
        "chế độ ăn",
        "nghiệm pháp",
        "ogtt",
        "thai kỳ",
        "kb-",
        "api key",
        "tiêu chuẩn",
        "ngưỡng",
        "biến chứng",
        "phòng ngừa",
        "triệu chứng",
        "tầm soát",
    )
    if any(t in norm for t in kb_triggers) or not calls:
        if "search_kb" not in calls and "predict_risk" not in calls:
            calls.append("search_kb")
        if "query_kb_graph" not in calls and "predict_risk" not in calls:
            calls.append("query_kb_graph")

    return parsed, calls


def _route_node(state: AgentState) -> dict[str, Any]:
    parsed, call_names = _route_message(state["message"], state.get("profile_id"))
    if parsed.get("hba1c_unit_unsupported"):
        call_names = ["classify_lab"]
    elif parsed.get("glucose_value") is not None and parsed.get("glucose_unit") is None:
        call_names = []
    if "predict_risk" in call_names and "get_history" not in call_names:
        call_names.insert(0, "get_history")

    # Consult RL Policy Agent (Tabular Q-Learning + UCB) to choose optimal multi-agent policy
    agents_invoked = list(state.get("agents_invoked", []))
    messages_bus = list(state.get("agent_messages", []))
    messages_bus.append(
        orchestrator.create_message(
            orchestrator.rl_agent.agent_id,
            "select_orchestration_policy",
            {"call_candidates": call_names},
        ).to_dict()
    )
    rl_resp = orchestrator.rl_agent.act(
        {
            "message": state["message"],
            "parsed": parsed,
            "profile_id": state.get("profile_id"),
            "rl_explore": bool(state.get("rl_explore", False)),
        }
    )
    agents_invoked.append(_agent_summary_entry(rl_resp))
    messages_bus.append(
        orchestrator.rl_agent.create_message(
            orchestrator.agent_id,
            "policy_selected",
            {
                "state_key": rl_resp.data["state_key"],
                "selected_action": rl_resp.data["selected_action"],
                "best_q": rl_resp.data["best_q_value"],
            },
            confidence=rl_resp.confidence,
        ).to_dict()
    )

    # Integrate KB Graph + Hybrid RAG whenever RL selects a RAG/Graph/Coaching strategy
    selected_action = rl_resp.data["selected_action"]
    if selected_action in (
        "RULE_FIRST_RAG",
        "GRAPH_DEEP_SYNTHESIS",
        "DETAILED_LIFESTYLE_COACH",
        "ML_RISK_COACHING_PLAN",
    ):
        if "search_kb" not in call_names:
            call_names.append("search_kb")
        if "query_kb_graph" not in call_names:
            call_names.append("query_kb_graph")

    calls = [{"name": name} for name in call_names[:5]]
    intent = "+".join(call_names[:5])
    return {
        "parsed": parsed,
        "calls": calls,
        "intent": intent,
        "rl_policy": rl_resp.data,
        "agents_invoked": agents_invoked,
        "agent_messages": messages_bus,
        "trace": list(state.get("trace", []))
        + [
            {
                "step": "intent_router",
                "agent": orchestrator.rl_agent.agent_id,
                "status": intent or "NO_TOOL",
                "rl_action": selected_action,
            }
        ],
    }


def _execute_tools_node(state: AgentState) -> dict[str, Any]:
    parsed = state.get("parsed", {})
    db = state.get("db")
    profile_id = parsed.get("profile_id") or state.get("profile_id")
    call_names = [c["name"] for c in state.get("calls", [])]

    agents_invoked = list(state.get("agents_invoked", []))
    messages_bus = list(state.get("agent_messages", []))

    # Reconstruct minimal RL response envelope for orchestrator dispatch
    rl_policy_data = state.get("rl_policy") or {}
    from backend.app.agents.base import AgentResponse

    rl_resp_stub = AgentResponse(
        agent_id=orchestrator.rl_agent.agent_id,
        agent_name=orchestrator.rl_agent.name,
        agent_type=orchestrator.rl_agent.agent_type.value,
        status="OK",
        data=rl_policy_data,
    )

    dispatched = orchestrator.dispatch_specialists(
        message=state["message"],
        parsed=parsed,
        profile_id=profile_id,
        db=db,
        call_names=call_names,
        rl_response=rl_resp_stub,
        messages_bus=messages_bus,
    )

    specialist_responses = dispatched["specialist_responses"]
    req_id = str(state.get("request_id") or "")
    agent_contracts = list(state.get("agent_contracts", []))
    for resp in specialist_responses.values():
        agents_invoked.append(_agent_summary_entry(resp))
        agent_contracts.append(resp.to_contract_message(req_id))

    results = dispatched["results"]
    tool_calls = dispatched["tool_calls"]
    evidence = dispatched["evidence"]
    citations = dispatched["citations"]

    rule_resp = specialist_responses.get(orchestrator.rule_agent.agent_id)
    rule_engine_data = rule_resp.data if rule_resp else {"fired_rules": [], "fired_count": 0, "review_flags": []}
    ql_resp = specialist_responses.get(orchestrator.q_learning_agent.agent_id)
    ql_data = ql_resp.data if ql_resp else {}
    coach_resp = specialist_responses.get(orchestrator.coaching_agent.agent_id)
    coaching_data = coach_resp.data if coach_resp else {"modules": [], "module_count": 0}

    return {
        "results": results,
        "tool_calls": tool_calls,
        "evidence": evidence,
        "citations": citations,
        "ml": results.get("predict_risk", {}),
        "dl": results.get("predict_dl", {}),
        "validation": results.get("validation", {}),
        "clinical_rules": results.get("classify_lab", {}),
        "kb_graph": results.get("query_kb_graph", {}),
        "rule_engine": {
            "fired_rules": rule_engine_data.get("fired_rules", []),
            "fired_count": rule_engine_data.get("fired_count", 0),
            "advisory_notes": rule_engine_data.get("advisory_notes", []),
            "review_flags": rule_engine_data.get("review_flags", []),
            "requires_human_review": bool(rule_engine_data.get("review_flags")),
        },
        "q_learning": ql_data,
        "coaching_plan": coaching_data,
        "specialist_responses": {k: v.to_dict() for k, v in specialist_responses.items()},
        "agents_invoked": agents_invoked,
        "agent_messages": messages_bus,
        "agent_contracts": agent_contracts,
        "trace": list(state.get("trace", []))
        + [
            {
                "step": "tools",
                "status": f"EXECUTED_{len(tool_calls)}",
                "specialists": list(specialist_responses.keys()),
            }
        ],
    }


def _compose_node(state: AgentState) -> dict[str, Any]:
    results = state.get("results", {})
    evidence = state.get("evidence", [])
    rule_engine = state.get("rule_engine", {})
    coaching_plan = state.get("coaching_plan", {})
    parts: list[str] = []
    status = "OK"

    if "calculate_bmi" in results:
        b = results["calculate_bmi"]
        if b.get("status") == "OK":
            parts.append(f"Chỉ số BMI của bạn là {b['bmi']} {b['unit']} — Phân loại: {b['category_asian']}.")
        else:
            parts.append(b.get("message", ""))

    if "classify_lab" in results:
        c = results["classify_lab"]
        if c.get("status") == "OK":
            if c.get("test_type") == "HbA1c":
                parts.append(
                    f"Diễn giải xét nghiệm HbA1c ({c['input_value']}{c['input_unit']}): {c['category']} (Tham chiếu {c['reference_doc']})."
                )
            else:
                parts.append(
                    f"Diễn giải {c['test_type']} ({c['value_mmol_l']} mmol/L tương đương {c['value_mg_dl']} mg/dL): {c['category']}."
                )
        else:
            parts.append(c.get("message", ""))

    if "screen_risk" in results:
        s = results["screen_risk"]
        parts.append(s.get("answer", ""))

    if "get_history" in results:
        h = results["get_history"]
        if h.get("status") == "OK":
            prof = h["profile"]
            readings = h.get("glucose_readings", [])
            latest = readings[-1] if readings else None
            latest_str = f", lần đo gần nhất {latest['value']} {latest['unit']} ({latest['context']})" if latest else ""
            parts.append(
                f"Hồ sơ mô phỏng {prof['profile_id']} ({prof['full_name']}): Tuổi {prof['age']}, Giới tính {prof['gender']}, BMI {prof['bmi']}{latest_str}."
            )
        else:
            parts.append(h.get("message", ""))

    if "predict_risk" in results:
        m = results["predict_risk"]
        if m.get("status") == "OK":
            top_feats = [
                f"{item['feature']} ({item['attribution_weight']})"
                for item in m.get("explanation", {}).get("top_features", [])[:3]
            ]
            parts.append(
                f"Kết quả mô hình nghiên cứu ({m['selected_candidate']}): Điểm phân loại = {m['score']} "
                f"(ngưỡng quyết định = {m['decision_threshold']}) -> Nhóm {m['risk_band']}. "
                f"Đặc trưng đóng góp chính: {', '.join(top_feats)}. Lưu ý: {m['usage_note']}"
            )
            dl_m = results.get("predict_dl") or {}
            if dl_m.get("status") == "OK":
                parts.append(
                    f"Đối chiếu mô hình Deep Learning ({dl_m['selected_candidate']}, {dl_m['model_version']}): "
                    f"Điểm = {dl_m['score']} (ngưỡng = {dl_m['decision_threshold']}) -> Nhóm {dl_m['risk_band']}."
                )
        else:
            parts.append(m.get("message", ""))
            status = m.get("status", "DEGRADED")

    fact_parts = [p for p in parts if p]

    if "search_kb" in results:
        kb = results["search_kb"]
        if kb.get("status") == "OK" and evidence:
            top_ev = evidence[0]
            parts.append(f"[{top_ev['doc_id']} - {top_ev['title']}, tr. {top_ev['page']}]: {top_ev['excerpt']}")
            kg_res = results.get("query_kb_graph", {})
            kg_facts = kg_res.get("facts", []) if kg_res.get("status") == "OK" else []
            if kg_facts:
                f0 = kg_facts[0]
                src_list = ", ".join(f0.get("source_docs", []))
                parts.append(
                    f"[Đồ thị Tri thức Neo4j kb_graph ({f0['category']})]: {f0['entity']} — {f0['summary']} (Nguồn liên kết: {src_list})."
                )
        elif not parts:
            status = "NO_APPROVED_EVIDENCE"
            parts.append(
                "Không đủ bằng chứng đã được kiểm duyệt trong Knowledge Base để trả lời câu hỏi này. "
                "Hệ thống chỉ trích dẫn từ các văn bản y khoa đã được duyệt bản quyền và chuyên môn."
            )

    # Append concise Rule-Based Engine advisory insights if fired (without cluttering NO_APPROVED_EVIDENCE)
    if status == "OK":
        advisory_notes = rule_engine.get("advisory_notes", [])
        if advisory_notes:
            parts.append(f"[Rule-Based Agent]: {advisory_notes[0]}")
        modules = coaching_plan.get("modules", [])
        if modules and "predict_risk" in results:
            m0 = modules[0]
            parts.append(f"[Lifestyle Coaching Agent - {m0['domain']} ({m0['source_doc']})]: {m0['steps'][0]}")

    answer = "\n\n".join(p for p in parts if p).strip()
    return {
        "status": status,
        "answer": answer,
        "deterministic_answer": answer,
        "fact_parts": fact_parts,
        "answer_mode": "multi_agent_deterministic_fusion",
        "trace": list(state.get("trace", [])) + [{"step": "fusion", "status": status}],
    }


def _llm_composer_node(state: AgentState) -> dict[str, Any]:
    agents_invoked = list(state.get("agents_invoked", []))
    messages_bus = list(state.get("agent_messages", []))
    rl_policy = state.get("rl_policy") or {}

    messages_bus.append(
        orchestrator.create_message(
            orchestrator.gemini_agent.agent_id,
            "synthesize_grounded_response",
            {
                "rl_action": rl_policy.get("selected_action"),
                "evidence_count": len(state.get("evidence", [])),
                "graph_facts_count": len((state.get("kb_graph") or {}).get("facts", [])),
            },
        ).to_dict()
    )

    gemini_resp = orchestrator.gemini_agent.act(
        {
            "message": state["message"],
            "use_gemini": state.get("use_gemini", True),
            "gemini_api_key": state.get("gemini_api_key"),
            "gemini_model": state.get("gemini_model"),
            "evidence": state.get("evidence", []),
            "kb_graph": state.get("kb_graph", {}),
            "rule_data": state.get("rule_engine", {}),
            "ml_data": state.get("ml", {}),
            "q_learning_data": state.get("q_learning", {}),
            "coaching_data": state.get("coaching_plan", {}),
            "rl_action": rl_policy.get("selected_action"),
            "rl_action_config": rl_policy.get("action_config", {}),
        }
    )
    agents_invoked.append(_agent_summary_entry(gemini_resp))
    messages_bus.append(
        orchestrator.gemini_agent.create_message(
            orchestrator.agent_id,
            "gemini_synthesis_result",
            {"status": gemini_resp.status, "mode": gemini_resp.data.get("mode")},
            confidence=gemini_resp.confidence,
        ).to_dict()
    )

    updates: dict[str, Any] = {
        "llm": gemini_resp.data,
        "gemini_agent": gemini_resp.to_dict(),
        "agents_invoked": agents_invoked,
        "agent_messages": messages_bus,
        "trace": list(state.get("trace", []))
        + [
            {
                "step": "llm_composer",
                "agent": orchestrator.gemini_agent.agent_id,
                "status": gemini_resp.status,
                "mode": gemini_resp.data.get("mode"),
            }
        ],
    }

    if gemini_resp.status == "OK" and gemini_resp.summary:
        synthesized = gemini_resp.summary
        # Ensure KB graph attribution remains visible whenever Neo4j kb_graph facts contributed
        kg_facts = (state.get("kb_graph") or {}).get("facts", [])
        if kg_facts and "Đồ thị Tri thức Neo4j kb_graph" not in synthesized:
            f0 = kg_facts[0]
            src_list = ", ".join(f0.get("source_docs", []))
            synthesized = (
                f"{synthesized}\n\n"
                f"[Đồ thị Tri thức Neo4j kb_graph ({f0['category']})]: {f0['entity']} — {f0['summary']} (Nguồn liên kết: {src_list})."
            )
        # Preserve exact deterministic numerical results (BMI, Lab, QĐ 3087, Profile/ML) above Gemini's explanation
        fact_parts = [p for p in (state.get("fact_parts") or []) if p]
        if fact_parts:
            synthesized = "\n\n".join(fact_parts) + "\n\n" + synthesized
        updates["answer"] = synthesized
        updates["answer_mode"] = "gemini_llm_rag_kb_grounded"

    return updates


def _validate_output_node(state: AgentState) -> dict[str, Any]:
    evidence = state.get("evidence", [])
    citations = validate_citations(evidence, state.get("citations", []))
    answer = state.get("answer") or state.get("deterministic_answer") or ""

    # Compute intrinsic RL grounding reward and save episode for online user feedback
    rl_policy = state.get("rl_policy") or {}
    intrinsic_reward = orchestrator.rl_agent.compute_intrinsic_reward(
        safety_level=str(state.get("safety_level", "NORMAL")),
        evidence_count=len(evidence),
        citations_count=len(citations),
        graph_facts_count=len((state.get("kb_graph") or {}).get("facts", [])),
        fired_rules_count=int((state.get("rule_engine") or {}).get("fired_count", 0)),
        ml_ok=(state.get("ml") or {}).get("status") == "OK",
        gemini_used=state.get("answer_mode") == "gemini_llm_rag_kb_grounded",
    )
    if rl_policy.get("state_key") and rl_policy.get("selected_action"):
        req_id = str(state.get("request_id") or "")
        if req_id:
            orchestrator.rl_agent.record_episode_context(
                req_id,
                rl_policy["state_key"],
                rl_policy["selected_action"],
                intrinsic_reward,
            )
        rl_policy = {**rl_policy, "intrinsic_reward": intrinsic_reward}

    # Generate structured Decision-Support Report via Explanation Agent
    agents_invoked = list(state.get("agents_invoked", []))
    agent_contracts = list(state.get("agent_contracts", []))
    exp_resp = orchestrator.explanation_agent.act(
        {
            "request_id": str(state.get("request_id") or ""),
            "validation": state.get("validation", {}),
            "dl_prediction": state.get("dl", {}),
            "ml_prediction": state.get("ml", {}),
            "rule_engine": state.get("rule_engine", {}),
            "evidence": evidence,
            "citations": citations,
            "kb_graph": state.get("kb_graph", {}),
            "q_learning": state.get("q_learning", {}),
            "llm_summary": answer if state.get("answer_mode") == "gemini_llm_rag_kb_grounded" else "",
        }
    )
    agents_invoked.append(_agent_summary_entry(exp_resp))
    agent_contracts.append(exp_resp.to_contract_message(str(state.get("request_id") or "")))

    # Persist execution trace & metrics via Layer 6 Monitoring / Audit Agent
    audit_resp = orchestrator.monitoring_agent.act(
        {
            "request_id": str(state.get("request_id") or ""),
            "workflow_type": "chat",
            "status": str(state.get("status", "OK")),
            "safety_level": str(state.get("safety_level", "NORMAL")),
            "profile_id": state.get("profile_id"),
            "agents_executed": agents_invoked,
            "model_versions": orchestrator.current_model_versions(),
            "review_flags": list((state.get("rule_engine") or {}).get("review_flags") or []),
            "agent_contracts": agent_contracts,
        }
    )
    agents_invoked.append(_agent_summary_entry(audit_resp))

    return {
        "answer": answer,
        "citations": citations,
        "rl_policy": rl_policy,
        "agents_invoked": agents_invoked,
        "agent_contracts": agent_contracts,
        "decision_support_report": exp_resp.data,
        "audit": audit_resp.data,
        "trace": list(state.get("trace", []))
        + [
            {
                "step": "output_validator",
                "status": "VALIDATED",
                "verified_citations": len(citations),
                "rl_intrinsic_reward": intrinsic_reward,
                "audit_id": audit_resp.data.get("audit_id"),
            }
        ],
    }


def _build_graph() -> CompiledStateGraph:
    workflow = StateGraph(AgentState)
    workflow.add_node("safety_gate", _safety_node)
    workflow.add_node("emergency_response", _emergency_node)
    workflow.add_node("safety_uncertain", _safety_uncertain_node)
    workflow.add_node("medication_refusal", _refusal_node)
    workflow.add_node("unit_clarification", _unit_clarification_node)
    workflow.add_node("guidance", _guidance_node)
    workflow.add_node("intent_router", _route_node)
    workflow.add_node("tools", _execute_tools_node)
    workflow.add_node("fusion", _compose_node)
    workflow.add_node("llm_composer", _llm_composer_node)
    workflow.add_node("output_validator", _validate_output_node)
    workflow.add_edge(START, "safety_gate")
    workflow.add_conditional_edges(
        "safety_gate",
        _safety_route,
        {
            "emergency": "emergency_response",
            "uncertain": "safety_uncertain",
            "refusal": "medication_refusal",
            "unit_clarification": "unit_clarification",
            "guidance": "guidance",
            "continue": "intent_router",
        },
    )
    workflow.add_edge("emergency_response", END)
    workflow.add_edge("safety_uncertain", "output_validator")
    workflow.add_edge("medication_refusal", "output_validator")
    workflow.add_edge("unit_clarification", "output_validator")
    workflow.add_edge("guidance", "output_validator")
    workflow.add_edge("intent_router", "tools")
    workflow.add_edge("tools", "fusion")
    workflow.add_edge("fusion", "llm_composer")
    workflow.add_edge("llm_composer", "output_validator")
    workflow.add_edge("output_validator", END)
    return workflow.compile()


agent_graph = _build_graph()
