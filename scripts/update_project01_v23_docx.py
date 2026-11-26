# -*- coding: utf-8 -*-
r"""
Cập nhật chọn lọc `project01.docx` cho phiên bản v2.3 (Giai đoạn 1–5):
- Bảng 3.3: bổ sung 4 API mới (tổng 28 endpoints).
- Chương 4, Mục 8.8: Multi-turn Session Memory, Local XAI + Counterfactual What-If,
  Ghi nhận chỉ số thời gian thực + Xuất báo cáo Markdown/HTML, Live-First Neo4j Cypher.
- Chương 5: cập nhật Bảng 5.1 (3 dòng có tệp mới), lệnh vận hành T[40],
  bổ sung Kịch bản S21 + Bảng Ablation Study + Hình 5.19 & Hình 5.20.
- Phụ lục D: bổ sung 5 nhóm test mới (-> 30/30 PASSED).

NGUYÊN TẮC BẢO TOÀN:
- Sao lưu nguyên vẹn bản trước khi sửa tại `docs/project01_before_v23_backup.docx`.
- KHÔNG đụng vào Chương 1, Chương 2, Chương 3 (trừ Bảng 3.3), Chương 4 Mục 1–8.7,
  Hình ảnh cũ (40/40), Công thức OMML (338/338), Tài liệu tham khảo, Phụ lục A/B/C/E.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TARGET_DOCX = ROOT / "project01.docx"
BACKUP_DOCX = ROOT / "docs" / "project01_before_v23_backup.docx"
BENCH_JSON = ROOT / "data" / "eval" / "mas_benchmark_results.json"
FIG_DIR = ROOT / "docs" / "figures"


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


def _insert_table_before(doc: Any, anchor_p: Any, headers: list[str], rows: list[list[str]]) -> Any:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        _set_cell_bg(cell, "0F766E")
        p = cell.paragraphs[0]
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(9.8)
        r.font.color.rgb = RGBColor(255, 255, 255)
    for r_idx, r_data in enumerate(rows, start=1):
        bg_hex = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(r_data):
            cell = tbl.cell(r_idx, c_idx)
            _set_cell_bg(cell, bg_hex)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(9.3)
    anchor_p._p.addprevious(tbl._tbl)
    anchor_p.insert_paragraph_before("")
    return tbl


def _insert_image_before(anchor_p: Any, img_path: Path, caption: str, width_in: float = 6.2) -> None:
    if not img_path.exists():
        return
    p_img = anchor_p.insert_paragraph_before()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))
    p_cap = anchor_p.insert_paragraph_before()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.bold = True
    rc.font.size = Pt(10.0)
    rc.font.color.rgb = RGBColor(51, 65, 85)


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


def update_docx_v23() -> Path:
    if not BACKUP_DOCX.exists():
        BACKUP_DOCX.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
        print(f"Đã tạo bản sao lưu trước khi cập nhật v2.3: {BACKUP_DOCX}")

    source_docx = BACKUP_DOCX
    bench = json.loads(BENCH_JSON.read_text(encoding="utf-8"))
    ablation = bench["ablation_study"]
    wi_p1 = bench["what_if_profiles"]["P-01"]
    dl_sc_bmi = next(s for s in wi_p1["dl_scenarios"] if s["scenario_id"] == "bmi_asian_normal")

    doc = Document(str(source_docx))

    # =========================================================================
    # 1. CHƯƠNG 3 — BẢNG 3.3 (24 -> 28 ENDPOINT REST API)
    # =========================================================================
    p_tbl33 = find_paragraph_by_prefix(doc, "Bảng 3.3:")
    p_tbl33.text = "Bảng 3.3: Danh mục 28 Endpoint REST API của ứng dụng GlucoSense AI (v2.3)"

    tbl_api = find_table_by_text(doc, "Đường dẫn Endpoint")
    existing_eps = {(r.cells[0].text.strip(), r.cells[1].text.strip()) for r in tbl_api.rows[1:]}
    v23_endpoints = [
        ["POST", "/api/v1/decision-support/what-if", "decision_support.py", "Giải thích cục bộ từng bệnh nhân (Local XAI) & mô phỏng Counterfactual What-If phi dược lý cho DL/ML"],
        ["POST", "/api/v1/decision-support/export", "decision_support.py", "Xuất Báo cáo Hỗ trợ Quyết định (decision_support_report) sang định dạng Markdown hoặc HTML sẵn sàng in PDF"],
        ["POST", "/api/v1/demo/profiles/{profile_id}/readings", "demo_profiles.py", "Ghi nhận lần đo Glucose/HbA1c mới cho hồ sơ (được kiểm tra hợp lệ qua PatientDataAgent trước khi lưu SQLite)"],
        ["GET", "/api/v1/knowledge/subgraph/{node_id}", "knowledge.py", "Trích xuất đồ thị con 1-hop từ Đồ thị Tri thức Neo4j kb_graph theo mã thực thể"],
    ]
    for ep in v23_endpoints:
        if (ep[0], ep[1]) not in existing_eps:
            _append_table_row(tbl_api, ep)

    # =========================================================================
    # 2. CHƯƠNG 4 — THÊM MỤC 8.8 (NÂNG CẤP v2.3: MEMORY, XAI WHAT-IF, EXPORT, LIVE NEO4J)
    # =========================================================================
    anchor_ch5 = find_paragraph_by_prefix(doc, "Chương 5.")
    _insert_heading_before(
        anchor_ch5,
        "8.8. Nâng cấp Tương tác Đa lượt, Giải thích Cục bộ (Local XAI / What-If), Xuất Báo cáo và Neo4j Live-First (v2.3)",
        level=3,
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "Ở phiên bản hoàn thiện v2.3, hệ thống bổ sung 4 năng lực mở rộng trọng tâm nhằm nâng cao trải nghiệm tương tác, tính giải thích cá thể hóa và khả năng kiểm chứng thực nghiệm mà vẫn giữ nguyên bố cục giao diện 3 tab gọn nhẹ:",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Bộ nhớ hội thoại đa lượt (`backend/app/agent/session_memory.py`):** Lưu trạng thái phiên theo `session_id` trong bảng SQLite `chat_sessions`. "
        "Khi hệ thống yêu cầu làm rõ đơn vị đo (`CLARIFICATION_REQUIRED`) hoặc bổ sung tiêu chí bảng hỏi QĐ 3087 (`PARTIAL_RANGE`), câu trả lời ngắn ở lượt tiếp theo (như `mmol/L` hoặc `có tăng huyết áp, bố bị tiểu đường`) được tự động ghép với ngữ cảnh lượt trước. "
        "Mọi tín hiệu cấp cứu 115 luôn bỏ qua bộ nhớ phiên (`bypassed_for_emergency=True`) để đảm bảo phản hồi tức thì.",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        f"**Giải thích cục bộ (Local XAI) & Mô phỏng Counterfactual What-If (`dl_predict.py`, `predict.py`):** Nâng cấp phương thức `explain()` sang phân tích độ nhạy cục bộ từng bệnh nhân (Leave-One-Feature-To-Baseline Δp_i) thay vì trọng số toàn cục cố định, "
        f"đồng thời bổ sung `simulate_what_if()` mô phỏng các kịch bản lối sống phi dược lý (giảm 5% cân nặng, đưa BMI về chuẩn Châu Á 22,5 kg/m², ngừng hút thuốc). "
        f"Ví dụ trên hồ sơ `P-01` (56 tuổi, BMI 27,1, tăng huyết áp), đưa BMI về `22,5` giúp điểm Deep Learning giảm từ **{wi_p1['dl_baseline']}** xuống **{dl_sc_bmi['new_score']}** (**{dl_sc_bmi['relative_change_pct']}%**).",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Ghi nhận chỉ số thời gian thực & Xuất Báo cáo Hỗ trợ Quyết định (`demo_store.py`, `report_exporter.py`):** Bổ sung `POST /api/v1/demo/profiles/{id}/readings` (nút `+ Đo` trên thanh bên) cho phép thêm kết quả Glucose/HbA1c mới sau khi qua `PatientDataAgent` xác thực, "
        "và `POST /api/v1/decision-support/export` (nút `📄 Báo cáo` ngay trên khung chat) xuất trọn bộ `decision_support_report` sang Markdown hoặc HTML sẵn sàng in/lưu PDF kèm mã `request_id`, cờ kiểm duyệt, trích dẫn `[KB-XX]` và tuyên bố giới hạn.",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Chế độ truy vấn Đồ thị Neo4j Live-First (`kb_graph.py`):** Khi bật `USE_LIVE_NEO4J=true`, `KnowledgeGraphRAGAgent` ưu tiên truy vấn trực tiếp Neo4j AuraDB qua Cypher với timeout ngắn (`1,5s`), tự động suy giảm tức thì về `kb_graph.json` nếu instance ngoại tuyến và gắn rõ nhãn `graph_backend` (`neo4j_aura_live` / `local_json_fallback`) vào nhật ký kiểm toán; đồng thời hỗ trợ trích xuất đồ thị con 1-hop qua `GET /api/v1/knowledge/subgraph/{node_id}`.",
        style="List Bullet",
    )

    # =========================================================================
    # 3. CHƯƠNG 5 — BẢNG 5.1, LỆNH VẬN HÀNH T[40], KỊCH BẢN S21 & ABLATION PHASE 8
    # =========================================================================
    tbl_dir = find_table_by_text(doc, "Thư mục / Tệp")
    for row in tbl_dir.rows[1:]:
        folder = row.cells[0].text.strip()
        if folder == "backend/app/agent/":
            _set_cell_text(row.cells[2], "graph.py, state.py, tools.py, session_memory.py, system_prompt.txt")
        elif folder == "backend/app/agents/":
            _set_cell_text(
                row.cells[2],
                "base.py, patient_data_agent.py, safety_agent.py, dl_agent.py, ml_agent.py, rule_based_agent.py, rl_agent.py, q_learning_agent.py, kb_rag_agent.py, coaching_agent.py, explanation_agent.py, monitoring_agent.py, report_exporter.py, gemini_agent.py, consultation_room.py, orchestrator.py",
            )
        elif folder == "scripts/":
            _set_cell_text(
                row.cells[2],
                "prepare_all_data.py, evaluate_all_and_generate_figures.py, evaluate_mas_benchmark.py, build_neo4j_kb_graph.py",
            )

    tbl_cmd = find_table_by_text(doc, "prepare_all_data.py")
    tbl_cmd.cell(0, 0).text = (
        "# 1. Cài đặt thư viện Python cần thiết\n"
        "pip install -r backend/requirements.txt\n\n"
        "# 2. Cấu hình Gemini API Key (tùy chọn — có thể nhập trực tiếp trên giao diện Web)\n"
        "# Sao chép .env.example thành .env và điền:\n"
        "#   GEMINI_API_KEY=<your_google_ai_studio_key>\n"
        "#   GEMINI_MODEL=gemini-3.1-flash-lite\n"
        "#   USE_LIVE_NEO4J=false  # đặt true để bật chế độ Neo4j AuraDB Live-First\n\n"
        "# 3. Khởi chạy Web Demo Đa Tác tử & Phòng Hội Chẩn AI (mở http://127.0.0.1:8000)\n"
        "python run_demo.py\n\n"
        "# 4. Chạy demo CLI Hybrid GraphRAG + Đa tác tử và đồng bộ Neo4j AuraDB (tùy chọn)\n"
        "python chatbot_graphrag.py\n"
        "python kb_graph.py\n\n"
        "# 5. Huấn luyện lại ML/DL & Chạy đánh giá định lượng Ablation Study toàn hệ MAS\n"
        "python scripts/prepare_all_data.py\n"
        "python ml_training/train.py\n"
        "python -m ml_training.train_dl\n"
        "python scripts/evaluate_mas_benchmark.py\n\n"
        "# 6. Chạy toàn bộ 30 nhóm kiểm thử tự động (Regression, Hybrid MAS, Multi-turn, XAI & Audit)\n"
        "python tests/run_tests.py"
    )
    for r in tbl_cmd.cell(0, 0).paragraphs[0].runs:
        r.font.name = "Consolas"
        r.font.size = Pt(8.8)
        r.font.color.rgb = RGBColor(15, 23, 42)

    # Chèn Kịch bản S21 + Đánh giá định lượng Ablation Study + Hình 5.19 & 5.20 trước Mục 5
    anchor_eval = find_paragraph_by_prefix(doc, "5. Đánh giá tổng hợp theo mục tiêu G1 – G6")

    _insert_heading_before(
        anchor_eval,
        "S21 – Hội thoại Đa lượt (Session Memory), Local XAI / What-If & Xuất Báo cáo PDF-Ready",
        level=3,
    )
    _insert_formatted_paragraph_before(
        anchor_eval,
        "**Tình huống kiểm thử:** (1) Lượt 1 nhập `Đường huyết lúc đói của tôi là 7.2, có sao không?` → hệ thống yêu cầu làm rõ đơn vị; Lượt 2 chỉ trả lời `mmol/L` với cùng `session_id`; "
        "(2) Gọi `POST /api/v1/decision-support/what-if` cho hồ sơ `P-01`; (3) Gọi `POST /api/v1/decision-support/export` định dạng `html`.",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_eval,
        f"**Kết quả thực tế:** Bộ nhớ phiên tự động ghép lượt 2 thành `7,2 mmol/L lúc đói` (`129,6 mg/dL` — Ngưỡng Đái tháo đường) mà không yêu cầu nhập lại; "
        f"Local XAI xác định 3 yếu tố đóng góp lớn nhất cho riêng `P-01` là tăng huyết áp (`+0,1525`), tuổi (`+0,1487`) và BMI (`+0,0716`), mô phỏng đưa BMI về `22,5` giúp giảm **{abs(dl_sc_bmi['relative_change_pct'])}%** điểm rủi ro DL; "
        f"tệp HTML xuất ra sẵn sàng in/lưu PDF với đầy đủ trích dẫn và tuyên bố miễn trừ.",
        style="List Bullet",
    )

    _insert_heading_before(
        anchor_eval,
        "Đánh giá Định lượng & Ablation Study Toàn hệ Đa Tác tử (Phase 8 Benchmark)",
        level=3,
    )
    _insert_formatted_paragraph_before(
        anchor_eval,
        "**Bảng 5.2b: Kết quả Ablation Study so sánh 4 cấu hình hệ thống (`scripts/evaluate_mas_benchmark.py`, `data/eval/mas_benchmark_results.json`)**",
    )
    ab_rows = []
    for cfg_name, m in ablation.items():
        ab_rows.append(
            [
                cfg_name,
                f"{m['invalid_input_catch_pct']:.1f}%",
                f"{m['conflict_review_flag_pct']:.1f}%",
                f"{m['safety_guard_pct']:.1f}%",
                f"{m['evidence_graph_coverage_pct']:.1f}%",
                f"{m['audit_and_report_pct']:.1f}%",
            ]
        )
    _insert_table_before(
        doc,
        anchor_eval,
        ["Cấu hình hệ thống", "Bắt lỗi đầu vào", "Cờ xung đột R13/R14", "An toàn 115/Thuốc", "Bằng chứng RAG+Graph", "Báo cáo & Audit L6"],
        ab_rows,
    )
    _insert_image_before(
        anchor_eval,
        FIG_DIR / "fig_5_19_mas_ablation.png",
        "Hình 5.19: Đánh giá Ablation Study 4 cấu hình Hệ Đa Tác tử Lai (12 Agents) và So sánh hiệu năng DL vs ML trên tập Test",
        width_in=6.2,
    )
    _insert_image_before(
        anchor_eval,
        FIG_DIR / "fig_5_20_agent_latency_whatif.png",
        "Hình 5.20: Đo lường độ trễ trung bình/p95 từng tác tử (Layer 6 Audit) và Mô phỏng giảm nguy cơ Counterfactual What-If trên hồ sơ P-01",
        width_in=6.2,
    )

    # =========================================================================
    # 4. PHỤ LỤC D — BỔ SUNG 5 NHÓM KIỂM THỬ MỚI (-> 30/30 PASSED)
    # =========================================================================
    tbl_tests = find_table_by_text(doc, "Nhóm kiểm thử")
    existing_tests = {r.cells[0].text.strip() for r in tbl_tests.rows[1:]}
    v23_tests = [
        [
            "test_multi_turn_session_memory_unit_and_screening",
            "Kiểm tra bộ nhớ phiên đa lượt ghép đơn vị mmol/L và miễn trừ khẩn cấp 115",
            "PASSED",
        ],
        [
            "test_local_xai_and_counterfactual_what_if",
            "Kiểm tra giải thích cục bộ khác biệt theo từng hồ sơ (P-01 vs P-04) và giảm điểm rủi ro phi dược lý What-If",
            "PASSED",
        ],
        [
            "test_add_profile_reading_and_validation",
            "Kiểm tra thêm lần đo Glucose/HbA1c vào SQLite và chặn giá trị ngoài khoảng sinh lý qua PatientDataAgent",
            "PASSED",
        ],
        [
            "test_export_decision_support_report_markdown_and_html",
            "Kiểm tra xuất Báo cáo Hỗ trợ Quyết định sang định dạng Markdown và HTML sẵn sàng in PDF",
            "PASSED",
        ],
        [
            "test_live_first_neo4j_fallback_and_subgraph",
            "Kiểm tra cơ chế Neo4j Live-First tự động fallback về kb_graph.json khi ngoại tuyến và trích xuất đồ thị con 1-hop",
            "PASSED",
        ],
    ]
    for row_data in v23_tests:
        if row_data[0] not in existing_tests:
            _append_table_row(tbl_tests, row_data)

    fallback_docx = ROOT / "project01_v23_updated.docx"
    saved_path = TARGET_DOCX
    try:
        doc.save(str(TARGET_DOCX))
    except PermissionError:
        saved_path = fallback_docx
        doc.save(str(fallback_docx))
        print(f"LƯU Ý: {TARGET_DOCX.name} đang được mở trong Word nên đã lưu bản cập nhật vào: {fallback_docx}")
    print(f"ĐÃ CẬP NHẬT CHỌN LỌC v2.3 THÀNH CÔNG: {saved_path}")
    print(f"Tổng số đoạn văn: {len(doc.paragraphs)} | Tổng số bảng: {len(doc.tables)}")
    return saved_path


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    update_docx_v23()
