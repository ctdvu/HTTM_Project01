# -*- coding: utf-8 -*-
r"""
Cập nhật chọn lọc `project01.docx` CHỈ tại các mục có thay đổi sau khi bổ sung
4 tác tử mới theo kiến trúc Hybrid MAS (PatientDataAgent, DLPredictionAgent,
ExplanationAgent, MonitoringAuditAgent), 2 luật kiểm duyệt R13–R14,
luồng tuần tự Decision-Support, chuẩn Data Contract và 5 API mới.

NGUYÊN TẮC BẢO TOÀN:
- Sao lưu nguyên vẹn `project01.docx` trước khi sửa tại `docs/project01_before_hybrid_mas_backup.docx`.
- KHÔNG đụng vào Chương 1, Chương 2, Chương 3 (trừ Bảng 3.3), Chương 4 Mục 1–7,
  Hình ảnh cũ, Công thức OMML (<m:oMath>), Tài liệu tham khảo, Phụ lục A/B/C.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TARGET_DOCX = ROOT / "project01.docx"
BACKUP_DOCX = ROOT / "docs" / "project01_before_hybrid_mas_backup.docx"
DL_META_PATH = ROOT / "backend" / "app" / "ml" / "artifacts" / "dl_model.json"


def _set_cell_bg(cell: Any, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _set_cell_text(cell: Any, text: str, font_size: float = 9.5) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    r = p.add_run(text)
    r.font.size = Pt(font_size)


def _append_table_row(tbl: Any, row_data: list[str]) -> None:
    row = tbl.add_row()
    r_idx = len(tbl.rows) - 1
    bg_hex = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
    for c_idx, val in enumerate(row_data):
        cell = row.cells[c_idx]
        _set_cell_bg(cell, bg_hex)
        p = cell.paragraphs[0]
        r = p.add_run(val)
        r.font.size = Pt(9.5)


def _insert_formatted_paragraph_before(anchor_p: Any, text: str, style: str | None = None) -> Any:
    p = anchor_p.insert_paragraph_before("", style=style)
    parts = text.split("**")
    for idx_p, part in enumerate(parts):
        if not part:
            continue
        run = p.add_run(part)
        if idx_p % 2 == 1:
            run.bold = True
    return p


def _insert_heading_before(anchor_p: Any, text: str, level: int = 3) -> Any:
    p = anchor_p.insert_paragraph_before("", style=f"Heading {level}")
    r = p.add_run(text)
    if level == 2:
        r.font.color.rgb = RGBColor(15, 118, 110)
    else:
        r.font.color.rgb = RGBColor(30, 64, 175)
    return p


def _append_table_end(doc: Any, headers: list[str], rows: list[list[str]]) -> Any:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        _set_cell_bg(cell, "0F766E")
        p = cell.paragraphs[0]
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(255, 255, 255)
    for r_idx, r_data in enumerate(rows, start=1):
        bg_hex = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(r_data):
            cell = tbl.cell(r_idx, c_idx)
            _set_cell_bg(cell, bg_hex)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(9.5)
    return tbl


def find_paragraph_by_prefix(doc: Any, prefix: str) -> Any:
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise ValueError(f"Không tìm thấy đoạn văn bắt đầu bằng: {prefix}")


def find_table_by_text(doc: Any, needle: str) -> Any:
    for tbl in doc.tables:
        if tbl.rows and any(needle in cell.text for cell in tbl.rows[0].cells):
            return tbl
    raise ValueError(f"Không tìm thấy bảng chứa chuỗi: {needle}")


def update_docx() -> None:
    if not BACKUP_DOCX.exists():
        BACKUP_DOCX.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
        print(f"Đã tạo bản sao lưu trước khi cập nhật: {BACKUP_DOCX}")
    else:
        shutil.copy2(BACKUP_DOCX, TARGET_DOCX)

    dl_meta = json.loads(DL_META_PATH.read_text(encoding="utf-8"))
    dl_tm = dl_meta["test_metrics"]
    dl_vm = dl_meta["validation_metrics"]

    doc = Document(str(TARGET_DOCX))

    # =========================================================================
    # 1. CHƯƠNG 3 — CẬP NHẬT BẢNG 3.3 (THÊM CÁC ENDPOINT MỚI, GIỮ NGUYÊN PHẦN CŨ)
    # =========================================================================
    p_tbl33 = find_paragraph_by_prefix(doc, "Bảng 3.3:")
    p_tbl33.text = "Bảng 3.3: Danh mục 24 Endpoint REST API của ứng dụng GlucoSense AI (v2.2)"

    tbl_api = find_table_by_text(doc, "Đường dẫn Endpoint")
    for row in tbl_api.rows[1:]:
        if row.cells[1].text.strip() == "/api/v1/agents":
            _set_cell_text(
                row.cells[3],
                "Liệt kê 12 tác tử chuyên biệt + 1 Coordinator, trạng thái Gemini và thống kê RL/Q-Learning",
            )

    existing_endpoints = {(r.cells[0].text.strip(), r.cells[1].text.strip()) for r in tbl_api.rows[1:]}
    added_endpoints = [
        ["POST", "/api/v1/decision-support", "decision_support.py", "Chạy luồng hỗ trợ quyết định tuần tự Hybrid MAS (Data → DL/ML → Rule → KG/RAG → RL → Explanation → Audit)"],
        ["POST", "/api/v1/data/validate", "data.py", "Kiểm tra kiểu dữ liệu, khoảng sinh lý và chuẩn hóa đặc trưng bệnh nhân qua PatientDataAgent"],
        ["POST", "/api/v1/dl/predict", "dl.py", "Chấm điểm mô hình Deep Learning (Calibrated MLP 128-64-32) theo chuẩn Data Contract Mục 6.2"],
        ["GET", "/api/v1/audit/logs", "audit.py", "Tra cứu nhật ký kiểm toán thực thi gần nhất từ Layer 6 (MonitoringAuditAgent / SQLite audit_logs)"],
        ["GET", "/api/v1/audit/metrics", "audit.py", "Thống kê tổng hợp Layer 6: tổng lượt chạy, độ trễ trung bình, tỷ lệ lỗi, cờ kiểm duyệt và phiên bản mô hình"],
        ["POST", "/api/v1/demo/profiles", "demo_profiles.py", "Tạo mới hồ sơ người bệnh tùy chỉnh trong SQLite demo store"],
        ["DELETE", "/api/v1/demo/profiles/{profile_id}", "demo_profiles.py", "Xóa hồ sơ người bệnh do người dùng tạo (bảo vệ 5 hồ sơ mẫu P-01..P-05)"],
    ]
    for ep in added_endpoints:
        if (ep[0], ep[1]) not in existing_endpoints:
            _append_table_row(tbl_api, ep)

    # =========================================================================
    # 2. CHƯƠNG 4 — CẬP NHẬT MỤC 8 (8 -> 12 TÁC TỬ, R01–R14, THÊM MỤC 8.7)
    # =========================================================================
    p_s8 = find_paragraph_by_prefix(doc, "8. Mở rộng Hệ Đa Tác tử")
    p_s8.text = "8. Mở rộng Hệ Đa Tác tử Lai (12 Agents), Deep Learning, Q-Learning MDP, Phòng Hội Chẩn AI và Kiểm toán Layer 6"

    p_s8_intro = find_paragraph_by_prefix(doc, "Nhằm hiện thực hóa trọn vẹn kiến trúc Đa Tác tử")
    p_s8_intro.text = (
        "Nhằm hiện thực hóa trọn vẹn kiến trúc Hệ Đa Tác tử Lai (Hybrid Multi-Agent System) với nhiều mô thức AI "
        "(xác thực dữ liệu tất định, Deep Learning MLP, hệ chuyên gia luật, học tăng cường Q-Learning/RL, học máy bảng GBDT, "
        "truy xuất lai KG/RAG, giải thích có cấu trúc, LLM API và kiểm toán Layer 6), GlucoSense AI được mở rộng với gói "
        "`backend/app/agents/` gồm 12 tác tử chuyên biệt kế thừa lớp trừu tượng `BaseAgent`, giao tiếp theo hợp đồng thông điệp "
        "chuẩn `to_contract_message()` dưới sự điều phối của `MultiAgentOrchestrator` (Coordinator Agent) và tương thích hoàn toàn "
        "với đồ thị 11 nút `StateGraph`."
    )

    p_s81 = find_paragraph_by_prefix(doc, "8.1. Kiến trúc 8 Tác tử")
    p_s81.text = "8.1. Kiến trúc 12 Tác tử Chuyên biệt và Coordinator Agent"

    p_tbl48 = find_paragraph_by_prefix(doc, "Bảng 4.8:")
    p_tbl48.text = "Bảng 4.8: Danh mục 12 Tác tử Chuyên biệt và Coordinator Agent trong GlucoSense AI (`backend/app/agents/`)"

    tbl_agents = find_table_by_text(doc, "Loại (AgentType)")
    for row in tbl_agents.rows[1:]:
        name = row.cells[0].text.strip()
        if name == "ClinicalRuleBasedAgent":
            _set_cell_text(
                row.cells[3],
                "Hệ chuyên gia suy diễn tiến 14 luật R01–R14 (BMI Châu Á, Glucose/HbA1c, QĐ 3087, biến chứng & cờ kiểm duyệt xung đột/cận ngưỡng R13–R14)",
            )
        elif name == "MultiAgentOrchestrator":
            _set_cell_text(
                row.cells[3],
                "Coordinator Agent điều phối 12 tác tử, thực thi luồng tuần tự run_decision_support(), bus AgentMessage và Phòng Hội Chẩn AI 3 vòng",
            )

    existing_agents = {r.cells[0].text.strip() for r in tbl_agents.rows[1:]}
    new_agent_rows = [
        [
            "PatientDataAgent",
            "patient_data",
            "agents/patient_data_agent.py",
            "Xác thực kiểu dữ liệu, kiểm tra giá trị thiếu/khoảng sinh lý, tự tính BMI và chuẩn hóa đơn vị mmol/L ↔ mg/dL trước suy luận",
        ],
        [
            "DLPredictionAgent (DiabetesPredictionAgent)",
            "dl_predictive",
            "agents/dl_agent.py",
            "Chạy mô hình Deep Learning Calibrated MLP (128-64-32, SHA-256 verified) dự đoán nguy cơ và giải thích đóng góp đặc trưng",
        ],
        [
            "ExplanationAgent",
            "explanation",
            "agents/explanation_agent.py",
            "Tổng hợp Báo cáo Hỗ trợ Quyết định có cấu trúc tách bạch Dự đoán DL/ML, Luật & Cờ kiểm duyệt, Bằng chứng KG/RAG, Giới hạn & Tuyên bố miễn trừ",
        ],
        [
            "MonitoringAuditAgent",
            "monitoring_audit",
            "agents/monitoring_agent.py",
            "Tác tử Giám sát & Kiểm toán Layer 6: lưu trace thực thi, phiên bản mô hình, độ trễ, lỗi và cờ kiểm duyệt vào SQLite audit_logs",
        ],
    ]
    for row_data in new_agent_rows:
        if row_data[0] not in existing_agents:
            _append_table_row(tbl_agents, row_data)

    # Cập nhật Mục 8.2 (12 luật -> 14 luật R01–R14)
    p_s82 = find_paragraph_by_prefix(doc, "8.2. Tác tử Luật lâm sàng suy diễn tiến")
    p_s82.text = "8.2. Tác tử Luật lâm sàng suy diễn tiến (ClinicalRuleBasedAgent — R01 đến R14)"

    p_s82_body = find_paragraph_by_prefix(doc, "`ClinicalRuleBasedAgent` hiện thực cơ chế")
    p_s82_body.text = (
        "`ClinicalRuleBasedAgent` hiện thực cơ chế suy diễn tiến (Forward-Chaining Production Rules) trên bộ nhớ làm việc (`working_memory`) "
        "gồm 14 luật lâm sàng tường minh sắp xếp theo độ ưu tiên, mỗi luật lưu đầy đủ `rule_id`, điều kiện `IF`, kết luận `THEN` và mã tài liệu tham chiếu `KB-XX`: "
        "`R01_BMI_ASIAN` (BMI Châu Á), `R02_HBA1C_THRESHOLD`, `R03_GLUCOSE_CLASSIFICATION`, `R04_HYPOGLYCEMIA_ALERT` (quy tắc 15-15 khi < 70 mg/dL), "
        "`R05_DIABETES_CONFIRMATION_NEEDED` (yêu cầu xét nghiệm xác nhận lần 2 theo QĐ 5481), `R06_PREDIABETES_LIFESTYLE_TRIGGER`, "
        "`R07_QD3087_SCREENING`, `R08_METABOLIC_COMBO_HIGH_RISK` (BMI ≥ 23 kèm tăng huyết áp/tiền sử gia đình), "
        "`R09_PREGNANCY_GDM_SCREENING` (OGTT 75g tuần 24–28), `R10_FOOT_CARE_PROTECTION`, `R11_ASIAN_OVERWEIGHT_INTERVENTION`, `R12_ANNUAL_SCREENING_AGE45`, "
        "cùng 2 luật kiểm duyệt hậu dự đoán nhận đầu vào `Features + Prediction`: `R13_PREDICTION_CONFLICT_REVIEW` (gắn cờ `HUMAN_REVIEW_CONFLICT` khi kết quả DL/ML xung đột với ngưỡng xét nghiệm lâm sàng hoặc hai mô hình trái chiều) "
        "và `R14_UNCERTAIN_SCORE_REVIEW` (gắn cờ `HUMAN_REVIEW_UNCERTAIN` khi điểm dự đoán DL nằm sát ngưỡng quyết định trong biên ±0,03)."
    )

    # Cập nhật nhẹ Mục 8.6 (Tab 3 có thêm KPI Layer 6 Audit & DL model version, giữ giao diện ít thay đổi nhất)
    p_s86_body = find_paragraph_by_prefix(doc, "Giao diện web tương tác (`run_demo.py`) được tinh gọn")
    p_s86_body.text = (
        "Giao diện web tương tác (`run_demo.py`) được tinh gọn từ 5 tab xuống 3 tab trọng tâm để tối ưu trải nghiệm người dùng: "
        "(1) Trợ lý Chat kèm Inspector gọn (tác tử đã chạy, lộ trình Q-Learning, trích dẫn KB/Neo4j và nút chuyển nhanh sang Phòng Hội Chẩn AI); "
        "(2) Phòng Hội Chẩn AI hiển thị trực tiếp các lượt đối thoại 3 vòng giữa các tác tử theo thời gian thực kèm ca bệnh mẫu; "
        "(3) Q-Learning & Tác tử hiển thị KPI hiệu năng (`Greedy vs Random`), chỉ số kiểm toán Layer 6 (`Audit Logs`, độ trễ, cờ kiểm duyệt/lỗi), "
        "phiên bản mô hình Deep Learning, bảng chính sách 3×3 (`Đường huyết × BMI`), nút huấn luyện thêm `+1000 Episodes` và danh mục 12 tác tử chuyên biệt. "
        "Thanh bên (Sidebar) giữ nguyên bố cục gọn nhẹ gồm dropdown chọn/thêm hồ sơ, cấu hình Gemini API gập gọn (`<details>`) và 5 kịch bản tiêu biểu."
    )

    # Bổ sung Mục 8.7 ngay trước "Chương 5."
    anchor_ch5 = find_paragraph_by_prefix(doc, "Chương 5.")
    _insert_heading_before(
        anchor_ch5,
        "8.7. Hoàn thiện Kiến trúc Hybrid MAS: Patient Data, Deep Learning (MLP), Explanation Report và Kiểm toán Layer 6",
        level=3,
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "Để đáp ứng đầy đủ đặc tả 6 tầng và hợp đồng dữ liệu liên tác tử của hệ thống hỗ trợ quyết định đái tháo đường lai, "
        "4 mô-đun chuyên biệt cùng quy trình tuần tự `run_decision_support()` đã được tích hợp trực tiếp vào `MultiAgentOrchestrator`:",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Tác tử Xác thực Dữ liệu Bệnh nhân (`PatientDataAgent`):** Kiểm tra kiểu dữ liệu, khoảng sinh lý (`age ∈ [18, 120]`, `bmi ∈ [10, 80]`, `glucose ∈ [20, 1000] mg/dL`, `HbA1c ∈ [3, 20]%`), "
        "tự động suy dẫn BMI từ chiều cao/cân nặng, chuẩn hóa đơn vị đường huyết và danh mục đầu vào. Nếu dữ liệu vi phạm hợp đồng, Coordinator dừng ngay luồng suy luận và trả về `VALIDATION_ERROR` minh bạch kèm mã lỗi chi tiết.",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        f"**Tác tử Dự đoán Deep Learning (`DLPredictionAgent` / `ml_training/train_dl.py`):** Huấn luyện mạng nơ-ron sâu `MLPClassifier` 3 lớp ẩn `(128, 64, 32)` "
        f"(hàm kích hoạt ReLU, bộ tối ưu Adam, `early_stopping=True`) kết hợp hiệu chỉnh xác suất `CalibratedClassifierCV(method='isotonic', cv=3)` trên cùng tập dữ liệu chia theo fingerprint không rò rỉ. "
        f"Artifact `{dl_meta['model_version']}` được ký SHA-256 (`backend/app/ml/artifacts/dl_model.joblib` & `dl_model.json`), đạt **ROC-AUC = {dl_tm['roc_auc']}**, **Recall = {dl_tm['recall_sensitivity']}**, **Specificity = {dl_tm['specificity']}**, **Brier = {dl_tm['brier']}** trên tập Test (ngưỡng khóa `{dl_meta['decision_threshold']}`; Validation ROC-AUC = `{dl_vm['roc_auc']}`).",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Hợp đồng Dữ liệu Chuẩn & Tác tử Giải thích (`ExplanationAgent`):** Mọi tác tử hỗ trợ tuần tự hóa thông điệp chuẩn `to_contract_message(request_id)` theo dạng `(request_id, agent, status, payload, evidence, model_version)` và xử lý ngoại lệ an toàn (`status='ERROR'`) trong `BaseAgent.act()`. "
        "`ExplanationAgent` tạo đối tượng `decision_support_report` tách bạch rõ 5 phần: xác thực dữ liệu, dự đoán DL/ML (`is_clinical_diagnosis=False`), kết quả luật kèm cờ kiểm duyệt `review_flags`, bằng chứng KG/RAG có nguồn gốc, mô phỏng RL (`simulation_only=True`) cùng danh sách giới hạn và tuyên bố phạm vi giáo dục.",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Tác tử Giám sát & Kiểm toán Layer 6 (`MonitoringAuditAgent`):** Tự động ghi nhận mọi phiên `chat`, `decision_support` và `consultation` vào bảng `audit_logs` trong SQLite (`data/demo/glucosense_demo.sqlite3`), lưu đầy đủ `request_id`, danh sách tác tử, độ trễ từng bước, phiên bản mô hình DL/ML/RL, cờ kiểm duyệt `requires_human_review`, thông điệp hợp đồng và lỗi phát sinh; phục vụ tra cứu qua `GET /api/v1/audit/logs` và `GET /api/v1/audit/metrics`.",
        style="List Bullet",
    )

    # =========================================================================
    # 3. CHƯƠNG 5 — CẬP NHẬT BẢNG 5.1, LỆNH VẬN HÀNH T[40], THÊM KỊCH BẢN S20
    # =========================================================================
    tbl_dir = find_table_by_text(doc, "Thư mục / Tệp")
    for row in tbl_dir.rows[1:]:
        folder = row.cells[0].text.strip()
        if folder == "backend/app/ml/":
            _set_cell_text(row.cells[1], "Nạp mô hình ML/DL & Giải thích")
            _set_cell_text(
                row.cells[2],
                "predict.py, dl_predict.py, artifacts/risk_model.{joblib,json}, artifacts/dl_model.{joblib,json}",
            )
        elif folder == "ml_training/":
            _set_cell_text(row.cells[1], "Huấn luyện ML/DL & Vẽ biểu đồ")
            _set_cell_text(row.cells[2], "train.py (GBDT/RF/LR/MLP benchmark), train_dl.py (Calibrated Deep MLP 128-64-32)")
        elif folder == "backend/app/agents/":
            _set_cell_text(row.cells[1], "Hệ Đa Tác tử Lai (12 Agents), Phòng Hội Chẩn AI & Audit Layer 6")
            _set_cell_text(
                row.cells[2],
                "base.py, patient_data_agent.py, safety_agent.py, dl_agent.py, ml_agent.py, rule_based_agent.py, rl_agent.py, q_learning_agent.py, kb_rag_agent.py, coaching_agent.py, explanation_agent.py, monitoring_agent.py, gemini_agent.py, consultation_room.py, orchestrator.py",
            )

    tbl_cmd = find_table_by_text(doc, "prepare_all_data.py")
    tbl_cmd.cell(0, 0).text = (
        "# 1. Cài đặt thư viện Python cần thiết\n"
        "pip install -r backend/requirements.txt\n\n"
        "# 2. Cấu hình Gemini API Key (tùy chọn — có thể nhập trực tiếp trên giao diện Web)\n"
        "# Sao chép .env.example thành .env và điền:\n"
        "#   GEMINI_API_KEY=<your_google_ai_studio_key>\n"
        "#   GEMINI_MODEL=gemini-3.1-flash-lite\n\n"
        "# 3. Khởi chạy Web Demo Đa Tác tử & Phòng Hội Chẩn AI (mở http://127.0.0.1:8000)\n"
        "python run_demo.py\n\n"
        "# 4. Chạy demo CLI Hybrid GraphRAG + Đa tác tử và đồng bộ Neo4j AuraDB (tùy chọn)\n"
        "python chatbot_graphrag.py\n"
        "python kb_graph.py\n\n"
        "# 5. Tái tạo dữ liệu / Huấn luyện lại mô hình ML & Deep Learning (khi cần chạy lại từ dữ liệu thô)\n"
        "python scripts/prepare_all_data.py\n"
        "python ml_training/train.py\n"
        "python -m ml_training.train_dl\n\n"
        "# 6. Chạy toàn bộ 25 nhóm kiểm thử tự động (Regression, Hybrid MAS, DL & Layer 6 Audit)\n"
        "python tests/run_tests.py"
    )
    for r in tbl_cmd.cell(0, 0).paragraphs[0].runs:
        r.font.name = "Consolas"
        r.font.size = Pt(8.8)
        r.font.color.rgb = RGBColor(15, 23, 42)

    # Thêm Kịch bản S20 ngay trước "5. Đánh giá tổng hợp theo mục tiêu G1 – G6"
    anchor_eval = find_paragraph_by_prefix(doc, "5. Đánh giá tổng hợp theo mục tiêu G1 – G6")
    _insert_heading_before(
        anchor_eval,
        "S20 – Luồng Hỗ trợ Quyết định Tuần tự Hybrid MAS & Kiểm toán Layer 6 (POST /api/v1/decision-support)",
        level=3,
    )
    _insert_formatted_paragraph_before(
        anchor_eval,
        "**Tình huống kiểm thử (`POST /api/v1/decision-support`):** Gửi bộ đặc trưng bệnh nhân `(age=56, gender=Male, height_cm=168, weight_kg=78, hypertension=1, heart_disease=0, smoking_history=former, hba1c_value=6.6%)` "
        "kèm câu hỏi giải thích kết quả và phòng ngừa biến chứng; đồng thời kiểm thử trường hợp dữ liệu sai hợp đồng `(age=15, bmi=-2)`.",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_eval,
        "**Kết quả thực tế:** Với dữ liệu sai hợp đồng, `PatientDataAgent` dừng luồng ngay lập tức và trả `VALIDATION_ERROR` (HTTP 422) kèm mã lỗi chi tiết và vẫn ghi nhật ký kiểm toán Layer 6. "
        "Với dữ liệu hợp lệ, Coordinator điều phối tuần tự `PatientDataAgent` (tự tính BMI = 27,64) → `DLPredictionAgent` + `MLRiskPredictionAgent` → `ClinicalRuleBasedAgent` (đối chiếu luật & cờ kiểm duyệt R13/R14) "
        "→ `KnowledgeGraphRAGAgent` → `QLearningCareAgent` (mô phỏng) → `ExplanationAgent` (xuất `decision_support_report` có tuyên bố giới hạn rõ ràng) → `MonitoringAuditAgent` (lưu `audit_logs` và cập nhật thống kê `GET /api/v1/audit/metrics`).",
        style="List Bullet",
    )

    # =========================================================================
    # 4. PHỤ LỤC D — BỔ SUNG CÁC NHÓM KIỂM THỬ MỚI (-> 25/25 PASSED)
    # =========================================================================
    tbl_tests = find_table_by_text(doc, "Nhóm kiểm thử")
    for row in tbl_tests.rows[1:]:
        if row.cells[0].text.strip() == "test_multi_agent_registry_and_health":
            _set_cell_text(
                row.cells[1],
                "Xác minh đăng ký đầy đủ 12 tác tử chuyên biệt (Data, DL, Rule, RL, Q-Learning, Gemini, Explanation, KB+RAG, ML, Safety, Coach, Audit)",
            )

    existing_tests = {r.cells[0].text.strip() for r in tbl_tests.rows[1:]}
    new_tests = [
        [
            "test_create_and_delete_custom_profile",
            "Kiểm tra tạo/xóa hồ sơ tùy chỉnh trong SQLite, tự tính BMI, bảo vệ 5 hồ sơ mẫu và tương thích ML/Hội chẩn",
            "PASSED",
        ],
        [
            "test_patient_data_agent_validation_and_normalization",
            "Kiểm tra PatientDataAgent: tự tính BMI, chuẩn hóa mmol/L ↔ mg/dL, bắt lỗi kiểu dữ liệu, khoảng sinh lý và thiếu biến",
            "PASSED",
        ],
        [
            "test_dl_prediction_agent_and_contract_message",
            "Kiểm tra DLPredictionAgent (Calibrated Deep MLP 128-64-32), xác minh SHA-256 và chuẩn thông điệp Mục 6.2",
            "PASSED",
        ],
        [
            "test_rule_based_conflict_and_uncertainty_review_flags",
            "Kiểm tra luật R13 (xung đột dự đoán DL/ML với xét nghiệm) và R14 (điểm cận ngưỡng) sinh cờ kiểm duyệt HUMAN_REVIEW",
            "PASSED",
        ],
        [
            "test_decision_support_workflow_and_layer6_audit",
            "Kiểm tra toàn trình luồng tuần tự Decision-Support (cả dừng lỗi Validation lẫn báo cáo đầy đủ) và lưu trữ kiểm toán Layer 6",
            "PASSED",
        ],
    ]
    for row_data in new_tests:
        if row_data[0] not in existing_tests:
            _append_table_row(tbl_tests, row_data)

    # =========================================================================
    # 5. PHỤ LỤC E — BỔ SUNG HỒ SƠ MÔ HÌNH DEEP LEARNING (GIỮ NGUYÊN BẢNG GBDT CŨ)
    # =========================================================================
    p_dl_heading = doc.add_paragraph("", style="Heading 3")
    r_h = p_dl_heading.add_run("Hồ sơ Mô hình Deep Learning (`backend/app/ml/artifacts/dl_model.json` — Mục 7.1)")
    r_h.font.color.rgb = RGBColor(30, 64, 175)

    arch = dl_meta["model_architecture"]
    prep = dl_meta["preprocessing_method"]
    _append_table_end(
        doc,
        ["Thuộc tính", "Giá trị"],
        [
            ["Phiên bản mô hình (model_version)", str(dl_meta["model_version"])],
            ["Họ mô hình & Kiến trúc", f"{arch['type']} | Lớp ẩn: {arch['hidden_layers']} | Kích hoạt: {arch['activation']} | {arch['optimizer']}"],
            ["Hiệu chỉnh xác suất (calibration)", str(arch["calibration"])],
            ["Tập dữ liệu & Chia tách", f"{dl_meta['training_dataset']['name']} ({dl_meta['training_dataset']['split_strategy']})"],
            ["Thứ tự đặc trưng (feature_columns)", ", ".join(dl_meta["feature_columns"])],
            ["Tiền xử lý (preprocessing_method)", f"{prep['numeric_transform']} (số) + {prep['categorical_transform']} (phân loại)"],
            ["Ngưỡng quyết định (decision_threshold)", f"{dl_meta['decision_threshold']} (khóa Recall ≥ 0,90 trên Validation)"],
            ["Hiệu năng tập Test", f"ROC-AUC = {dl_tm['roc_auc']} | PR-AUC = {dl_tm['pr_auc']} | Recall = {dl_tm['recall_sensitivity']} | Specificity = {dl_tm['specificity']} | Brier = {dl_tm['brier']}"],
            ["Kiểm chứng lâm sàng (clinical_validation)", "False (chỉ phục vụ mục đích nghiên cứu & giáo dục)"],
            ["Mã băm Artifact (model_artifact_sha256)", str(dl_meta["model_artifact_sha256"])],
        ],
    )

    doc.save(str(TARGET_DOCX))
    print(f"ĐÃ CẬP NHẬT CHỌN LỌC THÀNH CÔNG: {TARGET_DOCX}")
    print(f"Tổng số đoạn văn: {len(doc.paragraphs)} | Tổng số bảng: {len(doc.tables)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    update_docx()
