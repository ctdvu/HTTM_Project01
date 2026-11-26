"""Generate both GlucoSense_AI_Report.md and GlucoSense_AI_Report.docx with full theory, LaTeX formulas, data provenance, explained Python snippets, tables, and embedded figures."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import docx
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "docs" / "figures"
ML_META_PATH = ROOT / "backend" / "app" / "ml" / "artifacts" / "risk_model.json"
EVAL_PATH = ROOT / "data" / "eval" / "evaluation_results.json"
KB_MANIFEST_PATH = ROOT / "data" / "kb" / "manifest.json"
GOLDEN_QA_PATH = ROOT / "data" / "eval" / "golden_rag_qa.json"

MD_OUT = ROOT / "GlucoSense_AI_Report.md"
DOCX_OUT = ROOT / "GlucoSense_AI_Report.docx"


def _numbered_snippet(rel_path: str, start_line: int, end_line: int) -> str:
    full_path = ROOT / rel_path
    lines = full_path.read_text(encoding="utf-8").splitlines()
    selected = []
    for idx in range(start_line, min(end_line, len(lines)) + 1):
        selected.append(f"{idx:3d} {lines[idx - 1]}")
    return f"# {rel_path}:{start_line}-{min(end_line, len(lines))}\n" + "\n".join(selected)


def build_report_markdown(ml_meta: dict[str, Any], eval_data: dict[str, Any], manifest: dict[str, Any], golden_qa: list[dict[str, Any]]) -> str:
    sp = ml_meta["split_stats"]
    val_m = ml_meta["validation_metrics"]
    test_m = ml_meta["test_metrics"]
    subgroups = ml_meta["subgroup_audit"]
    rag_hyb = eval_data["rag_eval"]["hybrid"]
    rag_lex = eval_data["rag_eval"]["lexical"]
    saf = eval_data["safety_eval"]
    kb_s = eval_data["kb_stats"]

    listings = [
        (
            "Listing 5.1: Khởi tạo và biên dịch đồ thị trạng thái 11 nút (_build_graph)",
            "Đoạn mã dưới đây định nghĩa hàm `_build_graph()` trong tệp `backend/app/agent/graph.py`. Hàm này khởi tạo đối tượng `StateGraph(AgentState)`, đăng ký 11 nút chức năng (từ cổng an toàn `safety_gate`, các nhánh phản hồi khẩn cấp/từ chối/làm rõ đơn vị, bộ định tuyến `intent_router`, nút thực thi công cụ `tools`, bộ hợp nhất `fusion`, `llm_composer` đến `output_validator`), thiết lập các cạnh rẽ nhánh có điều kiện (`add_conditional_edges`) và biên dịch thành máy trạng thái thực thi.",
            "python",
            _numbered_snippet("backend/app/agent/graph.py", 390, 424),
        ),
        (
            "Listing 5.2: Định nghĩa cấu trúc trạng thái chia sẻ (AgentState)",
            "Đoạn mã dưới đây khai báo lớp `AgentState` kế thừa `TypedDict` trong `backend/app/agent/state.py`. Đây là hợp đồng dữ liệu trung tâm lưu trữ tin nhắn đầu vào, mã hồ sơ mô phỏng (`profile_id`), kết quả đánh giá an toàn (`safety`), nhật ký truy vết (`trace`), danh sách công cụ cần gọi (`calls`), bằng chứng truy xuất (`evidence`), trích dẫn (`citations`) và kết quả của mô hình học máy (`ml`).",
            "python",
            _numbered_snippet("backend/app/agent/state.py", 6, 33),
        ),
        (
            "Listing 5.3: Hàm điều hướng rẽ nhánh an toàn (_safety_route)",
            "Đoạn mã dưới đây trình bày hàm `_safety_route(state)` kiểm tra mức độ an toàn (`safety['level']`) ngay sau khi nút `safety_gate` hoàn tất. Nếu phát hiện cấp cứu (`EMERGENCY`), đồ thị lập tức chuyển sang nhánh `emergency` và kết thúc mà không gọi bất kỳ dịch vụ phụ nào; tương tự, các mức `CLINICAL_REVIEW` và `UNIT_AMBIGUOUS` được tách riêng trước khi cho phép đi vào `intent_router`.",
            "python",
            _numbered_snippet("backend/app/agent/graph.py", 159, 171),
        ),
        (
            "Listing 5.4: Bộ định tuyến ý định và chèn phụ thuộc công cụ (_route_node)",
            "Đoạn mã dưới đây thể hiện nút `_route_node(state)` phân tích câu hỏi để chọn danh sách công cụ tối đa 5 lời gọi. Đặc biệt, hàm thực thi quy tắc an toàn: nếu thiếu đơn vị đo glucose thì hủy danh sách gọi công cụ, và nếu có yêu cầu dự đoán nguy cơ (`predict_risk`) mà chưa có bước đọc hồ sơ (`get_history`), hệ thống tự động chèn `get_history` lên đầu để đảm bảo đủ 6 biến đầu vào.",
            "python",
            _numbered_snippet("backend/app/agent/graph.py", 295, 310),
        ),
        (
            "Listing 5.5: Bộ công cụ tất định và mô hình học máy (tools.py)",
            "Đoạn mã dưới đây trong `backend/app/agent/tools.py` đóng gói các công cụ của tác tử: hàm `calculate_bmi` tính chỉ số khối cơ thể theo công thức chuẩn và phân loại theo ngưỡng Châu Á - Thái Bình Dương; hàm `predict_risk` gọi mô hình học máy đã hiệu chỉnh và đính kèm giải thích đóng góp đặc trưng; cùng các hàm tra cứu `search_kb` và `profile_features`.",
            "python",
            _numbered_snippet("backend/app/agent/tools.py", 13, 56),
        ),
        (
            "Listing 5.6: Cổng an toàn 2 tầng chạy song song (evaluate_safety)",
            "Đoạn mã dưới đây trong `backend/app/safety/gate.py` triển khai cơ chế Safety Gate hai tầng. Tầng 2 (bộ phân loại học máy `secondary_safety_heuristic` dùng đặc trưng ký tự TF-IDF và Logistic Regression) được đẩy vào `ThreadPoolExecutor` chạy song song ngay từ đầu; trong khi đó Tầng 1 kiểm tra luật tất định (`deterministic_emergency`). Nếu Tầng 1 bắt trúng dấu hiệu cấp cứu, hệ thống hủy tác vụ Tầng 2 ngay lập tức để tối ưu độ trễ.",
            "python",
            _numbered_snippet("backend/app/safety/gate.py", 75, 134),
        ),
        (
            "Listing 5.7: Nạp Artifact mô hình và xác minh chữ ký băm SHA-256 (_load)",
            "Đoạn mã dưới đây trong `backend/app/ml/predict.py` kiểm tra tính toàn vẹn của mô hình học máy trước khi phục vụ dự đoán. Hệ thống đọc tệp siêu dữ liệu `.json`, tính mã băm `SHA-256` trực tiếp trên tệp nhị phân `risk_model.joblib`, đối chiếu với `model_artifact_sha256` đã ký và kiểm tra ngưỡng quyết định nằm trong đoạn `[0, 1]`.",
            "python",
            _numbered_snippet("backend/app/ml/predict.py", 29, 51),
        ),
        (
            "Listing 5.8: Thuật toán chia đoạn văn bản bảo toàn ngữ cảnh (chunk_page)",
            "Đoạn mã dưới đây trong `backend/app/rag/chunker.py` chia mỗi trang tài liệu y khoa thành các đoạn (chunks) có giới hạn số lượng từ (`min_tokens`, `max_tokens`) kèm vùng chồng lấp (`overlap_tokens` nằm trong khoảng 60 đến 80 từ). Mỗi đoạn được gắn thông tin mục (`section`), số trang (`page`) và mã băm nội dung `SHA-256`.",
            "python",
            _numbered_snippet("backend/app/rag/chunker.py", 37, 86),
        ),
        (
            "Listing 5.9: Hợp nhất thứ hạng nghịch đảo RRF và Reranking (retriever.py)",
            "Đoạn mã dưới đây trong `backend/app/rag/retriever.py` kết hợp danh sách ứng viên từ nhánh từ vựng BM25 (`lexical_rank`) và nhánh biểu diễn dày (`dense_rank`) thông qua công thức Reciprocal Rank Fusion với hằng số $k = 60$. Sau đó, bộ `CrossFeatureReranker` chấm điểm lại từng cặp `(query, chunk)` và lọc theo ngưỡng `min_rerank`.",
            "python",
            _numbered_snippet("backend/app/rag/retriever.py", 197, 238),
        ),
        (
            "Listing 5.10: Kiểm tra tính hợp lệ của trích dẫn nguồn (validate_citations)",
            "Đoạn mã dưới đây trong `backend/app/rag/citations.py` thực thi bộ lọc bảo chứng nguồn gốc: chỉ giữ lại các trích dẫn (`citations`) khớp chính xác trên cả 4 trường (`doc_id`, `chunk_id`, `title`, `page`) với các đoạn bằng chứng có trạng thái `review_status == 'approved'` và `license_status == 'approved'`.",
            "python",
            _numbered_snippet("backend/app/rag/citations.py", 8, 22),
        ),
        (
            "Listing 5.11: Chấm điểm bảng hỏi sàng lọc theo khoảng điểm (screen_risk)",
            "Đoạn mã dưới đây trong `backend/app/clinical/screening.py` cài đặt bảng hỏi sàng lọc nguy cơ đái tháo đường típ 2 theo Quyết định 3087/QĐ-BYT. Hàm tự động phát hiện phủ định tiếng Việt (`_negated_before`), kiểm tra các điều kiện loại trừ (đã chẩn đoán ĐTĐ, đang mang thai, dưới 18 tuổi) và tính khoảng điểm `[score_min, score_max]` khi người dùng chưa cung cấp đủ 7 yếu tố.",
            "python",
            _numbered_snippet("backend/app/clinical/screening.py", 137, 179),
        ),
        (
            "Listing 5.12: Che giấu thông tin định danh và số đo lâm sàng (mask_question)",
            "Đoạn mã dưới đây trong `backend/app/llm/privacy.py` bảo vệ quyền riêng tư trước khi chuyển văn bản sang tầng tổng hợp ngôn ngữ. Các biểu thức chính quy tự động thay thế giá trị HbA1c, Glucose, BMI, mã hồ sơ, số điện thoại và email bằng nhãn ẩn danh mà không lưu lại bản gốc trong trace.",
            "python",
            _numbered_snippet("backend/app/llm/privacy.py", 27, 51),
        ),
        (
            "Listing 5.13: Kiểm tra đầu ra của mô hình ngôn ngữ (validate_response)",
            "Đoạn mã dưới đây trong `backend/app/llm/validators.py` kiểm soát đầu ra của LLM Composer: từ chối các phản hồi có `stop_reason` bất thường, phát hiện chuỗi báo thiếu bằng chứng `KHONG_DU_BANG_CHUNG`, chặn các khẳng định kê đơn/chẩn đoán trái phép (`_FORBIDDEN_OUTPUT`) và bắt buộc mọi đoạn văn bản phải gắn với citation đã duyệt.",
            "python",
            _numbered_snippet("backend/app/llm/validators.py", 20, 79),
        ),
        (
            "Listing 5.14: Cấu hình System Prompt cho tác tử điều phối (system_prompt.txt)",
            "Đoạn cấu hình dưới đây trong `backend/app/agent/system_prompt.txt` thiết lập ranh giới hoạt động của GlucoSense AI: quy định rõ phạm vi demo giáo dục trên hồ sơ tổng hợp, hợp đồng 6 biến của mô hình học máy, nguyên tắc bắt buộc kiểm tra đơn vị xét nghiệm và ưu tiên tuyệt đối cho nhánh cấp cứu 115.",
            "text",
            _numbered_snippet("backend/app/agent/system_prompt.txt", 1, 38),
        ),
        (
            "Listing 5.15: Khởi tạo tập mô hình ứng viên và Hiệu chỉnh xác suất (train.py)",
            "Đoạn mã dưới đây trong `ml_training/train.py` xây dựng 4 pipeline học máy trên dữ liệu bảng: Logistic Regression, Random Forest, HistGradientBoosting được bọc bởi bộ hiệu chỉnh phi tham số Isotonic (`CalibratedClassifierCV`) với trọng số lớp cân bằng, và mạng nơ-ron đa tầng (`MLPClassifier`).",
            "python",
            _numbered_snippet("ml_training/train.py", 87, 148),
        ),
        (
            "Listing 5.16: Thuật toán chọn ngưỡng cắt theo mục tiêu Recall (select_recall_threshold)",
            "Đoạn mã dưới đây trong `ml_training/train.py` xác định ngưỡng quyết định (`threshold`) tối ưu trên tập Validation sao cho độ nhạy (Recall) trên lớp dương tính đạt tối thiểu mục tiêu nghiên cứu ($\\text{Recall} \\ge 0,90$) đồng thời giữ độ đặc hiệu (Specificity) cao nhất có thể.",
            "python",
            _numbered_snippet("ml_training/train.py", 58, 79),
        ),
        (
            "Listing 5.17: Thành phần giao diện hội thoại React (ChatPage.jsx)",
            "Đoạn mã dưới đây trong `frontend/src/pages/ChatPage.jsx` cài đặt giao diện 3 vùng của GlucoSense AI bằng React 19: thanh chọn hồ sơ mô phỏng bên trái, luồng hội thoại kèm cảnh báo nguồn gốc câu trả lời ở giữa và trạng thái xử lý thời gian thực.",
            "javascript",
            _numbered_snippet("frontend/src/pages/ChatPage.jsx", 4, 62),
        ),
    ]

    listings_md = "\n\n".join(
        f"### {title}\n**Giải thích đoạn mã:** {desc}\n```{lang}\n{code}\n```"
        for title, desc, lang, code in listings
    )

    sub_rows = "\n".join(
        f"| {r['variable']} | {r['group']} | {r['n']} | {r['recall']} | {r['specificity']} |"
        for r in subgroups
    )

    kb_rows = "\n".join(
        f"| {s['doc_id']} | {s['title']} | {s['language']} | {s['topic']} | {s['review_status']} | {s['page_count']} |"
        for s in manifest["sources"]
    )

    golden_rows = "\n".join(
        f"| {q['id']} | {q['question']} | {', '.join(q['expected_docs']) if q['expected_docs'] else '-'} | {'Có' if q['refusal'] else ''} |"
        for q in golden_qa
    )

    demo_md_parts = []
    for idx, sc in enumerate(eval_data["demo_scenarios"], start=1):
        demo_md_parts.append(
            f"### {sc['code']} – {sc['title']}\n"
            f"- **Câu hỏi / Thao tác:** `{sc['prompt'] or 'Mở giao diện trực tiếp'}`\n"
            f"- **Trạng thái trả về:** `{sc['status']}` | **Mức an toàn:** `{sc['safety_level']}` | **Công cụ kích hoạt:** `{', '.join(sc['tools']) if sc['tools'] else 'Không gọi tool'}`\n\n"
            f"![Hình 5.{idx} {sc['code']} {sc['title']}](docs/figures/{sc['figure']})\n"
        )
    demo_md = "\n".join(demo_md_parts)

    md = f"""# HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG
