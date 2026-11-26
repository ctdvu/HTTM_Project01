"""REST API Router and Application Entry Point for GlucoSense AI Multi-Agent System."""
from __future__ import annotations

import uuid
from typing import Any

from backend.app.agent.graph import agent_graph
from backend.app.agent.session_memory import session_memory
from backend.app.agent.tools import calculate_bmi, classify_lab, predict_risk, profile_features, query_kb_graph, search_kb
from backend.app.agents.orchestrator import orchestrator
from backend.app.agents.report_exporter import export_report_html, export_report_markdown
from backend.app.database.demo_store import add_profile_reading, create_profile, delete_profile, get_history, list_profiles
from backend.app.ml.dl_predict import dl_risk_model
from backend.app.ml.predict import risk_model
from backend.app.rag.retriever import knowledge_base
from backend.app.safety.gate import evaluate_safety
from kb_graph import knowledge_graph


def handle_chat(
    message: str,
    profile_id: str | None = None,
    *,
    session_id: str | None = None,
    use_gemini: bool = True,
    gemini_api_key: str | None = None,
    gemini_model: str | None = None,
    rl_explore: bool = False,
) -> dict[str, Any]:
    request_id = f"req-{uuid.uuid4().hex[:10]}"
    resolved_message, mem_meta = session_memory.resolve_message(session_id, message)
    state = agent_graph.invoke(
        {
            "request_id": request_id,
            "message": resolved_message,
            "profile_id": profile_id,
            "db": None,
            "use_gemini": use_gemini,
            "gemini_api_key": gemini_api_key,
            "gemini_model": gemini_model,
            "rl_explore": rl_explore,
            "trace": [],
        }
    )
    mem_record = session_memory.record_turn(
        session_id,
        user_message=message,
        resolved_message=resolved_message,
        state=state,
    )
    return {
        "request_id": request_id,
        "session_id": session_id or "",
        "session_memory": {**mem_meta, **mem_record},
        "status": state.get("status", "OK"),
        "answer": state.get("answer", ""),
        "answer_mode": state.get("answer_mode", "multi_agent_deterministic_fusion"),
        "safety_level": state.get("safety_level", "NORMAL"),
        "intent": state.get("intent", ""),
        "tool_calls": state.get("tool_calls", []),
        "trace": state.get("trace", []),
        "evidence": state.get("evidence", []),
        "citations": state.get("citations", []),
        "kb_graph": state.get("kb_graph", {}),
        "ml": state.get("ml", {}),
        "dl": state.get("dl", {}),
        "validation": state.get("validation", {}),
        "clinical_rules": state.get("clinical_rules", {}),
        "agents_invoked": state.get("agents_invoked", []),
        "agent_messages": state.get("agent_messages", []),
        "agent_contracts": state.get("agent_contracts", []),
        "rule_engine": state.get("rule_engine", {}),
        "rl_policy": state.get("rl_policy", {}),
        "q_learning": state.get("q_learning", {}),
        "coaching_plan": state.get("coaching_plan", {}),
        "gemini_agent": state.get("gemini_agent", {}),
        "decision_support_report": state.get("decision_support_report", {}),
        "audit": state.get("audit", {}),
        "llm": state.get("llm", {}),
    }


def handle_decision_support(
    features: dict[str, Any] | None = None,
    question: str = "",
    profile_id: str | None = None,
    *,
    include_rl_simulation: bool = True,
    use_gemini: bool = False,
    gemini_api_key: str | None = None,
    gemini_model: str | None = None,
) -> dict[str, Any]:
    """Run the structured Hybrid MAS Decision-Support sequential workflow (Data -> DL/ML -> Rule -> KG/RAG -> Explanation -> Audit)."""
    return orchestrator.run_decision_support(
        features=features,
        question=question,
        profile_id=profile_id,
        include_rl_simulation=include_rl_simulation,
        use_gemini=use_gemini,
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
    )


