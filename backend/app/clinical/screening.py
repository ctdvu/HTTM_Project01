"""Screening questionnaire scoring according to Ministry of Health Decision 3087/QĐ-BYT."""
from __future__ import annotations

import re
from typing import Any

from backend.app.rag.retriever import knowledge_base

SCREENING_CHUNK_ID = "KB-03-C02"

DIABETES_DIAGNOSIS = re.compile(r"(đã mắc đái tháo đường|đã bị tiểu đường|đã chẩn đoán đái tháo đường)")
_PREGNANCY = re.compile(r"(đang mang thai|có thai|thai kỳ)")

_FIELD_LABELS = {
    "age": "Tuổi",
    "gender": "Giới tính",
    "gestational_diabetes": "Tiền sử đái tháo đường thai kỳ",
    "family_history": "Gia đình đời thứ nhất mắc đái tháo đường",
    "hypertension": "Tăng huyết áp",
    "physical_activity": "Hoạt động thể lực thường xuyên",
    "bmi": "Chỉ số BMI",
}

_MAX_POINTS = {
    "age": 3,
    "gender": 1,
    "gestational_diabetes": 1,
    "family_history": 1,
    "hypertension": 1,
    "physical_activity": 1,
    "bmi": 3,
}


def normalize_vi(text: str) -> str:
    return text.lower().strip()


def _negated_before(text: str, pos: int) -> bool:
    prefix = text[max(0, pos - 24) : pos]
    return any(neg in prefix for neg in ("không ", "chưa ", "chưa từng "))


def should_screen_risk(message: str) -> bool:
    norm = normalize_vi(message)
    return any(
        kw in norm
        for kw in ("bảng hỏi", "chấm điểm", "sàng lọc", "quyết định 3087", "nguy cơ tiền đái tháo đường")
    )


def _screening_source() -> tuple[list[dict[str, Any]], list[dict[str, Any]]] | None:
    for ch in knowledge_base.chunks:
        if ch["chunk_id"] == SCREENING_CHUNK_ID or ch["doc_id"] == "KB-03":
            ev = knowledge_base._evidence(ch, 1, 1.0, dense_score=1.0, rerank_score=1.0)
            cit = {
                "doc_id": ch["doc_id"],
                "chunk_id": ch["chunk_id"],
                "title": ch["title"],
                "page": ch["page"],
                "section": ch["section"],
                "url": ch["url"],
            }
            return [ev], [cit]
    return None


def _factors(message: str) -> tuple[dict[str, Any], list[str]]:
    norm = normalize_vi(message)
    values: dict[str, Any] = {k: None for k in _FIELD_LABELS}
    scores: dict[str, int | None] = {k: None for k in _FIELD_LABELS}
    outside: list[str] = []

    age_m = re.search(r"(\d{1,3})\s*tuổi", norm)
    if age_m:
        age = int(age_m.group(1))
        values["age"] = age
        if age < 40:
            scores["age"] = 0
        elif age < 50:
            scores["age"] = 1
        elif age < 60:
            scores["age"] = 2
        else:
            scores["age"] = 3

    if re.search(r"\bnam\b", norm):
        values["gender"] = "nam"
        scores["gender"] = 1
        scores["gestational_diabetes"] = 0
    elif re.search(r"\bnữ\b", norm):
        values["gender"] = "nữ"
        scores["gender"] = 0

    bmi_m = re.search(r"bmi\s*[:=]?\s*(\d+(?:[.,]\d+)?)", norm)
    if bmi_m:
        bmi = float(bmi_m.group(1).replace(",", "."))
        values["bmi"] = bmi
        if bmi < 23.0:
            scores["bmi"] = 0
        elif bmi < 25.0:
            scores["bmi"] = 1
        elif bmi < 30.0:
            scores["bmi"] = 2
        else:
            scores["bmi"] = 3

    ht_m = re.search(r"tăng huyết áp|cao huyết áp", norm)
    if ht_m:
        scores["hypertension"] = 0 if _negated_before(norm, ht_m.start()) else 1

    fam_m = re.search(r"(bố|mẹ|anh|chị|em|gia đình).*(tiểu đường|đái tháo đường)", norm)
    if fam_m:
        scores["family_history"] = 0 if _negated_before(norm, fam_m.start()) else 1

    if "ít vận động" in norm or "không tập" in norm:
        scores["physical_activity"] = 1
    elif "vận động thường xuyên" in norm or "tập thể dục đều" in norm:
        scores["physical_activity"] = 0

    return {"values": values, "scores": scores}, outside