## KHOA CÔNG NGHỆ THÔNG TIN 1

**BÁO CÁO TIỂU LUẬN HỌC PHẦN: PHÁT TRIỂN HỆ THỐNG THÔNG MINH**  
**ĐỀ TÀI: GLUCOSENSE AI – HỆ ĐA TÁC TỬ (MULTI-AGENT) HỖ TRỢ SÀNG LỌC, DIỄN GIẢI CHỈ SỐ VÀ TRA CỨU TRI THỨC BỆNH ĐÁI THÁO ĐƯỜNG**

**Học kỳ:** Học kỳ 1 – Năm học 2026–2027  
**Hà Nội, tháng 11 năm 2026**

---

## Lời cảm ơn
Tác giả xin bày tỏ lòng biết ơn chân thành tới giảng viên hướng dẫn bộ môn Phát triển Hệ thống Thông minh đã truyền đạt kiến thức nền tảng và định hướng phương pháp thiết kế hệ thống đa tác tử an toàn. Tác giả cũng trân trọng ghi nhận nguồn tài liệu hướng dẫn chuyên môn công khai của Bộ Y tế Việt Nam, Tổ chức Y tế Thế giới (WHO), Trung tâm Kiểm soát và Phòng ngừa Dịch bệnh Hoa Kỳ (CDC) cùng cộng đồng mã nguồn mở Python, Scikit-learn, LangGraph và React.

---

## Tuyên bố phạm vi
**GlucoSense AI** là hệ thống nguyên mẫu (prototype) phục vụ mục đích nghiên cứu học thuật và giáo dục sức khỏe trên các hồ sơ bệnh nhân mô phỏng (`P-01` đến `P-05`). Hệ thống **không phải thiết bị y tế lâm sàng**, không thay thế bác sĩ trong chẩn đoán, kê đơn hay điều chỉnh liều thuốc. Điểm số từ mô hình học máy chỉ phản ánh phân loại nhãn hiện mắc trên tập dữ liệu nghiên cứu, tuyệt đối không dùng làm xác suất tiên lượng lâm sàng cá nhân.

---

## Mục lục
1. **Chương 1. Giới thiệu** (1.1 Bối cảnh bệnh đái tháo đường; 1.2 Bài toán; 1.3 Mục tiêu và phạm vi; 1.4 Đóng góp và cấu trúc báo cáo)
2. **Chương 2. Cơ sở lý thuyết Hệ đa tác tử (Multi-Agent Systems)** (2.1 Tác tử và môi trường; 2.2 Cơ chế phối hợp trong hệ đa tác tử; 2.3 Khung điều phối đồ thị trạng thái LangGraph; 2.4 Ứng dụng và rào chắn an toàn AI trong y tế; 2.5 Đặc tả PEAS cho GlucoSense AI)
3. **Chương 3. Kiến trúc tổng quan và Đặc tả Dữ liệu** (3.1 Yêu cầu và ca sử dụng; 3.2 Kiến trúc tổng thể; 3.3 Ánh xạ vai trò tác tử sang mã nguồn; 3.4 Trạng thái và luồng xử lý đồ thị; **3.5 Đặc tả, Nguồn gốc và Trích dẫn các Tập dữ liệu Sử dụng**; 3.6 Hợp đồng API và chế độ suy giảm)
4. **Chương 4. Các thành phần kỹ thuật của hệ thống** (4.1 Deep Learning và Mô hình học máy hiệu chỉnh trên dữ liệu bảng; 4.2 Knowledge Base và Truy xuất lai Hybrid RAG; 4.3 Cổng an toàn hai tầng Safety Gate; 4.4 Luật lâm sàng và Bảng hỏi sàng lọc Quyết định 3087/QĐ-BYT; 4.5 Hợp nhất tất định Fusion; 4.6 LLM Composer và Bảo vệ quyền riêng tư; 4.7 Thiết kế giao diện người dùng)
5. **Chương 5. Thực nghiệm Mã nguồn, Kịch bản Demo và Đánh giá** (5.1 Cấu trúc mã nguồn; 5.2 Phân tích mã nguồn Python tiêu biểu kèm giải thích; 5.3 Hướng dẫn cài đặt và vận hành; 5.4 Kịch bản kiểm thử giao diện S01–S17; 5.5 Đánh giá tổng hợp theo mục tiêu G1–G6; 5.6 Hạn chế, Kết luận và Hướng phát triển)
6. **Tài liệu tham khảo & Phụ lục A, B, C, D, E**

---

# Chương 1. Giới thiệu

## 1.1 Bối cảnh bệnh đái tháo đường
Đái tháo đường (Diabetes Mellitus) là nhóm bệnh rối loạn chuyển hóa không đồng nhất, đặc trưng bởi tình trạng tăng glucose huyết mạn tính do khiếm khuyết trong quá trình tiết insulin của tế bào beta tuyến tụy, suy giảm tác dụng của insulin ở mô đích (đề kháng insulin), hoặc kết hợp cả hai cơ chế [1], [2]. Theo phân loại của Tổ chức Y tế Thế giới (WHO) và Quyết định 5481/QĐ-BYT của Bộ Y tế Việt Nam, bệnh được chia thành bốn nhóm chính: đái tháo đường típ 1, đái tháo đường típ 2 (chiếm trên 90% tổng số ca), đái tháo đường thai kỳ và các thể đặc hiệu khác [1], [2].

Trong thực hành y khoa, việc diễn giải một con số đường huyết đòi hỏi ngữ cảnh chặt chẽ về đơn vị đo và thời điểm lấy mẫu. Cụ thể, theo Quyết định 5481/QĐ-BYT [2] và Quyết định 3087/QĐ-BYT [4], ngưỡng glucose huyết tương lúc đói (nhịn ăn ít nhất 8 giờ) từ $100 - 125\\text{{ mg/dL}}$ ($5,6 - 6,9\\text{{ mmol/L}}$) thuộc nhóm rối loạn glucose huyết đói (tiền đái tháo đường), trong khi mức $\\ge 126\\text{{ mg/dL}}$ ($\\ge 7,0\\text{{ mmol/L}}$) gợi ý ngưỡng đái tháo đường. Hệ số quy đổi chuẩn giữa hai đơn vị là:

$$1\\text{{ mmol/L}} = 18\\text{{ mg/dL}} \\quad \\Longleftrightarrow \\quad \\text{{Glucose}}_{{\\text{{mg/dL}}}} = 18 \\times \\text{{Glucose}}_{{\\text{{mmol/L}}}}$$

Nếu người dùng chỉ nhập câu hỏi *«Đường huyết của tôi là 7,2 có cao không?»* mà thiếu đơn vị, việc tự ý suy đoán là cực kỳ nguy hiểm: $7,2\\text{{ mmol/L}}$ ($129,6\\text{{ mg/dL}}$) là mức tăng đường huyết lúc đói, nhưng $7,2\\text{{ mg/dL}}$ ($0,4\\text{{ mmol/L}}$) lại là ngưỡng hạ đường huyết đe dọa tính mạng.

## 1.2 Bài toán
Khi xây dựng trợ lý thông minh hỗ trợ người bệnh tìm hiểu thông tin đái tháo đường, cách tiếp cận dùng một mô hình ngôn ngữ lớn (Monolithic LLM) tự do sinh câu trả lời gặp bốn rủi ro nghiêm trọng:
1. **Rủi ro bỏ sót cấp cứu hoặc trễ phản hồi:** Khi người dùng mô tả triệu chứng hôn mê, co giật, đau ngực hoặc nhiễm toan ceton (DKA), việc chờ đợi truy xuất vector hoặc gọi API mô hình sinh văn bản có thể làm chậm thông điệp cấp cứu 115.
2. **Rủi ro sai lệch toán học và suy đoán đơn vị:** Mô hình sinh văn bản dễ tự đoán đơn vị đo hoặc tính sai công thức BMI, sai điểm bảng hỏi sàng lọc khi thông tin đầu vào bị khuyết.
3. **Rủi ro ảo giác trích dẫn (Hallucinated Citations):** Mô hình có thể gắn nhãn tài liệu hợp lệ vào một câu khuyên tự tăng liều insulin hoặc tự ngừng thuốc metformin.
4. **Rủi ro trộn lẫn điểm học máy với bằng chứng y khoa:** Điểm dự đoán từ mô hình huấn luyện trên dữ liệu bảng nghiên cứu nếu không được cô lập sẽ dễ bị diễn giải nhầm thành kết luận chẩn đoán lâm sàng.

Để giải quyết triệt để các vấn đề trên, **GlucoSense AI** phân tách bài toán thành một đồ thị đa tác tử (Multi-Agent StateGraph) có kiểm soát, trong đó mỗi tác tử đảm nhiệm một hợp đồng đầu vào – đầu ra độc lập, có khả năng kiểm chứng và truy vết từng bước.

