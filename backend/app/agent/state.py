"""AgentState definition for GlucoSense AI StateGraph orchestration."""
from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    message: str
    profile_id: str | None
    db: Any
    safety: dict[str, Any]
    trace: list[dict[str, Any]]
    intent: str
    parsed: dict[str, Any]
    calls: list[dict[str, Any]]
    tool_calls: list[dict[str, Any]]
    results: dict[str, Any]
    evidence: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    reference_only: list[dict[str, Any]]
    web_sources: list[dict[str, Any]]
    answer: str
    deterministic_answer: str
    fact_parts: list[str]
    note_parts: list[str]
    answer_mode: str
    llm: dict[str, Any]
    status: str
    ml: dict[str, Any]
    dl: dict[str, Any]
    validation: dict[str, Any]
    clinical_rules: dict[str, Any]
    kb_graph: dict[str, Any]
    safety_level: str
    profile_type: str | None
    request_id: str
    use_gemini: bool
    gemini_api_key: str | None
    gemini_model: str | None
    rl_explore: bool
    agents_invoked: list[dict[str, Any]]
    agent_messages: list[dict[str, Any]]
    agent_contracts: list[dict[str, Any]]
    specialist_responses: dict[str, Any]
    rule_engine: dict[str, Any]
    rl_policy: dict[str, Any]
    q_learning: dict[str, Any]
    coaching_plan: dict[str, Any]
    gemini_agent: dict[str, Any]
    decision_support_report: dict[str, Any]
    audit: dict[str, Any]

