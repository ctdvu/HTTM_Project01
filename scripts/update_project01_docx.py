# -*- coding: utf-8 -*-
r"""
Cập nhật bổ sung nội dung Neo4j Knowledge Base (`kb_graph` từ 17 tài liệu KB-01..KB-17, bao gồm Vinmec)
và tích hợp Hybrid GraphRAG Chatbot trực tiếp vào file `D:\N4_K1\HTTM\project01\project01.docx`.

QUY TẮC BẢO TOÀN TUYỆT ĐỐI:
- Không chỉnh sửa, không ghi đè bất kỳ đoạn văn (paragraph), bảng (table) hay công thức toán học OMML (<m:oMath>)
  nào đã có sẵn trong `project01.docx`.
- Chỉ chèn thêm (insert) các mục mới, bảng mới, hình minh họa mới và dòng dữ liệu `KB-17` vào đúng vị trí.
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
FIG_DIR = ROOT / "docs" / "figures"
TARGET_DOCX = ROOT / "project01.docx"
BACKUP_DOCX = ROOT / "docs" / "project01_original_backup.docx"


def generate_neo4j_figure() -> Path:
    """Vẽ Hình 4.9: Sơ đồ Kiến trúc Đồ thị Tri thức Neo4j (kb_graph) & Luồng Hybrid GraphRAG Chatbot."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig_path = FIG_DIR / "fig_4_9_neo4j_kb_graph.png"

    fig, ax = plt.subplots(figsize=(12, 6.2), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    def draw_node(x: float, y: float, w: float, h: float, title: str, bg: str, border: str, fontsize: float = 9.0) -> None:
        rect = mpatches.FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.015,rounding_size=0.025",
            facecolor=bg,
            edgecolor=border,
            linewidth=1.8,
        )
        ax.add_patch(rect)
        ax.text(
            x + w / 2,
            y + h / 2,
            title,
            ha="center",
            va="center",
            fontsize=fontsize,
            color="#0f172a",
            fontweight="bold",
        )

    # Khối nguồn tài liệu bên trái
    draw_node(
        0.02, 0.56, 0.23, 0.32,
        "17 Tài liệu Y khoa Đã duyệt\n(data/kb/documents/KB-01..KB-17)\n\n"
        "• KB-01..KB-09, KB-16: Bộ Y tế\n"
        "• KB-10..KB-15: WHO & CDC\n"
        "• KB-17: Vinmec (BS.CKII\n  Nguyễn Xuân Thắng)",
        bg="#ecfdf5", border="#059669", fontsize=8.8
    )
    draw_node(
        0.02, 0.12, 0.23, 0.34,
        "Đồ thị Tri thức Neo4j (kb_graph)\n(112 Nodes | 279 Relationships)\n\n"
        "• Neo4j AuraDB Cloud:\n  9922f72f.databases.neo4j.io\n"
        "• File cục bộ: kb_graph,\n  kb_graph.cypher, kb_graph.json",
        bg="#eff6ff", border="#2563eb", fontsize=8.8
    )

    # Khối Schema đồ thị ở giữa
    draw_node(0.32, 0.72, 0.31, 0.18, "(:Disease:MetabolicDisease)\nBệnh Đái tháo đường & Tiền ĐTĐ\n-[:HAS_SUBTYPE]-> Típ 1, Típ 2, Thai kỳ", bg="#fef2f2", border="#dc2626", fontsize=8.8)
    draw_node(0.32, 0.49, 0.31, 0.18, "(:DiagnosticCriterion) & (:ClinicalRule)\n• ADA/BYT: FPG>=126, OGTT>=200, HbA1c>=6.5%\n• IFG (100-125), IGT (140-199), BMI Châu Á", bg="#fefce8", border="#ca8a04", fontsize=8.5)
    draw_node(0.32, 0.26, 0.31, 0.18, "(:Complication)-[:DAMAGES_ORGAN]->(:Organ)\n• Tim mạch (2-3x), Thận (CKD), Mắt (2.6% mù)\n• Thần kinh & Bàn chân (25x nguy cơ cắt cụt)", bg="#fdf4ff", border="#9333ea", fontsize=8.5)
    draw_node(0.32, 0.04, 0.31, 0.17, "(:ScreeningGroup) & (:ManagementMeasure)\n• Tầm soát >=45 tuổi hoặc BMI>=23 + 10 nguy cơ\n• Đĩa ăn Plate Method, Vận động 150p, Bàn chân", bg="#f0fdf4", border="#16a34a", fontsize=8.5)

    # Khối Tích hợp Agent Chatbot bên phải
    draw_node(
        0.70, 0.56, 0.28, 0.32,
        "Agent Chatbot StateGraph\n(backend/app/agent/graph.py)\n\n"
        "1. safety_gate (Cấp cứu 115 / Thuốc)\n"
        "2. intent_router:\n   search_kb + query_kb_graph\n"
        "3. tools: Truy xuất kép song song",
        bg="#fff7ed", border="#ea580c", fontsize=8.8
    )
    draw_node(
        0.70, 0.12, 0.28, 0.34,
        "Hợp nhất Hybrid GraphRAG\n(_compose_node & chatbot_graphrag.py)\n\n"
        "• Bằng chứng đoạn văn (BM25+RRF)\n"
        "• Sự kiện đa bước từ Neo4j kb_graph\n"
        "• Xác thực Citation (KB-01..KB-17)",
        bg="#f8fafc", border="#334155", fontsize=8.8
    )

    # Mũi tên liên kết
    ax.annotate("", xy=(0.135, 0.46), xytext=(0.135, 0.56), arrowprops=dict(arrowstyle="->", lw=2.0, color="#2563eb"))
    for y_mid in (0.81, 0.58, 0.35, 0.125):
        ax.annotate("", xy=(0.32, y_mid), xytext=(0.25, 0.32), arrowprops=dict(arrowstyle="->", lw=1.6, color="#475569"))
        ax.annotate("", xy=(0.70, 0.70), xytext=(0.63, y_mid), arrowprops=dict(arrowstyle="->", lw=1.6, color="#ea580c"))

    ax.annotate("", xy=(0.84, 0.46), xytext=(0.84, 0.56), arrowprops=dict(arrowstyle="->", lw=2.2, color="#059669"))

    ax.set_title(
        "Hình 4.9: Kiến trúc Đồ thị Tri thức Neo4j (kb_graph) từ 17 tài liệu và luồng tích hợp Hybrid GraphRAG Chatbot",
        fontsize=11.5,
        fontweight="bold",
        pad=10,
    )
    fig.tight_layout()
    fig.savefig(fig_path, dpi=200)
    plt.close(fig)
    return fig_path