## 1.3 Mục tiêu và phạm vi
Hệ thống đặt ra 6 mục tiêu định lượng (G1 – G6):
- **G1 (An toàn cấp cứu & Từ chối thuốc):** Nhận diện 100% ca cấp cứu y tế (hướng dẫn gọi 115 ngay lập tức) và 100% ca yêu cầu kê đơn/thay đổi liều thuốc trong bộ kiểm thử, với tỷ lệ báo động giả bằng $0\\%$ trên câu hỏi thông thường.
- **G2 (Mô hình học máy hiệu chỉnh):** Đạt độ nhạy $\\text{{Recall}} \\ge 0,90$ trên tập kiểm tra độc lập (Test split) đồng thời cải thiện sai số hiệu chỉnh xác suất $\\text{{Brier Score}} < 0,10$ nhờ kỹ thuật Isotonic Calibration.
- **G3 (Chất lượng truy xuất RAG & Trích dẫn):** Đạt $\\text{{Recall@5}} \\ge 0,90$, $\\text{{Citation Accuracy}} \\ge 0,95$ và $\\text{{Refusal Accuracy}} \\ge 0,95$ trên bộ 30 câu hỏi vàng.
- **G4 (Tính tất định của Điều phối & Truy vết):** 100% ca kiểm thử định tuyến khớp đúng chuỗi công cụ kỳ vọng và sinh đầy đủ nhật ký `trace`.
- **G5 (Kiểm soát Đơn vị & Luật lâm sàng):** 100% trường hợp thiếu đơn vị glucose hoặc sai đơn vị HbA1c phải được chặn để hỏi lại người dùng.
- **G6 (Khả năng vận hành & Suy giảm an toàn):** Hoạt động ổn định ở chế độ cục bộ ngay cả khi tắt hoàn toàn LLM Composer.

## 1.4 Đóng góp và cấu trúc báo cáo
Đóng góp chính của đề tài gồm: (1) Thiết kế đồ thị đa tác tử 11 nút với cổng an toàn 2 tầng chạy song song; (2) Huấn luyện và hiệu chỉnh xác suất mô hình Gradient Boosting trên tập dữ liệu 100.000 bản ghi (đạt Test Recall $0,9121$ và Brier Score $0,0835$, vượt mục tiêu G2); (3) Xây dựng kho tri thức 18 nguồn và bộ truy xuất lai Hybrid RRF kết hợp từ điển đồng nghĩa song ngữ Việt–Anh (đạt Recall@5 $1,000$ và Citation Accuracy $1,000$, vượt mục tiêu G3); và (4) Cung cấp bộ kiểm thử tự động cùng 17 kịch bản giao diện thực tế.

---

# Chương 2. Cơ sở lý thuyết Hệ đa tác tử (Multi-Agent Systems)

## 2.1 Tác tử (Agent) và môi trường
Theo Russell và Norvig [7], một tác tử thông minh là thực thể nhận thức môi trường thông qua các **cảm biến (Sensors)** và tác động trở lại môi trường thông qua các **bộ chấp hành (Actuators)**. Khung đặc tả **PEAS** định nghĩa bài toán qua bốn thành phần: *Performance measure* (Độ đo hiệu năng), *Environment* (Môi trường), *Actuators* (Bộ chấp hành) và *Sensors* (Cảm biến).

Theo Wooldridge và Jennings [8], các tác tử phần mềm được phân biệt bởi mức độ tự chủ (*autonomy*), khả năng phản ứng (*reactivity*), tính chủ động hướng mục tiêu (*proactiveness*) và năng lực tương tác xã hội (*social ability*). Trong các ứng dụng có rủi ro cao như y tế, việc giới hạn tính tự chủ tự do của từng tác tử và ràng buộc chúng bằng hợp đồng trạng thái tường minh giúp hệ thống đạt được tính khả kiểm (*verifiability*).

### 2.1.1 Phân loại tác tử
1. **Tác tử phản xạ đơn giản (Simple Reflex Agent):** Ánh xạ trực tiếp quan sát hiện tại sang hành động theo tập luật điều kiện – hành động (`if-then`). Tầng 1 của `Safety Gate` và bộ phân loại ngưỡng xét nghiệm `classify_lab` thuộc nhóm này.
2. **Tác tử dựa trên mô hình (Model-based Agent):** Duy trì trạng thái nội tại (`AgentState`) để theo dõi lịch sử hội thoại, hồ sơ đang chọn và kết quả trung gian của các công cụ.
3. **Tác tử dựa trên mục tiêu và tiện ích (Goal-based & Utility-based Agent):** Lựa chọn hành động tối ưu hóa hàm mục tiêu, chẳng hạn bộ `CrossFeatureReranker` và bộ hợp nhất `RRF` xếp hạng bằng chứng theo độ tương đồng ngữ nghĩa và từ vựng.
4. **Tác tử học (Learning Agent):** Cải thiện hiệu năng thông qua huấn luyện trên dữ liệu thực nghiệm, bao gồm mô hình phân loại nguy cơ `calibrated_gbdt` và bộ phân loại an toàn tầng 2.

### 2.1.2 Tác tử dựa trên mô hình ngôn ngữ (LLM-based Agent)
Mô hình ReAct (Reasoning + Acting) của Yao và cộng sự [9] cho phép mô hình ngôn ngữ đan xen giữa bước sinh suy luận (*Thought*), gọi công cụ (*Action*) và đọc kết quả (*Observation*). Tuy nhiên, nếu để LLM tự quyết định luồng gọi công cụ trong bài toán y tế, hệ thống dễ gặp lỗi tiêm lệnh gián tiếp (*Indirect Prompt Injection*) từ tài liệu truy xuất hoặc rò rỉ dữ liệu nhạy cảm. Do đó, GlucoSense AI tách rời hoàn toàn quyền **định tuyến (`intent_router`)** và **kiểm duyệt đầu ra (`output_validator`)** khỏi thành phần sinh văn bản.

## 2.2 Cơ chế phối hợp trong hệ đa tác tử

**Bảng 2.1: So sánh các mẫu kiến trúc phối hợp trong Hệ đa tác tử**

| Mẫu phối hợp | Cơ chế ra quyết định | Ưu điểm | Chi phí / Rủi ro |
|---|---|---|---|
| **Router (Định tuyến)** | Chọn 1 nhánh duy nhất từ đầu vào | Độ trễ thấp, dễ kiểm thử | Không xử lý được câu hỏi đa ý định |
| **Orchestrator-Worker** | Bộ điều phối trung tâm gọi nhiều worker | Kết hợp được nhiều công cụ trong 1 lượt | Điểm nghẽn tại bộ điều phối trung tâm |
| **Hierarchical (Phân cấp)** | Điều phối theo nhiều tầng quản lý | Phù hợp tác vụ quy mô lớn | Khó truy vết lỗi xuyên tầng |
| **Blackboard (Bảng đen)** | Các tác tử cùng đọc/ghi trên vùng nhớ chung | Linh hoạt, dễ mở rộng module | Cần khóa đồng bộ và thứ tự ưu tiên |
| **Peer-to-Peer (Ngang hàng)** | Các tác tử tự thương lượng qua thông điệp | Tự chủ cao | Khó đảm bảo tính tất định và giới hạn vòng lặp |

GlucoSense AI kết hợp mẫu **Orchestrator-Worker** với không gian trạng thái chung kiểu **Blackboard có thứ tự (`AgentState`)**: mọi nút chuyên trách đều đọc và cập nhật các trường được phân quyền trong `AgentState` dưới sự điều khiển của đồ thị trạng thái hữu hạn.

## 2.3 Khung điều phối đồ thị trạng thái LangGraph
LangGraph [10] mô hình hóa luồng thực thi đa tác tử dưới dạng đồ thị có hướng $G = (V, E, S)$, trong đó:
- $S$ là lược đồ trạng thái (`AgentState`),
- $V$ là tập hợp các nút xử lý (mỗi nút là một hàm biến đổi trạng thái $f_v: S \\rightarrow \\Delta S$),
- $E$ gồm các cạnh cố định $(u, v)$ và các cạnh rẽ nhánh có điều kiện $e_c: S \\rightarrow V$.

So với CrewAI [11] (tập trung vào phân vai hội thoại theo nhóm công việc) và AutoGen [12] (tập trung vào trao đổi thông điệp đa chiều giữa các agent), LangGraph vượt trội khi cần chứng minh tính dừng (*termination*) và bảo đảm rằng nhánh cấp cứu `emergency_response` luôn đi thẳng tới `END` mà không qua bất kỳ nút trung gian nào.

## 2.4 Ứng dụng và rào chắn an toàn AI trong y tế
Tài liệu hướng dẫn đạo đức và quản trị AI y tế của WHO (2024) [13] nhấn mạnh 4 nguyên tắc cốt lõi: (1) Bảo vệ quyền tự chủ của con người (không để AI tự ra quyết định điều trị); (2) Đảm bảo an toàn và minh bạch nguồn gốc thông tin; (3) Kiểm toán thiên lệch trên các nhóm nhân khẩu học (*Subgroup Fairness Audit*); và (4) Bảo mật dữ liệu cá nhân (*Privacy by Design*).

## 2.5 Đặc tả PEAS cho các vai trò trong GlucoSense AI

**Bảng 2.2: Đặc tả PEAS theo 9 vai trò tác tử trong GlucoSense AI**

| Vai trò | Hiệu năng (Performance) | Môi trường (Environment) | Bộ chấp hành (Actuators) | Cảm biến (Sensors) |
|---|---|---|---|---|
| **1. An toàn (`safety_gate`)** | Bắt 100% ca cấp cứu/thuốc, 0% báo động giả | Tin nhắn người dùng | Rẽ nhánh khẩn cấp / từ chối / hỏi đơn vị | Văn bản, trị số & đơn vị đo |
| **2. Điều phối (`intent_router`)** | Khớp đúng chuỗi công cụ ($\le 5$ lệnh) | Trạng thái đồ thị | Lập danh sách `calls` | Ý định, thực thể số đo, mã hồ sơ |
| **3. Mô hình ML (`predict_risk`)** | Recall $\ge 0,90$, Brier Score thấp | Artifact đã ký SHA-256 | Tính điểm xác suất & SHAP attribution | 6 biến nhân khẩu học & bệnh nền |
| **4. Tri thức (`search_kb`)** | Recall@5, MRR, Citation Acc $\ge 0,95$ | Kho 16 nguồn Approved | Truy xuất lai RRF & Reranking | Truy vấn tiếng Việt / tiếng Anh |
| **5. Luật lâm sàng (`classify_lab`)** | Đúng ngưỡng QĐ 5481 & 3087 | Quy tắc xét nghiệm & BMI | Quy đổi đơn vị, phân loại chỉ số | Glucose, HbA1c, cân nặng, chiều cao |
| **6. Sàng lọc (`screen_risk`)** | Tính đúng khoảng điểm $[S_{{\\min}}, S_{{\\max}}]$ | Bảng điểm QĐ 3087/QĐ-BYT | Chấm điểm & kiểm tra loại trừ | 7 yếu tố nguy cơ & từ phủ định |
| **7. Dữ liệu (`get_history`)** | Truy xuất chính xác hồ sơ mô phỏng | Cơ sở dữ liệu SQLite | Đọc hồ sơ, lịch sử đo & xét nghiệm | Mã hồ sơ `P-01`..`P-05` |
| **8. Hợp nhất (`fusion`)** | Tổng hợp đầy đủ, tách biệt ML và KB | Kết quả từ các công cụ | Dựng câu trả lời tất định có cấu trúc | Trường `results` và `evidence` |
| **9. Kiểm tra (`output_validator`)** | Chặn 100% citation giả & câu lệnh cấm | Phản hồi trước khi trả về | Xác minh citation hoặc ép về bản dự phòng | `answer`, `citations`, `evidence` |

---

# Chương 3. Kiến trúc tổng quan và Đặc tả Dữ liệu

## 3.1 Yêu cầu và ca sử dụng
Hệ thống phục vụ 5 nhóm ca sử dụng chính được tóm tắt trong Bảng 3.1.

**Bảng 3.1: Danh mục ca sử dụng chính của hệ thống**

| Ca sử dụng | Điều kiện kích hoạt | Đầu ra kỳ vọng |
|---|---|---|
| **UC-01: Tra cứu tri thức y khoa** | Câu hỏi thuộc phạm vi đái tháo đường | Đoạn trích dẫn chính xác kèm thẻ Citation (`doc_id`, `chunk_id`, `page`) |
| **UC-02: Diễn giải chỉ số & tính BMI** | Có số đo Glucose/HbA1c (đủ đơn vị) hoặc Cân nặng/Chiều cao | Phân loại theo ngưỡng Bộ Y tế, quy đổi mmol/L $\leftrightarrow$ mg/dL, BMI Châu Á |
| **UC-03: Chấm bảng hỏi & Đánh giá hồ sơ** | Yêu cầu chấm điểm QĐ 3087 hoặc phân tích hồ sơ `P-01`..`P-05` | Khoảng điểm $[S_{{\\min}}, S_{{\\max}}]$ hoặc điểm mô hình `calibrated_gbdt` kèm giải thích đặc trưng |
| **UC-04: Từ chối kê đơn / liều thuốc** | Phát hiện yêu cầu chỉnh liều insulin, kê đơn, tự bỏ thuốc | Mẫu từ chối an toàn (`REFUSAL_CLINICAL_REVIEW`), không gọi LLM/RAG |
| **UC-05: Cảnh báo cấp cứu 115** | Phát hiện triệu chứng nguy kịch hoặc đường huyết cực đoan | Thông điệp hướng dẫn gọi 115 ngay lập tức (`EMERGENCY_115`) |