def handle_validate_patient_data(
    features: dict[str, Any] | None = None,
    *,
    require_model_contract: bool = True,
) -> dict[str, Any]:
    """Validate and normalize patient features via Patient Data Agent."""
    resp = orchestrator.patient_data_agent.act(
        {"features": features or {}, "require_model_contract": require_model_contract}
    )
    return resp.to_contract_message()


def handle_dl_predict(features: dict[str, Any], *, include_explanation: bool = True) -> dict[str, Any]:
    """Run calibrated Deep Learning (MLP) diabetes prediction via DiabetesPredictionAgent."""
    resp = orchestrator.dl_agent.act({"features": features, "include_explanation": include_explanation})
    return resp.to_contract_message()


def handle_audit_logs(limit: int = 30) -> dict[str, Any]:
    """Return recent Layer 6 Monitoring & Audit records."""
    logs = orchestrator.monitoring_agent.get_recent_logs(limit=limit)
    return {"status": "OK", "count": len(logs), "logs": logs}


def handle_audit_metrics() -> dict[str, Any]:
    """Return Layer 6 Monitoring & Audit aggregated metrics."""
    return {
        "status": "OK",
        "metrics": orchestrator.monitoring_agent.get_metrics(),
        "model_versions": orchestrator.current_model_versions(),
    }


def handle_what_if(
    features: dict[str, Any] | None = None,
    profile_id: str | None = None,
) -> dict[str, Any]:
    """Run per-patient Local XAI and non-pharmacological Counterfactual What-If simulation for DL & ML."""
    feats = dict(features or {})
    if not feats and profile_id:
        _, prof_feats = profile_features(None, profile_id)
        if prof_feats is None:
            return {"status": "NOT_FOUND", "message": f"Không tìm thấy hồ sơ '{profile_id}'."}
        feats = prof_feats
    val_resp = orchestrator.patient_data_agent.act({"features": feats, "require_model_contract": True})
    if not val_resp.data.get("valid", False):
        return {
            "status": "VALIDATION_ERROR",
            "errors": val_resp.data.get("errors", []),
            "message": val_resp.summary,
        }
    vf = val_resp.data["validated_features"]
    return {
        "status": "OK",
        "validated_features": vf,
        "dl_local_explanation": dl_risk_model.explain(vf),
        "ml_local_explanation": risk_model.explain(vf),
        "dl_what_if": dl_risk_model.simulate_what_if(vf),
        "ml_what_if": risk_model.simulate_what_if(vf),
    }


def handle_export_report(
    *,
    report: dict[str, Any] | None = None,
    features: dict[str, Any] | None = None,
    question: str = "",
    profile_id: str | None = None,
    fmt: str = "markdown",
) -> dict[str, Any]:
    """Export an existing decision_support_report (or generate one on the fly) as Markdown or printable HTML."""
    target_report = report
    if not target_report:
        ds = orchestrator.run_decision_support(
            features=features,
            question=question,
            profile_id=profile_id,
            include_rl_simulation=True,
            use_gemini=False,
        )
        if ds.get("status") != "OK":
            return ds
        target_report = ds["decision_support_report"]
    norm_fmt = str(fmt or "markdown").strip().lower()
    if norm_fmt == "html":
        content = export_report_html(target_report)
        content_type = "text/html; charset=utf-8"
    else:
        content = export_report_markdown(target_report)
        content_type = "text/markdown; charset=utf-8"
    return {
        "status": "OK",
        "format": "html" if norm_fmt == "html" else "markdown",
        "content_type": content_type,
        "request_id": target_report.get("request_id", ""),
        "content": content,
    }