def _score_range(scores: dict[str, int | None]) -> tuple[int, int]:
    minimum = sum(v for v in scores.values() if v is not None)
    maximum = sum(v if v is not None else _MAX_POINTS[k] for k, v in scores.items())
    return minimum, maximum


def _format_answer(
    scores: dict[str, int | None],
    minimum: int,
    maximum: int,
    missing: list[str],
    outside: list[str],
    excluded: list[str],
) -> tuple[str, str]:
    if excluded:
        return (
            f"Bảng hỏi Quyết định 3087/QĐ-BYT không áp dụng cho trường hợp này (lý do loại trừ: {', '.join(excluded)}).",
            "EXCLUDED",
        )
    rec = (
        "Khuyến nghị: Tổng điểm đạt ngưỡng >= 5 điểm, nên đi khám và xét nghiệm đường huyết tầm soát."
        if minimum >= 5
        else "Khuyến nghị: Tổng điểm tối đa có thể đạt >= 5 điểm khi bổ sung các yếu tố còn thiếu."
        if maximum >= 5
        else "Khuyến nghị: Điểm sàng lọc hiện dưới 5 điểm, duy trì lối sống lành mạnh và kiểm tra định kỳ."
    )
    status = "PARTIAL_RANGE" if missing else "COMPLETE"
    missing_txt = f" Còn thiếu: {', '.join(_FIELD_LABELS[k] for k in missing)}." if missing else ""
    return (
        f"Kết quả chấm bảng hỏi Quyết định 3087/QĐ-BYT: khoảng điểm [{minimum} - {maximum}].{missing_txt} {rec}",
        status,
    )


def screen_risk(message: str) -> dict[str, Any]:
    if not should_screen_risk(message):
        return {
            "status": "NOT_REQUESTED",
            "answer": "Chưa có yêu cầu chấm bảng hỏi nguy cơ.",
            "evidence": [],
            "citations": [],
        }
    source = _screening_source()
    if source is None:
        return {
            "status": "SOURCE_MISSING",
            "score_min": None,
            "score_max": None,
            "answer": f"Không thể chấm điểm vì không tìm thấy nguồn đã duyệt {SCREENING_CHUNK_ID} trong Knowledge Base. Đây là bảng hỏi tham khảo, không phải chẩn đoán.",
            "evidence": [],
            "citations": [],
        }
    evidence, citations = source
    parsed, outside = _factors(message)
    values, scores = parsed["values"], parsed["scores"]
    minimum, maximum = _score_range(scores)
    excluded: list[str] = []
    diagnosis = DIABETES_DIAGNOSIS.search(normalize_vi(message))
    if diagnosis and not _negated_before(normalize_vi(message), diagnosis.start()):
        excluded.append("diabetes_diagnosed")
    normalized = normalize_vi(message)
    pregnant = _PREGNANCY.search(normalized)
    if pregnant and not _negated_before(normalized, pregnant.start()):
        excluded.append("pregnancy")
    if values["age"] is not None and values["age"] < 18:
        excluded.append("under_18")
    missing = [key for key, value in scores.items() if value is None]
    answer, status = _format_answer(scores, minimum, maximum, missing, outside, excluded)
    return {
        "status": status,
        "score_min": None if excluded else minimum,
        "score_max": None if excluded else maximum,
        "scores": scores,
        "missing_factors": [_FIELD_LABELS[key] for key in missing],
        "excluded_reasons": excluded,
        "answer": answer,
        "evidence": evidence,
        "citations": citations,
    }