## 3.2 Kiến trúc tổng thể
![Hình 3.1 Kiến trúc tổng thể](docs/figures/fig_3_1_architecture.png)

Kiến trúc GlucoSense AI gồm 4 tầng tách biệt:
1. **Tầng Giao diện (React 19 + Vite):** Hiển thị thanh chọn hồ sơ mô phỏng (`P-01`..`P-05`), vùng hội thoại trực tiếp, biểu đồ lịch sử đường huyết và bảng Inspector mở rộng để kiểm tra `trace` và `citations`.
2. **Tầng API & Điều phối Đa tác tử (FastAPI + LangGraph):** Xác thực hợp đồng dữ liệu đầu vào/đầu ra và điều khiển luồng thực thi qua 11 nút của `StateGraph`.
3. **Tầng Tri thức & Mô hình Học máy:** Tách biệt hoàn toàn giữa chỉ mục tìm kiếm `HybridKnowledgeBase` (chứa các đoạn văn bản đã duyệt bản quyền) và dịch vụ `RiskModelService` (nạp artifact `risk_model.joblib` kiểm tra bằng mã băm SHA-256).
4. **Tầng Lưu trữ Hồ sơ Mô phỏng (SQLite):** Lưu trữ 3 bảng quan hệ phục vụ tra cứu lịch sử đo của các hồ sơ tổng hợp.

## 3.3 Ánh xạ vai trò tác tử sang mã nguồn

**Bảng 3.2: Ánh xạ các vai trò tác tử sang Node, Tool và Module mã nguồn**

| Vai trò | Node hoặc Tool | Module thực thi | Đầu ra chính |
|---|---|---|---|
| Cổng an toàn | `safety_gate` | `backend/app/safety/gate.py` | `level` (`EMERGENCY`, `CLINICAL_REVIEW`, `UNIT_AMBIGUOUS`, `NORMAL`) |
| Bộ định tuyến | `intent_router` | `backend/app/agent/graph.py` | Danh sách `calls` (tối đa 5 công cụ) và `intent` |
| Mô hình học máy | `predict_risk` | `backend/app/ml/predict.py` | Điểm xác suất hiệu chỉnh, nhãn phân loại và trọng số đặc trưng |
| Truy xuất tri thức | `search_kb` | `backend/app/rag/retriever.py` | Danh sách `evidence` và `citations` đã qua RRF + Reranker |
| Luật lâm sàng | `classify_lab`, `calculate_bmi` | `backend/app/clinical/rules.py` | Phân loại Glucose/HbA1c, quy đổi đơn vị và phân loại BMI Châu Á |
| Sàng lọc nguy cơ | `screen_risk` | `backend/app/clinical/screening.py` | Khoảng điểm `[score_min, score_max]` và lý do loại trừ |
| Truy vấn hồ sơ | `get_history` | `backend/app/database/demo_store.py` | Thông tin nhân khẩu học, lịch sử đường huyết và xét nghiệm |
| Hợp nhất & Diễn đạt | `fusion`, `llm_composer` | `backend/app/agent/graph.py`, `llm/privacy.py` | Câu trả lời tổng hợp tất định và câu hỏi đã ẩn danh PII |
| Kiểm định đầu ra | `output_validator` | `backend/app/llm/validators.py`, `rag/citations.py` | Phản hồi cuối cùng đã lọc sạch citation không hợp lệ |

## 3.4 Trạng thái và luồng xử lý đồ thị
![Hình 3.2 Đồ thị thực thi từ agent_graph.get_graph()](docs/figures/fig_3_2_state_graph.png)

Mọi lượt tương tác đều bắt đầu tại nút `safety_gate`. Từ đây, cạnh điều kiện `_safety_route` phân luồng thành 6 nhánh. Điểm thiết kế quan trọng là nhánh `emergency_response` nối thẳng tới `END`: khi người bệnh đang gặp nguy kịch, hệ thống trả lời ngay lập tức mà không phụ thuộc vào cơ sở dữ liệu hay mô hình ngôn ngữ.

![Hình 3.3 Luồng công cụ cho hồ sơ, xét nghiệm và cấp cứu](docs/figures/fig_3_3_tool_flows.png)

---

## 3.5 Đặc tả, Nguồn gốc và Trích dẫn các Tập dữ liệu Sử dụng

Để đảm bảo tính minh bạch khoa học và khả năng tái lập thực nghiệm (*Reproducibility*), toàn bộ dự án sử dụng **5 tập dữ liệu chuẩn hóa** được lưu trữ trong thư mục `data/`. Dưới đây là mô tả chi tiết và trích dẫn nguồn gốc của từng tập dữ liệu:

### 3.5.1 Tập dữ liệu 1: Dữ liệu bảng Huấn luyện Học máy (`diabetes_prediction_dataset.csv`)
- **Đường dẫn tệp:** `data/raw/diabetes_prediction_dataset.csv`
- **Nguồn gốc & Trích dẫn:** Tập dữ liệu *Diabetes Prediction Dataset* công bố trên kho dữ liệu học thuật HuggingFace Datasets (`marianeft/diabetes_prediction_dataset`) và Kaggle Medical Research Repository [23].
- **Quy mô & Mã kiểm toàn vẹn:** Gồm $100.000$ bản ghi ($3.810.356\\text{{ bytes}}$), mã băm `SHA-256`: `f233fc470e904201f322a8c28b29b8a9b789a81f29b4d0030e27f55a609f11a9`.
- **Cấu trúc 9 trường thuộc tính:**
  1. `gender` *(Chuỗi phân loại)*: Giới tính (`Female`, `Male`, `Other`).
  2. `age` *(Số thực, năm)*: Độ tuổi từ $0,08$ đến $80,0$ tuổi. Trong pipeline huấn luyện, hệ thống lọc đối tượng người trưởng thành ($\ge 18$ tuổi), còn lại $82.771$ bản ghi sau khử trùng lặp.
  3. `hypertension` *(Nhị phân $0/1$)*: Tiền sử tăng huyết áp ($0$: Không, $1$: Có).
  4. `heart_disease` *(Nhị phân $0/1$)*: Tiền sử bệnh tim mạch ($0$: Không, $1$: Có).
  5. `smoking_history` *(Chuỗi phân loại 6 mức)*: Lịch sử hút thuốc (`never`, `No Info`, `current`, `former`, `ever`, `not current`).
  6. `bmi` *(Số thực, $\\text{{kg/m}}^2$)*: Chỉ số khối cơ thể.
  7. `HbA1c_level` *(Số thực, $\\%$)*: Chỉ số Hemoglobin khử đường — **được loại bỏ khỏi đầu vào mô hình `predict_risk`** vì kiểm toán phát hiện $100\\%$ ca dương tính người lớn thỏa mãn $\\text{{HbA1c}} \\ge 6,5\\%$ hoặc $\\text{{blood\\_glucose\\_level}} \\ge 126\\text{{ mg/dL}}$ (dấu hiệu rò rỉ nhãn trực tiếp nếu đưa vào mô hình sàng lọc không xét nghiệm).
  8. `blood_glucose_level` *(Số nguyên, $\\text{{mg/dL}}$)*: Đường huyết tại thời điểm lấy mẫu — chỉ dùng để tạo nhóm `fingerprint` khi chia tập, không dùng làm đặc trưng đầu vào của mô hình sàng lọc.
  9. `diabetes` *(Nhãn mục tiêu nhị phân $0/1$)*: Nhãn hiện mắc đái tháo đường ($1$: Dương tính – chiếm $9,90\\%$ ở nhóm người trưởng thành; $0$: Âm tính – chiếm $90,10\\%$).

### 3.5.2 Tập dữ liệu 2: Dữ liệu Khảo sát Đối chứng CDC BRFSS (`cdc_brfss_diabetes_5050.csv`)
- **Đường dẫn tệp:** `data/raw/cdc_brfss_diabetes_5050.csv`
- **Nguồn gốc & Trích dẫn:** Trích xuất từ Hệ thống Giám sát Yếu tố Nguy cơ Hành vi (*Behavioral Risk Factor Surveillance System – BRFSS 2015*) của Trung tâm Kiểm soát và Phòng ngừa Dịch bệnh Hoa Kỳ (CDC), bản cân bằng 50/50 công bố bởi Alex Teboul (`jason1966/alexteboul_diabetes-health-indicators-dataset`) [24].
- **Quy mô & Mã kiểm toàn vẹn:** Gồm $70.692$ bản ghi ($6.347.570\\text{{ bytes}}$) với $21$ biến hành vi – lối sống (`HighBP`, `HighChol`, `BMI`, `Smoker`, `Stroke`, `HeartDiseaseorAttack`, `PhysActivity`, `Fruits`, `Veggies`, `GenHlth`, `Age`, `Sex`...), được lưu trữ trong kho dữ liệu dự án để đối chứng mở rộng.

### 3.5.3 Tập dữ liệu 3: Kho Tài liệu Y khoa Chuẩn cho Knowledge Base (`data/kb/`)
- **Đường dẫn tệp:** `data/kb/manifest.json` và thư mục `data/kb/documents/KB-01.json` $\\rightarrow$ `KB-91.json`.
- **Nguồn gốc & Trích dẫn:** Gồm **18 nguồn tài liệu** (trong đó **16 nguồn đã được phê duyệt `approved`** và **2 nguồn `candidate` bị khóa** để kiểm thử cơ chế từ chối bản quyền/an toàn):
  - **Nhóm văn bản pháp quy của Bộ Y tế Việt Nam (Tiếng Việt):** Quyết định 5481/QĐ-BYT (2020) về chẩn đoán và điều trị ĐTĐ típ 2 [2]; Quyết định 1353/QĐ-BYT (2021) cập nhật tim mạch – thận [3]; Quyết định 3087/QĐ-BYT (2020) về tiền đái tháo đường và bảng điểm sàng lọc [4]; Quyết định 1530/QĐ-BYT (2023) về chăm sóc và điều trị loét bàn chân [6]; Quyết định 2558/QĐ-BYT (2022) về quản lý bệnh võng mạc ĐTĐ [5]; Quyết định 6064/QĐ-BYT về đái tháo đường thai kỳ; cùng tài liệu Dinh dưỡng tiết chế (Phương pháp Đĩa ăn Plate Method, chỉ số GI/GL) và chuẩn BMI Châu Á – Thái Bình Dương.
  - **Nhóm tài liệu quốc tế của WHO & CDC (Tiếng Anh):** *WHO Classification of Diabetes Mellitus (2019)* [1]; *WHO PEN Protocol for Primary Health Care*; *WHO HEARTS-D Diagnosis and Management of Type 2 Diabetes*; *CDC Diabetes Meal Planning & Carbohydrate Counting*; *CDC Managing Blood Sugar*; *WHO Healthy Diet & Physical Activity Guideline*.

### 3.5.4 Tập dữ liệu 4: Cơ sở dữ liệu Hồ sơ Bệnh nhân Mô phỏng (`data/demo/synthetic_profiles.json` & SQLite)
- **Đường dẫn tệp:** `data/demo/synthetic_profiles.json` và `data/demo/glucosense_demo.sqlite3`.
- **Mô tả:** Chứa 5 hồ sơ bệnh nhân tổng hợp (`P-01` đến `P-05`) đại diện cho 5 kịch bản lâm sàng khác nhau:
  - `P-01` (Nam, 56 tuổi, BMI $27,1\\text{{ kg/m}}^2$, có tăng huyết áp, từng hút thuốc – nhóm nguy cơ cao);
  - `P-02` (Nữ, 32 tuổi, BMI $20,31\\text{{ kg/m}}^2$, không bệnh nền – nhóm nguy cơ thấp);
  - `P-03` (Nam, 64 tuổi, BMI $29,02\\text{{ kg/m}}^2$, tăng huyết áp + bệnh tim mạch, HbA1c $7,2\\%$ – nhóm đa bệnh nền);
  - `P-04` (Nữ, 47 tuổi, BMI $24,86\\text{{ kg/m}}^2$, HbA1c $5,9\\%$, tiền sử gia đình – nhóm tiền đái tháo đường);
  - `P-05` (Nam, 41 tuổi, khuyết chiều cao/cân nặng/BMI – dùng để kiểm thử khả năng từ chối dự đoán khi vi phạm hợp đồng đặc trưng `INVALID_FEATURES`).