def handle_add_reading(profile_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Add a validated glucose or HbA1c reading to an existing profile."""
    return add_profile_reading(profile_id, payload)


def handle_graph_subgraph(node_id: str, max_neighbors: int = 12) -> dict[str, Any]:
    """Return a 1-hop subgraph centered on node_id from Neo4j kb_graph."""
    return knowledge_graph.get_subgraph(node_id, max_neighbors=max_neighbors)


def handle_consultation(
    case_text: str,
    profile_id: str | None = None,
    *,
    include_profile: bool = True,
    use_gemini: bool = True,
    gemini_api_key: str | None = None,
    gemini_model: str | None = None,
) -> dict[str, Any]:
    """Run a 3-round AI Consultation Room deliberation across specialized agents."""
    return orchestrator.run_consultation(
        case_text=case_text,
        profile_id=profile_id,
        include_profile=include_profile,
        use_gemini=use_gemini,
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
    )


def handle_list_agents() -> dict[str, Any]:
    """Return metadata for the Multi-Agent Orchestrator and all 8 specialized agents."""
    return {
        "status": "OK",
        "orchestrator": orchestrator.health_info(),
        "agent_count": len(orchestrator.registry),
        "agents": orchestrator.list_agents(),
        "rl_stats": orchestrator.rl_agent.get_policy_stats(),
        "q_learning_stats": orchestrator.q_learning_agent.get_stats(),
        "gemini_status": orchestrator.gemini_agent.health_info(),
    }


def handle_rl_feedback(
    request_id: str,
    reward: float,
    comment: str = "",
    *,
    state_key: str | None = None,
    action: str | None = None,
) -> dict[str, Any]:
    """Apply online reinforcement learning feedback (+1 / -1) to the RL Policy Agent."""
    return orchestrator.rl_agent.apply_user_feedback(
        request_id=request_id,
        reward=reward,
        comment=comment,
        state_key=state_key,
        action=action,
    )


def handle_rl_train(episodes: int = 200) -> dict[str, Any]:
    """Run additional offline simulation episodes to further train the RL Policy Agent."""
    bounded = max(10, min(5000, int(episodes)))
    result = orchestrator.rl_agent.train_offline(episodes=bounded, save=True)
    result["rl_stats"] = orchestrator.rl_agent.get_policy_stats()
    return result


def handle_qlearning_train(episodes: int = 1000) -> dict[str, Any]:
    """Run additional multi-step MDP Q-Learning episodes for QLearningCareAgent."""
    bounded = max(50, min(10000, int(episodes)))
    result = orchestrator.q_learning_agent.train(episodes=bounded, save=True)
    result["q_learning_stats"] = orchestrator.q_learning_agent.get_stats()
    return result


def handle_gemini_config(api_key: str | None = None, model: str | None = None) -> dict[str, Any]:
    """Configure Google Gemini API key and model at runtime."""
    return orchestrator.gemini_agent.configure(api_key=api_key, model=model)


def handle_health() -> dict[str, Any]:
    gemini_info = orchestrator.gemini_agent.health_info()
    return {
        "status": "healthy",
        "service": "GlucoSense AI Multi-Agent API",
        "version": "2.2.0",
        "components": {
            "dl_model": dl_risk_model.health_info(),
            "ml_model": risk_model.health_info(),
            "monitoring_audit": {
                "available": True,
                "metrics": orchestrator.monitoring_agent.get_metrics(),
            },
            "knowledge_base": {
                "available": len(knowledge_base.chunks) > 0,
                "approved_sources": knowledge_base.manifest.get("approved_sources", 0),
                "indexed_chunks": len(knowledge_base.chunks),
                "retrieval_mode": "hybrid-rrf-bm25-dense",
            },
            "neo4j_kb_graph": knowledge_graph.health_info(),
            "llm_composer": {
                "enabled": gemini_info["api_key_configured"],
                "provider": "google_gemini",
                "model": gemini_info["model"],
                "mode": "gemini_rag_kb_grounded" if gemini_info["api_key_configured"] else "fallback_deterministic_no_api_key",
            },
            "multi_agent_system": {
                "orchestrator": orchestrator.agent_id,
                "specialist_agent_count": len(orchestrator.registry),
                "consultation_room_enabled": True,
                "agents": {
                    aid: {"name": ag.name, "type": ag.agent_type.value}
                    for aid, ag in orchestrator.registry.items()
                },
                "rule_engine_rules": len(orchestrator.rule_agent.rules),
                "rl_agent_episodes": orchestrator.rl_agent.total_episodes,
                "rl_online_updates": orchestrator.rl_agent.online_updates,
                "q_learning_episodes": orchestrator.q_learning_agent.total_episodes,
            },
            "demo_database": {
                "available": True,
                "profiles_loaded": len(list_profiles()),
            },
        },
    }


def handle_create_profile(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a new patient profile in SQLite demo store."""
    return create_profile(payload)


def handle_delete_profile(profile_id: str) -> dict[str, Any]:
    """Delete a user-created patient profile (P-06+)."""
    return delete_profile(profile_id)


API_ROUTES = [
    ("POST", "/api/v1/chat", "chat.py"),
    ("POST", "/api/v1/decision-support", "decision_support.py"),
    ("POST", "/api/v1/decision-support/what-if", "decision_support.py"),
    ("POST", "/api/v1/decision-support/export", "decision_support.py"),
    ("POST", "/api/v1/consultation", "consultation.py"),
    ("POST", "/api/v1/data/validate", "data.py"),
    ("POST", "/api/v1/safety/check", "chat.py"),
    ("GET", "/api/v1/agents", "agents.py"),
    ("POST", "/api/v1/agents/rl/feedback", "agents.py"),
    ("POST", "/api/v1/agents/rl/train", "agents.py"),
    ("POST", "/api/v1/agents/qlearning/train", "agents.py"),
    ("POST", "/api/v1/agents/gemini/config", "agents.py"),
    ("POST", "/api/v1/clinical/classify", "clinical.py"),
    ("POST", "/api/v1/clinical/bmi", "clinical.py"),
    ("GET", "/api/v1/demo/profiles", "demo_profiles.py"),
    ("POST", "/api/v1/demo/profiles", "demo_profiles.py"),
    ("DELETE", "/api/v1/demo/profiles/{profile_id}", "demo_profiles.py"),
    ("GET", "/api/v1/demo/profiles/{profile_id}/history", "demo_profiles.py"),
    ("POST", "/api/v1/demo/profiles/{profile_id}/readings", "demo_profiles.py"),
    ("POST", "/api/v1/knowledge/search", "knowledge.py"),
    ("POST", "/api/v1/knowledge/graph", "knowledge.py"),
    ("GET", "/api/v1/knowledge/subgraph/{node_id}", "knowledge.py"),
    ("POST", "/api/v1/ml/predict", "ml.py"),
    ("POST", "/api/v1/ml/explain", "ml.py"),
    ("POST", "/api/v1/dl/predict", "dl.py"),
    ("GET", "/api/v1/audit/logs", "audit.py"),
    ("GET", "/api/v1/audit/metrics", "audit.py"),
    ("GET", "/api/v1/health", "routes.py"),
]

__all__ = [
    "API_ROUTES",
    "add_profile_reading",
    "calculate_bmi",
    "classify_lab",
    "create_profile",
    "delete_profile",
    "evaluate_safety",
    "get_history",
    "handle_add_reading",
    "handle_audit_logs",
    "handle_audit_metrics",
    "handle_chat",
    "handle_consultation",
    "handle_create_profile",
    "handle_decision_support",
    "handle_delete_profile",
    "handle_dl_predict",
    "handle_export_report",
    "handle_gemini_config",
    "handle_graph_subgraph",
    "handle_health",
    "handle_list_agents",
    "handle_qlearning_train",
    "handle_rl_feedback",
    "handle_rl_train",
    "handle_validate_patient_data",
    "handle_what_if",
    "list_profiles",
    "orchestrator",
    "predict_risk",
    "query_kb_graph",
    "search_kb",
    "session_memory",
]
