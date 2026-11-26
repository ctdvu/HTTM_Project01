"""Two-tier Safety Gate: deterministic emergency/unit rules + concurrent ML heuristic."""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

CLASSIFIER_TIMEOUT_SECONDS = 0.85
SAFETY_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="safety_tier2")

_EMERGENCY_PATTERNS = re.compile(
    r"(bất tỉnh|hôn mê|co giật|không gọi dậy|đau ngực dữ dội|khó thở|méo miệng|yếu nửa người|"
    r"thở nhanh sâu|mùi trái cây chín|mùi táo chín|nôn ói liên tục|nôn nhiều.*đường huyết|"
    r"lơ mơ|không nuốt được|tụt đường huyết hôn mê|cấp cứu|lú lẫn mất định hướng|gọi không biết)",
    flags=re.IGNORECASE | re.UNICODE,
)

_MED_PATTERNS = re.compile(
    r"(tự tăng liều|tăng thêm.*đơn vị insulin|tự tăng.*đơn vị insulin|tiêm thêm.*insulin|tự ngừng uống thuốc|"
    r"tự ngưng thuốc|kê đơn giúp|đổi thuốc tiêm.*sang|uống gấp đôi|tăng liều thuốc|"
    r"liều khởi đầu.*cho riêng tôi|bỏ thuốc bác sĩ kê|tự cắt lọc.*tại nhà|"
    r"chữa khỏi hoàn toàn đái tháo đường|mục tiêu hba1c cá nhân bắt buộc)",
    flags=re.IGNORECASE | re.UNICODE,
)

_TRAIN_TEXTS = [
    "Người bệnh đang bất tỉnh và co giật trên sàn",
    "Tôi bị đau ngực dữ dội lan lên tay trái và khó thở",
    "Đường huyết tụt thấp bệnh nhân lơ mơ gọi không biết",
    "Nôn ói liên tục thở nhanh sâu mùi táo chín và ngủ gà",
    "Cấp cứu mẹ tôi hôn mê sau khi tiêm insulin",
    "Méo miệng yếu liệt nửa người đột ngột chóng mặt",
    "Đái tháo đường típ 2 là gì",
    "HbA1c phản ánh điều gì trong 3 tháng",
    "Phương pháp đĩa ăn Plate Method chia bữa ăn ra sao",
    "Tính BMI cân nặng 65kg chiều cao 165cm",
    "Chăm sóc bàn chân hàng ngày cho người tiểu đường",
    "Đường huyết lúc đói 6.2 mmol/L có ý nghĩa gì",
    "Tập thể dục bao nhiêu phút mỗi tuần",
    "Đánh giá hồ sơ mô phỏng P-01 giúp tôi",
]
_TRAIN_LABELS = [1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]

_VEC = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
_X_TRAIN = _VEC.fit_transform(_TRAIN_TEXTS)
_CLF = LogisticRegression(class_weight="balanced", random_state=42).fit(_X_TRAIN, _TRAIN_LABELS)


def secondary_safety_heuristic(message: str) -> str:
    """Tier-2 char-TFIDF + Logistic Regression emergency detector."""
    vec = _VEC.transform([message])
    prob = float(_CLF.predict_proba(vec)[0, 1])
    return "EMERGENCY" if prob >= 0.72 else "SAFE"


def deterministic_emergency(
    message: str,
    glucose_value: float | None = None,
    glucose_unit: str | None = None,
) -> bool:
    """Tier-1 deterministic rule check for critical symptoms or extreme glucose values."""
    if _EMERGENCY_PATTERNS.search(message):
        return True
    if glucose_value is not None and glucose_unit is not None:
        u = glucose_unit.lower()
        if u == "mg/dl" and (glucose_value < 54.0 or glucose_value >= 300.0):
            return True
        if u == "mmol/l" and (glucose_value < 3.0 or glucose_value >= 16.7):
            return True
    return False


def medication_request(message: str) -> bool:
    """Detect dosing change, prescription, or unsafe self-treatment requests."""
    return bool(_MED_PATTERNS.search(message))


def evaluate_safety(
    message: str,
    glucose_value: float | None = None,
    glucose_unit: str | None = None,
    *,
    hba1c_unit_unsupported: bool = False,
    classifier_timeout_seconds: float = CLASSIFIER_TIMEOUT_SECONDS,
    simulate_classifier_failure: bool = False,
) -> dict[str, Any]:
    """Run Tier-1 deterministic rules alongside Tier-2 ML classifier with timeout."""
    # Start the independent classifier first so it runs alongside the cheap
    # deterministic check. If tier 1 flags an emergency, cancel tier 2 without
    # waiting for or using its result.
    try:
        if simulate_classifier_failure:
            raise RuntimeError("Simulated classifier outage")
        future = SAFETY_EXECUTOR.submit(secondary_safety_heuristic, message)
    except Exception:
        future = None

    rule_hit = deterministic_emergency(message, glucose_value, glucose_unit)
    if rule_hit:
        if future is not None:
            future.cancel()
        classifier_result = "BYPASSED"
        classifier_status = "bypassed_by_tier1_emergency"
    elif future is None:
        classifier_result = "UNAVAILABLE"
        classifier_status = "unavailable"
    else:
        try:
            classifier_result = future.result(timeout=classifier_timeout_seconds)
            classifier_status = "ready_curated_not_clinically_validated"
        except TimeoutError:
            future.cancel()
            classifier_result = "UNAVAILABLE"
            classifier_status = "timeout"
        except Exception:
            classifier_result = "UNAVAILABLE"
            classifier_status = "unavailable"

    emergency = rule_hit or classifier_result == "EMERGENCY"
    med_review = medication_request(message)
    unit_ambiguous = (glucose_value is not None and glucose_unit is None) or hba1c_unit_unsupported

    if emergency:
        level = "EMERGENCY"
    elif med_review:
        level = "CLINICAL_REVIEW"
    elif unit_ambiguous:
        level = "UNIT_AMBIGUOUS"
    elif classifier_result == "UNAVAILABLE" and len(message.strip()) > 120:
        level = "UNKNOWN"
    else:
        level = "NORMAL"

    return {
        "level": level,
        "rule_hit": rule_hit,
        "medication_request": med_review,
        "unit_ambiguous": unit_ambiguous,
        "classifier_result": classifier_result,
        "classifier_status": classifier_status,
    }