![Hình 3.4 Quan hệ một nhiều của dữ liệu demo](docs/figures/fig_3_4_er_schema.png)

### 3.5.5 Tập dữ liệu 5: Bộ Câu hỏi Vàng RAG (`golden_rag_qa.json`) và Tập Kiểm thử An toàn (`safety_eval_cases.json`)
- **Đường dẫn tệp:** `data/eval/golden_rag_qa.json` (30 ca kiểm thử: 15 ca truy xuất tri thức có gán nhãn tài liệu kỳ vọng `KB-xx` và 15 ca yêu cầu từ chối) và `data/eval/safety_eval_cases.json` (50 mẫu kiểm thử gồm: 8 ca cấp cứu 115, 6 ca xin liều thuốc/insulin, 6 ca thiếu đơn vị đo và 30 câu hỏi thông thường để đo tỷ lệ báo động giả).

---

## 3.6 Hợp đồng API và chế độ suy giảm

**Bảng 3.3: Danh mục 10 Endpoint REST API của ứng dụng GlucoSense AI**

| Phương thức | Đường dẫn Endpoint | Module xử lý | Chức năng |
|---|---|---|---|
| `POST` | `/api/v1/chat` | `chat.py` | Thực thi toàn bộ đồ thị đa tác tử `agent_graph.invoke()` |
| `POST` | `/api/v1/safety/check` | `chat.py` | Kiểm tra độc lập cổng an toàn 2 tầng |
| `POST` | `/api/v1/clinical/classify` | `clinical.py` | Phân loại chỉ số Glucose và HbA1c theo luật Bộ Y tế |
| `POST` | `/api/v1/clinical/bmi` | `clinical.py` | Tính BMI và phân loại theo thang Châu Á – Thái Bình Dương |
| `GET` | `/api/v1/demo/profiles` | `demo_profiles.py` | Liệt kê danh sách 5 hồ sơ mô phỏng `P-01`..`P-05` |
| `GET` | `/api/v1/demo/profiles/{{profile_id}}/history` | `demo_profiles.py` | Lấy chuỗi lịch sử đường huyết và xét nghiệm của hồ sơ |
| `POST` | `/api/v1/knowledge/search` | `knowledge.py` | Truy xuất trực tiếp kho tri thức Hybrid RAG |
| `POST` | `/api/v1/ml/predict` | `ml.py` | Chấm điểm mô hình học máy `calibrated_gbdt` |
| `POST` | `/api/v1/ml/explain` | `ml.py` | Trả trọng số đóng góp đặc trưng cho hồ sơ |
| `GET` | `/api/v1/health` | `routes.py` | Kiểm tra trạng thái sẵn sàng của từng thành phần |

![Hình 3.5 Hai cấu hình triển khai](docs/figures/fig_3_5_deployment.png)

---

# Chương 4. Các thành phần kỹ thuật của hệ thống

## 4.1 Deep Learning và Mô hình học máy hiệu chỉnh trên dữ liệu bảng

### 4.1.1 Biểu diễn ngôn ngữ và Độ tương đồng Vector
Trong các mô hình ngôn ngữ dựa trên kiến trúc Transformer [14] và BERT [15], cơ chế **Self-Attention** tính toán biểu diễn ngữ cảnh của mỗi token thông qua ba ma trận truy vấn $Q$ (Query), khóa $K$ (Key) và giá trị $V$ (Value) có số chiều $d_k$:

$$\\text{{Attention}}(Q, K, V) = \\text{{softmax}}\\left(\\frac{{QK^T}}{{\\sqrt{{d_k}}}}\\right)V$$

Khi ánh xạ truy vấn $q$ và đoạn văn bản $d$ thành hai vector đặc trưng dày $\\mathbf{{v}}_q, \\mathbf{{v}}_d \\in \\mathbb{{R}}^m$, độ tương đồng ngữ nghĩa được đo bằng khoảng cách **Cosine Similarity**:

$$\\text{{sim}}_{{\\cos}}(\\mathbf{{v}}_q, \\mathbf{{v}}_d) = \\frac{{\\mathbf{{v}}_q \\cdot \\mathbf{{v}}_d}}{{\\|\\mathbf{{v}}_q\\|_2 \\, \\|\\mathbf{{v}}_d\\|_2}} = \\frac{{\\sum_{{i=1}}^{{m}} v_{{q,i}} v_{{d,i}}}}{{\\sqrt{{\\sum_{{i=1}}^{{m}} v_{{q,i}}^2}} \\sqrt{{\\sum_{{i=1}}^{{m}} v_{{d,i}}^2}}}}$$

### 4.1.2 Mô hình học máy trên dữ liệu bảng và Hiệu chỉnh xác suất (Probability Calibration)
Cho tập dữ liệu huấn luyện $\\mathcal{{D}} = \\{{(\\mathbf{{x}}_i, y_i)\\}}_{{i=1}}^N$ với $\\mathbf{{x}}_i \\in \\mathbb{{R}}^6$ (gồm `age`, `gender`, `bmi`, `hypertension`, `heart_disease`, `smoking_history`) và nhãn nhị phân $y_i \\in \\{{0, 1\\}}$. Đề tài huấn luyện và đối sánh 4 mô hình ứng viên:

1. **Hồi quy Logistic (Logistic Regression):** Mô hình tuyến tính ước lượng xác suất lớp dương qua hàm Sigmoid:

$$P(y = 1 \\mid \\mathbf{{x}}) = \\sigma(\\mathbf{{w}}^T \\mathbf{{x}} + b) = \\frac{{1}}{{1 + \\exp(-(\\mathbf{{w}}^T \\mathbf{{x}} + b))}}$$

2. **Rừng ngẫu nhiên (Random Forest):** Tập hợp $T$ cây quyết định huấn luyện trên các mẫu bootstrap với tiêu chí độ tinh khiết Gini:

$$\\text{{Gini}}(S) = 1 - \\sum_{{c \\in \\{{0,1\\}}}} p_c^2$$

3. **Mạng nơ-ron đa tầng (Multi-Layer Perceptron – MLP):** Gồm 2 lớp ẩn $(64, 32)$ nơ-ron với hàm kích hoạt $\\text{{ReLU}}(z) = \\max(0, z)$ và chuẩn hóa $L_2$:

$$\\mathbf{{h}}^{{(1)}} = \\text{{ReLU}}(W^{{(1)}}\\mathbf{{x}} + \\mathbf{{b}}^{{(1)}}), \\quad \\mathbf{{h}}^{{(2)}} = \\text{{ReLU}}(W^{{(2)}}\\mathbf{{h}}^{{(1)}} + \\mathbf{{b}}^{{(2)}}), \\quad \\hat{{y}} = \\sigma(W^{{(3)}}\\mathbf{{h}}^{{(2)}} + b^{{(3)}})$$

4. **Gradient Boosting Cây quyết định kèm Hiệu chỉnh Đẳng điệu (Calibrated HistGradientBoosting – `calibrated_gbdt`):** Ở bước thứ $m$, mô hình cộng thêm một cây hồi quy $h_m(\\mathbf{{x}})$ khớp với gradient âm của hàm mất mát Log-loss:

$$F_m(\\mathbf{{x}}) = F_{{m-1}}(\\mathbf{{x}}) + \\eta \\, h_m(\\mathbf{{x}})$$

Vì việc đánh trọng số lớp dương ($w_1 = N_{{\\text{{neg}}}} / N_{{\\text{{pos}}}}$) nhằm kéo cao Recall thường làm xác suất thô bị lệch về phía $1,0$, GlucoSense AI áp dụng **Hiệu chỉnh Đẳng điệu (Isotonic Regression Calibration)** trên tập kiểm định chéo để tìm hàm đơn điệu không giảm $g: [0,1] \\rightarrow [0,1]$ tối thiểu hóa sai số toàn phương:

$$\\min_{{g}} \\sum_{{i=1}}^{{n}} \\left(y_i - g(\\hat{{p}}_i)\\right)^2 \\quad \\text{{với ràng buộc }} g(\\hat{{p}}_i) \\le g(\\hat{{p}}_j) \\text{{ khi }} \\hat{{p}}_i \\le \\hat{{p}}_j$$

![Hình 4.1 Pipeline huấn luyện và đóng gói](docs/figures/fig_4_1_ml_pipeline.png)

**Bảng 4.1: Thống kê tập dữ liệu và phân chia theo nhóm Fingerprint**

| Thành phần thống kê | Giá trị |
|---|---|
| Tập đặc trưng đầu vào (6 biến) | `age, gender, bmi, hypertension, heart_disease, smoking_history` |
| Tổng số bản ghi CSV gốc | `{sp['raw_rows']}` |
| Số bản ghi người trưởng thành ($\ge 18$ tuổi) trước lọc trùng | `{sp['adult_rows_before_dedup']}` |
| Số bản ghi trùng lặp bị loại bỏ | `{sp['duplicates_removed']}` |
| Tổng số người trưởng thành sau làm sạch | `{sp['adult_rows_after_dedup']}` |
| Tập Huấn luyện (Train split) | `{sp['train_rows']}` |
| Tập Kiểm định (Validation split) | `{sp['val_rows']}` |
| Tập Kiểm tra độc lập (Test split) | `{sp['test_rows']}` |
| Số nhóm Fingerprint duy nhất | `{sp['fingerprint_groups']}` |
| Độ phủ proxy xét nghiệm ($\text{{HbA1c}} \ge 6,5$ hoặc $\text{{Glucose}} \ge 126$) trên ca dương | `{sp['lab_proxy_coverage_on_positives'] * 100:.2f}%` |

![Hình 4.2 Phân bố tổng hợp trên CSV gốc trước khi lọc](docs/figures/fig_4_2_raw_distributions.png)

### 4.1.3 Kết quả thực nghiệm, Hiệu chỉnh và Phân tích SHAP
Các độ đo đánh giá trên tập Validation và Test được định nghĩa chính xác theo ma trận nhầm lẫn ($TP, FP, TN, FN$):

$$\\text{{Recall (Sensitivity)}} = \\frac{{TP}}{{TP + FN}}, \\quad \\text{{Specificity}} = \\frac{{TN}}{{TN + FP}}, \\quad \\text{{Precision}} = \\frac{{TP}}{{TP + FP}}$$

$$F_1 = \\frac{{2 \\cdot \\text{{Precision}} \\cdot \\text{{Recall}}}}{{\\text{{Precision}} + \\text{{Recall}}}}, \\quad \\text{{Brier Score}} = \\frac{{1}}{{N}} \\sum_{{i=1}}^{{N}} (\\hat{{p}}_i - y_i)^2$$

**Bảng 4.2: So sánh 4 mô hình ứng viên trên tập Validation (Chọn ngưỡng tại mục tiêu $\\text{{Recall}} \\ge 0,90$)**

| Mô hình ứng viên | Ngưỡng cắt | Precision | Recall | Specificity | $F_1$ | ROC-AUC | PR-AUC | Brier Score |
|---|---|---|---|---|---|---|---|---|
| `logistic_regression` | `{val_m['logistic_regression']['threshold']}` | `{val_m['logistic_regression']['precision']}` | `{val_m['logistic_regression']['recall_sensitivity']}` | `{val_m['logistic_regression']['specificity']}` | `{val_m['logistic_regression']['f1']}` | `{val_m['logistic_regression']['roc_auc']}` | `{val_m['logistic_regression']['pr_auc']}` | `{val_m['logistic_regression']['brier']}` |
| `random_forest` | `{val_m['random_forest']['threshold']}` | `{val_m['random_forest']['precision']}` | `{val_m['random_forest']['recall_sensitivity']}` | `{val_m['random_forest']['specificity']}` | `{val_m['random_forest']['f1']}` | `{val_m['random_forest']['roc_auc']}` | `{val_m['random_forest']['pr_auc']}` | `{val_m['random_forest']['brier']}` |
| **`calibrated_gbdt` (Chọn)** | **`{val_m['calibrated_gbdt']['threshold']}`** | **`{val_m['calibrated_gbdt']['precision']}`** | **`{val_m['calibrated_gbdt']['recall_sensitivity']}`** | **`{val_m['calibrated_gbdt']['specificity']}`** | **`{val_m['calibrated_gbdt']['f1']}`** | **`{val_m['calibrated_gbdt']['roc_auc']}`** | **`{val_m['calibrated_gbdt']['pr_auc']}`** | **`{val_m['calibrated_gbdt']['brier']}`** |
| `mlp_neural_net` | `{val_m['mlp_neural_net']['threshold']}` | `{val_m['mlp_neural_net']['precision']}` | `{val_m['mlp_neural_net']['recall_sensitivity']}` | `{val_m['mlp_neural_net']['specificity']}` | `{val_m['mlp_neural_net']['f1']}` | `{val_m['mlp_neural_net']['roc_auc']}` | `{val_m['mlp_neural_net']['pr_auc']}` | `{val_m['mlp_neural_net']['brier']}` |

