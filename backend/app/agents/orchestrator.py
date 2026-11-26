"""Multi-Agent Orchestrator (Coordinator Agent) coordinating all 12 specialized agents over a shared message bus."""
from __future__ import annotations

import time
import uuid
from typing import Any

from backend.app.agents.base import AgentMessage, AgentResponse, AgentType, BaseAgent
from backend.app.agents.coaching_agent import LifestyleCoachingAgent
from backend.app.agents.consultation_room import AIConsultationRoom
from backend.app.agents.dl_agent import DLPredictionAgent
from backend.app.agents.explanation_agent import ExplanationAgent
from backend.app.agents.gemini_agent import GeminiLLMAgent
from backend.app.agents.kb_rag_agent import KnowledgeGraphRAGAgent
from backend.app.agents.ml_agent import MLRiskPredictionAgent
from backend.app.agents.monitoring_agent import MonitoringAuditAgent
from backend.app.agents.patient_data_agent import PatientDataAgent
from backend.app.agents.q_learning_agent import QLearningCareAgent
from backend.app.agents.rl_agent import RLPolicyAgent
from backend.app.agents.rule_based_agent import ClinicalRuleBasedAgent
from backend.app.agents.safety_agent import SafetyGuardianAgent
from backend.app.database.demo_store import get_profile
from backend.app.ml.dl_predict import dl_risk_model
from backend.app.ml.predict import risk_model
from backend.app.rag.citations import validate_citations


