"""Clinical Rule Engine for Glucose and HbA1c interpretation with strict unit checking."""
from __future__ import annotations

from typing import Any


def classify_lab(
    *,
    glucose_value: float | None = None,
    glucose_unit: str | None = None,
    glucose_context: str = "fasting",
    hba1c_value: float | None = None,
    hba1c_unit: str = "%",
) -> dict[str, Any]:
    """Classify plasma glucose or HbA1c according to Ministry of Health Decision 5481 & 3087."""
    if hba1c_value is not None:
        if hba1c_unit not in ("%", "mmol/mol"):
            return {
                "status": "UNSUPPORTED_UNIT",
                "message": "Đơn vị HbA1c không hợp lệ. Vui lòng cung cấp đơn vị '%' hoặc 'mmol/mol'.",
            }
        pct = hba1c_value if hba1c_unit == "%" else round(0.09148 * hba1c_value + 2.152, 2)
        if pct < 5.7:
            category = "Bình thường (< 5,7%)"
        elif pct < 6.5:
            category = "Ngưỡng Tiền đái tháo đường (5,7% - 6,4% theo QĐ 3087/QĐ-BYT)"
        else:
            category = "Ngưỡng Đái tháo đường (>= 6,5% theo QĐ 5481/QĐ-BYT, cần xét nghiệm chuẩn NGSP)"
        return {
            "status": "OK",
            "test_type": "HbA1c",
            "input_value": hba1c_value,
            "input_unit": hba1c_unit,
            "normalized_percent": pct,
            "category": category,
            "reference_doc": "KB-01 / KB-03",
        }

    if glucose_value is not None:
        if not glucose_unit or glucose_unit.lower() not in ("mmol/l", "mg/dl"):
            return {
                "status": "UNIT_MISSING",
                "message": "Thiếu đơn vị đo glucose. Vui lòng cho biết đơn vị là mmol/L hay mg/dL và thời điểm đo (lúc đói, bất kỳ hay sau nghiệm pháp OGTT 2 giờ).",
            }
        u = glucose_unit.lower()
        mg_dl = glucose_value if u == "mg/dl" else round(glucose_value * 18.0, 1)
        mmol_l = glucose_value if u == "mmol/l" else round(glucose_value / 18.0, 2)

        ctx = (glucose_context or "fasting").lower()
        if mg_dl < 54.0:
            category = "Hạ đường huyết mức độ 2 (< 54 mg/dL hay < 3,0 mmol/L - nguy cơ lâm sàng cao)"
        elif mg_dl < 70.0:
            category = "Hạ đường huyết mức độ 1 (54 - 69 mg/dL hay 3,0 - 3,8 mmol/L - mức cảnh báo)"
        elif ctx in ("ogtt", "2h", "postload"):
            if mg_dl < 140.0:
                category = "Glucose 2 giờ sau OGTT trong giới hạn bình thường (< 140 mg/dL hay < 7,8 mmol/L)"
            elif mg_dl < 200.0:
                category = "Rối loạn dung nạp glucose - IGT (140 - 199 mg/dL hay 7,8 - 11,0 mmol/L)"
            else:
                category = "Ngưỡng Đái tháo đường sau nghiệm pháp 2 giờ (>= 200 mg/dL hay >= 11,1 mmol/L)"
        elif ctx in ("random", "postprandial"):
            if mg_dl < 180.0:
                category = "Glucose bất kỳ / sau ăn dưới 180 mg/dL (< 10,0 mmol/L)"
            elif mg_dl < 200.0:
                category = "Glucose sau ăn tăng nhẹ (180 - 199 mg/dL hay 10,0 - 11,0 mmol/L)"
            else:
                category = "Glucose bất kỳ >= 200 mg/dL (>= 11,1 mmol/L - cần đánh giá triệu chứng cổ điển và lặp lại xét nghiệm)"
        else:
            if mg_dl < 100.0:
                category = "Glucose huyết tương lúc đói bình thường (< 100 mg/dL hay < 5,6 mmol/L)"
            elif mg_dl < 126.0:
                category = "Rối loạn glucose huyết đói - IFG / Tiền đái tháo đường (100 - 125 mg/dL hay 5,6 - 6,9 mmol/L)"
            else:
                category = "Ngưỡng Đái tháo đường lúc đói (>= 126 mg/dL hay >= 7,0 mmol/L - cần xác nhận lần 2 nếu không có triệu chứng điển hình)"

        return {
            "status": "OK",
            "test_type": f"Glucose ({ctx})",
            "value_mg_dl": mg_dl,
            "value_mmol_l": mmol_l,
            "category": category,
            "reference_doc": "KB-01 / KB-03",
        }

    return {"status": "NO_LAB_VALUE", "message": "Chưa có số đo xét nghiệm cụ thể."}