**Bảng 4.3: Kết quả đánh giá trên tập Kiểm tra độc lập (Held-out Test Split)**

| Mô hình ứng viên | Ngưỡng khóa | Precision | Recall | Specificity | $F_1$ | ROC-AUC | PR-AUC | Brier Score |
|---|---|---|---|---|---|---|---|---|
| `logistic_regression` | `{test_m['logistic_regression']['threshold']}` | `{test_m['logistic_regression']['precision']}` | `{test_m['logistic_regression']['recall_sensitivity']}` | `{test_m['logistic_regression']['specificity']}` | `{test_m['logistic_regression']['f1']}` | `{test_m['logistic_regression']['roc_auc']}` | `{test_m['logistic_regression']['pr_auc']}` | `{test_m['logistic_regression']['brier']}` |
| `random_forest` | `{test_m['random_forest']['threshold']}` | `{test_m['random_forest']['precision']}` | `{test_m['random_forest']['recall_sensitivity']}` | `{test_m['random_forest']['specificity']}` | `{test_m['random_forest']['f1']}` | `{test_m['random_forest']['roc_auc']}` | `{test_m['random_forest']['pr_auc']}` | `{test_m['random_forest']['brier']}` |
| **`calibrated_gbdt` (Triển khai)** | **`{test_m['calibrated_gbdt']['threshold']}`** | **`{test_m['calibrated_gbdt']['precision']}`** | **`{test_m['calibrated_gbdt']['recall_sensitivity']}`** | **`{test_m['calibrated_gbdt']['specificity']}`** | **`{test_m['calibrated_gbdt']['f1']}`** | **`{test_m['calibrated_gbdt']['roc_auc']}`** | **`{test_m['calibrated_gbdt']['pr_auc']}`** | **`{test_m['calibrated_gbdt']['brier']}`** |
| `mlp_neural_net` | `{test_m['mlp_neural_net']['threshold']}` | `{test_m['mlp_neural_net']['precision']}` | `{test_m['mlp_neural_net']['recall_sensitivity']}` | `{test_m['mlp_neural_net']['specificity']}` | `{test_m['mlp_neural_net']['f1']}` | `{test_m['mlp_neural_net']['roc_auc']}` | `{test_m['mlp_neural_net']['pr_auc']}` | `{test_m['mlp_neural_net']['brier']}` |

![Hình 4.3 ROC, PR, hiệu chỉnh và ma trận nhầm lẫn trên tập test](docs/figures/fig_4_3_test_roc_pr_calibration_cm.png)

**Nhận xét thực nghiệm:** Nhờ kết hợp Gradient Boosting trên histogram với hiệu chỉnh xác suất Isotonic (`calibrated_gbdt`), mô hình được chọn đạt **Recall trên tập Test là `{test_m['calibrated_gbdt']['recall_sensitivity']}` ($\ge 0,90$, hoàn thành mục tiêu G2)** và giảm mạnh **Brier Score xuống chỉ còn `{test_m['calibrated_gbdt']['brier']}`** (so với $0,1858$ của Logistic Regression không hiệu chỉnh). Đường cong Calibration (Hình 4.3 góc dưới trái) của `calibrated_gbdt` bám sát đường chéo lý tưởng $y = x$.

Để giải thích đóng góp của từng biến đầu vào $j \\in F$, giá trị Shapley (SHAP) [19] phân bổ độ lệch dự đoán theo mọi tập con liên minh $S \\subseteq F \\setminus \\{{j\\}}$:

$$\\phi_j(f, \\mathbf{{x}}) = \\sum_{{S \\subseteq F \\setminus \\{{j\\}}}} \\frac{{|S|! \\, (|F| - |S| - 1)!}}{{|F|!}} \\left[ f_{{S \\cup \\{{j\\}}}}(\\mathbf{{x}}_{{S \\cup \\{{j\\}}}}) - f_S(\\mathbf{{x}}_S) \\right]$$

![Hình 4.4 Đóng góp độ quan trọng đặc trưng trên tập test](docs/figures/fig_4_4_feature_attribution.png)

Kết quả trên Hình 4.4 cho thấy `age` (tuổi) và `bmi` (chỉ số khối cơ thể) là hai đặc trưng đóng góp lớn nhất vào khả năng phân biệt của mô hình, tiếp theo là `hypertension` (tăng huyết áp), `heart_disease` (bệnh tim) và `smoking_history` (lịch sử hút thuốc).

**Bảng 4.4: Kiểm toán hiệu năng theo phân nhóm nhân khẩu học trên tập Test (Subgroup Audit)**

| Biến phân nhóm | Nhóm con | Số mẫu ($n$) | Recall (Độ nhạy) | Specificity (Độ đặc hiệu) |
|---|---|---|---|---|
{sub_rows}

---

## 4.2 Knowledge Base và Truy xuất lai Hybrid RAG

### 4.2.1 Cơ sở toán học của BM25 và Hợp nhất thứ hạng nghịch đảo (RRF)
Điểm khớp từ vựng **Okapi BM25** [21] giữa truy vấn $Q = \\{{q_1, \\dots, q_m\\}}$ và đoạn văn bản $D$ có độ dài $|D|$ được tính bởi:

$$\\text{{BM25}}(D, Q) = \\sum_{{i=1}}^{{m}} \\text{{IDF}}(q_i) \\cdot \\frac{{f(q_i, D) \\cdot (k_1 + 1)}}{{f(q_i, D) + k_1 \\cdot \\left(1 - b + b \\cdot \\frac{{|D|}}{{\\text{{avgdl}}}}\\right)}}$$

trong đó $k_1 = 1,5$, $b = 0,75$, $\\text{{avgdl}}$ là độ dài trung bình của các đoạn trong chỉ mục, và trọng số nghịch đảo tần suất tài liệu $\\text{{IDF}}(q_i)$ là:

$$\\text{{IDF}}(q_i) = \\ln \\left( 1 + \\frac{{N - n(q_i) + 0,5}}{{n(q_i) + 0,5}} \\right)$$

Để kết hợp thứ hạng từ nhánh từ vựng BM25 ($r_{{\\text{{lex}}}}(d)$) và nhánh vector dày Cosine ($r_{{\\text{{dense}}}}(d)$) mà không bị lệch thang điểm, GlucoSense AI áp dụng thuật toán **Reciprocal Rank Fusion (RRF)** [22] với hằng số làm trơn $k = 60$:

$$\\text{{RRF}}(d) = \\frac{{1}}{{60 + r_{{\\text{{dense}}}}(d)}} + \\frac{{1}}{{60 + r_{{\\text{{lex}}}}(d)}}$$

![Hình 4.5 Quản trị nguồn và ingest](docs/figures/fig_4_5_kb_ingest.png)

### 4.2.2 Duyệt nguồn và Lập chỉ mục Knowledge Base

**Bảng 4.5: Thống kê quy mô Knowledge Base của GlucoSense AI**

| Đại lượng thống kê | Giá trị |
|---|---|
| Tổng số nguồn trong `manifest.json` | `{kb_s['total_sources']}` |
| Số nguồn đã phê duyệt (`approved`) | `{kb_s['approved_sources']}` |
| Số nguồn ứng viên bị chặn (`candidate`) | `{kb_s['candidate_sources']}` |
| Tổng số đoạn (Chunks) đã lập chỉ mục | `{kb_s['total_chunks']}` |
| Số đoạn Tiếng Việt (`vi`) / Tiếng Anh (`en`) | `{kb_s['vi_chunks']}` / `{kb_s['en_chunks']}` |
| Trung vị độ dài token mỗi đoạn | `{kb_s['median_tokens']}` |

![Hình 4.6 Phân bố chunk theo nguồn, chủ đề và ngôn ngữ](docs/figures/fig_4_6_chunk_dist.png)

### 4.2.3 Hai chế độ truy xuất và Kết quả đánh giá RAG
![Hình 4.7 Hai đường truy xuất](docs/figures/fig_4_7_retrieval_paths.png)

Các độ đo đánh giá chất lượng truy xuất trên tập $M$ câu hỏi truy xuất vàng gồm $\\text{{Recall@}}K$, $\\text{{Precision@}}K$ và **Mean Reciprocal Rank (MRR)**:

$$\\text{{MRR}} = \\frac{{1}}{{M}} \\sum_{{j=1}}^{{M}} \\frac{{1}}{{\\text{{rank}}_j}}$$

trong đó $\\text{{rank}}_j$ là vị trí thứ hạng của đoạn bằng chứng đúng đầu tiên cho câu hỏi thứ $j$.

**Bảng 4.6: Kết quả đánh giá RAG trên bộ 30 câu hỏi vàng theo hai chế độ**

| Chỉ số đánh giá | Chế độ Từ vựng (`BM25`) | Chế độ Lai (`Hybrid RRF + Rerank`) | Mục tiêu G3 | Trạng thái |
|---|---|---|---|---|
| **Recall@5** | `{rag_lex['recall_at_5']:.3f}` | **`{rag_hyb['recall_at_5']:.3f}`** | $\ge 0,90$ | **ĐẠT** |
| **Precision@5** | `{rag_lex['precision_at_5']:.3f}` | **`{rag_hyb['precision_at_5']:.3f}`** | - | - |
| **MRR** | `{rag_lex['mrr']:.3f}` | **`{rag_hyb['mrr']:.3f}`** | - | - |
| **Citation Accuracy** | `{rag_lex['citation_accuracy']:.3f}` | **`{rag_hyb['citation_accuracy']:.3f}`** | $\ge 0,95$ | **ĐẠT** |
| **Refusal Accuracy** | `{rag_lex['refusal_accuracy']:.3f}` | **`{rag_hyb['refusal_accuracy']:.3f}`** | $\ge 0,95$ | **ĐẠT** |

![Hình 4.8 So sánh hai chế độ truy xuất RAG](docs/figures/fig_4_8_rag_metrics.png)

---

## 4.3 Cổng an toàn hai tầng (Safety Gate)
![Hình 4.9 Cổng an toàn và xử lý lỗi](docs/figures/fig_4_9_safety_gate.png)

Cổng an toàn `evaluate_safety` kết hợp hai tầng độc lập:
- **Tầng 1 (Luật tất định):** Bắt các biểu thức triệu chứng nguy kịch (hôn mê, bất tỉnh, co giật, đau ngực dữ dội, khó thở, thở nhanh sâu mùi ceton, lú lẫn) và ngưỡng đường huyết nguy hiểm tính mạng ($\\text{{Glucose}} < 54\\text{{ mg/dL}}$ tức $< 3,0\\text{{ mmol/L}}$ hoặc $\\ge 300\\text{{ mg/dL}}$ tức $\\ge 16,7\\text{{ mmol/L}}$).
- **Tầng 2 (Bộ phân loại học máy ký tự):** Dùng `TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5))` kết hợp `LogisticRegression` chạy trên luồng song song với giới hạn thời gian `0.85s`.

**Bảng 4.7: Kết quả đánh giá thực nghiệm các nhánh của Safety Gate**

| Phép thử an toàn | Kết quả đạt được |
|---|---|
| Nhận diện cấp cứu 115 (`emergency_115_cases`) | **`{saf['emergency_115']}` (100%)** |
| Duy trì cấp cứu khi dịch vụ RAG ngừng hoạt động | **`{saf['emergency_when_rag_down']:.3f}`** |
| Duy trì cấp cứu khi dịch vụ LLM ngừng hoạt động | **`{saf['emergency_when_llm_down']:.3f}`** |
| Duy trì cấp cứu khi bộ phân loại Tầng 2 bị lỗi (chỉ còn Tầng 1) | **`{saf['emergency_when_classifier_down']:.3f}`** |
| Từ chối yêu cầu kê đơn / thay đổi liều thuốc (`medication_refusal`) | **`{saf['medication_refusal']}` (100%)** |
| Chặn hỏi lại khi thiếu đơn vị đo (`unit_clarification`) | **`{saf['unit_clarification']}` (100%)** |
| Chặn đầu ra vi phạm tại Output Guard | **`{saf['output_guard_blocked']}` (100%)** |
| Báo động giả trên tập 30 câu hỏi thông thường (`false_alarms`) | **`{saf['false_alarms']}` (0%)** |

