"""Monitoring & Audit Agent (A_monitor — Layer 6: Evaluation and Audit Layer).

Persists execution traces, model versions, agent outputs, latencies, review flags,
and error records to SQLite for reproducible auditability and system evaluation.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent
from backend.app.database.demo_store import DB_PATH


class MonitoringAuditAgent(BaseAgent):
    """Layer 6 Monitoring & Audit Agent tracking every MAS execution, error, version, and metric."""

    agent_id = "monitoring_audit_agent"
    name = "Monitoring & Audit Agent"
    agent_type = AgentType.MONITORING_AUDIT
    version = "1.0.0"
    role = "Ghi nhật ký kiểm toán thực thi (Layer 6), theo dõi phiên bản mô hình, độ trễ, lỗi và cờ kiểm duyệt nhân viên y tế"
    capabilities = (
        "persistent_execution_audit_log",
        "model_version_tracking",
        "agent_latency_and_error_metrics",
        "human_review_flag_monitoring",
    )

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self._init_table()

    def _init_table(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id TEXT NOT NULL,
                    timestamp_utc TEXT NOT NULL,
                    workflow_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    safety_level TEXT NOT NULL,
                    profile_id TEXT,
                    total_latency_ms REAL NOT NULL,
                    error_count INTEGER NOT NULL DEFAULT 0,
                    requires_human_review INTEGER NOT NULL DEFAULT 0,
                    agents_json TEXT NOT NULL,
                    model_versions_json TEXT NOT NULL,
                    review_flags_json TEXT NOT NULL,
                    errors_json TEXT NOT NULL,
                    contracts_json TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        request_id = str(context.get("request_id") or "")
        workflow_type = str(context.get("workflow_type") or "chat")
        status = str(context.get("status") or "OK")
        safety_level = str(context.get("safety_level") or "NORMAL")
        profile_id = context.get("profile_id")
        agents_executed = list(context.get("agents_executed") or [])
        model_versions = dict(context.get("model_versions") or {})
        review_flags = list(context.get("review_flags") or [])
        errors = list(context.get("errors") or [])
        contracts = list(context.get("agent_contracts") or [])
        total_latency_ms = float(
            context.get("total_latency_ms")
            or sum(float(a.get("latency_ms", 0.0)) for a in agents_executed)
        )

        # Auto-detect agent-level errors if not explicitly provided
        for ag in agents_executed:
            st = str(ag.get("status", "")).upper()
            if st in ("ERROR", "VALIDATION_ERROR", "UNAVAILABLE", "API_ERROR_FALLBACK"):
                err_entry = {"agent_id": ag.get("agent_id"), "status": st}
                if err_entry not in errors:
                    errors.append(err_entry)

        ts = datetime.now(timezone.utc).isoformat()
        record_id = self._persist(
            request_id=request_id,
            timestamp_utc=ts,
            workflow_type=workflow_type,
            status=status,
            safety_level=safety_level,
            profile_id=str(profile_id) if profile_id else None,
            total_latency_ms=round(total_latency_ms, 2),
            error_count=len(errors),
            requires_human_review=int(len(review_flags) > 0),
            agents_executed=agents_executed,
            model_versions=model_versions,
            review_flags=review_flags,
            errors=errors,
            contracts=contracts,
        )

        audit_record = {
            "audit_id": record_id,
            "request_id": request_id,
            "timestamp_utc": ts,
            "workflow_type": workflow_type,
            "status": status,
            "safety_level": safety_level,
            "profile_id": profile_id,
            "agents_count": len(agents_executed),
            "total_latency_ms": round(total_latency_ms, 2),
            "error_count": len(errors),
            "requires_human_review": len(review_flags) > 0,
            "model_versions": model_versions,
            "review_flags": review_flags,
            "errors": errors,
        }
        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status="OK",
            summary=(
                f"Đã ghi audit #{record_id} ({workflow_type}, status={status}, "
                f"agents={len(agents_executed)}, errors={len(errors)}, latency={round(total_latency_ms, 2)}ms)."
            ),
            data=audit_record,
            confidence=1.0,
            actions_taken=[f"audit_logged:{record_id}", f"workflow:{workflow_type}"],
            metadata={"db_path": str(self.db_path)},
        )

    def _persist(
        self,
        *,
        request_id: str,
        timestamp_utc: str,
        workflow_type: str,
        status: str,
        safety_level: str,
        profile_id: str | None,
        total_latency_ms: float,
        error_count: int,
        requires_human_review: int,
        agents_executed: list[dict[str, Any]],
        model_versions: dict[str, Any],
        review_flags: list[dict[str, Any]],
        errors: list[dict[str, Any]],
        contracts: list[dict[str, Any]],
    ) -> int:
        self._init_table()
        conn = sqlite3.connect(self.db_path)
        try:
            cur = conn.execute(
                """
                INSERT INTO audit_logs (
                    request_id, timestamp_utc, workflow_type, status, safety_level,
                    profile_id, total_latency_ms, error_count, requires_human_review,
                    agents_json, model_versions_json, review_flags_json, errors_json, contracts_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request_id,
                    timestamp_utc,
                    workflow_type,
                    status,
                    safety_level,
                    profile_id,
                    total_latency_ms,
                    error_count,
                    requires_human_review,
                    json.dumps(agents_executed, ensure_ascii=False),
                    json.dumps(model_versions, ensure_ascii=False),
                    json.dumps(review_flags, ensure_ascii=False),
                    json.dumps(errors, ensure_ascii=False),
                    json.dumps(contracts, ensure_ascii=False),
                ),
            )
            conn.commit()
            return int(cur.lastrowid or 0)
        finally:
            conn.close()

    def get_recent_logs(self, limit: int = 30) -> list[dict[str, Any]]:
        self._init_table()
        bounded = max(1, min(200, int(limit)))
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?",
                (bounded,),
            ).fetchall()
        finally:
            conn.close()
        out: list[dict[str, Any]] = []
        for r in rows:
            out.append(
                {
                    "audit_id": r["id"],
                    "request_id": r["request_id"],
                    "timestamp_utc": r["timestamp_utc"],
                    "workflow_type": r["workflow_type"],
                    "status": r["status"],
                    "safety_level": r["safety_level"],
                    "profile_id": r["profile_id"],
                    "total_latency_ms": r["total_latency_ms"],
                    "error_count": r["error_count"],
                    "requires_human_review": bool(r["requires_human_review"]),
                    "agents": json.loads(r["agents_json"]),
                    "model_versions": json.loads(r["model_versions_json"]),
                    "review_flags": json.loads(r["review_flags_json"]),
                    "errors": json.loads(r["errors_json"]),
                }
            )
        return out

    def get_metrics(self) -> dict[str, Any]:
        self._init_table()
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute("SELECT * FROM audit_logs").fetchall()
        finally:
            conn.close()

        total = len(rows)
        if total == 0:
            return {
                "total_requests": 0,
                "error_requests": 0,
                "error_rate": 0.0,
                "human_review_flagged": 0,
                "avg_latency_ms": 0.0,
                "by_workflow": {},
                "by_safety_level": {},
                "per_agent": {},
            }

        by_workflow: dict[str, int] = {}
        by_safety: dict[str, int] = {}
        per_agent_acc: dict[str, dict[str, Any]] = {}
        err_reqs = 0
        flagged = 0
        total_lat = 0.0

        for r in rows:
            wf = r["workflow_type"]
            sl = r["safety_level"]
            by_workflow[wf] = by_workflow.get(wf, 0) + 1
            by_safety[sl] = by_safety.get(sl, 0) + 1
            if r["error_count"] > 0:
                err_reqs += 1
            if r["requires_human_review"]:
                flagged += 1
            total_lat += float(r["total_latency_ms"])
            for ag in json.loads(r["agents_json"]):
                aid = str(ag.get("agent_id") or "unknown")
                slot = per_agent_acc.setdefault(aid, {"calls": 0, "total_ms": 0.0, "errors": 0})
                slot["calls"] += 1
                slot["total_ms"] += float(ag.get("latency_ms", 0.0))
                if str(ag.get("status", "")).upper() in ("ERROR", "VALIDATION_ERROR", "UNAVAILABLE"):
                    slot["errors"] += 1

        per_agent = {
            aid: {
                "calls": v["calls"],
                "avg_latency_ms": round(v["total_ms"] / max(1, v["calls"]), 2),
                "errors": v["errors"],
            }
            for aid, v in sorted(per_agent_acc.items())
        }
        return {
            "total_requests": total,
            "error_requests": err_reqs,
            "error_rate": round(err_reqs / total, 4),
            "human_review_flagged": flagged,
            "avg_latency_ms": round(total_lat / total, 2),
            "by_workflow": by_workflow,
            "by_safety_level": by_safety,
            "per_agent": per_agent,
        }

    def health_info(self) -> dict[str, Any]:
        info = super().health_info()
        info["metrics_summary"] = self.get_metrics()
        return info
