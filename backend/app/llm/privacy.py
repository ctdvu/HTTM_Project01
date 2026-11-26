"""Privacy redaction module for masking identifiers and numeric clinical measurements."""
from __future__ import annotations

import re

_HBA1C = re.compile(r"(hba1c\s*[:=]?\s*)\d+(?:[.,]\d+)?\s*%?", flags=re.IGNORECASE)
_GLUCOSE = re.compile(
    r"((?:glucose|đường huyết|đường máu)\s*(?:lúc đói|bất kỳ|sau ăn)?\s*[:=]?\s*)\d+(?:[.,]\d+)?\s*(?:mmol/l|mg/dl)?",
    flags=re.IGNORECASE,
)
_BMI = (
    re.compile(r"\bbmi\s*[:=]?\s*\d+(?:[.,]\d+)?\s*(?:kg/m2)?", flags=re.IGNORECASE),
    re.compile(r"\bcân nặng\s*\d+(?:[.,]\d+)?\s*kg", flags=re.IGNORECASE),
)
_BMI_SCORE = re.compile(r"(bmi\s*[:=]?\s*)\d+(?:[.,]\d+)?", flags=re.IGNORECASE)
_MODEL_SCORE = re.compile(r"(score\s*[:=]?\s*)\d+(?:[.,]\d+)?", flags=re.IGNORECASE)
_EMAIL = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
DEMO_ID = re.compile(r"\b(?:P-\d{2}|DEMO-\d{2})\b", flags=re.IGNORECASE)
PHONE = re.compile(r"\b(?:0|\+84)\d{9,10}\b")
_LONG_ID = re.compile(r"\b\d{9,12}\b")
_NUMERIC = re.compile(r"\b\d+(?:[.,]\d+)?\b")


def _mask_numeric_values(text: str) -> tuple[str, bool]:
    new_text, count = _NUMERIC.subn("[số đã ẩn]", text)
    return new_text, count > 0


def mask_question(message: str, *, max_chars: int = 2000) -> dict[str, object]:
    """Mask common measurements and direct identifiers without retaining the original in traces."""
    value = str(message)
    redacted = False
    for pattern, replacement in (
        (_HBA1C, r"\1[giá trị đã ẩn]"),
        (_GLUCOSE, r"\1[giá trị đã ẩn]"),
    ):
        value, count = pattern.subn(replacement, value)
        redacted = redacted or count > 0
    for pattern in _BMI:
        value, count = pattern.subn("[chỉ số đã ẩn]", value)
        redacted = redacted or count > 0
    for pattern in (_BMI_SCORE, _MODEL_SCORE):
        value, count = pattern.subn(r"\1[giá trị đã ẩn]", value)
        redacted = redacted or count > 0
    for pattern in (_EMAIL, DEMO_ID, PHONE, _LONG_ID):
        value, count = pattern.subn("[định danh đã ẩn]", value)
        redacted = redacted or count > 0
    value, count = _mask_numeric_values(value)
    redacted = redacted or count
    truncated = len(value) > max_chars
    return {"question": value[:max_chars], "masked": redacted, "truncated": truncated}