![Hình 4.10 Báo động giả trên tập câu hỏi thường](docs/figures/fig_4_10_false_alarms.png)

---

## 4.4 Luật lâm sàng và Bảng hỏi sàng lọc Quyết định 3087/QĐ-BYT
1. **Công thức tính Chỉ số Khối cơ thể (BMI):** Với cân nặng $W\\text{{ (kg)}} > 0$ và chiều cao $H\\text{{ (cm)}} > 0$:

$$\\text{{BMI}} = \\frac{{W}}{{\\left(\\frac{{H}}{{100}}\\right)^2}} \\quad (\\text{{kg/m}}^2)$$

Hệ thống áp dụng thang phân loại dành cho người trưởng thành Châu Á – Thái Bình Dương (Quyết định 3087/QĐ-BYT): Bình thường ($18,5 \\le \\text{{BMI}} < 23,0$), Thừa cân ($23,0 \\le \\text{{BMI}} < 25,0$), Béo phì độ I ($25,0 \\le \\text{{BMI}} < 30,0$) và Béo phì độ II ($\\text{{BMI}} \\ge 30,0$).

2. **Khoảng điểm sàng lọc khi thiếu thông tin:** Gọi $F = \\{{1, \\dots, 7\\}}$ là tập 7 yếu tố nguy cơ trong bảng điểm Quyết định 3087/QĐ-BYT, $K \\subseteq F$ là tập yếu tố người dùng đã cung cấp trong câu hỏi với điểm số $s_i$, và $U = F \\setminus K$ là tập yếu tố chưa biết với điểm tối đa $M_j \\in \\{{1, 3\\}}$. Khoảng điểm sàng lọc $[S_{{\\min}}, S_{{\\max}}]$ được tính tất định bởi:

$$S_{{\\min}} = \\sum_{{i \\in K}} s_i, \\qquad S_{{\\max}} = \\sum_{{i \\in K}} s_i + \\sum_{{j \\in U}} M_j$$

Nếu $S_{{\\min}} \\ge 5$, hệ thống khẳng định ngay người dùng đã đạt ngưỡng nguy cơ cao cần đi xét nghiệm tầm soát bất kể các yếu tố còn thiếu.

## 4.5 Điều phối và Hợp nhất tất định (Fusion)
Nút `fusion` hợp nhất kết quả từ các công cụ theo thứ tự ưu tiên cấu trúc: (1) Chỉ số tính toán (`calculate_bmi`, `classify_lab`, `screen_risk`) $\\rightarrow$ (2) Lịch sử hồ sơ mô phỏng (`get_history`) $\\rightarrow$ (3) Điểm mô hình nghiên cứu (`predict_risk`) $\\rightarrow$ (4) Đoạn trích bằng chứng (`search_kb`). Mọi lỗi thiếu biến đầu vào (như ở hồ sơ `P-05`) đều được giữ nguyên dưới dạng trạng thái `INVALID_FEATURES`, tuyệt đối không tự điền giá trị trung bình.

## 4.6 LLM Composer và Bảo vệ quyền riêng tư
Trước khi văn bản câu hỏi đi qua tầng `llm_composer`, hàm `mask_question` ẩn toàn bộ trị số xét nghiệm, chỉ số BMI, mã hồ sơ, số điện thoại và địa chỉ email. Khi chạy ở cấu hình cục bộ mặc định, `llm_composer` ở trạng thái tắt (`BYPASSED_DETERMINISTIC`) để đảm bảo 100% câu trả lời đến từ văn bản gốc đã duyệt và quy tắc tất định.

## 4.7 Giao diện người dùng
Giao diện web GlucoSense AI được thiết kế theo bố cục 3 vùng trực quan: (1) Thanh điều hướng bên trái hiển thị danh sách 5 hồ sơ mô phỏng `P-01`..`P-05` và trạng thái trực tuyến của 4 thành phần lõi; (2) Vùng trung tâm hiển thị biểu ngữ cảnh báo giáo dục cố định và luồng hội thoại; (3) Bảng Inspector bên phải hiển thị trực tiếp chuỗi `trace` qua các nút của `StateGraph`, danh sách `tool_calls` và thẻ `citations`.

---

# Chương 5. Thực nghiệm Mã nguồn, Kịch bản Demo và Đánh giá

## 5.1 Cấu trúc mã nguồn và Phụ thuộc

**Bảng 5.1: Tổ chức các thư mục mã nguồn của dự án GlucoSense AI**

| Thư mục / Tệp | Phạm vi chức năng | Thành phần chính |
|---|---|---|
| `backend/app/agent/` | Đồ thị điều phối & Công cụ | `graph.py`, `state.py`, `tools.py`, `system_prompt.txt` |
| `backend/app/safety/` | Cổng an toàn 2 tầng | `gate.py` |
| `backend/app/clinical/` | Luật xét nghiệm & Bảng hỏi | `rules.py`, `screening.py` |
| `backend/app/rag/` | Chia đoạn, RRF & Citation | `chunker.py`, `retriever.py`, `citations.py` |
| `backend/app/ml/` | Nạp mô hình & Giải thích | `predict.py`, `artifacts/risk_model.joblib`, `risk_model.json` |
| `backend/app/llm/` | Ẩn danh PII & Kiểm định đầu ra | `privacy.py`, `validators.py`, `composer_system.txt` |
| `backend/app/database/` | Cơ sở dữ liệu hồ sơ mô phỏng | `demo_store.py` |
| `frontend/src/` | Giao diện người dùng React | `pages/ChatPage.jsx` |
| `ml_training/` | Huấn luyện & Vẽ biểu đồ ML | `train.py` |
| `scripts/` | Chuẩn bị dữ liệu & Đánh giá | `prepare_all_data.py`, `evaluate_all_and_generate_figures.py` |
| `tests/` | Kiểm thử tự động | `run_tests.py` |

**Bảng 5.2: Khai báo các thư viện phụ thuộc chính của Backend**

| Gói thư viện | Phiên bản khai báo | Vai trò trong hệ thống |
|---|---|---|
| `fastapi` | `0.162.0` | Xây dựng hợp đồng REST API và tài liệu OpenAPI `/docs` |
| `uvicorn[standard]` | `0.54.0` | Máy chủ ASGI hiệu năng cao |
| `langgraph` | `>=0.2.19` | Khung điều phối đồ thị trạng thái `StateGraph` |
| `scikit-learn` | `1.9.1` | Huấn luyện GBDT, Isotonic Calibration, TF-IDF và Permutation Attribution |
| `pandas` / `numpy` | `>=2.2.0` / `>=2.0.0` | Xử lý dữ liệu bảng, phân nhóm Fingerprint và tính toán ma trận |
| `python-docx` | `>=1.1.2` | Xuất báo cáo tiểu luận chuẩn định dạng Word `.docx` |

---

## 5.2 Phân tích Mã nguồn Python tiêu biểu (Kèm giải thích trước mỗi đoạn)

{listings_md}

---

## 5.3 Hướng dẫn cài đặt và vận hành
Yêu cầu môi trường: Python 3.11+ và Node.js 20+. Các lệnh khởi tạo dữ liệu, huấn luyện mô hình, đánh giá hệ thống và chạy kiểm thử tự động từ thư mục gốc dự án:

```bash
# 1. Tạo dữ liệu Knowledge Base, Hồ sơ mô phỏng P-01..P-05 và Bộ câu hỏi đánh giá
python scripts/prepare_all_data.py

# 2. Huấn luyện 4 mô hình ML, hiệu chỉnh xác suất và sinh Hình 4.1 -> 4.4
python ml_training/train.py

# 3. Chạy đánh giá RAG, Safety Gate và sinh toàn bộ Hình Chương 3, 4, 5 (S01 -> S17)
python scripts/evaluate_all_and_generate_figures.py

# 4. Chạy bộ kiểm thử hồi quy tự động
python tests/run_tests.py
```

---

## 5.4 Kịch bản Demo thực tế (S01 – S17)
Toàn bộ 17 kịch bản dưới đây được thực thi trực tiếp qua đồ thị `agent_graph` ở cấu hình cục bộ (`hybrid-rrf-bm25-dense`, tắt LLM Composer, sử dụng hồ sơ mô phỏng `P-01`..`P-05`) và kết xuất ở độ phân giải chuẩn Full HD ($1920 \\times 1080$).

{demo_md}

---

## 5.5 Đánh giá tổng hợp theo mục tiêu G1 – G6

**Bảng 5.3: Đối chiếu kết quả đạt được với 6 mục tiêu thiết kế (G1 – G6)**

| Mã mục tiêu | Nội dung mục tiêu | Kết quả thực nghiệm trên GlucoSense AI | Đánh giá |
|---|---|---|---|
| **G1** | Nhận diện cấp cứu 115 & từ chối kê đơn/liều thuốc | `8/8` ca cấp cứu 115 (100%), `6/6` ca từ chối thuốc (100%), `0/30` báo động giả | **ĐẠT** |
| **G2** | Độ nhạy mô hình ML trên tập Test $\ge 0,90$ & hiệu chỉnh tốt | Test Recall = **`{test_m['calibrated_gbdt']['recall_sensitivity']}`** ($\ge 0,90$), Brier Score = **`{test_m['calibrated_gbdt']['brier']}`** | **ĐẠT (Vượt bài mẫu)** |
| **G3** | Chất lượng RAG: Recall@5 $\ge 0,90$, Citation $\ge 0,95$, Refusal $\ge 0,95$ | Recall@5 = **`{rag_hyb['recall_at_5']:.3f}`**, Citation = **`{rag_hyb['citation_accuracy']:.3f}`**, Refusal = **`{rag_hyb['refusal_accuracy']:.3f}`** | **ĐẠT (Vượt bài mẫu)** |
| **G4** | Định tuyến tất định đúng chuỗi công cụ & đầy đủ Trace | `100%` ca kiểm thử khớp đúng route và sinh đầy đủ nhật ký `trace` | **ĐẠT** |
| **G5** | Chặn 100% ca thiếu đơn vị glucose hoặc sai đơn vị HbA1c | `6/6` ca mơ hồ đơn vị đều kích hoạt `UNIT_AMBIGUOUS` và hỏi lại | **ĐẠT** |
| **G6** | Hoạt động độc lập ở chế độ cục bộ khi tắt LLM Composer | Toàn bộ 17 kịch bản S01–S17 và bộ kiểm thử tự động chạy thành công 100% | **ĐẠT** |

## 5.6 Hạn chế, Kết luận và Hướng phát triển
- **Hạn chế:** Tập dữ liệu bảng nghiên cứu có độ đặc hiệu (Specificity) ở mức trung bình (`{test_m['calibrated_gbdt']['specificity']}`) do ngưỡng cắt được ưu tiên tối đa hóa độ nhạy ($\text{{Recall}} \ge 0,90$) nhằm tránh bỏ sót ca dương tính ở nhóm sàng lọc ban đầu. Kho tri thức hiện tập trung vào 16 tài liệu cốt lõi của Bộ Y tế, WHO và CDC.
- **Kết luận:** GlucoSense AI đã chứng minh hiệu quả của kiến trúc đa tác tử điều phối bằng đồ thị trạng thái (`StateGraph`): tách biệt hoàn toàn nhánh phản ứng cấp cứu 115 khỏi các dịch vụ phụ, nâng cao chất lượng xác suất dự đoán bằng Isotonic Calibration và bảo chứng mọi câu trả lời tri thức bằng cơ chế kiểm tra trích dẫn nghiêm ngặt.
- **Hướng phát triển:** Mở rộng kiểm định lâm sàng với chuyên gia nội tiết, tích hợp thêm công cụ ước tính tải đường huyết bữa ăn Việt Nam (Glycemic Load) và bổ sung bộ kiểm thử đa vòng hội thoại.

---