def _set_cell_bg(cell: Any, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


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
    # Di chuyển bảng vừa tạo về ngay trước anchor_p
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
    run.font.size = Pt(9.0)
    run.font.color.rgb = RGBColor(15, 23, 42)
    anchor_p._p.addprevious(tbl._tbl)
    anchor_p.insert_paragraph_before("")
    return tbl


def _insert_image_before(anchor_p: Any, img_path: Path, caption: str) -> None:
    if not img_path.exists():
        return
    p_img = anchor_p.insert_paragraph_before()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(img_path), width=Inches(6.1))
    p_cap = anchor_p.insert_paragraph_before()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.bold = True
    rc.font.size = Pt(10.5)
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


def update_docx_in_place() -> None:
    # Tạo bản sao lưu gốc lần đầu tiên để đảm bảo có thể chạy lại idempotent mà không mất công thức toán học
    if not BACKUP_DOCX.exists():
        shutil.copy2(TARGET_DOCX, BACKUP_DOCX)
        print(f"Đã tạo bản sao lưu gốc an toàn tại: {BACKUP_DOCX}")
    else:
        shutil.copy2(BACKUP_DOCX, TARGET_DOCX)

    fig_path = generate_neo4j_figure()
    doc = Document(str(TARGET_DOCX))

    # =========================================================================
    # VỊ TRÍ CHÈN 1: Cuối mục 5.3 Chương 3 (Ngay trước mục 5.4)
    # =========================================================================
    anchor_ch3 = find_paragraph_by_prefix(doc, "5.4. Tập dữ liệu 4:")
    _insert_formatted_paragraph_before(
        anchor_ch3,
        "**Nhóm tài liệu chuyên khảo lâm sàng từ Hệ thống Y tế Vinmec (`KB-17`)**: Bài viết *\"Tổng quan về bệnh đái tháo đường\"* "
        "của BS.CKII Nguyễn Xuân Thắng – Phó khoa Khám bệnh & Nội khoa kiêm Trưởng Đơn nguyên Nội trú Nội, Bệnh viện Đa khoa Quốc tế Vinmec Central Park "
        "(`https://www.vinmec.com/vie/bai-viet/tong-quan-ve-benh-dai-thao-duong-vi`), được chuẩn hóa thành tệp `data/kb/documents/KB-17.json` (gồm 4 phần: "
        "Định nghĩa & Phân loại; Tiêu chuẩn chẩn đoán ĐTĐ & Tiền ĐTĐ theo ADA/WHO; Triệu chứng & Biến chứng tim mạch, thận, thần kinh, mắt; và 10 yếu tố nguy cơ tầm soát sớm), "
        "nâng tổng số nguồn trong `data/kb/manifest.json` lên **19 nguồn** (**17 nguồn `approved`** từ `KB-01` đến `KB-17` và 2 nguồn `candidate`).",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch3,
        "**Tập dữ liệu Đồ thị Tri thức Neo4j (`kb_graph`, `kb_graph.cypher`, `kb_graph.json`)**: Được trích xuất và hợp nhất từ toàn bộ **17 tài liệu đã phê duyệt (`KB-01` – `KB-17`)**, "
        "bao gồm **112 thực thể (Nodes)** và **279 mối quan hệ có hướng (Relationships)** biểu diễn đầy đủ mạng lưới bệnh học, cơ chế sinh lý bệnh, ngưỡng chẩn đoán, "
        "biến chứng đa cơ quan, đối tượng tầm soát, phác đồ dinh dưỡng/vận động và liên kết truy vết nguồn `EVIDENCED_IN`. Đồ thị được đồng bộ trực tiếp lên "
        "**Neo4j AuraDB Cloud** (`neo4j+s://9922f72f.databases.neo4j.io`, Database `9922f72f`).",
        style="List Bullet",
    )

    # =========================================================================
    # VỊ TRÍ CHÈN 2: Cuối mục 2 Chương 4 (Ngay trước mục 3. Cổng an toàn hai tầng)
    # =========================================================================
    anchor_ch4 = find_paragraph_by_prefix(doc, "3. Cổng an toàn hai tầng")
    _insert_heading_before(
        anchor_ch4,
        "2.4. Xây dựng Đồ thị Tri thức Neo4j (kb_graph) từ Đa nguồn Tài liệu (KB-01 – KB-17) và Tích hợp Hybrid GraphRAG Chatbot",
        level=3,
    )
    _insert_formatted_paragraph_before(
        anchor_ch4,
        "Bên cạnh cơ chế truy xuất đoạn văn bản lai (BM25 + Dense Vector + RRF), hệ thống GlucoSense AI mở rộng thêm tầng **Đồ thị Tri thức Neo4j (`kb_graph`)** "
        "được xây dựng từ toàn bộ **17 tài liệu y khoa đã duyệt (`KB-01` đến `KB-17`)**, trong đó tích hợp toàn diện bài viết chuyên môn *\"Tổng quan về bệnh đái tháo đường\"* "
        "từ Bệnh viện Đa khoa Quốc tế Vinmec (`KB-17`) cùng các phác đồ của Bộ Y tế, WHO, CDC và ADA. Việc kết hợp **Document RAG** và **Knowledge Graph (GraphRAG)** "
        "giúp khắc phục hạn chế của tìm kiếm phân mảnh văn bản khi người dùng đặt các câu hỏi suy luận đa bước (*multi-hop reasoning*), chẳng hạn: "
        "*\"Đái tháo đường gây biến chứng lên những cơ quan đích nào, mức độ nguy hiểm ra sao và biện pháp nào phòng ngừa từng biến chứng đó?\"*.",
    )
    _insert_formatted_paragraph_before(
        anchor_ch4,
        "**Bảng 4.7: Thống kê Schema các Nhãn Thực thể (Node Labels) và Quan hệ (Relationship Types) trong Đồ thị Tri thức Neo4j (`kb_graph`)**",
    )
    _insert_table_before(
        doc,
        anchor_ch4,
        ["Nhóm Nhãn (Node Labels)", "Số lượng", "Các Quan hệ chính (Relationships)", "Nội dung biểu diễn từ 17 tài liệu (KB-01 .. KB-17)"],
        [
            [
                "KnowledgeSource, DocumentSection, Organization, Author",
                "49",
                "PUBLISHED_BY, WRITTEN_BY, HAS_SECTION, AFFILIATED_WITH",
                "17 tài liệu chuẩn (KB-01..KB-17), 26 phân mục (Sections) và 6 tổ chức/tác giả (Bộ Y tế, WHO, CDC, ADA, BVĐK Quốc tế Vinmec, BS.CKII Nguyễn Xuân Thắng).",
            ],
            [
                "Disease, Condition, DiseaseType, AcuteEmergency",
                "8",
                "HAS_SUBTYPE, PRECURSOR_OF, HAS_ACUTE_EMERGENCY",
                "Bệnh đái tháo đường, Tiền đái tháo đường, ĐTĐ típ 1, ĐTĐ típ 2, ĐTĐ thai kỳ, ĐTĐ do nguyên nhân khác (sơ sinh, thuốc glucocorticoid, HIV/AIDS, ghép mô), Hạ đường huyết 3 mức độ, Cấp cứu DKA/HHS.",
            ],
            [
                "Pathophysiology, Organ",
                "9",
                "CAUSED_BY_MECHANISM, CHARACTERIZED_BY, AFFECTS_ORGAN",
                "Khiếm khuyết tiết insulin, Đề kháng insulin, Tăng glucose huyết mạn tính; 6 cơ quan đích: Tim & mạch máu, Thận, Mắt (Võng mạc), Hệ thần kinh, Chi dưới & bàn chân, Răng & nha chu.",
            ],
            [
                "DiagnosticCriterion, ClinicalRule, ClinicalTarget",
                "11",
                "DIAGNOSED_BY, STANDARDIZED_BY, PROTOCOL_BY, HAS_TREATMENT_TARGET, GOVERNED_BY_RULE",
                "4 tiêu chuẩn chẩn đoán ĐTĐ (FPG >= 126 mg/dL, OGTT 2h >= 200 mg/dL, HbA1c >= 6,5%, Glucose bất kỳ >= 200 mg/dL), 3 tiêu chuẩn Tiền ĐTĐ (IFG, IGT, HbA1c 5,7-6,4%), ngưỡng ĐTĐ thai kỳ tuần 24-28 (QĐ 6064), quy tắc 1 mmol/L = 18 mg/dL, BMI Châu Á (KB-16).",
            ],
            [
                "Symptom, Complication",
                "13",
                "HAS_SYMPTOM, CHARACTERISTIC_SYMPTOM, CAUSES_COMPLICATION, DAMAGES_ORGAN",
                "8 triệu chứng lâm sàng (4 triệu chứng cổ điển + sụt cân típ 1, tê bì tay chân típ 2); 5 nhóm biến chứng lớn (Tim mạch ASCVD tăng 2-3 lần, Bệnh thận CKD, Thần kinh ngoại biên tăng 25 lần nguy cơ cắt cụt chi, Võng mạc chiếm 2,6% mù toàn cầu, Nhiễm khuẩn & nha chu).",
            ],
            [
                "ScreeningGroup, RiskFactor",
                "13",
                "REQUIRES_SCREENING_FOR, INCLUDES_RISK_FACTOR, HAS_RISK_FACTOR",
                "Nhóm >= 45 tuổi, Bảng điểm QĐ 3087/QĐ-BYT (>= 5 điểm) và nhóm BMI >= 23 kg/m2 kèm 10 yếu tố nguy cơ (ít vận động, gia đình đời thứ nhất, tăng huyết áp >= 140/90, HDL < 35 / Triglyceride > 250, vòng eo nam >= 90 / nữ >= 80 cm, PCOS, ĐTĐ thai kỳ, tiền sử IFG/IGT/HbA1c >= 5,7%, dấu gai đen, bệnh tim mạch xơ vữa).",
            ],
            [
                "ManagementMeasure, Prevention",
                "9",
                "MANAGED_BY, PREVENTS_COMPLICATION, EVIDENCED_IN",
                "Kiểm soát đường huyết/HA/lipid, 5 bước chăm sóc bàn chân (QĐ 1530), khám đáy mắt định kỳ (QĐ 2558), Đĩa ăn Plate Method & 15g Carb (KB-07, KB-13), thực phẩm GI thấp & chế độ ăn WHO (KB-15), vận động >= 150 phút/tuần (KB-08), theo dõi SMBG & HbA1c (KB-09), quy tắc 15-15 (KB-01).",
            ],
        ],
    )
    _insert_image_before(
        anchor_ch4,
        fig_path,
        "Hình 4.9: Kiến trúc Đồ thị Tri thức Neo4j (kb_graph) từ 17 tài liệu và luồng tích hợp Hybrid GraphRAG Chatbot",
    )
    _insert_formatted_paragraph_before(
        anchor_ch4,
        "**Cơ chế tích hợp `kb_graph` thực tế vào Agent Chatbot (`StateGraph`)**: Trong `backend/app/agent/tools.py` và `backend/app/agent/graph.py`, "
        "công cụ `query_kb_graph(query, top_k=4)` được đăng ký trực tiếp vào máy trạng thái 11 nút. Khi nút `intent_router` phát hiện câu hỏi tra cứu tri thức y khoa, "
        "hệ thống kích hoạt đồng thời hai nhánh truy xuất song song tại nút `tools`: (1) `search_kb` truy xuất các đoạn văn bản bằng BM25 + Dense Vector + RRF + Reranker, "
        "và (2) `query_kb_graph` truy vấn đồ thị Neo4j đa bước để lấy các thực thể, ngưỡng lâm sàng và chuỗi quan hệ nhân quả (`CAUSES_COMPLICATION -> DAMAGES_ORGAN <- PREVENTS_COMPLICATION`) "
        "kèm danh sách mã tài liệu chứng thực (`source_docs`). Tại nút `fusion` (`_compose_node`), kết quả từ hai nhánh được hợp nhất thành câu trả lời hoàn chỉnh và trả về trường `kb_graph` trong JSON API `/api/v1/chat`.",
    )
    _insert_formatted_paragraph_before(
        anchor_ch4,
        "**Hướng dẫn xem và truy vấn trực quan Knowledge Base trên Neo4j AuraDB / Neo4j Browser**: "
        "Đồ thị tri thức đã được đồng bộ lên đám mây Neo4j AuraDB (`URI: neo4j+s://9922f72f.databases.neo4j.io`, `Database: 9922f72f`, `Instance ID: 9922f72f`) "
        "và lưu thành các tệp `kb_graph`, `kb_graph.cypher`, `kb_graph.json`. Người dùng có thể xem trực quan đồ thị theo 2 cách:",
    )
    _insert_formatted_paragraph_before(
        anchor_ch4,
        "**Cách 1 (Xem trực tiếp trên Neo4j Aura Console)**: Truy cập `https://console.neo4j.io`, chọn instance `Free instance (9922f72f)` (nếu trạng thái đang tạm dừng *Paused* thì bấm *Resume*, sau đó chạy `python kb_graph.py` để đồng bộ tự động 112 Nodes & 279 Relationships), bấm nút **Open** (hoặc thẻ **Query** / **Explore**) và đăng nhập bằng thông tin trong `neo4j_aura_credentials.txt`.",
        style="List Bullet",
    )
    _insert_formatted_paragraph_before(
        anchor_ch4,
        "**Cách 2 (Nạp tệp `kb_graph.cypher` vào Neo4j Desktop / Neo4j Browser bất kỳ)**: Mở giao diện Neo4j Browser, kéo thả hoặc dán nội dung tệp `kb_graph.cypher` (hoặc `kb_graph`) vào khung lệnh để khởi tạo toàn bộ 112 Nodes và 279 Relationships, sau đó chạy các truy vấn Cypher trực quan dưới đây:",
        style="List Bullet",
    )
    _insert_code_box_before(
        doc,
        anchor_ch4,
        "// 1. Hiển thị toàn cảnh mạng lưới Đồ thị Tri thức Đái tháo đường (112 Nodes, 279 Relationships):\n"
        "MATCH (n)-[r]->(m) RETURN n, r, m LIMIT 250;\n\n"
        "// 2. Xem bài viết Vinmec (KB-17), tác giả BS.CKII Nguyễn Xuân Thắng và các thực thể y khoa liên kết:\n"
        "MATCH p = (e:Entity)-[:EVIDENCED_IN]->(doc:KnowledgeSource {doc_id: 'KB-17'})-[:WRITTEN_BY|PUBLISHED_BY]->(org)\n"
        "RETURN p;\n\n"
        "// 3. Truy vấn đa bước (Multi-hop): Biến chứng -> Cơ quan bị tổn thương <- Biện pháp dự phòng:\n"
        "MATCH p1 = (d:Disease {id: 'DISEASE_DAI_THAO_DUONG'})-[:CAUSES_COMPLICATION]->(c:Complication)-[:DAMAGES_ORGAN]->(o:Organ)\n"
        "OPTIONAL MATCH p2 = (m:ManagementMeasure)-[:PREVENTS_COMPLICATION]->(c)\n"
        "RETURN p1, p2;\n\n"
        "// 4. Xem sơ đồ 4 tiêu chuẩn chẩn đoán ĐTĐ (ADA/BYT), 3 tiêu chuẩn Tiền ĐTĐ và ĐTĐ thai kỳ:\n"
        "MATCH p = (d)-[:DIAGNOSED_BY|HAS_SUBTYPE|PRECURSOR_OF]->(crit) RETURN p;\n\n"
        "// 5. Xem nhóm đối tượng tầm soát sớm và 10 yếu tố nguy cơ đi kèm BMI >= 23 kg/m2:\n"
        "MATCH p = (d:Disease {id: 'DISEASE_DAI_THAO_DUONG'})-[:REQUIRES_SCREENING_FOR]->(s:ScreeningGroup)-[:INCLUDES_RISK_FACTOR]->(rf:RiskFactor)\n"
        "RETURN p;",
    )

    # =========================================================================
    # VỊ TRÍ CHÈN 3: Cuối mục 2 Chương 5 (Ngay trước mục 3. Hướng dẫn cài đặt và vận hành)
    # =========================================================================
    anchor_ch5 = find_paragraph_by_prefix(doc, "3. Hướng dẫn cài đặt và vận hành")
    _insert_heading_before(
        anchor_ch5,
        "Listing 5.18: Đồng bộ Đồ thị Tri thức lên Neo4j AuraDB và Truy vấn Đa bước (kb_graph.py)",
        level=3,
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Giải thích đoạn mã:** Đoạn mã dưới đây trong tệp `kb_graph.py` cài đặt lớp `Neo4jKnowledgeGraph` thực hiện hai nhiệm vụ cốt lõi: "
        "(1) phương thức `push_to_neo4j` sử dụng truy vấn Cypher tham số hóa kết hợp `UNWIND $batch` để đồng bộ nhanh toàn bộ 112 Nodes và 279 Relationships "
        "từ 17 tài liệu (`KB-01`..`KB-17`) lên Neo4j AuraDB (`neo4j+s://9922f72f.databases.neo4j.io`), đồng thời xử lý an toàn khi instance đám mây tạm dừng; "
        "(2) phương thức `search_graph` thực hiện duyệt đồ thị đa bước (*multi-hop graph retrieval*) phục vụ trực tiếp cho Agent Chatbot.",
    )
    _insert_code_box_before(
        doc,
        anchor_ch5,
        _numbered_snippet("kb_graph.py", 71, 145),
    )

    _insert_heading_before(
        anchor_ch5,
        "Listing 5.19: Tích hợp công cụ query_kb_graph và hợp nhất Hybrid GraphRAG trong StateGraph (graph.py & chatbot_graphrag.py)",
        level=3,
    )
    _insert_formatted_paragraph_before(
        anchor_ch5,
        "**Giải thích đoạn mã:** Đoạn mã dưới đây trong `backend/app/agent/graph.py` minh họa cách tác tử điều phối kích hoạt đồng thời `search_kb` "
        "(Hybrid Document RAG) và `query_kb_graph` (Neo4j Knowledge Graph), sau đó hợp nhất cả đoạn trích văn bản lẫn sự kiện đồ thị có cấu trúc tại nút `_compose_node`.",
    )
    _insert_code_box_before(
        doc,
        anchor_ch5,
        _numbered_snippet("backend/app/agent/graph.py", 408, 502),
    )

    # =========================================================================
    # VỊ TRÍ CHÈN 4: Bổ sung dòng KB-17 vào Bảng Phụ lục A (manifest.json)
    # =========================================================================
    for tbl in doc.tables:
        first_cell_txt = tbl.cell(0, 0).text.strip()
        if "Mã nguồn" in first_cell_txt and len(tbl.columns) >= 5:
            # Kiểm tra xem đã có KB-17 chưa
            existing_ids = [r.cells[0].text.strip() for r in tbl.rows]
            if "KB-17" not in existing_ids:
                row_cells = tbl.add_row().cells
                kb17_vals = [
                    "KB-17",
                    "Tổng quan về bệnh đái tháo đường - BS.CKII Nguyễn Xuân Thắng (Bệnh viện Đa khoa Quốc tế Vinmec)",
                    "vi",
                    "diagnosis_management",
                    "approved / approved",
                ]
                for c_idx in range(min(len(row_cells), len(kb17_vals))):
                    _set_cell_bg(row_cells[c_idx], "F8FAFC")
                    p = row_cells[c_idx].paragraphs[0]
                    r = p.add_run(kb17_vals[c_idx])
                    r.font.size = Pt(9.5)
            break

    doc.save(str(TARGET_DOCX))
    print(f"Đã cập nhật thành công file: {TARGET_DOCX} ({TARGET_DOCX.stat().st_size:,} bytes)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    update_docx_in_place()
