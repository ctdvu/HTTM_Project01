"""Multi-turn Conversation Session Memory for GlucoSense AI.

Persists short-term session context (recent turns, pending unit clarification,
partial QĐ 3087 screening facts) in SQLite so follow-up replies like "mmol/L"
or "có tăng huyết áp, bố bị tiểu đường" resolve cleanly against the previous turn.
Emergency inputs always bypass clarification merging.
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.database.demo_store import DB_PATH
from backend.app.safety.gate import deterministic_emergency

_UNIT_REPLY_RE = re.compile(
    r"^\s*(?:đơn vị\s*(?:là)?\s*)?(mmol(?:\s*/\s*l)?|mg(?:\s*/\s*dl)?|%|mmol/mol)"
    r"(?:\s*(?:,|và)?\s*(lúc đói|nhịn ăn|bất kỳ|sau ăn|ogtt|2 giờ))?\s*[.!?]?\s*$",
    flags=re.IGNORECASE | re.UNICODE,
)

_SCREENING_FOLLOWUP_KEYWORDS = (
    "tăng huyết áp",
    "cao huyết áp",
    "không tăng huyết áp",
    "huyết áp bình thường",
    "gia đình",
    "bố bị",
    "mẹ bị",
    "ít vận động",
    "vận động thường xuyên",
    "vòng eo",
    "bmi",
    "tuổi",
    "nam",
    "nữ",
)


class SessionMemoryStore:
    """SQLite-backed multi-turn session memory for slot-filling and conversation history."""

    def __init__(self, db_path: Path = DB_PATH, max_turns: int = 10) -> None:
        self.db_path = db_path
        self.max_turns = max_turns
        self._init_table()

    def _init_table(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    session_id TEXT PRIMARY KEY,
                    updated_at TEXT NOT NULL,
                    pending_json TEXT NOT NULL,
                    turns_json TEXT NOT NULL
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def get_session(self, session_id: str | None) -> dict[str, Any]:
        if not session_id or not str(session_id).strip():
            return {"session_id": "", "pending": {}, "turns": []}
        sid = str(session_id).strip()
        self._init_table()
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            row = conn.execute(
                "SELECT session_id, updated_at, pending_json, turns_json FROM chat_sessions WHERE session_id = ?",
                (sid,),
            ).fetchone()
        finally:
            conn.close()
        if not row:
            return {"session_id": sid, "pending": {}, "turns": []}
        return {
            "session_id": row["session_id"],
            "updated_at": row["updated_at"],
            "pending": json.loads(row["pending_json"] or "{}"),
            "turns": json.loads(row["turns_json"] or "[]"),
        }

    def save_session(self, session_id: str, pending: dict[str, Any], turns: list[dict[str, Any]]) -> None:
        if not session_id or not str(session_id).strip():
            return
        sid = str(session_id).strip()
        self._init_table()
        trimmed_turns = turns[-self.max_turns :]
        now = datetime.now(timezone.utc).isoformat()
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO chat_sessions (session_id, updated_at, pending_json, turns_json)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    updated_at = excluded.updated_at,
                    pending_json = excluded.pending_json,
                    turns_json = excluded.turns_json
                """,
                (
                    sid,
                    now,
                    json.dumps(pending, ensure_ascii=False),
                    json.dumps(trimmed_turns, ensure_ascii=False),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def clear_session(self, session_id: str) -> None:
        if not session_id:
            return
        self._init_table()
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("DELETE FROM chat_sessions WHERE session_id = ?", (str(session_id).strip(),))
            conn.commit()
        finally:
            conn.close()

    def resolve_message(self, session_id: str | None, message: str) -> tuple[str, dict[str, Any]]:
        """Merge follow-up clarification replies with pending slot context when safe."""
        if not session_id or not str(session_id).strip():
            return message, {"merged": False, "history_turns": 0}
        # Never delay or rewrite emergency messages
        if deterministic_emergency(message):
            return message, {"merged": False, "bypassed_for_emergency": True}

        sess = self.get_session(session_id)
        pending = sess.get("pending") or {}
        turns = sess.get("turns") or []
        meta: dict[str, Any] = {
            "session_id": sess["session_id"],
            "merged": False,
            "history_turns": len(turns),
        }

        if not pending:
            return message, meta

        ptype = pending.get("type")
        stripped = message.strip()
        norm = stripped.lower()

        # Case 1: User answering a unit clarification question (e.g. "mmol/L" or "mg/dL lúc đói")
        if ptype == "unit_clarification":
            m_unit = _UNIT_REPLY_RE.match(stripped)
            has_unit_kw = any(k in norm for k in ("mmol/l", "mmol", "mg/dl", "mg", "%", "mmol/mol"))
            if m_unit or (len(stripped) <= 45 and has_unit_kw):
                if pending.get("kind") == "hba1c":
                    val = pending.get("hba1c_value")
                    unit = "mmol/mol" if "mmol/mol" in norm else "%"
                    merged_msg = f"Chỉ số HbA1c của tôi là {val} {unit}"
                else:
                    val = pending.get("glucose_value")
                    unit = "mmol/L" if "mmol" in norm else "mg/dL"
                    ctx = pending.get("glucose_context") or "fasting"
                    if "ogtt" in norm or "2 giờ" in norm:
                        ctx_vi = "sau nghiệm pháp OGTT 2 giờ"
                    elif "bất kỳ" in norm or "sau ăn" in norm:
                        ctx_vi = "bất kỳ"
                    elif "đói" in norm or ctx == "fasting":
                        ctx_vi = "lúc đói"
                    else:
                        ctx_vi = "lúc đói"
                    merged_msg = f"Đường huyết {ctx_vi} của tôi là {val} {unit}"
                meta.update({"merged": True, "merge_type": "unit_clarification", "original_message": message})
                return merged_msg, meta

        # Case 2: User supplying missing facts for partial QĐ 3087 screening
        if ptype == "screening_partial":
            if len(stripped) <= 120 and any(k in norm for k in _SCREENING_FOLLOWUP_KEYWORDS):
                base_msg = str(pending.get("accumulated_message") or "").strip()
                if base_msg:
                    merged_msg = f"{base_msg}, {stripped}"
                    meta.update({"merged": True, "merge_type": "screening_partial", "original_message": message})
                    return merged_msg, meta

        return message, meta

    def record_turn(
        self,
        session_id: str | None,
        *,
        user_message: str,
        resolved_message: str,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        """Update session history and compute any new pending clarification slot."""
        if not session_id or not str(session_id).strip():
            return {"session_id": "", "turns_stored": 0, "pending": {}}

        sess = self.get_session(session_id)
        turns = list(sess.get("turns") or [])
        turns.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "user": user_message,
                "resolved": resolved_message,
                "status": state.get("status", "OK"),
                "safety_level": state.get("safety_level", "NORMAL"),
                "intent": state.get("intent", ""),
                "answer_preview": str(state.get("answer") or "")[:240],
            }
        )

        # Compute pending slot for next turn
        new_pending: dict[str, Any] = {}
        status = str(state.get("status") or "")
        parsed = state.get("parsed") or {}
        if status == "CLARIFICATION_REQUIRED":
            if parsed.get("hba1c_unit_unsupported") and parsed.get("hba1c_value") is not None:
                new_pending = {
                    "type": "unit_clarification",
                    "kind": "hba1c",
                    "hba1c_value": parsed.get("hba1c_value"),
                }
            elif parsed.get("glucose_value") is not None:
                new_pending = {
                    "type": "unit_clarification",
                    "kind": "glucose",
                    "glucose_value": parsed.get("glucose_value"),
                    "glucose_context": parsed.get("glucose_context", "fasting"),
                }
        else:
            screen_res = (state.get("results") or {}).get("screen_risk") or {}
            if screen_res.get("status") == "PARTIAL_RANGE":
                new_pending = {
                    "type": "screening_partial",
                    "accumulated_message": resolved_message,
                    "missing_fields": screen_res.get("missing_fields", []),
                }

        self.save_session(session_id, new_pending, turns)
        return {
            "session_id": str(session_id).strip(),
            "turns_stored": min(len(turns), self.max_turns),
            "pending": new_pending,
        }


session_memory = SessionMemoryStore()
