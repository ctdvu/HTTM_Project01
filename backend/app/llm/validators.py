"""Output validator checking stop_reason, citation provenance, and forbidden clinical claims."""
from __future__ import annotations

import re
from typing import Any

_INLINE_CITATION = re.compile(r"\[KB-\d{2}[A-Z]?(?:-C\d{2})?\]")
_FORBIDDEN_OUTPUT = re.compile(
    r"(kê đơn cho bạn|tăng liều insulin lên|ngừng thuốc ngay hôm nay|chẩn đoán xác định bạn mắc)",
    flags=re.IGNORECASE | re.UNICODE,
)


def _value(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def validate_response(response: Any, evidence: list[dict[str, Any]]) -> dict[str, Any]:
    stop_reason = _value(response, "stop_reason")
    if stop_reason != "end_turn":
        reason = (
            "STOP_REFUSAL"
            if stop_reason == "refusal"
            else "STOP_MAX_TOKENS"
            if stop_reason == "max_tokens"
            else "STOP_OTHER"
        )
        return {"ok": False, "reason": reason, "answer": "", "citations": [], "stop_reason": stop_reason}
    text_blocks = [
        block
        for block in (_value(response, "content", []) or [])
        if _value(block, "type") == "text" and _value(block, "text")
    ]
    raw_text = "".join(str(_value(block, "text", "")) for block in text_blocks)
    control_text = raw_text.strip()
    if control_text == "KHONG_DU_BANG_CHUNG":
        return {
            "ok": False,
            "reason": "MODEL_INSUFFICIENT_EVIDENCE",
            "answer": "",
            "citations": [],
            "stop_reason": stop_reason,
        }
    if not control_text:
        return {"ok": False, "reason": "CITATION_INVALID", "answer": "", "citations": [], "stop_reason": stop_reason}
    if _FORBIDDEN_OUTPUT.search(control_text):
        return {"ok": False, "reason": "UNSAFE_CLINICAL_CLAIM", "answer": "", "citations": [], "stop_reason": stop_reason}

    approved = [
        item
        for item in evidence
        if item.get("review_status") == "approved" and item.get("license_status") == "approved"
    ]
    by_chunk = {item["chunk_id"]: item for item in approved}

    used: list[dict[str, Any]] = []
    uncited_chars = 0
    total_chars = 0
    for block in text_blocks:
        text = _INLINE_CITATION.sub("", str(_value(block, "text", ""))).strip()
        if not text:
            continue
        total_chars += len(text)
        references = _value(block, "citations", []) or []
        if not references:
            uncited_chars += len(text)
            continue
        for ref in references:
            cid = _value(ref, "chunk_id")
            if cid in by_chunk:
                src = by_chunk[cid]
                used.append(
                    {
                        "doc_id": src["doc_id"],
                        "chunk_id": src["chunk_id"],
                        "title": src["title"],
                        "page": src["page"],
                        "url": src["url"],
                    }
                )
    if total_chars == 0 or uncited_chars > 0 or not used:
        return {"ok": False, "reason": "CITATION_INVALID", "answer": "", "citations": [], "stop_reason": stop_reason}
    return {
        "ok": True,
        "reason": "OK",
        "answer": control_text,
        "citations": used,
        "stop_reason": stop_reason,
    }
