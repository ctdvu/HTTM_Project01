"""Base classes and shared message/response schemas for GlucoSense AI Multi-Agent System."""
from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class AgentType(str, Enum):
    """Taxonomy of specialized agents in GlucoSense AI."""

    PATIENT_DATA = "patient_data"
    RULE_BASED = "rule_based"
    REINFORCEMENT_LEARNING = "reinforcement_learning"
    Q_LEARNING = "q_learning"
    LLM_API = "llm_api"
    EXPLANATION = "explanation"
    KNOWLEDGE_RAG = "knowledge_rag"
    ML_PREDICTIVE = "ml_predictive"
    DL_PREDICTIVE = "dl_predictive"
    SAFETY_GUARD = "safety_guard"
    COACHING_PLANNER = "coaching_planner"
    MONITORING_AUDIT = "monitoring_audit"
    ORCHESTRATOR = "orchestrator"


@dataclass
class AgentMessage:
    """Structured message exchanged between agents over the orchestrator message bus."""

    sender: str
    recipient: str
    intent: str
    payload: dict[str, Any] = field(default_factory=dict)
    confidence: float = 1.0
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "sender": self.sender,
            "recipient": self.recipient,
            "intent": self.intent,
            "payload": self.payload,
            "confidence": round(float(self.confidence), 4),
            "timestamp": self.timestamp,
        }


@dataclass
class AgentResponse:
    """Standardized response envelope returned by every specialized agent."""

    agent_id: str
    agent_name: str
    agent_type: str
    status: str
    summary: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    citations: list[dict[str, Any]] = field(default_factory=list)
    confidence: float = 1.0
    latency_ms: float = 0.0
    actions_taken: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    request_id: str = ""
    version: str = "1.0.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "agent_type": self.agent_type,
            "status": self.status,
            "summary": self.summary,
            "data": self.data,
            "evidence": self.evidence,
            "citations": self.citations,
            "confidence": round(float(self.confidence), 4),
            "latency_ms": round(float(self.latency_ms), 2),
            "actions_taken": self.actions_taken,
            "metadata": self.metadata,
            "request_id": self.request_id,
            "version": self.version,
        }

    def to_contract_message(self, request_id: str | None = None) -> dict[str, Any]:
        """Serialize to Section 6.1/6.2 MAS message contract: (request_id, agent, status, payload, evidence, version)."""
        req_id = request_id or self.request_id or ""
        model_ver = str(
            self.metadata.get("model_version")
            or (self.data.get("model_version") if isinstance(self.data, dict) else None)
            or self.version
        )
        return {
            "request_id": req_id,
            "agent": self.agent_name,
            "agent_id": self.agent_id,
            "status": "ok" if self.status == "OK" else self.status,
            "payload": self.data,
            "evidence": self.evidence,
            "version": model_ver,
            "model_version": model_ver,
            "latency_ms": round(float(self.latency_ms), 2),
        }


class BaseAgent(ABC):
    """Abstract base class for all autonomous agents in GlucoSense AI."""

    agent_id: str = "base_agent"
    name: str = "Base Agent"
    agent_type: AgentType = AgentType.RULE_BASED
    role: str = "General purpose agent"
    version: str = "1.0.0"
    capabilities: tuple[str, ...] = ()

    def can_handle(self, context: dict[str, Any]) -> bool:
        """Return whether this agent should participate given the current blackboard context."""
        return True

    @abstractmethod
    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        """Core agent reasoning logic implemented by each concrete subclass."""

    def act(self, context: dict[str, Any]) -> AgentResponse:
        """Execute agent logic with latency instrumentation and failure awareness."""
        t0 = time.perf_counter()
        req_id = str(context.get("request_id") or "")
        try:
            response = self._execute(context)
        except Exception as exc:
            response = AgentResponse(
                agent_id=self.agent_id,
                agent_name=self.name,
                agent_type=self.agent_type.value,
                status="ERROR",
                summary=f"Lỗi thực thi tác tử {self.name}: {type(exc).__name__}: {exc}",
                data={"error_type": type(exc).__name__, "error": str(exc)},
                confidence=0.0,
                actions_taken=[f"error:{type(exc).__name__}"],
            )
        response.latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if req_id and not response.request_id:
            response.request_id = req_id
        if not response.version or response.version == "1.0.0":
            response.version = self.version
        return response

    def create_message(
        self,
        recipient: str,
        intent: str,
        payload: dict[str, Any] | None = None,
        confidence: float = 1.0,
    ) -> AgentMessage:
        return AgentMessage(
            sender=self.agent_id,
            recipient=recipient,
            intent=intent,
            payload=payload or {},
            confidence=confidence,
        )

    def health_info(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "type": self.agent_type.value,
            "role": self.role,
            "version": self.version,
            "capabilities": list(self.capabilities),
            "available": True,
        }