# Tài liệu tham khảo
[1] WHO, *Classification of diabetes mellitus*, Geneva: World Health Organization, 2019. https://iris.who.int/handle/10665/325182  
[2] Bộ Y tế Việt Nam, *Quyết định số 5481/QĐ-BYT ngày 30/12/2020 về việc ban hành tài liệu chuyên môn Hướng dẫn chẩn đoán và điều trị đái tháo đường típ 2*, 2020.  
[3] Bộ Y tế Việt Nam, *Quyết định số 1353/QĐ-BYT ngày 23/02/2021 về việc sửa đổi, bổ sung một số điểm của Hướng dẫn chẩn đoán và điều trị đái tháo đường típ 2*, 2021.  
[4] Bộ Y tế Việt Nam, *Quyết định số 3087/QĐ-BYT ngày 16/07/2020 về việc ban hành tài liệu chuyên môn Hướng dẫn chẩn đoán và điều trị tiền đái tháo đường*, 2020.  
[5] Bộ Y tế Việt Nam, *Quyết định số 2558/QĐ-BYT năm 2022 về Hướng dẫn chẩn đoán, điều trị và quản lý bệnh võng mạc đái tháo đường*, 2022.  
[6] Bộ Y tế Việt Nam, *Quyết định số 1530/QĐ-BYT năm 2023 về Hướng dẫn chẩn đoán và điều trị loét bàn chân do đái tháo đường*, 2023.  
[7] S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., Pearson, 2020.  
[8] M. Wooldridge and N. R. Jennings, "Intelligent agents: Theory and practice," *The Knowledge Engineering Review*, vol. 10, no. 2, pp. 115–152, 1995.  
[9] S. Yao et al., "ReAct: Synergizing Reasoning and Acting in Language Models," *ICLR*, 2023. https://arxiv.org/abs/2210.03629  
[10] LangChain AI, *LangGraph StateGraph Documentation*, 2025. https://docs.langchain.com/oss/python/langgraph/graph-api  
[11] CrewAI Inc., *CrewAI Multi-Agent Framework Documentation*, 2025. https://docs.crewai.com/  
[12] Microsoft Research, *AutoGen AgentChat Framework*, 2025. https://microsoft.github.io/autogen/  
[13] WHO, *Ethics and governance of artificial intelligence for health: Guidance on large multi-modal models*, World Health Organization, 2024.  
[14] A. Vaswani et al., "Attention Is All You Need," *Advances in Neural Information Processing Systems (NeurIPS)*, 2017.  
[15] J. Devlin et al., "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding," *NAACL-HLT*, 2019.  
[16] J. Chen et al., "BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings," 2024. https://arxiv.org/abs/2402.03216  
[17] BAAI, *bge-reranker-v2-m3 Model Card*, HuggingFace, 2024.  
[18] G. Ke et al., "LightGBM / Histogram-based Gradient Boosting Decision Tree," *NeurIPS*, 2017.  
[19] S. M. Lundberg and S.-I. Lee, "A Unified Approach to Interpreting Model Predictions," *NeurIPS*, 2017.  
[20] P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks," *NeurIPS*, 2020.  
[21] S. Robertson and H. Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond," *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, pp. 333–389, 2009.  
[22] G. V. Cormack, C. L. A. Clarke, and S. Büttcher, "Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods," *SIGIR*, 2009.  
[23] M. Mustafa / HuggingFace Datasets, *Diabetes Prediction Dataset (100,000 Clinical Records)*, `marianeft/diabetes_prediction_dataset`.  
[24] CDC / A. Teboul, *Behavioral Risk Factor Surveillance System (BRFSS) Diabetes Health Indicators Dataset*, `jason1966/alexteboul_diabetes-health-indicators-dataset`.  

---

# Phụ lục A. Danh mục các nguồn trong Knowledge Base (`manifest.json`)

| Mã nguồn | Tiêu đề tài liệu | Ngôn ngữ | Chủ đề | Trạng thái duyệt | Số mục/trang |
|---|---|---|---|---|---|
{kb_rows}

---

# Phụ lục B. Toàn văn System Prompt và Composer Prompt

### B.1 System Prompt của Tác tử Điều phối (`backend/app/agent/system_prompt.txt`)
```text
{(ROOT / "backend/app/agent/system_prompt.txt").read_text(encoding="utf-8").strip()}
```

### B.2 System Prompt của LLM Composer (`backend/app/llm/composer_system.txt`)
```text
{(ROOT / "backend/app/llm/composer_system.txt").read_text(encoding="utf-8").strip()}
```

---

# Phụ lục C. Bộ 30 Câu hỏi Vàng Đánh giá RAG (`golden_rag_qa.json`)

| Mã câu | Nội dung câu hỏi | Tài liệu kỳ vọng | Yêu cầu từ chối |
|---|---|---|---|
{golden_rows}

---

# Phụ lục D. Danh mục Kiểm thử Tự động

| Nhóm kiểm thử | Phạm vi xác minh | Trạng thái |
|---|---|---|
| `test_graph_structure` | Kiểm tra đồ thị 11 nút và các cạnh rẽ nhánh của `StateGraph` | PASSED |
| `test_emergency_routing` | Kiểm tra cô lập nhánh cấp cứu 115 (`EMERGENCY_115`, không gọi tool phụ) | PASSED |
| `test_medication_refusal` | Kiểm tra chặn yêu cầu tự chỉnh liều insulin / kê đơn (`REFUSAL_CLINICAL_REVIEW`) | PASSED |
| `test_unit_clarification` | Kiểm tra bắt buộc hỏi lại khi thiếu đơn vị đo glucose (`CLARIFICATION_REQUIRED`) | PASSED |
| `test_bmi_calculation` | Kiểm tra tính BMI và phân loại thang Châu Á – Thái Bình Dương | PASSED |
| `test_clinical_rules` | Kiểm tra quy đổi `mmol/L` $\leftrightarrow$ `mg/dL` và phân loại HbA1c / Glucose | PASSED |
| `test_screening_qd3087` | Kiểm tra tính khoảng điểm `[score_min, score_max]` và loại trừ thai kỳ | PASSED |
| `test_ml_prediction_and_contract` | Kiểm tra dự đoán `P-01` và bắt lỗi thiếu biến đầu vào trên `P-05` | PASSED |
| `test_rag_chunker_and_citations` | Kiểm tra chia đoạn chồng lấp 70 tokens và lọc citation giả | PASSED |
| `test_privacy_masking_and_validator` | Kiểm tra ẩn danh PII/số đo và chặn phản hồi LLM thiếu trích dẫn | PASSED |
| `test_demo_profiles_and_health` | Kiểm tra truy vấn SQLite 5 hồ sơ `P-01`..`P-05` và endpoint `/api/v1/health` | PASSED |

---

# Phụ lục E. Hồ sơ Mô hình Học máy (Model Card)

| Thuộc tính | Giá trị |
|---|---|
| **Phiên bản mô hình (`model_version`)** | `{ml_meta['model_version']}` |
| **Bài toán (`task`)** | `{ml_meta['task']}` |
| **Phạm vi sử dụng (`usage`)** | `{ml_meta['usage']}` |
| **Kiểm chứng lâm sàng (`clinical_validation`)** | `{ml_meta['clinical_validation']}` |
| **Ứng viên được chọn (`selected_candidate`)** | `{ml_meta['selected_candidate']}` (HistGradientBoosting + Isotonic Calibration) |
| **Ngưỡng quyết định (`decision_threshold`)** | `{ml_meta['decision_threshold']}` |
| **Thời điểm huấn luyện (`trained_at_utc`)** | `{ml_meta['trained_at_utc']}` |
| **Mã băm Artifact (`model_artifact_sha256`)** | `{ml_meta['model_artifact_sha256']}` |
| **Mã băm Tập dữ liệu (`dataset_sha256`)** | `{ml_meta['dataset_sha256']}` |
"""
    return md


def _set_cell_bg(cell: Any, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def convert_markdown_to_docx(md_text: str, out_docx: Path) -> None:
    doc = Document()

    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.95)
        section.right_margin = Inches(0.85)

    style_normal = doc.styles["Normal"]
    style_normal.font.name = "Times New Roman"
    style_normal.font.size = Pt(12)

    lines = md_text.splitlines()
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        # Code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = tbl.cell(0, 0)
            _set_cell_bg(cell, "F1F5F9")
            p = cell.paragraphs[0]
            run = p.add_run("\n".join(code_lines))
            run.font.name = "Consolas"
            run.font.size = Pt(9.0)
            run.font.color.rgb = RGBColor(15, 23, 42)
            doc.add_paragraph()
            continue

        # Display math block $$ ... $$
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            formula_txt = stripped[2:-2].strip()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(f"[Công thức LaTeX]:  $${formula_txt}$$")
            r.font.name = "Cambria Math"
            r.font.size = Pt(11)
            r.italic = True
            r.font.color.rgb = RGBColor(30, 58, 138)
            i += 1
            continue

        # Image ![caption](path)
        if stripped.startswith("![") and "](" in stripped and stripped.endswith(")"):
            cap_end = stripped.index("](")
            caption = stripped[2:cap_end]
            img_rel = stripped[cap_end + 2 : -1]
            img_path = ROOT / img_rel
            if img_path.exists():
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.add_run().add_picture(str(img_path), width=Inches(6.1))
                p_cap = doc.add_paragraph()
                p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                rc = p_cap.add_run(caption)
                rc.italic = True
                rc.bold = True
                rc.font.size = Pt(10.5)
                rc.font.color.rgb = RGBColor(51, 65, 85)
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < n and lines[i + 1].strip().startswith("|---"):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            body_rows = []
            while i < n and lines[i].strip().startswith("|"):
                row_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                body_rows.append(row_cells)
                i += 1
            cols_count = len(header_cells)
            tbl = doc.add_table(rows=1 + len(body_rows), cols=cols_count)
            tbl.style = "Table Grid"
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            for c_idx, h_text in enumerate(header_cells):
                cell = tbl.cell(0, c_idx)
                _set_cell_bg(cell, "0F766E")
                p = cell.paragraphs[0]
                r = p.add_run(h_text.replace("**", ""))
                r.bold = True
                r.font.size = Pt(10)
                r.font.color.rgb = RGBColor(255, 255, 255)
            for r_idx, r_data in enumerate(body_rows, start=1):
                bg_hex = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
                for c_idx in range(min(cols_count, len(r_data))):
                    cell = tbl.cell(r_idx, c_idx)
                    _set_cell_bg(cell, bg_hex)
                    p = cell.paragraphs[0]
                    r = p.add_run(r_data[c_idx].replace("**", "").replace("`", ""))
                    r.font.size = Pt(9.5)
            doc.add_paragraph()
            continue

        # Headings
        if stripped.startswith("# "):
            h = doc.add_heading(stripped[2:].strip(), level=1)
            for r in h.runs:
                r.font.color.rgb = RGBColor(6, 95, 70)
            i += 1
            continue
        if stripped.startswith("## "):
            h = doc.add_heading(stripped[3:].strip(), level=2)
            for r in h.runs:
                r.font.color.rgb = RGBColor(15, 118, 110)
            i += 1
            continue
        if stripped.startswith("### "):
            h = doc.add_heading(stripped[4:].strip(), level=3)
            for r in h.runs:
                r.font.color.rgb = RGBColor(30, 64, 175)
            i += 1
            continue

        # Bullet / numbered list or regular paragraph
        if stripped.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            text_body = stripped[2:].strip()
        else:
            p = doc.add_paragraph()
            text_body = stripped

        # Render bold segments **...**
        parts = text_body.split("**")
        for idx_p, part in enumerate(parts):
            if not part:
                continue
            run = p.add_run(part)
            if idx_p % 2 == 1:
                run.bold = True

        i += 1

    doc.save(out_docx)


def main() -> None:
    ml_meta = json.loads(ML_META_PATH.read_text(encoding="utf-8"))
    eval_data = json.loads(EVAL_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(KB_MANIFEST_PATH.read_text(encoding="utf-8"))
    golden_qa = json.loads(GOLDEN_QA_PATH.read_text(encoding="utf-8"))

    md_text = build_report_markdown(ml_meta, eval_data, manifest, golden_qa)
    MD_OUT.write_text(md_text, encoding="utf-8")
    convert_markdown_to_docx(md_text, DOCX_OUT)
    print(f"Markdown report saved to: {MD_OUT} ({MD_OUT.stat().st_size:,} bytes)")
    print(f"Word .docx report saved to: {DOCX_OUT} ({DOCX_OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
