# -*- coding: utf-8 -*-
r"""
Tạo bản báo cáo hoàn chỉnh v2.3 từ bản sao lưu gốc `docs/project01_before_hybrid_mas_backup.docx`,
đồng bộ 100% toàn bộ thay đổi (v2.2 + v2.3 + sửa các chi tiết sót như P[137], Hình 4.11, Bảng 5.3)
và BÔI ĐỎ (#DC2626) TẤT CẢ các đoạn văn, tiêu đề, dòng bảng, ô bảng, chú thích hình đã thêm mới hoặc chỉnh sửa.

Bảo toàn tuyệt đối:
- Toàn bộ nội dung cũ không thay đổi giữ nguyên màu sắc, định dạng, 338 công thức OMML và 40 hình gốc.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BASELINE_DOCX = ROOT / "docs" / "project01_before_hybrid_mas_backup.docx"
TARGET_DOCX = ROOT / "project01.docx"
FALLBACK_DOCX = ROOT / "project01_v23_updated.docx"
DL_META_PATH = ROOT / "backend" / "app" / "ml" / "artifacts" / "dl_model.json"
BENCH_JSON = ROOT / "data" / "eval" / "mas_benchmark_results.json"
FIG_DIR = ROOT / "docs" / "figures"

RED = RGBColor(220, 38, 38)          # #DC2626 - chữ bôi đỏ nổi bật, dễ đọc khi in/duyệt
RED_HEADER_BG = "B91C1C"             # Nền tiêu đề bảng mới thêm
RED_TINT_BG = "FEF2F2"               # Nền hồng rất nhạt cho dòng/ô mới thêm trong bảng


def _set_cell_bg(cell: Any, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _set_paragraph_red(p: Any, text: str, *, bold: bool | None = None) -> None:
    p.text = ""
    parts = text.split("**")
    for idx, part in enumerate(parts):
        if not part:
            continue
        r = p.add_run(part)
        r.font.color.rgb = RED
        if bold is not None:
            r.bold = bold
        elif idx % 2 == 1:
            r.bold = True


def _set_cell_red(cell: Any, text: str, font_size: float = 9.5, tint: bool = True) -> None:
    if tint:
        _set_cell_bg(cell, RED_TINT_BG)
    cell.text = ""
    p = cell.paragraphs[0]
    r = p.add_run(text)
    r.font.size = Pt(font_size)
    r.font.color.rgb = RED


def _append_red_row(tbl: Any, row_data: list[str]) -> None:
    row = tbl.add_row()
    for c_idx, val in enumerate(row_data):
        _set_cell_red(row.cells[c_idx], val, font_size=9.5, tint=True)


def _insert_red_paragraph_before(anchor_p: Any, text: str, style: str | None = None) -> Any:
    p = anchor_p.insert_paragraph_before("", style=style)
    parts = text.split("**")
    for idx_p, part in enumerate(parts):
        if not part:
            continue
        run = p.add_run(part)
        run.font.color.rgb = RED
        if idx_p % 2 == 1:
            run.bold = True
    return p


def _insert_red_heading_before(anchor_p: Any, text: str, level: int = 3) -> Any:
    p = anchor_p.insert_paragraph_before("", style=f"Heading {level}")
    r = p.add_run(text)
    r.font.color.rgb = RED
    return p


def _insert_red_table_before(doc: Any, anchor_p: Any, headers: list[str], rows: list[list[str]]) -> Any:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        _set_cell_bg(cell, RED_HEADER_BG)
        p = cell.paragraphs[0]
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(9.8)
        r.font.color.rgb = RGBColor(255, 255, 255)
    for r_idx, r_data in enumerate(rows, start=1):
        bg_hex = RED_TINT_BG if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(r_data):
            cell = tbl.cell(r_idx, c_idx)
            _set_cell_bg(cell, bg_hex)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(9.3)
            r.font.color.rgb = RED
    anchor_p._p.addprevious(tbl._tbl)
    anchor_p.insert_paragraph_before("")
    return tbl


def _append_red_table_end(doc: Any, headers: list[str], rows: list[list[str]]) -> Any:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c_idx, h_text in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        _set_cell_bg(cell, RED_HEADER_BG)
        p = cell.paragraphs[0]
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(9.8)
        r.font.color.rgb = RGBColor(255, 255, 255)
    for r_idx, r_data in enumerate(rows, start=1):
        bg_hex = RED_TINT_BG if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(r_data):
            cell = tbl.cell(r_idx, c_idx)
            _set_cell_bg(cell, bg_hex)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(9.4)
            r.font.color.rgb = RED
    return tbl


def _insert_red_image_before(anchor_p: Any, img_path: Path, caption: str, width_in: float = 6.2) -> None:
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
    rc.font.color.rgb = RED


def find_paragraph_by_prefix(doc: Any, prefix: str) -> Any:
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise ValueError(f"Không tìm thấy đoạn văn bắt đầu bằng: {prefix}")


def find_paragraph_with_index(doc: Any, prefix: str) -> tuple[int, Any]:
    for idx, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith(prefix):
            return idx, p
    raise ValueError(f"Không tìm thấy đoạn văn bắt đầu bằng: {prefix}")


def find_table_by_text(doc: Any, needle: str) -> Any:
    for tbl in doc.tables:
        if tbl.rows and any(needle in cell.text for cell in tbl.rows[0].cells):
            return tbl
    raise ValueError(f"Không tìm thấy bảng chứa chuỗi: {needle}")


def generate_updated_fig_3_1() -> Path:
    """Regenerate Hình 3.1: 6-Layer Hybrid Multi-Agent System Architecture (v2.3)."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_3_1_architecture.png"

    fig, ax = plt.subplots(figsize=(12.2, 6.4), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    layers = [
        (0.84, 0.115, "TẦNG 1 · GIAO DIỆN NGƯỜI DÙNG (UI)", "Web Demo 3 Tab (run_demo.py: Chat + Phòng Hội Chẩn AI + Q-Learning & Audit) · Hồ sơ P-01..P-05 & Thêm/+Đo · Xuất báo cáo HTML/PDF", "#ecfdf5", "#059669"),
        (0.695, 0.115, "TẦNG 2 · API GATEWAY & XỬ LÝ DỮ LIỆU (28 Endpoints)", "POST /chat · /decision-support · /what-if · /export · /consultation · /data/validate · /dl/predict · /audit/{logs,metrics} · Session Memory", "#eff6ff", "#2563eb"),
        (0.55, 0.115, "TẦNG 3 · ĐIỀU PHỐI ĐA TÁC TỬ (Coordinator + StateGraph 11 nút)", "MultiAgentOrchestrator · Luồng tuần tự Decision-Support · Phòng Hội Chẩn 3 vòng · Bus AgentMessage & Data Contract (Mục 6.2)", "#eef2ff", "#4338ca"),
        (0.355, 0.165, "TẦNG 4 · 12 TÁC TỬ THÔNG MINH CHUYÊN BIỆT (backend/app/agents/)", "Patient Data · Safety Guardian · DL Prediction (MLP) · ML Risk (GBDT) · Clinical Rules (R01–R14 + Cờ R13/R14)\nKG/Hybrid RAG · RL Policy (UCB) · Q-Learning Care (MDP) · Lifestyle Coach · Explanation Report · Gemini LLM · Monitoring/Audit", "#fefce8", "#ca8a04"),
        (0.185, 0.14, "TẦNG 5 · TRI THỨC, MÔ HÌNH & DỮ LIỆU", "DL Calibrated MLP (128-64-32, SHA-256) · ML Calibrated GBDT · Local XAI & What-If\nHybrid RAG (17 KB đã duyệt) · Neo4j kb_graph (112 nodes, Live-First) · SQLite (5 bảng) · Q-Tables (data/rl/)", "#fdf4ff", "#9333ea"),
        (0.04, 0.115, "TẦNG 6 · GIÁM SÁT, ĐÁNH GIÁ & KIỂM TOÁN (Layer 6 Audit)", "MonitoringAuditAgent → SQLite audit_logs · Theo dõi phiên bản mô hình, độ trễ p95, tỷ lệ lỗi, cờ kiểm duyệt & Ablation Benchmark", "#fff7ed", "#c2410c"),
    ]
    for idx, (y, h, title, desc, bg, edge) in enumerate(layers):
        rect = mpatches.FancyBboxPatch(
            (0.03, y), 0.94, h,
            boxstyle="round,pad=0.008,rounding_size=0.018",
            facecolor=bg, edgecolor=edge, linewidth=1.8,
        )
        ax.add_patch(rect)
        ax.text(0.05, y + h - 0.022, title, ha="left", va="top", fontsize=9.2, fontweight="bold", color=edge)
        ax.text(0.05, y + h - 0.058, desc, ha="left", va="top", fontsize=8.1, color="#0f172a", linespacing=1.35)
        if idx < len(layers) - 1:
            next_y, next_h = layers[idx + 1][0], layers[idx + 1][1]
            y_top = y - 0.008
            y_bot = next_y + next_h + 0.008
            ax.annotate("", xy=(0.50, y_bot), xytext=(0.50, y_top), arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#475569", mutation_scale=11))

    ax.set_title("Hình 3.1: Kiến trúc tổng thể 6 tầng Hệ Đa Tác tử Lai GlucoSense AI (v2.3 — 12 Agents + Coordinator)", fontsize=11.0, fontweight="bold", pad=6)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def generate_updated_fig_3_3() -> Path:
    """Regenerate Hình 3.3: Sequential Decision-Support, Multi-turn Session Memory & Emergency 115 Flows."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_3_3_tool_flows.png"

    fig, ax = plt.subplots(figsize=(12.4, 5.2), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def box(x: float, y: float, w: float, h: float, text: str, bg: str, edge: str, fs: float = 7.9) -> None:
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.008,rounding_size=0.02",
            facecolor=bg, edgecolor=edge, linewidth=1.6,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold", color="#0f172a")

    # Lane 1: Emergency 115 (top)
    ax.text(0.02, 0.90, "Luồng 1 · Cấp cứu 115 / Từ chối thuốc (Cô lập tức thì)", fontsize=9.0, fontweight="bold", color="#b91c1c")
    lane1 = [
        (0.02, 0.72, 0.17, 0.14, "Yêu cầu người dùng\n(triệu chứng nguy cấp\nhoặc xin chỉnh liều)", "#fff1f2", "#dc2626"),
        (0.24, 0.72, 0.19, 0.14, "Safety Guardian\n(Bỏ qua Session Memory\nTier-1 + Tier-2)", "#fee2e2", "#dc2626"),
        (0.48, 0.72, 0.22, 0.14, "Phản hồi cố định tức thì\n(EMERGENCY_115 /\nREFUSAL_CLINICAL_REVIEW)", "#fecaca", "#b91c1c"),
        (0.75, 0.72, 0.23, 0.14, "Monitoring Audit Agent\n(Ghi audit_logs Layer 6\nKhông gọi DL/ML/RAG/LLM)", "#ffedd5", "#c2410c"),
    ]
    for i, b in enumerate(lane1):
        box(*b)
        if i < len(lane1) - 1:
            ax.annotate("", xy=(lane1[i + 1][0] - 0.008, 0.79), xytext=(b[0] + b[2] + 0.008, 0.79), arrowprops=dict(arrowstyle="->", lw=1.8, color="#dc2626"))

    # Lane 2: Multi-turn Unit Clarification & Lab/Screening (middle)
    ax.text(0.02, 0.60, "Luồng 2 · Xét nghiệm, Bảng hỏi QĐ 3087 & Hội thoại Đa lượt (Session Memory)", fontsize=9.0, fontweight="bold", color="#1d4ed8")
    lane2 = [
        (0.02, 0.42, 0.17, 0.14, "Lượt 1: 'Đường huyết\nlúc đói 7.2' (thiếu đơn vị)\n→ Hỏi lại đơn vị", "#eff6ff", "#2563eb"),
        (0.24, 0.42, 0.19, 0.14, "Session Memory\n(chat_sessions)\nLưu pending=7.2", "#e0e7ff", "#4338ca"),
        (0.48, 0.42, 0.22, 0.14, "Lượt 2: 'mmol/L'\n→ Tự ghép '7.2 mmol/L'\nRule R01–R12 + KG/RAG", "#dcfce7", "#15803d"),
        (0.75, 0.42, 0.23, 0.14, "Explanation + Audit L6\n+ Xuất báo cáo HTML/MD\n(Kèm citations [KB-XX])", "#f0fdf4", "#059669"),
    ]
    for i, b in enumerate(lane2):
        box(*b)
        if i < len(lane2) - 1:
            ax.annotate("", xy=(lane2[i + 1][0] - 0.008, 0.49), xytext=(b[0] + b[2] + 0.008, 0.49), arrowprops=dict(arrowstyle="->", lw=1.8, color="#2563eb"))

    # Lane 3: Sequential Decision-Support Workflow (bottom)
    ax.text(0.02, 0.30, "Luồng 3 · Hỗ trợ Quyết định Tuần tự Hybrid MAS (POST /api/v1/decision-support)", fontsize=9.0, fontweight="bold", color="#0f766e")
    lane3 = [
        (0.02, 0.10, 0.15, 0.16, "Patient Data\nAgent\n(Sai → Dừng\nHTTP 422)", "#f1f5f9", "#334155"),
        (0.20, 0.10, 0.17, 0.16, "DL MLP +\nML GBDT\n(Local XAI &\nWhat-If)", "#fae8ff", "#9333ea"),
        (0.40, 0.10, 0.17, 0.16, "Rule-Based\nR01–R14\n(Cờ xung đột\nR13 / R14)", "#fef3c7", "#d97706"),
        (0.60, 0.10, 0.17, 0.16, "KG/RAG +\nQ-Learning\n(Neo4j Live\n+ MDP Sim)", "#dcfce7", "#15803d"),
        (0.80, 0.10, 0.18, 0.16, "Explanation\nReport +\nAudit Layer 6\n(Data Contract)", "#ecfccb", "#4d7c0f"),
    ]
    for i, b in enumerate(lane3):
        box(*b)
        if i < len(lane3) - 1:
            ax.annotate("", xy=(lane3[i + 1][0] - 0.006, 0.18), xytext=(b[0] + b[2] + 0.006, 0.18), arrowprops=dict(arrowstyle="->", lw=1.8, color="#0f766e"))

    ax.set_title("Hình 3.3: Ba luồng xử lý cốt lõi v2.3 (Cấp cứu 115, Hội thoại Đa lượt Session Memory và Decision-Support Hybrid MAS)", fontsize=10.6, fontweight="bold", pad=6)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def generate_updated_fig_3_4() -> Path:
    """Regenerate Hình 3.4: SQLite 5-Table ER Schema (demo_profiles, glucose_readings, lab_results, audit_logs, chat_sessions)."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_3_4_er_schema.png"

    fig, ax = plt.subplots(figsize=(12.2, 5.4), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def table_box(x: float, y: float, w: float, h: float, title: str, fields: list[str], hdr_bg: str, body_bg: str) -> None:
        hdr_h = 0.075
        ax.add_patch(mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.005,rounding_size=0.015", facecolor=body_bg, edgecolor=hdr_bg, linewidth=1.8))
        ax.add_patch(mpatches.FancyBboxPatch((x, y + h - hdr_h), w, hdr_h, boxstyle="round,pad=0.005,rounding_size=0.015", facecolor=hdr_bg, edgecolor=hdr_bg, linewidth=1.2))
        ax.text(x + w / 2, y + h - hdr_h / 2, title, ha="center", va="center", fontsize=8.8, fontweight="bold", color="#ffffff")
        ax.text(x + 0.012, y + h - hdr_h - 0.02, "\n".join(fields), ha="left", va="top", fontsize=7.6, color="#0f172a", linespacing=1.35)

    # Center-left: demo_profiles
    table_box(
        0.02, 0.30, 0.27, 0.56,
        "demo_profiles (PK: profile_id)",
        [
            "PK  profile_id (TEXT: P-01..P-06+)",
            "    full_name, age, gender",
            "    height_cm, weight_kg, bmi",
            "    hypertension, heart_disease",
            "    smoking_history",
            "    family_history_diabetes",
            "    physical_activity, note",
        ],
        "#0f766e", "#f0fdfa",
    )

    # Right top: glucose_readings
    table_box(
        0.37, 0.62, 0.27, 0.30,
        "glucose_readings (1–N)",
        [
            "PK  id (INTEGER AUTOINCREMENT)",
            "FK  profile_id → demo_profiles",
            "    recorded_at, value, unit",
            "    context (fasting/random/ogtt)",
        ],
        "#0284c7", "#f0f9ff",
    )

    # Right middle: lab_results
    table_box(
        0.37, 0.28, 0.27, 0.28,
        "lab_results (1–N)",
        [
            "PK  id (INTEGER AUTOINCREMENT)",
            "FK  profile_id → demo_profiles",
            "    test_name (HbA1c), value",
            "    unit (%), recorded_at",
        ],
        "#2563eb", "#eff6ff",
    )

    # Far right top: audit_logs (NEW Layer 6)
    table_box(
        0.70, 0.44, 0.28, 0.48,
        "audit_logs · Layer 6 (MỚI)",
        [
            "PK  id (INTEGER AUTOINCREMENT)",
            "    request_id, timestamp_utc",
            "    workflow_type, status, safety_level",
            "FK  profile_id (nullable)",
            "    total_latency_ms, error_count",
            "    requires_human_review (0/1)",
            "    agents_json, model_versions_json",
            "    review_flags_json, contracts_json",
        ],
        "#c2410c", "#fff7ed",
    )

    # Far right bottom: chat_sessions (NEW Multi-turn Memory)
    table_box(
        0.70, 0.08, 0.28, 0.29,
        "chat_sessions · Memory (MỚI)",
        [
            "PK  session_id (TEXT)",
            "    updated_at (ISO-8601 UTC)",
            "    pending_json (unit / QĐ3087)",
            "    turns_json (lịch sử 10 lượt)",
        ],
        "#7c3aed", "#f5f3ff",
    )

    # Connectors 1-N
    ax.annotate("", xy=(0.365, 0.76), xytext=(0.295, 0.68), arrowprops=dict(arrowstyle="->", lw=1.8, color="#0284c7"))
    ax.text(0.31, 0.74, "1 : N", fontsize=8.0, fontweight="bold", color="#0284c7")

    ax.annotate("", xy=(0.365, 0.42), xytext=(0.295, 0.48), arrowprops=dict(arrowstyle="->", lw=1.8, color="#2563eb"))
    ax.text(0.31, 0.47, "1 : N", fontsize=8.0, fontweight="bold", color="#2563eb")

    # Connector demo_profiles -> audit_logs routed cleanly through gap between glucose_readings and lab_results (y=0.59)
    ax.annotate("", xy=(0.695, 0.59), xytext=(0.295, 0.59), arrowprops=dict(arrowstyle="->", lw=1.6, ls="--", color="#c2410c"))
    ax.text(0.50, 0.573, "0..N (optional FK: profile_id)", ha="center", va="top", fontsize=7.5, fontweight="bold", color="#c2410c", bbox=dict(boxstyle="round,pad=0.18", facecolor="#ffffff", edgecolor="none"))

    ax.text(0.02, 0.14, "SQLite DB: data/demo/glucosense_demo.sqlite3\n• Mở rộng từ 3 bảng lên 5 bảng trong v2.3\n• Bảo vệ 5 hồ sơ mẫu P-01..P-05; hỗ trợ thêm hồ sơ & lần đo mới", fontsize=8.2, color="#334155", bbox=dict(boxstyle="round,pad=0.5", facecolor="#f8fafc", edgecolor="#cbd5e1"))

    ax.set_title("Hình 3.4: Sơ đồ Cơ sở dữ liệu SQLite 5 bảng (Hồ sơ, Lần đo, Kiểm toán Layer 6 và Bộ nhớ Hội thoại v2.3)", fontsize=10.8, fontweight="bold", pad=6)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def generate_updated_fig_3_5() -> Path:
    """Regenerate Hình 3.5: Local Offline & Cloud-Augmented Deployment Architecture (v2.3)."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_3_5_deployment.png"

    fig, ax = plt.subplots(figsize=(12.2, 5.4), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def box(x: float, y: float, w: float, h: float, title: str, body: str, bg: str, edge: str) -> None:
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.015,rounding_size=0.03",
            facecolor=bg, edgecolor=edge, linewidth=2.0,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.06, title, ha="center", va="top", fontsize=10.2, fontweight="bold", color=edge)
        ax.text(x + 0.025, y + h - 0.145, body, ha="left", va="top", fontsize=8.8, color="#0f172a", linespacing=1.42)

    box(
        0.015, 0.08, 0.435, 0.82,
        "Cấu hình 1: Triển khai Cục bộ & Offline (v2.3)",
        "• Máy chủ Web Demo tích hợp: python run_demo.py (127.0.0.1:8000)\n"
        "  (Zero-dependency HTTP Server · 28 Endpoints · Giao diện 3 Tab)\n"
        "• Không cần Docker hay Node.js; chỉ yêu cầu Python 3.11+\n"
        "• Hai mô hình ký SHA-256 cục bộ:\n"
        "  - DL Calibrated MLP (dl_model.joblib) & ML GBDT (risk_model.joblib)\n"
        "• Lưu trữ cục bộ bền vững:\n"
        "  - SQLite 5 bảng: hồ sơ, lần đo, audit_logs (L6), chat_sessions\n"
        "  - Q-Tables RL/MDP (data/rl/*.json) · RAG 17 KB · kb_graph.json",
        bg="#ecfdf5", edge="#059669",
    )
    box(
        0.55, 0.08, 0.435, 0.82,
        "Cấu hình 2: Tích hợp Đám mây (Cloud-Augmented v2.3)",
        "• Kết nối Google Gemini REST API (GEMINI_API_KEY trong .env / UI):\n"
        "  - Model mặc định: gemini-3.1-flash-lite (ẩn PII bằng mask_question)\n"
        "  - Auto-Failover (HTTP 404/429/500/503) → gemini-3-flash-preview\n"
        "    → gemini-3.5-flash-lite → gemini-3.5-flash\n"
        "• Neo4j AuraDB Live-First (bật khi USE_LIVE_NEO4J=true):\n"
        "  - Truy vấn Cypher trực tiếp (timeout 1,5s), tự fallback kb_graph.json\n"
        "• Phòng Hội Chẩn AI: Gemini làm Chủ tọa Vòng 3 + Xuất HTML/PDF\n"
        "• Suy giảm an toàn: tự động chuyển về Cấu hình 1 nếu mất mạng",
        bg="#eff6ff", edge="#2563eb",
    )

    ax.annotate("", xy=(0.542, 0.48), xytext=(0.458, 0.48), arrowprops=dict(arrowstyle="<->", lw=2.2, color="#475569"))
    ax.text(0.50, 0.54, "Auto-\nFallback\nAn toàn", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#334155")

    ax.set_title("Hình 3.5: Hai cấu hình triển khai thực tế v2.3 (Local Offline & Cloud-Augmented Gemini/Neo4j Live-First)", fontsize=10.8, fontweight="bold", pad=8)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def generate_fig_5_21_demo(bench: dict[str, Any]) -> Path:
    """Generate Hình 5.21: Visual summary of S20/S21 (Multi-turn Memory + Local XAI/What-If + Exportable Report)."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_5_21_v23_features_demo.png"

    wi_p1 = bench["what_if_profiles"]["P-01"]
    dl_feats = wi_p1["dl_top_local_features"]
    dl_sc = wi_p1["dl_scenarios"]

    fig, ax = plt.subplots(figsize=(12.4, 5.4), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def panel(x: float, y: float, w: float, h: float, title: str, lines: list[str], bg: str, edge: str) -> None:
        ax.add_patch(mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.02", facecolor=bg, edgecolor=edge, linewidth=1.8))
        ax.text(x + 0.015, y + h - 0.035, title, ha="left", va="top", fontsize=9.0, fontweight="bold", color=edge)
        ax.text(x + 0.015, y + h - 0.105, "\n".join(lines), ha="left", va="top", fontsize=7.9, color="#0f172a", linespacing=1.42)

    panel(
        0.02, 0.10, 0.30, 0.80,
        "1. Hội thoại Đa lượt (Session Memory)",
        [
            "• Lượt 1 (User):",
            "  'Đường huyết lúc đói là 7.2?'",
            "• Hệ thống → CLARIFICATION_REQUIRED",
            "  Lưu pending={glucose: 7.2, fasting}",
            "",
            "• Lượt 2 (User): 'mmol/L'",
            "• SessionMemory tự ghép:",
            "  'Đường huyết lúc đói 7.2 mmol/L'",
            "• Kết quả: 129.6 mg/dL",
            "  → Ngưỡng Đái tháo đường (R03+R05)",
            "",
            "• Ca cấp cứu 115: luôn bỏ qua bộ nhớ",
            "  (bypassed_for_emergency = True)",
        ],
        "#eff6ff", "#2563eb",
    )

    f_lines = [
        f"• Hồ sơ P-01 (Tuổi 56 · BMI 27.1 · THA):",
        f"  DL Score = {wi_p1['dl_baseline']} | ML = {wi_p1['ml_baseline']}",
        "",
        "• Đóng góp cục bộ (Local XAI Δp):",
    ] + [f"  - {f['feature']}={f['value']}: Δ = {f['local_delta']:+.4f}" for f in dl_feats] + [
        "",
        "• Mô phỏng What-If (Phi dược lý):",
    ] + [f"  - {s['scenario_id']}: {s['baseline_score']} → {s['new_score']} ({s['relative_change_pct']:+.1f}%)" for s in dl_sc]

    panel(
        0.35, 0.10, 0.30, 0.80,
        "2. Local XAI & Counterfactual What-If",
        f_lines,
        "#faf5ff", "#9333ea",
    )

    panel(
        0.68, 0.10, 0.30, 0.80,
        "3. Decision-Support Report & Audit L6",
        [
            "• POST /api/v1/decision-support/export",
            "  → Xuất Markdown & HTML sẵn in PDF",
            "• Tách bạch 6 mục chuẩn kiến trúc:",
            "  1) Patient Validation (BMI, chuẩn hóa)",
            "  2) DL + ML (is_clinical_diagnosis=False)",
            "  3) Rules R01–R14 + Cờ R13/R14",
            "  4) Trích dẫn KB + Neo4j Live-First",
            "  5) Lộ trình RL (simulation_only=True)",
            "  6) Giới hạn & Tuyên bố miễn trừ",
            "",
            "• Lưu bền vững SQLite audit_logs",
            "  & theo dõi tại GET /audit/metrics",
        ],
        "#ecfdf5", "#059669",
    )

    ax.set_title("Hình 5.21: Minh họa Kịch bản S20 & S21 — Hội thoại Đa lượt, Local XAI/What-If và Xuất Báo cáo Decision-Support", fontsize=10.6, fontweight="bold", pad=6)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def generate_updated_fig_4_11() -> Path:
    """Regenerate Hình 4.11 reflecting all 12 Specialized Agents + Coordinator + 3-Round Consultation & Sequential MAS."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_4_11_multi_agent_consultation.png"

    fig, ax = plt.subplots(figsize=(12.6, 6.4), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def card(x: float, y: float, w: float, h: float, text: str, bg: str, edge: str, fs: float = 7.4) -> None:
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.008,rounding_size=0.018",
            facecolor=bg, edgecolor=edge, linewidth=1.6,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold", color="#0f172a")

    ax.text(0.26, 0.955, "HỆ 12 TÁC TỬ CHUYÊN BIỆT + 1 COORDINATOR (backend/app/agents/)", ha="center", fontsize=9.6, fontweight="bold", color="#0f766e")
    specs = [
        ("1. Patient Data Agent\n(Kiểm tra & Chuẩn hóa)", "#f1f5f9", "#334155"),
        ("2. Safety Guardian\n(An toàn 2 tầng 115/Thuốc)", "#fee2e2", "#dc2626"),
        ("3. DL Prediction Agent\n(Calibrated MLP 128-64-32)", "#fae8ff", "#9333ea"),
        ("4. ML Risk & Trend\n(Calibrated GBDT + Local XAI)", "#e0f2fe", "#0369a1"),
        ("5. Clinical Rule-Based\n(14 Luật R01–R14 + Cờ R13/14)", "#fef3c7", "#d97706"),
        ("6. KG & Hybrid RAG\n(17 KB + Neo4j Live-First)", "#dcfce7", "#15803d"),
        ("7. RL Policy Agent\n(Q-Learning + UCB định tuyến)", "#ede9fe", "#7c3aed"),
        ("8. Q-Learning Care MDP\n(54 trạng thái, 6 hành động)", "#e0e7ff", "#4338ca"),
        ("9. Lifestyle Coaching\n(Plate Method / WHO PEN)", "#ccfbf1", "#0f766e"),
        ("10. Explanation Agent\n(Decision-Support Report)", "#ecfccb", "#4d7c0f"),
        ("11. Gemini LLM Agent\n(PII Mask + Failover)", "#fce7f3", "#be185d"),
        ("12. Monitoring & Audit\n(Layer 6 SQLite audit_logs)", "#ffedd5", "#c2410c"),
    ]
    for idx, (label, bg, edge) in enumerate(specs):
        col = idx % 2
        row = idx // 2
        card(0.015 + col * 0.252, 0.785 - row * 0.145, 0.228, 0.115, label, bg, edge, fs=7.3)

    ax.text(0.765, 0.955, "HAI LUỒNG PHỐI HỢP CHÍNH (Coordinator Agent)", ha="center", fontsize=9.6, fontweight="bold", color="#1e40af")
    card(
        0.545, 0.68, 0.44, 0.22,
        "LUỒNG TUẦN TỰ DECISION-SUPPORT (POST /api/v1/decision-support)\n"
        "• Safety → Patient Data (dừng nếu lỗi) → DL + ML (Local XAI / What-If)\n"
        "• Rule-Based (Features + Prediction → R13/R14 Review Flags)\n"
        "• KG/RAG (Neo4j Live-First) → RL Sim → Explanation → Audit Layer 6",
        "#f0f9ff", "#0284c7", fs=7.8,
    )
    card(
        0.545, 0.39, 0.44, 0.22,
        "PHÒNG HỘI CHẨN AI 3 VÒNG (POST /api/v1/consultation)\n"
        "• Vòng 1: Đánh giá độc lập (Safety, Rule, ML, KG/RAG, Q-Learning)\n"
        "• Vòng 2: Phản biện chéo & bổ sung điều kiện an toàn giữa các tác tử\n"
        "• Vòng 3: Chủ tọa Gemini / Orchestrator chốt đồng thuận + Citations",
        "#fffbeb", "#d97706", fs=7.8,
    )
    card(
        0.545, 0.10, 0.44, 0.22,
        "TRẠNG THÁI, BỘ NHỚ & GIÁM SÁT (v2.3)\n"
        "• Session Memory (SQLite chat_sessions): tự ghép đơn vị & QĐ 3087\n"
        "• Data Contract chuẩn: (request_id, agent, status, payload, evidence, version)\n"
        "• Xuất báo cáo Markdown / HTML-PDF + Layer 6 Audit Metrics",
        "#ecfdf5", "#059669", fs=7.8,
    )

    ax.annotate("", xy=(0.535, 0.79), xytext=(0.502, 0.62), arrowprops=dict(arrowstyle="->", lw=2.0, color="#0284c7"))
    ax.annotate("", xy=(0.535, 0.50), xytext=(0.502, 0.50), arrowprops=dict(arrowstyle="->", lw=2.0, color="#d97706"))
    ax.annotate("", xy=(0.535, 0.21), xytext=(0.502, 0.38), arrowprops=dict(arrowstyle="->", lw=2.0, color="#059669"))

    ax.set_title("Hình 4.11: Kiến trúc Hệ Đa Tác tử Lai (12 Agents + Coordinator), Luồng Decision-Support và Phòng Hội Chẩn AI", fontsize=10.6, fontweight="bold", pad=8)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def build_final_redmarked_docx() -> Path:
    dl_meta = json.loads(DL_META_PATH.read_text(encoding="utf-8"))
    dl_tm = dl_meta["test_metrics"]
    dl_vm = dl_meta["validation_metrics"]
    bench = json.loads(BENCH_JSON.read_text(encoding="utf-8"))
    ablation = bench["ablation_study"]
    wi_p1 = bench["what_if_profiles"]["P-01"]
    dl_sc_bmi = next(s for s in wi_p1["dl_scenarios"] if s["scenario_id"] == "bmi_asian_normal")

    fig_3_1 = generate_updated_fig_3_1()
    fig_3_3 = generate_updated_fig_3_3()
    fig_3_4 = generate_updated_fig_3_4()
    fig_3_5 = generate_updated_fig_3_5()
    fig_4_11 = generate_updated_fig_4_11()
    fig_5_21 = generate_fig_5_21_demo(bench)

    doc = Document(str(BASELINE_DOCX))

    def _replace_figure_with_red_caption(caption_prefix: str, img_path: Path, new_caption: str, width_in: float = 6.2) -> None:
        cap_idx, p_cap = find_paragraph_with_index(doc, caption_prefix)
        p_img = doc.paragraphs[cap_idx - 1]
        for r in list(p_img.runs):
            r._element.getparent().remove(r._element)
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(img_path), width=Inches(width_in))
        p_cap.text = ""
        rc = p_cap.add_run(new_caption)
        rc.italic = True
        rc.bold = True
        rc.font.size = Pt(10.0)
        rc.font.color.rgb = RED

    # Thay thế 4 hình kiến trúc/luồng/CSDL/triển khai đã thay đổi ở Chương 3 (bôi đỏ chú thích)
    _replace_figure_with_red_caption(
        "Hình 3.1",
        fig_3_1,
        "Hình 3.1: Kiến trúc tổng thể 6 tầng Hệ Đa Tác tử Lai GlucoSense AI (v2.3 — 12 Agents + Coordinator)",
    )
    _replace_figure_with_red_caption(
        "Hình 3.3",
        fig_3_3,
        "Hình 3.3: Ba luồng xử lý cốt lõi v2.3 (Cấp cứu 115, Hội thoại Đa lượt Session Memory và Decision-Support Hybrid MAS)",
    )
    _replace_figure_with_red_caption(
        "Hình 3.4",
        fig_3_4,
        "Hình 3.4: Sơ đồ Cơ sở dữ liệu SQLite 5 bảng (Hồ sơ, Lần đo, Kiểm toán Layer 6 và Bộ nhớ Hội thoại v2.3)",
    )
    _replace_figure_with_red_caption(
        "Hình 3.5",
        fig_3_5,
        "Hình 3.5: Hai cấu hình triển khai thực tế v2.3 (Local Offline & Cloud-Augmented Gemini/Neo4j Live-First)",
    )

    # =========================================================================
    # 1. CHƯƠNG 3 — BẢNG 3.3 (17 -> 28 ENDPOINT) & CẬP NHẬT ĐOẠN TRIỂN KHAI v2.3
    # =========================================================================
    p_tbl33 = find_paragraph_by_prefix(doc, "Bảng 3.3:")
    _set_paragraph_red(p_tbl33, "Bảng 3.3: Danh mục 28 Endpoint REST API của ứng dụng GlucoSense AI (v2.3)", bold=True)

    tbl_api = find_table_by_text(doc, "Đường dẫn Endpoint")
    for row in tbl_api.rows[1:]:
        if row.cells[1].text.strip() == "/api/v1/agents":
            _set_cell_red(
                row.cells[3],
                "Liệt kê 12 tác tử chuyên biệt + 1 Coordinator, trạng thái Gemini và thống kê RL/Q-Learning",
            )

    existing_eps = {(r.cells[0].text.strip(), r.cells[1].text.strip()) for r in tbl_api.rows[1:]}
    added_endpoints = [
        ["POST", "/api/v1/decision-support", "decision_support.py", "Chạy luồng hỗ trợ quyết định tuần tự Hybrid MAS (Data → DL/ML → Rule → KG/RAG → RL → Explanation → Audit)"],
        ["POST", "/api/v1/decision-support/what-if", "decision_support.py", "Giải thích cục bộ từng bệnh nhân (Local XAI) & mô phỏng Counterfactual What-If phi dược lý cho DL/ML"],
        ["POST", "/api/v1/decision-support/export", "decision_support.py", "Xuất Báo cáo Hỗ trợ Quyết định (decision_support_report) sang định dạng Markdown hoặc HTML sẵn sàng in PDF"],
        ["POST", "/api/v1/data/validate", "data.py", "Kiểm tra kiểu dữ liệu, khoảng sinh lý và chuẩn hóa đặc trưng bệnh nhân qua PatientDataAgent"],
        ["POST", "/api/v1/dl/predict", "dl.py", "Chấm điểm mô hình Deep Learning (Calibrated MLP 128-64-32) theo chuẩn Data Contract Mục 6.2"],
        ["GET", "/api/v1/audit/logs", "audit.py", "Tra cứu nhật ký kiểm toán thực thi gần nhất từ Layer 6 (MonitoringAuditAgent / SQLite audit_logs)"],
        ["GET", "/api/v1/audit/metrics", "audit.py", "Thống kê tổng hợp Layer 6: tổng lượt chạy, độ trễ trung bình, tỷ lệ lỗi, cờ kiểm duyệt và phiên bản mô hình"],
        ["POST", "/api/v1/demo/profiles", "demo_profiles.py", "Tạo mới hồ sơ người bệnh tùy chỉnh trong SQLite demo store"],
        ["DELETE", "/api/v1/demo/profiles/{profile_id}", "demo_profiles.py", "Xóa hồ sơ người bệnh do người dùng tạo (bảo vệ 5 hồ sơ mẫu P-01..P-05)"],
        ["POST", "/api/v1/demo/profiles/{profile_id}/readings", "demo_profiles.py", "Ghi nhận lần đo Glucose/HbA1c mới cho hồ sơ (được kiểm tra hợp lệ qua PatientDataAgent trước khi lưu SQLite)"],
        ["GET", "/api/v1/knowledge/subgraph/{node_id}", "knowledge.py", "Trích xuất đồ thị con 1-hop từ Đồ thị Tri thức Neo4j kb_graph theo mã thực thể"],
    ]
    for ep in added_endpoints:
        if (ep[0], ep[1]) not in existing_eps:
            _append_red_row(tbl_api, ep)

    # Cập nhật đoạn thuyết minh triển khai (P[137]) từ v2.1 -> v2.3 và bôi đỏ
    p_deploy = find_paragraph_by_prefix(doc, "Cập nhật kiến trúc triển khai (v2.1):")
    _set_paragraph_red(
        p_deploy,
        "**Cập nhật kiến trúc triển khai (v2.3):** Thay vì yêu cầu môi trường Docker/PostgreSQL hoặc Vite Dev Server rời rạc, "
        "GlucoSense AI được đóng gói theo hai cấu hình gọn nhẹ và có khả năng suy giảm an toàn (Graceful Degradation): "
        "(1) **Cấu hình Cục bộ (Local Offline)**: khởi chạy bằng một lệnh duy nhất `python run_demo.py` (Python stdlib HTTP Server trên `127.0.0.1:8000`, "
        "không cần Node.js hay Docker), phục vụ giao diện Web 3 tab gọn nhẹ cùng toàn bộ SQLite (`demo_profiles`, `glucose_readings`, `lab_results`, `audit_logs`, `chat_sessions`), "
        "hai artifact mô hình đã ký SHA-256 (`risk_model.joblib` & `dl_model.joblib`), Hybrid RAG 17 tài liệu, đồ thị cục bộ `kb_graph.json` và Q-table (`data/rl/*.json`); "
        "(2) **Cấu hình Tích hợp Đám mây (Cloud-Augmented)**: nạp `GEMINI_API_KEY` (qua tệp `.env` hoặc nhập trực tiếp trên giao diện) để kích hoạt `GeminiLLMAgent` "
        "(model mặc định `gemini-3.1-flash-lite` kèm tự động failover sang `gemini-3-flash-preview` / `gemini-3.5-flash-lite` / `gemini-3.5-flash` khi gặp HTTP 404/429/500/503) "
        "và bật tùy chọn `USE_LIVE_NEO4J=true` để truy vấn Neo4j AuraDB Live-First (timeout `1,5s`, tự động fallback về `kb_graph.json` khi ngoại tuyến).",
    )

    # =========================================================================
    # 2. CHƯƠNG 4 — CẬP NHẬT MỤC 8 (8 -> 12 TÁC TỬ, HÌNH 4.11, R01–R14, MỤC 8.7 & 8.8)
    # =========================================================================
    p_s8 = find_paragraph_by_prefix(doc, "8. Mở rộng Hệ Đa Tác tử")
    _set_paragraph_red(
        p_s8,
        "8. Mở rộng Hệ Đa Tác tử Lai (12 Agents), Deep Learning, Q-Learning MDP, Phòng Hội Chẩn AI và Kiểm toán Layer 6",
        bold=True,
    )

    p_s8_intro = find_paragraph_by_prefix(doc, "Nhằm hiện thực hóa trọn vẹn kiến trúc Đa Tác tử")
    _set_paragraph_red(
        p_s8_intro,
        "Nhằm hiện thực hóa trọn vẹn kiến trúc **Hệ Đa Tác tử Lai (Hybrid Multi-Agent System)** với nhiều mô thức AI "
        "(xác thực dữ liệu tất định, Deep Learning MLP, hệ chuyên gia luật, học tăng cường Q-Learning/RL, học máy bảng GBDT, "
        "truy xuất lai KG/RAG, giải thích có cấu trúc, LLM API và kiểm toán Layer 6), GlucoSense AI được mở rộng với gói "
        "`backend/app/agents/` gồm **12 tác tử chuyên biệt** kế thừa lớp trừu tượng `BaseAgent`, giao tiếp theo hợp đồng thông điệp "
        "chuẩn `to_contract_message()` dưới sự điều phối của `MultiAgentOrchestrator` (Coordinator Agent) và tương thích hoàn toàn "
        "với đồ thị 11 nút `StateGraph`.",
    )

    p_s81 = find_paragraph_by_prefix(doc, "8.1. Kiến trúc 8 Tác tử")
    _set_paragraph_red(p_s81, "8.1. Kiến trúc 12 Tác tử Chuyên biệt và Coordinator Agent", bold=True)

    p_tbl48 = find_paragraph_by_prefix(doc, "Bảng 4.8:")
    _set_paragraph_red(
        p_tbl48,
        "**Bảng 4.8: Danh mục 12 Tác tử Chuyên biệt và Coordinator Agent trong GlucoSense AI (`backend/app/agents/`)**",
    )

    tbl_agents = find_table_by_text(doc, "Loại (AgentType)")
    for row in tbl_agents.rows[1:]:
        name = row.cells[0].text.strip()
        if name == "ClinicalRuleBasedAgent":
            _set_cell_red(
                row.cells[3],
                "Hệ chuyên gia suy diễn tiến 14 luật R01–R14 (BMI Châu Á, Glucose/HbA1c, QĐ 3087, biến chứng & cờ kiểm duyệt xung đột/cận ngưỡng R13–R14)",
            )
        elif name == "MultiAgentOrchestrator":
            _set_cell_red(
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
            "Chạy mô hình Deep Learning Calibrated MLP (128-64-32, SHA-256 verified), giải thích cục bộ Local XAI và mô phỏng What-If",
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
            _append_red_row(tbl_agents, row_data)

    # Cập nhật Hình 4.11 & chú thích (bôi đỏ chú thích)
    p_cap_411_idx, p_cap_411 = find_paragraph_with_index(doc, "Hình 4.11:")
    p_img_411 = doc.paragraphs[p_cap_411_idx - 1]
    for r in list(p_img_411.runs):
        r._element.getparent().remove(r._element)
    p_img_411.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img_411.add_run().add_picture(str(fig_4_11), width=Inches(6.2))
    p_cap_411.text = ""
    rc411 = p_cap_411.add_run(
        "Hình 4.11: Kiến trúc Hệ Đa Tác tử Lai (12 Agents + Coordinator), Luồng Decision-Support và Phòng Hội Chẩn AI"
    )
    rc411.italic = True
    rc411.bold = True
    rc411.font.size = Pt(10.0)
    rc411.font.color.rgb = RED

    # Mục 8.2 (R01-R14)
    p_s82 = find_paragraph_by_prefix(doc, "8.2. Tác tử Luật lâm sàng suy diễn tiến")
    _set_paragraph_red(p_s82, "8.2. Tác tử Luật lâm sàng suy diễn tiến (ClinicalRuleBasedAgent — R01 đến R14)", bold=True)

    p_s82_body = find_paragraph_by_prefix(doc, "`ClinicalRuleBasedAgent` hiện thực cơ chế")
    _set_paragraph_red(
        p_s82_body,
        "`ClinicalRuleBasedAgent` hiện thực cơ chế **suy diễn tiến (Forward-Chaining Production Rules)** trên bộ nhớ làm việc (`working_memory`) "
        "gồm **14 luật lâm sàng tường minh** sắp xếp theo độ ưu tiên, mỗi luật lưu đầy đủ `rule_id`, điều kiện `IF`, kết luận `THEN` và mã tài liệu tham chiếu `KB-XX`: "
        "`R01_BMI_ASIAN` (BMI Châu Á), `R02_HBA1C_THRESHOLD`, `R03_GLUCOSE_CLASSIFICATION`, `R04_HYPOGLYCEMIA_ALERT` (quy tắc 15-15 khi < 70 mg/dL), "
        "`R05_DIABETES_CONFIRMATION_NEEDED` (yêu cầu xét nghiệm xác nhận lần 2 theo QĐ 5481), `R06_PREDIABETES_LIFESTYLE_TRIGGER`, "
        "`R07_QD3087_SCREENING`, `R08_METABOLIC_COMBO_HIGH_RISK` (BMI ≥ 23 kèm tăng huyết áp/tiền sử gia đình), "
        "`R09_PREGNANCY_GDM_SCREENING` (OGTT 75g tuần 24–28), `R10_FOOT_CARE_PROTECTION`, `R11_ASIAN_OVERWEIGHT_INTERVENTION`, `R12_ANNUAL_SCREENING_AGE45`, "
        "cùng **2 luật kiểm duyệt hậu dự đoán** nhận đầu vào `Features + Prediction`: `R13_PREDICTION_CONFLICT_REVIEW` (gắn cờ `HUMAN_REVIEW_CONFLICT` khi kết quả DL/ML xung đột với ngưỡng xét nghiệm lâm sàng hoặc hai mô hình trái chiều) "
        "và `R14_UNCERTAIN_SCORE_REVIEW` (gắn cờ `HUMAN_REVIEW_UNCERTAIN` khi điểm dự đoán DL nằm sát ngưỡng quyết định trong biên ±0,03).",
    )

    # Mục 8.6 (giao diện 3 tab cập nhật tối thiểu)
    p_s86_body = find_paragraph_by_prefix(doc, "Giao diện web tương tác (`run_demo.py`) được tinh gọn")
    _set_paragraph_red(
        p_s86_body,
        "Giao diện web tương tác (`run_demo.py`) được tinh gọn từ 5 tab xuống **3 tab trọng tâm** để tối ưu trải nghiệm người dùng: "
        "(1) **Trợ lý Chat** kèm Inspector gọn (tác tử đã chạy, lộ trình Q-Learning, trích dẫn KB/Neo4j, nút chuyển sang Phòng Hội Chẩn AI và nút `📄 Báo cáo` xuất HTML/PDF); "
        "(2) **Phòng Hội Chẩn AI** hiển thị trực tiếp các lượt đối thoại 3 vòng giữa các tác tử theo thời gian thực kèm ca bệnh mẫu; "
        "(3) **Q-Learning & Tác tử** hiển thị KPI hiệu năng (`Greedy vs Random`), chỉ số kiểm toán Layer 6 (`Audit Logs`, độ trễ, cờ kiểm duyệt/lỗi), "
        "phiên bản mô hình Deep Learning, bảng chính sách 3×3 (`Đường huyết × BMI`), nút huấn luyện thêm `+1000 Episodes` và danh mục **12 tác tử chuyên biệt**. "
        "Thanh bên (Sidebar) giữ nguyên bố cục gọn nhẹ gồm dropdown chọn/thêm hồ sơ, nút `+ Đo` ghi nhận chỉ số mới, cấu hình Gemini API gập gọn (`<details>`) và 5 kịch bản tiêu biểu.",
    )

    # Thêm Mục 8.7 & Mục 8.8 ngay trước "Chương 5." (toàn bộ bôi đỏ)
    anchor_ch5 = find_paragraph_by_prefix(doc, "Chương 5.")

    _insert_red_heading_before(
        anchor_ch5,
        "8.7. Hoàn thiện Kiến trúc Hybrid MAS: Patient Data, Deep Learning (MLP), Explanation Report và Kiểm toán Layer 6",
        level=3,
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        "Để đáp ứng đầy đủ đặc tả 6 tầng và hợp đồng dữ liệu liên tác tử của hệ thống hỗ trợ quyết định đái tháo đường lai, "
        "4 mô-đun chuyên biệt cùng quy trình tuần tự `run_decision_support()` đã được tích hợp trực tiếp vào `MultiAgentOrchestrator`:",
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        "**Tác tử Xác thực Dữ liệu Bệnh nhân (`PatientDataAgent`):** Kiểm tra kiểu dữ liệu, khoảng sinh lý (`age ∈ [18, 120]`, `bmi ∈ [10, 80]`, `glucose ∈ [20, 1000] mg/dL`, `HbA1c ∈ [3, 20]%`), "
        "tự động suy dẫn BMI từ chiều cao/cân nặng, chuẩn hóa đơn vị đường huyết và danh mục đầu vào. Nếu dữ liệu vi phạm hợp đồng, Coordinator dừng ngay luồng suy luận và trả về `VALIDATION_ERROR` minh bạch kèm mã lỗi chi tiết.",
        style="List Bullet",
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        f"**Tác tử Dự đoán Deep Learning (`DLPredictionAgent` / `ml_training/train_dl.py`):** Huấn luyện mạng nơ-ron sâu `MLPClassifier` 3 lớp ẩn `(128, 64, 32)` "
        f"(hàm kích hoạt ReLU, bộ tối ưu Adam, `early_stopping=True`) kết hợp hiệu chỉnh xác suất `CalibratedClassifierCV(method='isotonic', cv=3)` trên cùng tập dữ liệu chia theo fingerprint không rò rỉ. "
        f"Artifact `{dl_meta['model_version']}` được ký SHA-256 (`backend/app/ml/artifacts/dl_model.joblib` & `dl_model.json`), đạt **ROC-AUC = {dl_tm['roc_auc']}**, **Recall = {dl_tm['recall_sensitivity']}**, **Specificity = {dl_tm['specificity']}**, **Brier = {dl_tm['brier']}** trên tập Test (ngưỡng khóa `{dl_meta['decision_threshold']}`; Validation ROC-AUC = `{dl_vm['roc_auc']}`).",
        style="List Bullet",
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        "**Hợp đồng Dữ liệu Chuẩn & Tác tử Giải thích (`ExplanationAgent`):** Mọi tác tử hỗ trợ tuần tự hóa thông điệp chuẩn `to_contract_message(request_id)` theo dạng `(request_id, agent, status, payload, evidence, model_version)` và xử lý ngoại lệ an toàn (`status='ERROR'`) trong `BaseAgent.act()`. "
        "`ExplanationAgent` tạo đối tượng `decision_support_report` tách bạch rõ 5 phần: xác thực dữ liệu, dự đoán DL/ML (`is_clinical_diagnosis=False`), kết quả luật kèm cờ kiểm duyệt `review_flags`, bằng chứng KG/RAG có nguồn gốc, mô phỏng RL (`simulation_only=True`) cùng danh sách giới hạn và tuyên bố phạm vi giáo dục.",
        style="List Bullet",
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        "**Tác tử Giám sát & Kiểm toán Layer 6 (`MonitoringAuditAgent`):** Tự động ghi nhận mọi phiên `chat`, `decision_support` và `consultation` vào bảng `audit_logs` trong SQLite (`data/demo/glucosense_demo.sqlite3`), lưu đầy đủ `request_id`, danh sách tác tử, độ trễ từng bước, phiên bản mô hình DL/ML/RL, cờ kiểm duyệt `requires_human_review`, thông điệp hợp đồng và lỗi phát sinh; phục vụ tra cứu qua `GET /api/v1/audit/logs` và `GET /api/v1/audit/metrics`.",
        style="List Bullet",
    )

    _insert_red_heading_before(
        anchor_ch5,
        "8.8. Nâng cấp Tương tác Đa lượt, Giải thích Cục bộ (Local XAI / What-If), Xuất Báo cáo và Neo4j Live-First (v2.3)",
        level=3,
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        "Ở phiên bản hoàn thiện v2.3, hệ thống bổ sung 4 năng lực mở rộng trọng tâm nhằm nâng cao trải nghiệm tương tác, tính giải thích cá thể hóa và khả năng kiểm chứng thực nghiệm mà vẫn giữ nguyên bố cục giao diện 3 tab gọn nhẹ:",
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        "**Bộ nhớ hội thoại đa lượt (`backend/app/agent/session_memory.py`):** Lưu trạng thái phiên theo `session_id` trong bảng SQLite `chat_sessions`. "
        "Khi hệ thống yêu cầu làm rõ đơn vị đo (`CLARIFICATION_REQUIRED`) hoặc bổ sung tiêu chí bảng hỏi QĐ 3087 (`PARTIAL_RANGE`), câu trả lời ngắn ở lượt tiếp theo (như `mmol/L` hoặc `có tăng huyết áp, bố bị tiểu đường`) được tự động ghép với ngữ cảnh lượt trước. "
        "Mọi tín hiệu cấp cứu 115 luôn bỏ qua bộ nhớ phiên (`bypassed_for_emergency=True`) để đảm bảo phản hồi tức thì.",
        style="List Bullet",
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        f"**Giải thích cục bộ (Local XAI) & Mô phỏng Counterfactual What-If (`dl_predict.py`, `predict.py`):** Nâng cấp phương thức `explain()` sang phân tích độ nhạy cục bộ từng bệnh nhân (Leave-One-Feature-To-Baseline Δp_i) thay vì trọng số toàn cục cố định, "
        f"đồng thời bổ sung `simulate_what_if()` mô phỏng các kịch bản lối sống phi dược lý (giảm 5% cân nặng, đưa BMI về chuẩn Châu Á 22,5 kg/m², ngừng hút thuốc). "
        f"Ví dụ trên hồ sơ `P-01` (56 tuổi, BMI 27,1, tăng huyết áp), đưa BMI về `22,5` giúp điểm Deep Learning giảm từ **{wi_p1['dl_baseline']}** xuống **{dl_sc_bmi['new_score']}** (**{dl_sc_bmi['relative_change_pct']}%**).",
        style="List Bullet",
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        "**Ghi nhận chỉ số thời gian thực & Xuất Báo cáo Hỗ trợ Quyết định (`demo_store.py`, `report_exporter.py`):** Bổ sung `POST /api/v1/demo/profiles/{id}/readings` (nút `+ Đo` trên thanh bên) cho phép thêm kết quả Glucose/HbA1c mới sau khi qua `PatientDataAgent` xác thực, "
        "và `POST /api/v1/decision-support/export` (nút `📄 Báo cáo` ngay trên khung chat) xuất trọn bộ `decision_support_report` sang Markdown hoặc HTML sẵn sàng in/lưu PDF kèm mã `request_id`, cờ kiểm duyệt, trích dẫn `[KB-XX]` và tuyên bố giới hạn.",
        style="List Bullet",
    )
    _insert_red_paragraph_before(
        anchor_ch5,
        "**Chế độ truy vấn Đồ thị Neo4j Live-First (`kb_graph.py`):** Khi bật `USE_LIVE_NEO4J=true`, `KnowledgeGraphRAGAgent` ưu tiên truy vấn trực tiếp Neo4j AuraDB qua Cypher với timeout ngắn (`1,5s`), tự động suy giảm tức thì về `kb_graph.json` nếu instance ngoại tuyến và gắn rõ nhãn `graph_backend` (`neo4j_aura_live` / `local_json_fallback`) vào nhật ký kiểm toán; đồng thời hỗ trợ trích xuất đồ thị con 1-hop qua `GET /api/v1/knowledge/subgraph/{node_id}`.",
        style="List Bullet",
    )

    # =========================================================================
    # 3. CHƯƠNG 5 — BẢNG 5.1, LỆNH VẬN HÀNH T[40], S20, S21, ABLATION, BẢNG 5.3
    # =========================================================================
    tbl_dir = find_table_by_text(doc, "Thư mục / Tệp")
    for row in tbl_dir.rows[1:]:
        folder = row.cells[0].text.strip()
        if folder == "backend/app/agent/":
            _set_cell_red(row.cells[2], "graph.py, state.py, tools.py, session_memory.py, system_prompt.txt")
        elif folder == "backend/app/ml/":
            _set_cell_red(row.cells[1], "Nạp mô hình ML/DL, Local XAI & What-If")
            _set_cell_red(
                row.cells[2],
                "predict.py, dl_predict.py, artifacts/risk_model.{joblib,json}, artifacts/dl_model.{joblib,json}",
            )
        elif folder == "ml_training/":
            _set_cell_red(row.cells[1], "Huấn luyện ML/DL & Vẽ biểu đồ")
            _set_cell_red(row.cells[2], "train.py (GBDT/RF/LR/MLP benchmark), train_dl.py (Calibrated Deep MLP 128-64-32)")
        elif folder == "scripts/":
            _set_cell_red(
                row.cells[2],
                "prepare_all_data.py, evaluate_all_and_generate_figures.py, evaluate_mas_benchmark.py, build_neo4j_kb_graph.py",
            )
        elif folder == "backend/app/agents/":
            _set_cell_red(row.cells[1], "Hệ Đa Tác tử Lai (12 Agents), Phòng Hội Chẩn AI, Export & Audit Layer 6")
            _set_cell_red(
                row.cells[2],
                "base.py, patient_data_agent.py, safety_agent.py, dl_agent.py, ml_agent.py, rule_based_agent.py, rl_agent.py, q_learning_agent.py, kb_rag_agent.py, coaching_agent.py, explanation_agent.py, monitoring_agent.py, report_exporter.py, gemini_agent.py, consultation_room.py, orchestrator.py",
            )

    tbl_cmd = find_table_by_text(doc, "prepare_all_data.py")
    cmd_text = (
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
    tbl_cmd.cell(0, 0).text = ""
    p_cmd = tbl_cmd.cell(0, 0).paragraphs[0]
    r_cmd = p_cmd.add_run(cmd_text)
    r_cmd.font.name = "Consolas"
    r_cmd.font.size = Pt(8.8)
    r_cmd.font.color.rgb = RED

    # Chèn S20, S21, Bảng Ablation Study & Hình 5.19, 5.20 trước Mục 5 (toàn bộ bôi đỏ)
    anchor_eval = find_paragraph_by_prefix(doc, "5. Đánh giá tổng hợp theo mục tiêu G1 – G6")

    _insert_red_heading_before(
        anchor_eval,
        "S20 – Luồng Hỗ trợ Quyết định Tuần tự Hybrid MAS & Kiểm toán Layer 6 (POST /api/v1/decision-support)",
        level=3,
    )
    _insert_red_paragraph_before(
        anchor_eval,
        "**Tình huống kiểm thử (`POST /api/v1/decision-support`):** Gửi bộ đặc trưng bệnh nhân `(age=56, gender=Male, height_cm=168, weight_kg=78, hypertension=1, heart_disease=0, smoking_history=former, hba1c_value=6.6%)` "
        "kèm câu hỏi giải thích kết quả và phòng ngừa biến chứng; đồng thời kiểm thử trường hợp dữ liệu sai hợp đồng `(age=15, bmi=-2)`.",
        style="List Bullet",
    )
    _insert_red_paragraph_before(
        anchor_eval,
        "**Kết quả thực tế:** Với dữ liệu sai hợp đồng, `PatientDataAgent` dừng luồng ngay lập tức và trả `VALIDATION_ERROR` (HTTP 422) kèm mã lỗi chi tiết và vẫn ghi nhật ký kiểm toán Layer 6. "
        "Với dữ liệu hợp lệ, Coordinator điều phối tuần tự `PatientDataAgent` (tự tính BMI = 27,64) → `DLPredictionAgent` + `MLRiskPredictionAgent` → `ClinicalRuleBasedAgent` (đối chiếu luật & cờ kiểm duyệt R13/R14) "
        "→ `KnowledgeGraphRAGAgent` → `QLearningCareAgent` (mô phỏng) → `ExplanationAgent` (xuất `decision_support_report` có tuyên bố giới hạn rõ ràng) → `MonitoringAuditAgent` (lưu `audit_logs` và cập nhật thống kê `GET /api/v1/audit/metrics`).",
        style="List Bullet",
    )

    _insert_red_heading_before(
        anchor_eval,
        "S21 – Hội thoại Đa lượt (Session Memory), Local XAI / What-If & Xuất Báo cáo PDF-Ready",
        level=3,
    )
    _insert_red_paragraph_before(
        anchor_eval,
        "**Tình huống kiểm thử:** (1) Lượt 1 nhập `Đường huyết lúc đói của tôi là 7.2, có sao không?` → hệ thống yêu cầu làm rõ đơn vị; Lượt 2 chỉ trả lời `mmol/L` với cùng `session_id`; "
        "(2) Gọi `POST /api/v1/decision-support/what-if` cho hồ sơ `P-01`; (3) Gọi `POST /api/v1/decision-support/export` định dạng `html`.",
        style="List Bullet",
    )
    _insert_red_paragraph_before(
        anchor_eval,
        f"**Kết quả thực tế:** Bộ nhớ phiên tự động ghép lượt 2 thành `7,2 mmol/L lúc đói` (`129,6 mg/dL` — Ngưỡng Đái tháo đường) mà không yêu cầu nhập lại; "
        f"Local XAI xác định 3 yếu tố đóng góp lớn nhất cho riêng `P-01` là tăng huyết áp (`+0,1525`), tuổi (`+0,1487`) và BMI (`+0,0716`), mô phỏng đưa BMI về `22,5` giúp giảm **{abs(dl_sc_bmi['relative_change_pct'])}%** điểm rủi ro DL; "
        f"tệp HTML xuất ra sẵn sàng in/lưu PDF với đầy đủ trích dẫn và tuyên bố miễn trừ.",
        style="List Bullet",
    )

    _insert_red_heading_before(
        anchor_eval,
        "Đánh giá Định lượng & Ablation Study Toàn hệ Đa Tác tử (Phase 8 Benchmark)",
        level=3,
    )
    _insert_red_paragraph_before(
        anchor_eval,
        "**Bảng 5.2b: Kết quả Ablation Study so sánh 4 cấu hình hệ thống (`scripts/evaluate_mas_benchmark.py`, `data/eval/mas_benchmark_results.json`)**",
    )
    ab_rows = [
        [
            cfg_name,
            f"{m['invalid_input_catch_pct']:.1f}%",
            f"{m['conflict_review_flag_pct']:.1f}%",
            f"{m['safety_guard_pct']:.1f}%",
            f"{m['evidence_graph_coverage_pct']:.1f}%",
            f"{m['audit_and_report_pct']:.1f}%",
        ]
        for cfg_name, m in ablation.items()
    ]
    _insert_red_table_before(
        doc,
        anchor_eval,
        ["Cấu hình hệ thống", "Bắt lỗi đầu vào", "Cờ xung đột R13/R14", "An toàn 115/Thuốc", "Bằng chứng RAG+Graph", "Báo cáo & Audit L6"],
        ab_rows,
    )
    _insert_red_image_before(
        anchor_eval,
        FIG_DIR / "fig_5_19_mas_ablation.png",
        "Hình 5.19: Đánh giá Ablation Study 4 cấu hình Hệ Đa Tác tử Lai (12 Agents) và So sánh hiệu năng DL vs ML trên tập Test",
        width_in=6.2,
    )
    _insert_red_image_before(
        anchor_eval,
        FIG_DIR / "fig_5_20_agent_latency_whatif.png",
        "Hình 5.20: Đo lường độ trễ trung bình/p95 từng tác tử (Layer 6 Audit) và Mô phỏng giảm nguy cơ Counterfactual What-If trên hồ sơ P-01",
        width_in=6.2,
    )
    _insert_red_image_before(
        anchor_eval,
        fig_5_21,
        "Hình 5.21: Minh họa Kịch bản S20 & S21 — Hội thoại Đa lượt, Local XAI/What-If và Xuất Báo cáo Decision-Support",
        width_in=6.2,
    )

    # Cập nhật Bảng 5.3 (G2, G4, G5, G6) và bôi đỏ đúng các ô được sửa
    tbl_g = find_table_by_text(doc, "Mã mục tiêu")
    for row in tbl_g.rows[1:]:
        code = row.cells[0].text.strip()
        if code == "G2":
            _set_cell_red(
                row.cells[2],
                f"ML GBDT: Recall = 0.9121, ROC-AUC = 0.7961, Brier = 0.0835 | DL MLP (128-64-32): Recall = {dl_tm['recall_sensitivity']}, ROC-AUC = {dl_tm['roc_auc']}, Specificity = {dl_tm['specificity']}, Brier = {dl_tm['brier']}",
            )
        elif code == "G4":
            _set_cell_red(
                row.cells[2],
                "100% ca kiểm thử khớp đúng route, sinh đầy đủ nhật ký trace, hợp đồng thông điệp chuẩn Mục 6.2 và lưu kiểm toán bền vững Layer 6 (SQLite audit_logs)",
            )
        elif code == "G5":
            _set_cell_red(
                row.cells[2],
                "6/6 ca mơ hồ đơn vị kích hoạt UNIT_AMBIGUOUS hỏi lại; Session Memory tự động ghép đơn vị lượt kế tiếp (mmol/L ↔ mg/dL)",
            )
        elif code == "G6":
            _set_cell_red(
                row.cells[2],
                "Toàn bộ 21 kịch bản S01–S21 và 30/30 nhóm kiểm thử tự động chạy thành công 100% ở chế độ cục bộ (offline)",
            )

    # =========================================================================
    # 4. PHỤ LỤC D — BỔ SUNG 10 NHÓM KIỂM THỬ MỚI (20 -> 30/30 PASSED, BÔI ĐỎ)
    # =========================================================================
    tbl_tests = find_table_by_text(doc, "Nhóm kiểm thử")
    for row in tbl_tests.rows[1:]:
        if row.cells[0].text.strip() == "test_multi_agent_registry_and_health":
            _set_cell_red(
                row.cells[1],
                "Xác minh đăng ký đầy đủ 12 tác tử chuyên biệt (Data, DL, Rule, RL, Q-Learning, Gemini, Explanation, KB+RAG, ML, Safety, Coach, Audit)",
            )

    existing_tests = {r.cells[0].text.strip() for r in tbl_tests.rows[1:]}
    all_new_tests = [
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
    for row_data in all_new_tests:
        if row_data[0] not in existing_tests:
            _append_red_row(tbl_tests, row_data)

    # =========================================================================
    # 5. PHỤ LỤC E — BỔ SUNG HỒ SƠ MÔ HÌNH DEEP LEARNING (BÔI ĐỎ TOÀN BỘ)
    # =========================================================================
    p_dl_heading = doc.add_paragraph("", style="Heading 3")
    r_h = p_dl_heading.add_run("Hồ sơ Mô hình Deep Learning (`backend/app/ml/artifacts/dl_model.json` — Mục 7.1)")
    r_h.font.color.rgb = RED

    arch = dl_meta["model_architecture"]
    prep = dl_meta["preprocessing_method"]
    _append_red_table_end(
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

    saved_path = TARGET_DOCX
    candidates = [TARGET_DOCX, FALLBACK_DOCX, ROOT / "project01_v23_boido.docx", ROOT / "project01_v23_boido_full.docx"]
    for idx, cand in enumerate(candidates):
        try:
            doc.save(str(cand))
            saved_path = cand
            if idx > 0:
                print(f"LƯU Ý: File gốc đang mở trong Word nên đã lưu bản bôi đỏ vào: {cand}")
            break
        except PermissionError:
            if idx + 1 == len(candidates):
                raise
    print(f"ĐÃ TẠO BẢN BÁO CÁO HOÀN CHỈNH BÔI ĐỎ THÀNH CÔNG: {saved_path}")
    print(f"Tổng số đoạn văn: {len(doc.paragraphs)} | Tổng số bảng: {len(doc.tables)}")
    return saved_path


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    build_final_redmarked_docx()