class MultiAgentOrchestrator(BaseAgent):
    """Coordinator Agent orchestrating Data, Safety, DL, ML, Rule-Based, KG/RAG, RL, Q-Learning, Coaching, Explanation, Monitoring & Gemini agents."""

    agent_id = "multi_agent_orchestrator"
    name = "Coordinator Agent (Multi-Agent Orchestrator)"
    agent_type = AgentType.ORCHESTRATOR
    version = "2.2.0"
    role = "Điều phối viên đa tác tử (Coordinator) quản lý xác thực dữ liệu, suy luận DL/ML/Rule/KG-RAG/RL, giải thích và kiểm toán Layer 6"
    capabilities = (
        "agent_registry_management",
        "inter_agent_message_bus",
        "sequential_decision_support_workflow",
        "rl_guided_specialist_dispatch",
        "ai_consultation_room_deliberation",
        "multi_agent_consensus_fusion",
        "failure_aware_execution",
        "layer6_audit_coordination",
    )

    def __init__(self) -> None:
        self.safety_agent = SafetyGuardianAgent()
        self.patient_data_agent = PatientDataAgent()
        self.dl_agent = DLPredictionAgent()
        self.rule_agent = ClinicalRuleBasedAgent()
        self.rl_agent = RLPolicyAgent()
        self.q_learning_agent = QLearningCareAgent()
        self.kb_rag_agent = KnowledgeGraphRAGAgent()
        self.ml_agent = MLRiskPredictionAgent()
        self.coaching_agent = LifestyleCoachingAgent()
        self.explanation_agent = ExplanationAgent()
        self.monitoring_agent = MonitoringAuditAgent()
        self.gemini_agent = GeminiLLMAgent()

        self.registry: dict[str, BaseAgent] = {
            self.safety_agent.agent_id: self.safety_agent,
            self.patient_data_agent.agent_id: self.patient_data_agent,
            self.dl_agent.agent_id: self.dl_agent,
            self.rule_agent.agent_id: self.rule_agent,
            self.rl_agent.agent_id: self.rl_agent,
            self.q_learning_agent.agent_id: self.q_learning_agent,
            self.kb_rag_agent.agent_id: self.kb_rag_agent,
            self.ml_agent.agent_id: self.ml_agent,
            self.coaching_agent.agent_id: self.coaching_agent,
            self.explanation_agent.agent_id: self.explanation_agent,
            self.monitoring_agent.agent_id: self.monitoring_agent,
            self.gemini_agent.agent_id: self.gemini_agent,
        }
        self.consultation_room = AIConsultationRoom(self)

    def current_model_versions(self) -> dict[str, Any]:
        return {
            "dl_model_version": dl_risk_model.model_version if dl_risk_model.is_available else None,
            "ml_model_version": risk_model.health_info().get("model_version"),
            "rule_engine_rules": len(self.rule_agent.rules),
            "rl_episodes": self.rl_agent.total_episodes,
            "q_learning_episodes": self.q_learning_agent.total_episodes,
            "coordinator_version": self.version,
        }

    def run_consultation(
        self,
        case_text: str,
        profile_id: str | None = None,
        *,
        include_profile: bool = True,
        use_gemini: bool = True,
        gemini_api_key: str | None = None,
        gemini_model: str | None = None,
    ) -> dict[str, Any]:
        """Run a full 3-round AI Consultation Room deliberation session across agents with Layer 6 audit logging."""
        result = self.consultation_room.run_session(
            case_text=case_text,
            profile_id=profile_id,
            include_profile=include_profile,
            use_gemini=use_gemini,
            gemini_api_key=gemini_api_key,
            gemini_model=gemini_model,
        )
        audit_resp = self.monitoring_agent.act(
            {
                "request_id": result.get("session_id", ""),
                "workflow_type": "consultation",
                "status": result.get("status", "OK"),
                "safety_level": result.get("safety_level", "NORMAL"),
                "profile_id": result.get("profile_id"),
                "agents_executed": result.get("participants", []),
                "model_versions": self.current_model_versions(),
                "total_latency_ms": result.get("elapsed_ms", 0.0),
            }
        )
        result["audit"] = audit_resp.data
        return result

    def run_decision_support(
        self,
        features: dict[str, Any] | None = None,
        question: str = "",
        profile_id: str | None = None,
        *,
        include_rl_simulation: bool = True,
        use_gemini: bool = False,
        gemini_api_key: str | None = None,
        gemini_model: str | None = None,
    ) -> dict[str, Any]:
        """Execute the Section 5.1/5.2/5.3 Hybrid MAS Sequential Decision-Support Workflow."""
        t0 = time.perf_counter()
        request_id = f"req-{uuid.uuid4().hex[:10]}"
        agents_executed: list[dict[str, Any]] = []
        agent_contracts: list[dict[str, Any]] = []
        messages_bus: list[dict[str, Any]] = []
        trace: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []

        def record_agent(resp: AgentResponse) -> None:
            agents_executed.append(
                {
                    "agent_id": resp.agent_id,
                    "agent_name": resp.agent_name,
                    "agent_type": resp.agent_type,
                    "status": resp.status,
                    "confidence": resp.confidence,
                    "latency_ms": resp.latency_ms,
                    "version": resp.version,
                    "actions_taken": resp.actions_taken,
                }
            )
            agent_contracts.append(resp.to_contract_message(request_id))
            if resp.status in ("ERROR", "VALIDATION_ERROR", "UNAVAILABLE"):
                errors.append({"agent_id": resp.agent_id, "status": resp.status, "summary": resp.summary})

        # Step 1: Optional safety screening when natural-language question is provided
        safety_level = "NORMAL"
        parsed: dict[str, Any] = {}
        if question.strip():
            safety_resp = self.safety_agent.act({"request_id": request_id, "message": question, "profile_id": profile_id})
            record_agent(safety_resp)
            safety = safety_resp.data.get("safety", {})
            parsed = safety_resp.data.get("parsed", {})
            safety_level = str(safety.get("level", "NORMAL"))
            trace.append({"step": "safety_gate", "agent": self.safety_agent.agent_id, "status": safety_level})
            if safety_level in ("EMERGENCY", "CLINICAL_REVIEW", "UNIT_AMBIGUOUS", "UNKNOWN"):
                audit_resp = self.monitoring_agent.act(
                    {
                        "request_id": request_id,
                        "workflow_type": "decision_support",
                        "status": f"HALTED_{safety_level}",
                        "safety_level": safety_level,
                        "profile_id": profile_id,
                        "agents_executed": agents_executed,
                        "model_versions": self.current_model_versions(),
                        "agent_contracts": agent_contracts,
                        "errors": errors,
                        "total_latency_ms": (time.perf_counter() - t0) * 1000.0,
                    }
                )
                return {
                    "request_id": request_id,
                    "status": "EMERGENCY_115" if safety_level == "EMERGENCY" else f"SAFETY_{safety_level}",
                    "safety_level": safety_level,
                    "message": safety_resp.summary,
                    "agents_invoked": agents_executed,
                    "agent_contracts": agent_contracts,
                    "trace": trace,
                    "audit": audit_resp.data,
                }

        # Step 2: Patient Data Agent validation & normalization (halt immediately if invalid)
        profile_snapshot = get_profile(None, profile_id) if profile_id else None
        messages_bus.append(
            self.create_message(
                self.patient_data_agent.agent_id,
                "validate_patient_features",
                {"has_features": bool(features), "profile_id": profile_id},
            ).to_dict()
        )
        data_resp = self.patient_data_agent.act(
            {
                "request_id": request_id,
                "features": features or {},
                "parsed": parsed,
                "profile_snapshot": profile_snapshot,
                "require_model_contract": True,
            }
        )
        record_agent(data_resp)
        trace.append({"step": "patient_data_validation", "agent": self.patient_data_agent.agent_id, "status": data_resp.status})
        if not data_resp.data.get("valid", False):
            audit_resp = self.monitoring_agent.act(
                {
                    "request_id": request_id,
                    "workflow_type": "decision_support",
                    "status": "VALIDATION_ERROR",
                    "safety_level": safety_level,
                    "profile_id": profile_id,
                    "agents_executed": agents_executed,
                    "model_versions": self.current_model_versions(),
                    "agent_contracts": agent_contracts,
                    "errors": errors,
                    "total_latency_ms": (time.perf_counter() - t0) * 1000.0,
                }
            )
            return {
                "request_id": request_id,
                "status": "VALIDATION_ERROR",
                "safety_level": safety_level,
                "validation": data_resp.data,
                "errors": data_resp.data.get("errors", []),
                "message": data_resp.summary,
                "agents_invoked": agents_executed,
                "agent_messages": messages_bus,
                "agent_contracts": agent_contracts,
                "trace": trace,
                "audit": audit_resp.data,
            }

        validated_features = dict(data_resp.data["validated_features"])

        # Step 3: DL Prediction Agent (+ GBDT ML comparison)
        messages_bus.append(
            self.create_message(self.dl_agent.agent_id, "predict_diabetes_dl", {"features": validated_features}).to_dict()
        )
        dl_resp = self.dl_agent.act(
            {"request_id": request_id, "validated_features": validated_features, "include_explanation": True}
        )
        record_agent(dl_resp)
        trace.append({"step": "dl_prediction", "agent": self.dl_agent.agent_id, "status": dl_resp.status})

        ml_pred = risk_model.predict(validated_features)
        if ml_pred.get("status") == "OK":
            ml_pred["explanation"] = risk_model.explain(validated_features)

        # Step 4: Rule-Based Agent receiving Features + Prediction -> rule results & human review flags
        messages_bus.append(
            self.create_message(
                self.rule_agent.agent_id,
                "evaluate_rules_with_prediction",
                {"dl_status": dl_resp.status, "dl_prediction": dl_resp.data.get("prediction")},
            ).to_dict()
        )
        rule_resp = self.rule_agent.act(
            {
                "request_id": request_id,
                "message": question,
                "parsed": parsed,
                "profile_snapshot": profile_snapshot,
                "validated_features": validated_features,
                "dl_prediction": dl_resp.data,
                "ml_prediction": ml_pred,
            }
        )
        record_agent(rule_resp)
        trace.append(
            {
                "step": "rule_based_reasoning",
                "agent": self.rule_agent.agent_id,
                "status": rule_resp.status,
                "fired_count": rule_resp.data.get("fired_count", 0),
                "review_flags": len(rule_resp.data.get("review_flags", [])),
            }
        )

        # Step 5: KG/RAG Agent retrieving diabetes knowledge & traceable evidence
        kg_query = question.strip() or (
            "tiêu chuẩn chẩn đoán đái tháo đường tầm soát yếu tố nguy cơ phòng ngừa biến chứng dinh dưỡng"
        )
        messages_bus.append(
            self.create_message(self.kb_rag_agent.agent_id, "retrieve_knowledge", {"query": kg_query}).to_dict()
        )
        kb_resp = self.kb_rag_agent.act({"request_id": request_id, "message": kg_query, "rag_top_k": 5, "graph_top_k": 5})
        record_agent(kb_resp)
        evidence = list(kb_resp.evidence) + list(rule_resp.evidence)
        citations = validate_citations(evidence, list(kb_resp.citations) + list(rule_resp.citations))
        kb_graph = kb_resp.data.get("query_kb_graph") or {}
        trace.append(
            {
                "step": "kg_rag_retrieval",
                "agent": self.kb_rag_agent.agent_id,
                "status": kb_resp.status,
                "rag_hits": len(kb_resp.evidence),
                "graph_facts": len(kb_graph.get("facts", [])),
            }
        )

        # Step 6: Optional RL simulation module (strictly simulation-only educational pathway)
        ql_data: dict[str, Any] = {}
        if include_rl_simulation:
            ql_resp = self.q_learning_agent.act(
                {
                    "request_id": request_id,
                    "message": question,
                    "rule_data": rule_resp.data,
                    "ml_data": dl_resp.data if dl_resp.status == "OK" else ml_pred,
                    "profile_snapshot": validated_features,
                }
            )
            if ql_resp.status == "OK":
                record_agent(ql_resp)
                ql_data = ql_resp.data
                trace.append({"step": "rl_simulation", "agent": self.q_learning_agent.agent_id, "status": "OK"})

        # Step 7: Optional Gemini LLM natural-language enrichment
        llm_summary = ""
        if use_gemini:
            gem_resp = self.gemini_agent.act(
                {
                    "request_id": request_id,
                    "message": kg_query,
                    "use_gemini": True,
                    "gemini_api_key": gemini_api_key,
                    "gemini_model": gemini_model,
                    "evidence": evidence,
                    "kb_graph": kb_graph,
                    "rule_data": rule_resp.data,
                    "ml_data": dl_resp.data,
                    "q_learning_data": ql_data,
                    "rl_action": "ML_RISK_COACHING_PLAN",
                    "rl_action_config": {"gemini_style": "clinical_clear_concise"},
                }
            )
            record_agent(gem_resp)
            if gem_resp.status == "OK":
                llm_summary = gem_resp.summary

        # Step 8: Explanation Agent -> Structured Decision-Support Report
        exp_resp = self.explanation_agent.act(
            {
                "request_id": request_id,
                "validation": data_resp.data,
                "dl_prediction": dl_resp.data,
                "ml_prediction": ml_pred,
                "rule_engine": rule_resp.data,
                "evidence": evidence,
                "citations": citations,
                "kb_graph": kb_graph,
                "q_learning": ql_data,
                "llm_summary": llm_summary,
            }
        )
        record_agent(exp_resp)
        trace.append({"step": "explanation_report", "agent": self.explanation_agent.agent_id, "status": exp_resp.status})

        # Step 9: Monitoring / Audit Agent (Layer 6)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        audit_resp = self.monitoring_agent.act(
            {
                "request_id": request_id,
                "workflow_type": "decision_support",
                "status": "OK",
                "safety_level": safety_level,
                "profile_id": profile_id,
                "agents_executed": agents_executed,
                "model_versions": self.current_model_versions(),
                "review_flags": rule_resp.data.get("review_flags", []),
                "agent_contracts": agent_contracts,
                "errors": errors,
                "total_latency_ms": elapsed_ms,
            }
        )
        record_agent(audit_resp)
        trace.append({"step": "monitoring_audit", "agent": self.monitoring_agent.agent_id, "status": audit_resp.status})

        return {
            "request_id": request_id,
            "status": "OK",
            "safety_level": safety_level,
            "validation": data_resp.data,
            "dl_prediction": dl_resp.data,
            "ml_prediction": ml_pred,
            "rule_results": rule_resp.data,
            "review_flags": rule_resp.data.get("review_flags", []),
            "requires_human_review": bool(rule_resp.data.get("review_flags")),
            "evidence": evidence,
            "citations": citations,
            "kb_graph": kb_graph,
            "rl_simulation": ql_data,
            "decision_support_report": exp_resp.data,
            "answer": exp_resp.summary,
            "agents_invoked": agents_executed,
            "agent_messages": messages_bus,
            "agent_contracts": agent_contracts,
            "trace": trace,
            "audit": audit_resp.data,
            "elapsed_ms": round(elapsed_ms, 2),
        }

    def list_agents(self) -> list[dict[str, Any]]:
        """Return health and capability metadata for the orchestrator and all 8 specialized agents."""
        items = [self.health_info()]
        for agent in self.registry.values():
            items.append(agent.health_info())
        return items

    def get_agent(self, agent_id: str) -> BaseAgent | None:
        if agent_id == self.agent_id:
            return self
        return self.registry.get(agent_id)

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        """Run the full multi-agent pipeline directly (used for standalone orchestrator invocation)."""
        from backend.app.agent.graph import agent_graph

        request_id = str(context.get("request_id") or f"req-{uuid.uuid4().hex[:10]}")
        state = agent_graph.invoke(
            {
                "request_id": request_id,
                "message": str(context.get("message", "")),
                "profile_id": context.get("profile_id"),
                "db": context.get("db"),
                "use_gemini": context.get("use_gemini", True),
                "gemini_api_key": context.get("gemini_api_key"),
                "gemini_model": context.get("gemini_model"),
                "rl_explore": context.get("rl_explore", False),
                "trace": [],
            }
        )
        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status=str(state.get("status", "OK")),
            summary=str(state.get("answer", "")),
            data=dict(state),
            evidence=list(state.get("evidence", [])),
            citations=list(state.get("citations", [])),
            confidence=1.0,
            actions_taken=[a["agent_id"] for a in state.get("agents_invoked", [])],
        )

    def dispatch_specialists(
        self,
        *,
        message: str,
        parsed: dict[str, Any],
        profile_id: str | None,
        db: Any,
        call_names: list[str],
        rl_response: AgentResponse,
        messages_bus: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Dispatch specialist agents based on intent + RL strategy and record inter-agent messages."""
        rl_data = rl_response.data
        rl_action = str(rl_data.get("selected_action", "CONCISE_KB_DIRECT"))
        rl_cfg = dict(rl_data.get("action_config", {}))

        wants_profile_context = any(c in call_names for c in ("get_history", "predict_risk"))
        profile_snapshot = get_profile(db, profile_id) if (profile_id and wants_profile_context) else None
        specialist_responses: dict[str, AgentResponse] = {}
        results: dict[str, Any] = {}
        tool_calls: list[dict[str, Any]] = []
        evidence: list[dict[str, Any]] = []
        citations: list[dict[str, Any]] = []

        # 0. Patient Data Validation Agent (runs whenever patient features or clinical measurements are present)
        has_patient_data = bool(
            profile_snapshot
            or parsed.get("weight_kg") is not None
            or parsed.get("glucose_value") is not None
            or parsed.get("hba1c_value") is not None
        )
        validated_features: dict[str, Any] = {}
        if has_patient_data:
            data_resp = self.patient_data_agent.act(
                {
                    "parsed": parsed,
                    "profile_snapshot": profile_snapshot,
                    "require_model_contract": False,
                }
            )
            specialist_responses[self.patient_data_agent.agent_id] = data_resp
            results["validation"] = data_resp.data
            validated_features = dict(data_resp.data.get("validated_features") or {})
            messages_bus.append(
                self.patient_data_agent.create_message(
                    self.agent_id,
                    "patient_data_validated",
                    {"valid": data_resp.data.get("valid", True), "fields": len(validated_features)},
                    confidence=data_resp.confidence,
                ).to_dict()
            )

        # 1. ML Risk Prediction & DL Prediction Agents (when profile evaluation is requested)
        should_run_ml = any(c in call_names for c in ("get_history", "predict_risk"))
        dl_data: dict[str, Any] = {}
        if should_run_ml:
            messages_bus.append(
                self.create_message(
                    self.ml_agent.agent_id,
                    "evaluate_profile_ml",
                    {"profile_id": profile_id, "force_ml": "predict_risk" in call_names},
                ).to_dict()
            )
            ml_resp = self.ml_agent.act(
                {
                    "message": message,
                    "parsed": parsed,
                    "profile_id": profile_id,
                    "db": db,
                    "force_ml": "predict_risk" in call_names,
                }
            )
            specialist_responses[self.ml_agent.agent_id] = ml_resp
            messages_bus.append(
                self.ml_agent.create_message(
                    self.agent_id,
                    "ml_prediction_completed",
                    {"status": ml_resp.status, "actions": ml_resp.actions_taken},
                    confidence=ml_resp.confidence,
                ).to_dict()
            )
            if ml_resp.data.get("get_history"):
                results["get_history"] = ml_resp.data["get_history"]
                tool_calls.append({"tool": "get_history", "status": results["get_history"].get("status", "OK"), "agent": self.ml_agent.agent_id})
            if ml_resp.data.get("predict_risk"):
                results["predict_risk"] = ml_resp.data["predict_risk"]
                tool_calls.append({"tool": "predict_risk", "status": results["predict_risk"].get("status", "OK"), "agent": self.ml_agent.agent_id})

            if "predict_risk" in call_names and validated_features:
                dl_resp = self.dl_agent.act(
                    {"validated_features": validated_features, "include_explanation": True}
                )
                specialist_responses[self.dl_agent.agent_id] = dl_resp
                dl_data = dl_resp.data
                results["predict_dl"] = dl_data
                tool_calls.append({"tool": "predict_dl", "status": dl_resp.status, "agent": self.dl_agent.agent_id})
                messages_bus.append(
                    self.dl_agent.create_message(
                        self.agent_id,
                        "dl_prediction_completed",
                        {"status": dl_resp.status, "prediction": dl_data.get("prediction"), "score": dl_data.get("score")},
                        confidence=dl_resp.confidence,
                    ).to_dict()
                )

        # 2. Clinical Rule-Based Expert Agent (receives Features + DL/ML Prediction for conflict & review flags)
        should_run_rules = any(c in call_names for c in ("calculate_bmi", "classify_lab", "screen_risk")) or (
            self.rule_agent.can_handle(
                {
                    "message": message,
                    "parsed": parsed,
                    "profile_snapshot": profile_snapshot,
                    "dl_prediction": dl_data or None,
                    "ml_prediction": results.get("predict_risk") or None,
                }
            )
        )
        if should_run_rules:
            messages_bus.append(
                self.create_message(
                    self.rule_agent.agent_id,
                    "evaluate_clinical_rules",
                    {"parsed": parsed, "rl_action": rl_action},
                ).to_dict()
            )
            rule_resp = self.rule_agent.act(
                {
                    "message": message,
                    "parsed": parsed,
                    "profile_snapshot": profile_snapshot,
                    "validated_features": validated_features,
                    "dl_prediction": dl_data,
                    "ml_prediction": results.get("predict_risk", {}),
                }
            )
            specialist_responses[self.rule_agent.agent_id] = rule_resp
            messages_bus.append(
                self.rule_agent.create_message(
                    self.agent_id,
                    "clinical_rules_evaluated",
                    {
                        "fired_rules": [r["rule_id"] for r in rule_resp.data.get("fired_rules", [])],
                        "review_flags": [f["flag"] for f in rule_resp.data.get("review_flags", [])],
                    },
                    confidence=rule_resp.confidence,
                ).to_dict()
            )
            if rule_resp.data.get("calculate_bmi") is not None:
                results["calculate_bmi"] = rule_resp.data["calculate_bmi"]
                tool_calls.append({"tool": "calculate_bmi", "status": results["calculate_bmi"].get("status", "OK"), "agent": self.rule_agent.agent_id})
            if rule_resp.data.get("classify_lab") is not None:
                results["classify_lab"] = rule_resp.data["classify_lab"]
                tool_calls.append({"tool": "classify_lab", "status": results["classify_lab"].get("status", "OK"), "agent": self.rule_agent.agent_id})
            if rule_resp.data.get("screen_risk") is not None:
                results["screen_risk"] = rule_resp.data["screen_risk"]
                tool_calls.append({"tool": "screen_risk", "status": results["screen_risk"].get("status", "OK"), "agent": self.rule_agent.agent_id})
            evidence.extend(rule_resp.evidence)
            citations.extend(rule_resp.citations)

        # 3. Knowledge Graph & Hybrid RAG Agent (always integrated when KB/RAG requested or for evidence enrichment)
        should_run_kb_rag = any(c in call_names for c in ("search_kb", "query_kb_graph"))
        if should_run_kb_rag:
            rag_k = int(rl_cfg.get("rag_top_k", 5))
            graph_k = int(rl_cfg.get("graph_top_k", 4))
            messages_bus.append(
                self.create_message(
                    self.kb_rag_agent.agent_id,
                    "retrieve_kb_and_graph",
                    {"rag_top_k": rag_k, "graph_top_k": graph_k, "rl_action": rl_action},
                ).to_dict()
            )
            kb_resp = self.kb_rag_agent.act(
                {
                    "message": message,
                    "rag_top_k": rag_k,
                    "graph_top_k": graph_k,
                }
            )
            specialist_responses[self.kb_rag_agent.agent_id] = kb_resp
            messages_bus.append(
                self.kb_rag_agent.create_message(
                    self.agent_id,
                    "kb_rag_evidence_retrieved",
                    {
                        "rag_chunks": kb_resp.data.get("rag_evidence_count", 0),
                        "graph_facts": kb_resp.data.get("graph_facts_count", 0),
                    },
                    confidence=kb_resp.confidence,
                ).to_dict()
            )
            results["search_kb"] = kb_resp.data.get("search_kb", {})
            results["query_kb_graph"] = kb_resp.data.get("query_kb_graph", {})
            tool_calls.append({"tool": "search_kb", "status": results["search_kb"].get("status", "OK"), "agent": self.kb_rag_agent.agent_id})
            tool_calls.append({"tool": "query_kb_graph", "status": results["query_kb_graph"].get("status", "OK"), "agent": self.kb_rag_agent.agent_id})
            evidence.extend(kb_resp.evidence)
            citations.extend(kb_resp.citations)

        # 4. Q-Learning Care Pathway Agent (multi-step MDP rollout)
        rule_data = specialist_responses[self.rule_agent.agent_id].data if self.rule_agent.agent_id in specialist_responses else {}
        ml_data = results.get("predict_risk", {})
        history_data = results.get("get_history", {})
        ql_ctx = {
            "message": message,
            "rule_data": rule_data,
            "ml_data": ml_data,
            "profile_snapshot": profile_snapshot,
            "history": history_data,
        }
        if self.q_learning_agent.can_handle(ql_ctx):
            messages_bus.append(
                self.create_message(
                    self.q_learning_agent.agent_id,
                    "plan_q_learning_pathway",
                    {"has_profile": profile_snapshot is not None},
                ).to_dict()
            )
            ql_resp = self.q_learning_agent.act(ql_ctx)
            if ql_resp.status == "OK":
                specialist_responses[self.q_learning_agent.agent_id] = ql_resp
                results["q_learning"] = ql_resp.data
                messages_bus.append(
                    self.q_learning_agent.create_message(
                        self.agent_id,
                        "q_learning_pathway_ready",
                        {
                            "start_state": ql_resp.data.get("start_state"),
                            "actions": [p["action"] for p in ql_resp.data.get("plan", [])],
                        },
                        confidence=ql_resp.confidence,
                    ).to_dict()
                )

        # 5. Lifestyle & Preventive Coaching Agent (guided by RL policy + rules + ML risk)
        coaching_ctx = {
            "message": message,
            "rule_data": rule_data,
            "ml_data": ml_data,
            "rl_action": rl_action,
            "rl_action_config": rl_cfg,
        }
        if self.coaching_agent.can_handle(coaching_ctx):
            coach_resp = self.coaching_agent.act(coaching_ctx)
            if coach_resp.status == "OK":
                specialist_responses[self.coaching_agent.agent_id] = coach_resp
                results["coaching_plan"] = coach_resp.data
                messages_bus.append(
                    self.coaching_agent.create_message(
                        self.agent_id,
                        "coaching_plan_created",
                        {"modules": [m["domain"] for m in coach_resp.data.get("modules", [])]},
                        confidence=coach_resp.confidence,
                    ).to_dict()
                )

        return {
            "specialist_responses": specialist_responses,
            "results": results,
            "tool_calls": tool_calls,
            "evidence": evidence,
            "citations": citations,
        }

    def health_info(self) -> dict[str, Any]:
        info = super().health_info()
        info["registered_agent_count"] = len(self.registry)
        info["registered_agents"] = list(self.registry.keys())
        return info


orchestrator = MultiAgentOrchestrator()
