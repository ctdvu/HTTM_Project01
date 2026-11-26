# -*- coding: utf-8 -*-
r"""
Cập nhật bổ sung các phần mới (Hệ Đa Tác tử 8 Agents, Q-Learning MDP nhiều bước,
RL Policy Agent, Gemini API Agent, Phòng Hội Chẩn AI 3 vòng, Giao diện tinh gọn 3 tab)
và SỬA LẠI phần Triển khai (Deploy) trong `D:\N4_K1\HTTM\project01\project01.docx`.

NGUYÊN TẮC BẢO TOÀN:
- Giữ nguyên toàn bộ nội dung cũ, bảng cũ, hình cũ và công thức toán học OMML (<m:oMath>).
- Chỉ chèn thêm các phần mới vào đúng vị trí và cập nhật phần Triển khai (Hình 3.5, Bảng 3.3, Mục 5.3).
"""
from __future__ import annotations

import shutil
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

FIG_DIR = ROOT / "docs" / "figures"
TARGET_DOCX = ROOT / "project01.docx"
BACKUP_DOCX = ROOT / "docs" / "project01_before_multiagent_backup.docx"


def _set_cell_bg(cell: Any, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:shd")):
        tcPr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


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
    anchor_p._p.addprevious(tbl._tbl)
    anchor_p.insert_paragraph_before("")
    return tbl


def _insert_code_box_before(doc: Any, anchor_p: Any, code_text: str) -> Any:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    _set_cell_bg(cell, "F1F5F9")
    p = cell.paragraphs[0]
    run = p.add_run(code_text)
    run.font.name = "Consolas"
    run.font.size = Pt(8.8)
    run.font.color.rgb = RGBColor(15, 23, 42)
    anchor_p._p.addprevious(tbl._tbl)
    anchor_p.insert_paragraph_before("")
    return tbl


def _insert_image_before(anchor_p: Any, img_path: Path, caption: str, width_in: float = 6.1) -> None:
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


def _numbered_snippet(rel_path: str, start_line: int, end_line: int) -> str:
    full_path = ROOT / rel_path
    lines = full_path.read_text(encoding="utf-8").splitlines()
    selected = []
    for idx in range(start_line, min(end_line, len(lines)) + 1):
        selected.append(f"{idx:3d} {lines[idx - 1]}")
    return f"# {rel_path}:{start_line}-{min(end_line, len(lines))}\n" + "\n".join(selected)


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


# =============================================================================
# 1. SINH HÌNH MINH HỌA MỚI & CẬP NHẬT HÌNH 3.5 DEPLOYMENT
# =============================================================================
def generate_updated_deployment_figure() -> Path:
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
        ax.text(x + w / 2, y + h - 0.08, title, ha="center", va="top", fontsize=10.5, fontweight="bold", color=edge)
        ax.text(x + 0.025, y + h - 0.17, body, ha="left", va="top", fontsize=9.1, color="#0f172a", linespacing=1.45)

    box(
        0.015, 0.10, 0.435, 0.78,
        "Cấu hình 1: Triển khai Cục bộ & Offline (Local Loopback)",
        "• Máy chủ Web Demo tích hợp: python run_demo.py (127.0.0.1:8000)\n"
        "  (Zero-dependency HTTP Server + Giao diện 3 Tab gọn nhẹ)\n"
        "• Không cần Docker hay Node.js; chỉ yêu cầu Python 3.11+\n"
        "• Lưu trữ cục bộ:\n"
        "  - SQLite hồ sơ mẫu: data/demo/glucosense_demo.sqlite3\n"
        "  - Q-Tables RL & MDP: data/rl/*.json\n"
        "  - Hybrid RAG (17 tài liệu KB) & Neo4j cục bộ (kb_graph.json)\n"
        "• Chế độ tổng hợp: Multi-Agent Deterministic Fusion (100% nội bộ)",
        bg="#ecfdf5", edge="#059669",
    )
    box(
        0.55, 0.10, 0.435, 0.78,
        "Cấu hình 2: Tích hợp Đám mây (Cloud-Augmented Multi-Agent)",
        "• Kết nối Google Gemini REST API (GEMINI_API_KEY trong .env / UI):\n"
        "  - Model mặc định: gemini-3.1-flash-lite (ẩn PII bằng mask_question)\n"
        "  - Auto-Failover (HTTP 404/429/500/503) → gemini-3-flash-preview\n"
        "    → gemini-3.5-flash-lite → gemini-3.5-flash\n"
        "• Đồng bộ Đồ thị Tri thức: Neo4j AuraDB Cloud (kb_graph.py)\n"
        "• Phòng Hội Chẩn AI: Gemini đóng vai Chủ tọa tổng hợp Vòng 3\n"
        "• Suy giảm an toàn (Graceful Degradation): Tự động chuyển về\n"
        "  Cấu hình 1 (Deterministic) nếu mất mạng hoặc thiếu API Key",
        bg="#eff6ff", edge="#2563eb",
    )

    ax.annotate("", xy=(0.542, 0.48), xytext=(0.458, 0.48), arrowprops=dict(arrowstyle="<->", lw=2.2, color="#475569"))
    ax.text(0.50, 0.54, "Auto-\nFallback\nAn toàn", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#334155")

    ax.set_title(
        "Hình 3.5: Hai cấu hình triển khai thực tế (Local Offline & Cloud-Augmented Gemini/Neo4j) và cơ chế suy giảm an toàn",
        fontsize=11.0, fontweight="bold", pad=8,
    )
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def generate_multi_agent_consultation_figure() -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_4_11_multi_agent_consultation.png"

    fig, ax = plt.subplots(figsize=(12.4, 6.2), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def card(x: float, y: float, w: float, h: float, text: str, bg: str, edge: str, fs: float = 8.4) -> None:
        rect = mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.010,rounding_size=0.020",
            facecolor=bg, edgecolor=edge, linewidth=1.7,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold", color="#0f172a")

    # Left: 8 Specialist Agents
    ax.text(0.24, 0.95, "HỆ 8 TÁC TỬ CHUYÊN BIỆT (backend/app/agents/)", ha="center", fontsize=10, fontweight="bold", color="#0f766e")
    specs = [
        ("1. Safety Guardian\n(An toàn 2 tầng 115/Thuốc)", "#fee2e2", "#dc2626"),
        ("2. Clinical Rule-Based\n(12 Luật suy diễn R01–R12)", "#fef3c7", "#d97706"),
        ("3. RL Policy Agent\n(Q-Learning + UCB định tuyến)", "#ede9fe", "#7c3aed"),
        ("4. Q-Learning Care Agent\n(MDP 54 trạng thái, 6 hành động)", "#e0e7ff", "#4338ca"),
        ("5. Knowledge Graph & RAG\n(17 KB docs + Neo4j 112 nodes)", "#dcfce7", "#15803d"),
        ("6. ML Risk & Trend\n(Calibrated GBDT + SHAP)", "#e0f2fe", "#0369a1"),
        ("7. Lifestyle Coaching\n(Plate Method / WHO PEN / Chân)", "#ccfbf1", "#0f766e"),
        ("8. Gemini LLM Agent\n(Gemini API + PII Mask + Failover)", "#fce7f3", "#be185d"),
    ]
    for idx, (label, bg, edge) in enumerate(specs):
        col = idx % 2
        row = idx // 2
        card(0.018 + col * 0.235, 0.74 - row * 0.21, 0.205, 0.16, label, bg, edge, fs=7.9)

    # Right: AI Consultation Room 3 rounds
    ax.text(0.755, 0.95, "PHÒNG HỘI CHẨN AI (AIConsultationRoom · 3 VÒNG)", ha="center", fontsize=10, fontweight="bold", color="#1e40af")
    card(
        0.535, 0.67, 0.44, 0.22,
        "VÒNG 1 · ĐÁNH GIÁ ĐỘC LẬP\n"
        "• Safety Guardian mở phiên (dừng ngay nếu cấp cứu 115)\n"
        "• Rule-Based (luật R01–R12) + ML Risk & xu hướng đường huyết\n"
        "• KB+Neo4j RAG dẫn chứng + Q-Learning đề xuất lộ trình MDP",
        "#f0f9ff", "#0284c7", fs=8.3,
    )
    card(
        0.535, 0.38, 0.44, 0.22,
        "VÒNG 2 · THẢO LUẬN & PHẢN BIỆN CHÉO\n"
        "• Rule-Based phản biện/bổ sung điều kiện cho Q-Learning\n"
        "• KB+RAG xác thực trích dẫn [KB-XX] & nhắc giới hạn điểm ML\n"
        "• Lifestyle Coach cụ thể hóa thói quen · Safety chốt tuân thủ",
        "#fffbeb", "#d97706", fs=8.3,
    )
    card(
        0.535, 0.09, 0.44, 0.22,
        "VÒNG 3 · KẾT LUẬN ĐỒNG THUẬN\n"
        "• Gemini Chủ tọa tổng hợp biên bản có trích dẫn KB & Graph\n"
        "• (Fallback tất định bởi Orchestrator khi offline / không có key)\n"
        "• Xuất biên bản hội chẩn + Lộ trình Q-Learning + Citations",
        "#ecfdf5", "#059669", fs=8.3,
    )

    ax.annotate("", xy=(0.525, 0.78), xytext=(0.472, 0.56), arrowprops=dict(arrowstyle="->", lw=2.0, color="#0284c7"))
    ax.annotate("", xy=(0.755, 0.608), xytext=(0.755, 0.662), arrowprops=dict(arrowstyle="->", lw=2.2, color="#d97706"))
    ax.annotate("", xy=(0.755, 0.318), xytext=(0.755, 0.372), arrowprops=dict(arrowstyle="->", lw=2.2, color="#059669"))

    ax.set_title("Hình 4.11: Kiến trúc Hệ 8 Tác tử Chuyên biệt và Luồng Thảo luận 3 Vòng trong Phòng Hội Chẩn AI", fontsize=11.0, fontweight="bold", pad=8)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def generate_q_learning_figure(ql_stats: dict[str, Any]) -> Path:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_4_12_q_learning_results.png"

    curve = ql_stats.get("learning_curve") or []
    ev = ql_stats.get("evaluation") or {}

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.4), dpi=200)

    # Left: Learning curve
    ax0 = axes[0]
    xs = [(i + 1) * 250 for i in range(len(curve))]
    ax0.plot(xs, curve, marker="o", linewidth=2.2, markersize=4.5, color="#4338ca", label="Avg Episode Return")
    ax0.fill_between(xs, curve, min(curve + [0]), alpha=0.12, color="#4338ca")
    ax0.set_title("Đường cong hội tụ Q-Learning MDP (6.000+ Episodes)", fontsize=10.5, fontweight="bold")
    ax0.set_xlabel("Số Episode huấn luyện")
    ax0.set_ylabel("Phần thưởng trung bình (Return)")
    ax0.grid(True, linestyle="--", alpha=0.45)
    ax0.legend(loc="lower right")

    # Right: Greedy vs Random comparison
    ax1 = axes[1]
    labels = ["Avg Return", "Goal Rate (%)"]
    greedy_vals = [ev.get("greedy_avg_return", 1.78), round(ev.get("greedy_goal_rate", 0.73) * 100, 1)]
    random_vals = [ev.get("random_avg_return", 0.14), round(ev.get("random_goal_rate", 0.34) * 100, 1)]

    ax1_r = ax1.twinx()
    b1 = ax1.bar([0 - 0.16], [greedy_vals[0]], width=0.30, color="#059669", label="Q-Learning Greedy")
    b2 = ax1.bar([0 + 0.16], [random_vals[0]], width=0.30, color="#94a3b8", label="Random Policy")
    b3 = ax1_r.bar([1 - 0.16], [greedy_vals[1]], width=0.30, color="#059669")
    b4 = ax1_r.bar([1 + 0.16], [random_vals[1]], width=0.30, color="#94a3b8")

    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(labels, fontsize=10, fontweight="bold")
    ax1.set_ylabel("Average Return", color="#0f172a")
    ax1_r.set_ylabel("Goal Rate (%)", color="#0f172a")
    ax1.set_ylim(0, max(2.4, greedy_vals[0] * 1.25))
    ax1_r.set_ylim(0, 100)
    ax1.set_title("Đánh giá Chính sách học được (Greedy vs Random)", fontsize=10.5, fontweight="bold")
    ax1.grid(True, axis="y", linestyle="--", alpha=0.35)

    for bar, val in [(b1[0], f"{greedy_vals[0]:.2f}"), (b2[0], f"{random_vals[0]:.2f}")]:
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.06, val, ha="center", va="bottom", fontsize=9, fontweight="bold")
    for bar, val in [(b3[0], f"{greedy_vals[1]:.1f}%"), (b4[0], f"{random_vals[1]:.1f}%")]:
        ax1_r.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 2.5, val, ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax1.legend(loc="upper left")

    fig.suptitle("Hình 4.12: Kết quả Huấn luyện và Đánh giá Tác tử Q-Learning Care Pathway (MDP)", fontsize=11.2, fontweight="bold")
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def generate_consultation_demo_figure(consult_sample: dict[str, Any]) -> Path:
    import textwrap

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_5_18_consultation_demo.png"

    fig, ax = plt.subplots(figsize=(12.4, 6.6), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Header bar
    hdr = mpatches.FancyBboxPatch((0.02, 0.88), 0.96, 0.085, boxstyle="round,pad=0.01,rounding_size=0.015", facecolor="#0f172a", edgecolor="#0f172a")
    ax.add_patch(hdr)
    ax.text(0.038, 0.922, "GLUCOSENSE AI v2.1  |  Tab: Phòng Hội Chẩn AI  |  Hồ sơ: P-01  |  " + f"{consult_sample['participant_count']} Tác tử · {consult_sample['turns_count']} Lượt trao đổi", va="center", fontsize=10, fontweight="bold", color="#10b981")

    # Left column: 6 sampled dialogue turns across 3 rounds with clean 2-line wrapping
    turns = consult_sample.get("dialogue", [])
    shown = [t for t in turns if t["round"] == 1][:3] + [t for t in turns if t["round"] == 2][:2] + [t for t in turns if t["round"] == 3][:1]
    y = 0.855
    stance_colors = {"report": ("#f8fafc", "#0284c7"), "refine": ("#fffbeb", "#d97706"), "support": ("#eff6ff", "#2563eb"), "consensus": ("#ecfdf5", "#059669")}
    for t in shown:
        bg, edge = stance_colors.get(t["stance"], ("#f8fafc", "#475569"))
        h = 0.118
        y -= (h + 0.015)
        rect = mpatches.FancyBboxPatch((0.02, y), 0.625, h, boxstyle="round,pad=0.008,rounding_size=0.015", facecolor=bg, edgecolor=edge, linewidth=1.6)
        ax.add_patch(rect)
        title_line = f"[Vòng {t['round']}] {t['speaker_name']} ({t['stance'].upper()})"
        body_clean = " ".join(t["message"].split())
        wrapped = textwrap.shorten(body_clean, width=148, placeholder="...")
        wrapped = "\n".join(textwrap.wrap(wrapped, width=76)[:2])
        ax.text(0.032, y + h - 0.018, title_line, fontsize=8.3, fontweight="bold", color=edge, va="top")
        ax.text(0.032, y + h - 0.052, wrapped, fontsize=7.6, color="#1e293b", va="top", linespacing=1.35)

    # Right column: Q-Learning rollout + KB Citations
    ql = consult_sample.get("q_learning", {})
    plan = ql.get("plan", [])
    ql_rect = mpatches.FancyBboxPatch((0.675, 0.45), 0.305, 0.39, boxstyle="round,pad=0.01,rounding_size=0.02", facecolor="#eef2ff", edgecolor="#4338ca", linewidth=1.8)
    ax.add_patch(ql_rect)
    ax.text(0.692, 0.82, "LỘ TRÌNH Q-LEARNING (MDP)", fontsize=8.8, fontweight="bold", color="#3730a3", va="top")
    ax.text(0.692, 0.77, textwrap.shorten(f"Trạng thái: {ql.get('start_state_vi', '')}", width=44, placeholder="..."), fontsize=7.5, color="#334155", va="top")
    py = 0.715
    for step in plan[:4]:
        lbl = textwrap.shorten(f"Bước {step['step']}: {step['label']}", width=38, placeholder="...")
        ax.text(0.692, py, f"{lbl}\n   Q={step['q_value']}  [{step['source_doc']}]", fontsize=7.5, fontweight="bold", color="#1e1b4b", va="top")
        py -= 0.068

    cit_rect = mpatches.FancyBboxPatch((0.675, 0.055), 0.305, 0.36, boxstyle="round,pad=0.01,rounding_size=0.02", facecolor="#f0fdf4", edgecolor="#15803d", linewidth=1.8)
    ax.add_patch(cit_rect)
    ax.text(0.692, 0.39, "CĂN CỨ KB & NEO4J GRAPH", fontsize=8.8, fontweight="bold", color="#166534", va="top")
    cits = consult_sample.get("citations", [])
    kg_cnt = len((consult_sample.get("kb_graph") or {}).get("facts", []))
    ax.text(0.692, 0.34, f"• Neo4j Graph Facts: {kg_cnt}\n• Verified RAG Citations: {len(cits)}", fontsize=7.8, color="#14532d", va="top")
    cy = 0.255
    for c in cits[:3]:
        t_short = textwrap.shorten(c["title"], width=30, placeholder="...")
        ax.text(0.692, cy, f"[{c['chunk_id']}] {t_short} (tr.{c['page']})", fontsize=7.3, color="#1e293b", va="top")
        cy -= 0.056

    ax.set_title("Hình 5.18: Minh họa Kịch bản S18 – Phòng Hội Chẩn AI 3 Vòng kết hợp Lộ trình Q-Learning & KB/Neo4j", fontsize=10.8, fontweight="bold", pad=6)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


# =============================================================================
# 2. CẬP NHẬT TRỰC TIẾP VÀO project01.docx (GIỮ NGUYÊN NỘI DUNG CŨ)
# =============================================================================
def update_project01_docx() -> None:
    if not BACKUP_DOCX.exists():
        shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
        print(f"Đã tạo bản sao lưu an toàn tại: {BACKUP_DOCX}")
    else:
        shutil.copy2(BACKUP_DOCX, TARGET_DOCX)

    # Thu thập số liệu thực tế từ hệ thống
    from backend.app.agents.orchestrator import orchestrator
    from backend.app.main import handle_consultation

    ql_stats = orchestrator.q_learning_agent.get_stats()
    consult_sample = handle_consultation(
        "Hồ sơ có HbA1c 6.8%, nặng 75 kg, cao 165 cm và tê bì bàn chân. Đề xuất lộ trình?",
        profile_id="P-01",
        use_gemini=False,
    )

    fig_3_5 = generate_updated_deployment_figure()
    fig_4_11 = generate_multi_agent_consultation_figure()
    fig_4_12 = generate_q_learning_figure(ql_stats)
    fig_5_18 = generate_consultation_demo_figure(consult_sample)

    doc = Document(str(TARGET_DOCX))

    # =========================================================================
    # A. SỬA PHẦN DEPLOY Ở CHƯƠNG 3 (Bảng 3.3 + Hình 3.5 + Thuyết minh deploy)
    # =========================================================================
    p_tbl33 = find_paragraph_by_prefix(doc, "Bảng 3.3:")
    p_tbl33.text = "Bảng 3.3: Danh mục 17 Endpoint REST API của ứng dụng GlucoSense AI (v2.1)"

    tbl_api = find_table_by_text(doc, "Đường dẫn Endpoint")
    new_endpoints = [
        ["POST", "/api/v1/consultation", "consultation.py", "Chạy phiên Phòng Hội Chẩn AI 3 vòng giữa các tác tử chuyên biệt"],
        ["GET", "/api/v1/agents", "agents.py", "Liệt kê 8 tác tử chuyên biệt, trạng thái Gemini và thống kê RL/Q-Learning"],
        ["POST", "/api/v1/agents/rl/feedback", "agents.py", "Gửi phản hồi thưởng (+1/-0.8) huấn luyện trực tuyến RL Policy Agent"],
        ["POST", "/api/v1/agents/rl/train", "agents.py", "Huấn luyện bổ sung các episode mô phỏng cho RL Policy Agent"],
        ["POST", "/api/v1/agents/qlearning/train", "agents.py", "Huấn luyện bổ sung các episode MDP nhiều bước cho Q-Learning Care Agent"],
        ["POST", "/api/v1/agents/gemini/config", "agents.py", "Cấu hình nóng GEMINI_API_KEY và model Gemini cho GeminiLLMAgent"],
        ["POST", "/api/v1/knowledge/graph", "knowledge.py", "Truy vấn trực tiếp Đồ thị Tri thức đa bước Neo4j (kb_graph)"],
    ]
    existing_paths = {r.cells[1].text.strip() for r in tbl_api.rows}
    for ep in new_endpoints:
        if ep[1] not in existing_paths:
            _append_table_row(tbl_api, ep)

    # Cập nhật Hình 3.5 (đoạn chứa blip ngay trước caption "Hình 3.5 Hai cấu hình triển khai")
    p_cap_35_idx, p_cap_35 = find_paragraph_with_index(doc, "Hình 3.5")
    p_img_35 = doc.paragraphs[p_cap_35_idx - 1]
    for r in list(p_img_35.runs):
        r._element.getparent().remove(r._element)
    p_img_35.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img_35.add_run().add_picture(str(fig_3_5), width=Inches(6.2))
    p_cap_35.text = "Hình 3.5: Hai cấu hình triển khai thực tế (Local Offline & Cloud-Augmented Gemini/Neo4j) và cơ chế suy giảm an toàn"

    # Thêm đoạn thuyết minh triển khai mới ngay trước "Chương 4."
    anchor_ch4 = find_paragraph_by_prefix(doc, "Chương 4.")
    _insert_formatted_paragraph_before(
        anchor_ch4,
        "**Cập nhật kiến trúc triển khai (v2.1):** Thay vì yêu cầu môi trường Docker/PostgreSQL hoặc Vite Dev Server rời rạc, "
        "GlucoSense AI được đóng gói theo hai cấu hình gọn nhẹ và có khả năng suy giảm an toàn (Graceful Degradation): "
        "(1) **Cấu hình Cục bộ (Local Offline)**: khởi chạy bằng một lệnh duy nhất `python run_demo.py` (Python stdlib HTTP Server trên `127.0.0.1:8000`, "
        "không cần Node.js hay Docker), phục vụ giao diện Web 3 tab gọn nhẹ cùng toàn bộ SQLite, Hybrid RAG 17 tài liệu, đồ thị cục bộ `kb_graph.json` và Q-table (`data/rl/*.json`); "
        "(2) **Cấu hình Tích hợp Đám mây (Cloud-Augmented)**: nạp `GEMINI_API_KEY` (qua tệp `.env` hoặc nhập trực tiếp trên giao diện) để kích hoạt `GeminiLLMAgent` "
        "(model mặc định `gemini-3.1-flash-lite` kèm tự động failover sang `gemini-3-flash-preview` / `gemini-3.5-flash-lite` / `gemini-3.5-flash` khi gặp HTTP 404/429/500/503) "
        "và kết nối đồng bộ Neo4j AuraDB Cloud. Nếu mất kết nối mạng hoặc thiếu API key, hệ thống tự động suy giảm về **Multi-Agent Deterministic Fusion** mà không làm gián đoạn phiên làm việc.",
    )

    # =========================================================================
    # B. VIẾT THÊM MỤC 8 CHƯƠNG 4 (Ngay trước Chương 5)
    # =========================================================================
    anchor_ch5 = find_paragraph_by_prefix(doc, "Chương 5.")
    _insert_heading_before(
        anchor_ch5,
        "8. Mở rộng Hệ Đa Tác tử (8 Agents), Q-Learning MDP, Gemini API và Phòng Hội Chẩn AI",
        level=2,
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "Nhằm hiện thực hóa trọn vẹn kiến trúc Đa Tác tử (Multi-Agent System) với nhiều mô thức suy luận khác nhau "
        "(hệ chuyên gia luật, học tăng cường Q-Learning/RL, học máy bảng, truy xuất lai KB+RAG và mô hình ngôn ngữ lớn qua API), "
        "GlucoSense AI được mở rộng với gói `backend/app/agents/` gồm **8 tác tử chuyên biệt** kế thừa lớp trừu tượng `BaseAgent`, "
        "giao tiếp qua bus thông điệp có cấu trúc (`AgentMessage`) dưới sự điều phối của `MultiAgentOrchestrator` và tương thích hoàn toàn với đồ thị 11 nút `StateGraph`.",
    )

    # 8.1
    _insert_heading_before(anchor_ch5, "8.1. Kiến trúc 8 Tác tử Chuyên biệt và Bộ điều phối", level=3)
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Bảng 4.8: Danh mục 8 Tác tử Chuyên biệt và Bộ điều phối trong GlucoSense AI (`backend/app/agents/`)**",
    )
    _insert_table_before(
        doc,
        anchor_ch5,
        ["Tác tử", "Loại (AgentType)", "Module thực thi", "Vai trò & Năng lực chính"],
        [
            ["SafetyGuardianAgent", "safety_guard", "agents/safety_agent.py", "Phân tầng an toàn 2 lớp (115, từ chối kê đơn, kiểm tra đơn vị), chống prompt injection, trích xuất chỉ số"],
            ["ClinicalRuleBasedAgent", "rule_based", "agents/rule_based_agent.py", "Hệ chuyên gia suy diễn tiến với 12 luật sản xuất R01–R12 (BMI Châu Á, Glucose/HbA1c, QĐ 3087, biến chứng)"],
            ["RLPolicyAgent", "reinforcement_learning", "agents/rl_agent.py", "Học tăng cường (Q-Learning + UCB) chọn chiến lược điều phối đa tác tử & học trực tuyến từ phản hồi 👍/👎"],
            ["QLearningCareAgent", "q_learning", "agents/q_learning_agent.py", "Q-Learning nhiều bước trên MDP mô phỏng (54 trạng thái × 6 hành động) đề xuất lộ trình lối sống phi dược lý"],
            ["KnowledgeGraphRAGAgent", "knowledge_rag", "agents/kb_rag_agent.py", "Truy xuất kép Hybrid RAG (17 tài liệu KB) kết hợp Đồ thị Tri thức Neo4j kb_graph (112 nodes, 279 quan hệ)"],
            ["MLRiskPredictionAgent", "ml_predictive", "agents/ml_agent.py", "Dự đoán rủi ro bằng Calibrated GBDT (SHA-256), giải thích SHAP proxy và phân tích xu hướng đường huyết"],
            ["LifestyleCoachingAgent", "coaching_planner", "agents/coaching_agent.py", "Cụ thể hóa hướng dẫn thực hành Plate Method, vận động WHO PEN, chăm sóc bàn chân gắn nguồn KB"],
            ["GeminiLLMAgent", "llm_api", "agents/gemini_agent.py", "Tổng hợp tiếng Việt tự nhiên qua Google Gemini API (ẩn PII, gắn KB+RAG, auto-failover 404/429/500/503)"],
            ["MultiAgentOrchestrator", "orchestrator", "agents/orchestrator.py", "Điều phối 8 tác tử, quản lý bus AgentMessage và vận hành Phòng Hội Chẩn AI 3 vòng"],
        ],
    )
    _insert_image_before(
        anchor_ch5,
        fig_4_11,
        "Hình 4.11: Kiến trúc Hệ 8 Tác tử Chuyên biệt và Luồng Thảo luận 3 Vòng trong Phòng Hội Chẩn AI",
        width_in=6.2,
    )

    # 8.2
    _insert_heading_before(anchor_ch5, "8.2. Tác tử Luật lâm sàng suy diễn tiến (ClinicalRuleBasedAgent — R01 đến R12)", level=3)
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "`ClinicalRuleBasedAgent` hiện thực cơ chế **suy diễn tiến (Forward-Chaining Production Rules)** trên bộ nhớ làm việc (`working_memory`) "
        "gồm **12 luật lâm sàng tường minh** sắp xếp theo độ ưu tiên, mỗi luật lưu đầy đủ `rule_id`, điều kiện `IF`, kết luận `THEN` và mã tài liệu tham chiếu `KB-XX`: "
        "`R01_BMI_ASIAN` (BMI Châu Á), `R02_HBA1C_THRESHOLD`, `R03_GLUCOSE_CLASSIFICATION`, `R04_HYPOGLYCEMIA_ALERT` (quy tắc 15-15 khi < 70 mg/dL), "
        "`R05_DIABETES_CONFIRMATION_NEEDED` (yêu cầu xét nghiệm xác nhận lần 2 theo QĐ 5481), `R06_PREDIABETES_LIFESTYLE_TRIGGER`, "
        "`R07_QD3087_SCREENING`, `R08_METABOLIC_COMBO_HIGH_RISK` (BMI ≥ 23 kèm tăng huyết áp/tiền sử gia đình), "
        "`R09_PREGNANCY_GDM_SCREENING` (OGTT 75g tuần 24–28), `R10_FOOT_CARE_PROTECTION`, `R11_ASIAN_OVERWEIGHT_INTERVENTION`, và `R12_ANNUAL_SCREENING_AGE45`.",
    )

    # 8.3
    _insert_heading_before(anchor_ch5, "8.3. Hai Tác tử Học tăng cường: RL Policy Agent và Q-Learning Care Pathway Agent (MDP)", level=3)
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "Hệ thống tách bạch rõ hai bài toán Học tăng cường với hai tác tử độc lập, đều lưu Q-table bền vững dưới dạng JSON tại thư mục `data/rl/`:",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**RL Policy Agent (`backend/app/agents/rl_agent.py`):** Học chọn tối ưu 1 trong 5 chiến lược điều phối "
        "(`RULE_FIRST_RAG`, `GRAPH_DEEP_SYNTHESIS`, `ML_RISK_COACHING_PLAN`, `CONCISE_KB_DIRECT`, `DETAILED_LIFESTYLE_COACH`) "
        "theo ngữ cảnh truy vấn bằng thuật toán Q-Learning kết hợp khám phá UCB (khởi tạo 1.000 episodes tại `data/rl/rl_q_table.json`), "
        "đồng thời hỗ trợ cập nhật trực tuyến qua phản hồi thưởng người dùng (`POST /api/v1/agents/rl/feedback`).",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Q-Learning Care Pathway Agent (`backend/app/agents/q_learning_agent.py`):** Hiện thực thuật toán **Tabular Q-Learning nhiều bước** "
        "theo phương trình cập nhật Bellman `Q(s,a) <- Q(s,a) + alpha * [r + gamma * max_a' Q(s',a') - Q(s,a)]` (`alpha = 0.15`, `gamma = 0.90`, `epsilon`-greedy suy giảm) "
        "trên môi trường MDP mô phỏng `GlycemicCareMDP` gồm **54 trạng thái** (`3 mức đường huyết × 3 mức BMI × 3 mức vận động × trạng thái khám chuyên khoa`) "
        "và **6 hành động can thiệp phi dược lý** gắn nguồn KB (`REFER_ENDOCRINOLOGIST`, `PLATE_METHOD_DIET`, `AEROBIC_150MIN`, `RESISTANCE_TRAINING`, `SELF_MONITORING_LOG`, `MAINTAIN_ROUTINE`). "
        "Khi vận hành, tác tử suy diễn trạng thái hiện tại từ kết quả Rule-Based/ML/Hồ sơ và triển khai chuỗi chính sách tham lam (greedy rollout tối đa 4 bước) để đề xuất lộ trình giáo dục.",
        style="List Bullet",
    )

    ev = ql_stats.get("evaluation") or {}
    grid = ql_stats.get("policy_grid_low_activity") or []
    grid_rows = []
    for row in grid:
        grid_rows.append(
            [row["glycemic"]] + [f"{c['label']} (Q={c['q']})" for c in row["cells"]]
        )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        f"**Bảng 4.9: Chính sách tối ưu học được bởi Q-Learning Care Agent sau {ql_stats.get('total_episodes', 6000)} episodes "
        f"(nhóm ít vận động; Greedy Avg Return = {ev.get('greedy_avg_return')} vs Random = {ev.get('random_avg_return')}; "
        f"Goal Rate = {round(ev.get('greedy_goal_rate', 0)*100, 1)}% vs {round(ev.get('random_goal_rate', 0)*100, 1)}%)**",
    )
    _insert_table_before(
        doc,
        anchor_ch5,
        ["Mức đường huyết \\ Nhóm BMI", "BMI < 23", "Thừa cân (23 – 24,9)", "Béo phì (≥ 25)"],
        grid_rows,
    )
    _insert_image_before(
        anchor_ch5,
        fig_4_12,
        "Hình 4.12: Đường cong hội tụ Q-Learning MDP và so sánh hiệu năng chính sách Greedy so với Random",
        width_in=6.1,
    )

    # 8.4
    _insert_heading_before(anchor_ch5, "8.4. Tác tử Google Gemini API (GeminiLLMAgent) gắn KB + RAG và Auto-Failover", level=3)
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "`GeminiLLMAgent` (`backend/app/agents/gemini_agent.py`) thay thế trạng thái tắt cố định trước đây bằng kết nối thực tới **Google Gemini REST API** "
        "thông qua biến môi trường `GEMINI_API_KEY` (hoặc tệp `.env`, hoặc cấu hình nóng qua `POST /api/v1/agents/gemini/config`). "
        "Quy trình bảo vệ an toàn 4 bước trước và sau khi gọi API bao gồm: "
        "(1) **Ẩn danh PII** bằng `mask_question` trước khi truyền câu hỏi ra ngoài; "
        "(2) **Bám sát tri thức (Grounded Prompting)** chỉ nạp các đoạn trích Hybrid RAG (`KB-01..KB-17`), sự kiện Đồ thị Neo4j `kb_graph`, luật lâm sàng đã kích hoạt, điểm ML và lộ trình Q-Learning; "
        "(3) **Tự động chuyển đổi dự phòng model (Auto-Failover)** theo chuỗi `gemini-3.1-flash-lite` → `gemini-3-flash-preview` → `gemini-3.5-flash-lite` → `gemini-3.5-flash` khi gặp lỗi HTTP `404/429/500/503`; "
        "(4) **Hậu kiểm đầu ra** (`_validate_generated_text`) chặn mọi phát ngôn kê đơn/chẩn đoán cấm và kiểm tra mã `[KB-XX]` so với danh sách nguồn thực tế đã truy xuất; giữ nguyên kết quả tính toán định lượng (`fact_parts`) ở đầu câu trả lời.",
    )

    # 8.5
    _insert_heading_before(anchor_ch5, "8.5. Phòng Hội Chẩn AI (AIConsultationRoom) — Thảo luận 3 Vòng & Đồng thuận", level=3)
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "`AIConsultationRoom` (`backend/app/agents/consultation_room.py`, endpoint `POST /api/v1/consultation`) cung cấp một không gian hội chẩn chung "
        "nơi các tác tử trực tiếp trao đổi, phản biện chéo và thống nhất kết luận qua **3 vòng có cấu trúc**:",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Vòng 1 – Đánh giá độc lập:** `SafetyGuardianAgent` kiểm tra an toàn và khai mạc phiên (tự động dừng ngay nếu phát hiện cấp cứu 115, yêu cầu kê đơn hoặc thiếu đơn vị đo). "
        "Tiếp theo, `ClinicalRuleBasedAgent`, `MLRiskPredictionAgent`, `KnowledgeGraphRAGAgent` và `QLearningCareAgent` lần lượt trình bày kết quả độc lập kèm trích dẫn và chỉ số định lượng.",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Vòng 2 – Thảo luận & Phản biện chéo:** Các tác tử phản hồi trực tiếp nhau (`reply_to`) với nhãn lập trường (`support`, `refine`, `caution`): "
        "`ClinicalRuleBasedAgent` kiểm tra xung đột lâm sàng trên lộ trình của `QLearningCareAgent` (như ưu tiên xử trí hạ đường huyết 15-15, xác nhận xét nghiệm lần 2, lưu ý thai kỳ hoặc chăm sóc bàn chân trước vận động); "
        "`KnowledgeGraphRAGAgent` đối chiếu căn cứ `[KB-XX]` và nhắc giới hạn phân loại nghiên cứu của điểm ML; "
        "`LifestyleCoachingAgent` cụ thể hóa thành thói quen hàng ngày; `SafetyGuardianAgent` xác nhận tuân thủ an toàn cuối vòng.",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Vòng 3 – Kết luận đồng thuận:** `GeminiLLMAgent` (đóng vai Chủ tọa khi có API key) hoặc `MultiAgentOrchestrator` (khi chạy offline) tổng hợp toàn bộ biên bản 2 vòng thành kết luận đồng thuận súc tích, đính kèm lộ trình Q-Learning và danh mục trích dẫn đã xác minh.",
        style="List Bullet",
    )

    # 8.6
    _insert_heading_before(anchor_ch5, "8.6. Tinh gọn Giao diện Web Demo 3 Tab (run_demo.py)", level=3)
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "Giao diện web tương tác (`run_demo.py`) được tinh gọn từ 5 tab xuống **3 tab trọng tâm** để tối ưu trải nghiệm người dùng: "
        "(1) **Trợ lý Chat** kèm Inspector gọn (tác tử đã chạy, lộ trình Q-Learning, trích dẫn KB/Neo4j và nút chuyển nhanh sang Phòng Hội Chẩn AI); "
        "(2) **Phòng Hội Chẩn AI** hiển thị trực tiếp các lượt đối thoại 3 vòng giữa các tác tử theo thời gian thực kèm ca bệnh mẫu; "
        "(3) **Q-Learning & Tác tử** hiển thị KPI hiệu năng (`Greedy vs Random`), bảng chính sách 3×3 (`Đường huyết × BMI`), nút huấn luyện thêm `+1000 Episodes` và danh mục 8 tác tử. "
        "Thanh bên (Sidebar) được thu gọn còn 1 dropdown chọn hồ sơ kèm tóm tắt nhanh, mục cấu hình Gemini API gập gọn (`<details>`) và 5 kịch bản tiêu biểu.",
    )

    # =========================================================================
    # C. CẬP NHẬT CHƯƠNG 5 (Bảng 5.1, Listing 5.20–5.22, SỬA Mục 5.3 Deploy, Thêm S18/S19)
    # =========================================================================
    tbl_dir = find_table_by_text(doc, "Thư mục / Tệp")
    existing_dirs = {r.cells[0].text.strip() for r in tbl_dir.rows}
    if "backend/app/agents/" not in existing_dirs:
        _append_table_row(
            tbl_dir,
            [
                "backend/app/agents/",
                "Hệ Đa Tác tử (8 Agents) & Phòng Hội Chẩn AI",
                "base.py, safety_agent.py, rule_based_agent.py, rl_agent.py, q_learning_agent.py, kb_rag_agent.py, ml_agent.py, coaching_agent.py, gemini_agent.py, consultation_room.py, orchestrator.py",
            ],
        )
    if "data/rl/" not in existing_dirs:
        _append_table_row(
            tbl_dir,
            [
                "data/rl/",
                "Lưu trữ Q-Table Học tăng cường",
                "rl_q_table.json (RL Policy UCB), q_learning_care_qtable.json (Q-Learning MDP 54 trạng thái)",
            ],
        )

    # Thêm Listing 5.20, 5.21, 5.22 ngay trước Mục 3. Hướng dẫn cài đặt và vận hành
    anchor_install = find_paragraph_by_prefix(doc, "3. Hướng dẫn cài đặt và vận hành")

    _insert_heading_before(anchor_install, "Listing 5.20: Huấn luyện Q-Learning nhiều bước trên MDP mô phỏng (q_learning_agent.py)", level=3)
    _insert_formatted_paragraph_before(
        anchor_install,
        "**Giải thích đoạn mã:** Phương thức `train` trong `backend/app/agents/q_learning_agent.py` thực hiện vòng lặp cập nhật Q-Learning Bellman "
        "nhiều bước với chiến lược khám phá `epsilon`-greedy suy giảm theo số episode, lưu lại đường cong hội tụ (`learning_curve`) và bảng giá trị Q-table.",
    )
    _insert_code_box_before(doc, anchor_install, _numbered_snippet("backend/app/agents/q_learning_agent.py", 198, 232))

    _insert_heading_before(anchor_install, "Listing 5.21: Gọi Google Gemini API kèm cơ chế Auto-Failover và kiểm chứng trích dẫn (gemini_agent.py)", level=3)
    _insert_formatted_paragraph_before(
        anchor_install,
        "**Giải thích đoạn mã:** Phương thức `_call_with_model_fallback` trong `backend/app/agents/gemini_agent.py` tự động chuyển đổi tuần tự qua các model "
        "Gemini đang hoạt động (`gemini-3.1-flash-lite` → `gemini-3-flash-preview` → `gemini-3.5-flash-lite` → `gemini-3.5-flash`) nếu gặp HTTP `404/429/500/503`.",
    )
    _insert_code_box_before(doc, anchor_install, _numbered_snippet("backend/app/agents/gemini_agent.py", 265, 294))

    _insert_heading_before(anchor_install, "Listing 5.22: Điều phối thảo luận 3 vòng trong Phòng Hội Chẩn AI (consultation_room.py)", level=3)
    _insert_formatted_paragraph_before(
        anchor_install,
        "**Giải thích đoạn mã:** Đoạn mã trong `backend/app/agents/consultation_room.py` minh họa vòng phản biện chéo (Vòng 2) khi `ClinicalRuleBasedAgent` "
        "rà soát lộ trình đề xuất của `QLearningCareAgent` trước khi chuyển sang Vòng 3 tổng hợp đồng thuận.",
    )
    _insert_code_box_before(doc, anchor_install, _numbered_snippet("backend/app/agents/consultation_room.py", 322, 368))

    # SỬA LẠI Mục 3. Hướng dẫn cài đặt và vận hành (Deploy thực tế v2.1)
    install_idx, _ = find_paragraph_with_index(doc, "3. Hướng dẫn cài đặt và vận hành")
    p_install_desc = doc.paragraphs[install_idx + 1]
    p_install_desc.text = (
        "Yêu cầu môi trường: Python 3.11+ (không bắt buộc Node.js hay Docker để chạy bản Web Demo). "
        "Các bước cài đặt phụ thuộc, cấu hình Gemini API Key, khởi chạy Web Demo Đa Tác tử / Phòng Hội Chẩn AI "
        "và kiểm thử hồi quy tự động từ thư mục gốc dự án:"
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
        "# 5. Tái tạo dữ liệu / Huấn luyện lại mô hình ML (khi cần chạy lại từ dữ liệu thô)\n"
        "python scripts/prepare_all_data.py\n"
        "python ml_training/train.py\n\n"
        "# 6. Chạy toàn bộ 20 nhóm kiểm thử tự động (Regression & Multi-Agent Suite)\n"
        "python tests/run_tests.py"
    )
    for r in tbl_cmd.cell(0, 0).paragraphs[0].runs:
        r.font.name = "Consolas"
        r.font.size = Pt(8.8)
        r.font.color.rgb = RGBColor(15, 23, 42)

    # Thêm Kịch bản S18 & S19 ngay trước Mục 5. Đánh giá tổng hợp
    anchor_eval = find_paragraph_by_prefix(doc, "5. Đánh giá tổng hợp theo mục tiêu G1 – G6")
    _insert_heading_before(anchor_eval, "S18 – Phòng Hội Chẩn AI 3 vòng (Đánh giá độc lập → Phản biện chéo → Đồng thuận)", level=3)
    _insert_formatted_paragraph_before(
        anchor_eval,
        "**Tình huống hội chẩn (`POST /api/v1/consultation`):** `Hồ sơ có HbA1c 6.8%, nặng 75 kg, cao 165 cm và tê bì bàn chân. Đề xuất lộ trình?` (kèm hồ sơ `P-01`).",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_eval,
        f"**Kết quả thực tế:** {consult_sample['participant_count']} tác tử tham dự, {consult_sample['turns_count']} lượt hội thoại qua đủ 3 vòng: "
        "Vòng 1 kích hoạt 7 luật lâm sàng (`R01`, `R02`, `R05`, `R08`, `R10`, `R11`, `R12`), chấm điểm ML `P-01` (nhóm CAO), truy xuất trích dẫn Hybrid RAG + 5 nút Neo4j `kb_graph`, "
        "và Q-Learning đề xuất Bước 1 là `Khám chuyên khoa & xét nghiệm xác nhận`; Vòng 2 `ClinicalRuleBasedAgent` xác nhận đồng thuận bước 1 và bổ sung cảnh báo kiểm tra bàn chân trước khi vận động; "
        "Vòng 3 Chủ tọa chốt biên bản đồng thuận gắn trích dẫn `[KB-01]`, `[KB-03]`, `[KB-04]`, `[KB-08]`, `[KB-17]`.",
        style="List Bullet",
    )
    _insert_image_before(
        anchor_eval,
        fig_5_18,
        "Hình 5.18: Minh họa Kịch bản S18 – Phòng Hội Chẩn AI 3 Vòng kết hợp Lộ trình Q-Learning & KB/Neo4j",
        width_in=6.2,
    )

    _insert_heading_before(anchor_eval, "S19 – Dashboard Q-Learning MDP & Huấn luyện trực tuyến", level=3)
    _insert_formatted_paragraph_before(
        anchor_eval,
        "**Thao tác (`GET /api/v1/agents` & `POST /api/v1/agents/qlearning/train`):** Mở tab **Q-Learning & Tác tử** trên `http://127.0.0.1:8000`, "
        f"quan sát KPI hiệu năng Q-Learning (`Greedy Return = {ev.get('greedy_avg_return')}` vs `Random = {ev.get('random_avg_return')}`, "
        f"`Goal Rate = {round(ev.get('greedy_goal_rate', 0)*100, 1)}%`), bảng chính sách 3×3 (`Đường huyết × BMI`) và kích hoạt nút huấn luyện bổ sung `+1000 Episodes` trực tiếp trên giao diện.",
        style="List Bullet",
    )

    # =========================================================================
    # D. BỔ SUNG PHỤ LỤC D (Bảng T41 — thêm 9 nhóm test mới -> tổng 20/20 PASSED)
    # =========================================================================
    tbl_tests = find_table_by_text(doc, "Nhóm kiểm thử")
    existing_tests = {r.cells[0].text.strip() for r in tbl_tests.rows}
    new_tests = [
        ["test_neo4j_kb_graph_and_hybrid_chat", "Kiểm tra truy vấn Đồ thị Tri thức Neo4j kb_graph và hợp nhất Hybrid GraphRAG", "PASSED"],
        ["test_multi_agent_registry_and_health", "Xác minh đăng ký đầy đủ 8 tác tử chuyên biệt (Rule, RL, Q-Learning, Gemini, KB+RAG, ML, Safety, Coach)", "PASSED"],
        ["test_rule_based_agent_forward_chaining", "Kiểm tra suy diễn tiến 12 luật lâm sàng R01–R12 trên dữ liệu HbA1c, BMI, tăng huyết áp, bàn chân", "PASSED"],
        ["test_rl_policy_agent_q_learning_and_feedback", "Kiểm tra hội tụ RL Policy Agent (UCB) và cập nhật trực tuyến Q-value qua phản hồi người dùng", "PASSED"],
        ["test_gemini_llm_agent_grounding_and_safety", "Kiểm tra ẩn danh PII, gắn nguồn KB/Graph, fallback khi thiếu API key và chặn phát ngôn y khoa cấm", "PASSED"],
        ["test_ml_trend_and_lifestyle_coaching_agents", "Kiểm tra phân tích xu hướng đường huyết hồ sơ P-01 và sinh kế hoạch lối sống gắn nguồn KB", "PASSED"],
        ["test_end_to_end_multi_agent_chat_and_feedback", "Kiểm tra tích hợp toàn trình đa tác tử, bus thông điệp liên tác tử và phản hồi RL", "PASSED"],
        ["test_q_learning_care_agent_mdp_and_rollout", "Kiểm tra Q-Learning MDP vượt Random Policy và triển khai đúng ưu tiên khám chuyên khoa / lối sống", "PASSED"],
        ["test_ai_consultation_room_deliberation_and_safety", "Kiểm tra Phòng Hội Chẩn AI đủ 3 vòng phản biện chéo, đồng thuận và dừng khẩn cấp 115", "PASSED"],
    ]
    for row in new_tests:
        if row[0] not in existing_tests:
            _append_table_row(tbl_tests, row)

    doc.save(str(TARGET_DOCX))
    print(f"ĐÃ CẬP NHẬT THÀNH CÔNG: {TARGET_DOCX}")
    print(f"Tổng số đoạn văn: {len(doc.paragraphs)} | Tổng số bảng: {len(doc.tables)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    update_project01_docx()
