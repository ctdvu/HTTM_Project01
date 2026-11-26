"""Export structured Decision-Support Reports to Markdown or print-ready HTML (PDF-printable)."""
from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from typing import Any


def export_report_markdown(report: dict[str, Any]) -> str:
    """Render a decision_support_report dict into a clean, readable Markdown document."""
    req_id = report.get("request_id") or "N/A"
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = [
        f"# Báo cáo Hỗ trợ Quyết định Đái tháo đường — GlucoSense AI",
        f"- **Mã phiên (Request ID):** `{req_id}`",
        f"- **Thời điểm xuất:** {now_str}",
        f"- **Yêu cầu chuyên gia xem xét (Human Review):** `{'CÓ' if report.get('requires_human_review') else 'Không'}`",
        "",
        "## 1. Xác thực Dữ liệu Bệnh nhân (Patient Data Agent)",
    ]
    pv = report.get("patient_validation") or {}
    vf = pv.get("validated_features") or {}
    if vf:
        for k, v in vf.items():
            lines.append(f"- **{k}:** `{v}`")
    else:
        lines.append("- Không có bộ đặc trưng bệnh nhân chuẩn hóa kèm theo.")
    for w in pv.get("warnings") or []:
        lines.append(f"- *Lưu ý chuẩn hóa:* {w}")

    lines.append("")
    lines.append("## 2. Kết quả Mô hình Dự đoán (Nghiên cứu — Không phải chẩn đoán)")
    pred = report.get("prediction") or {}
    dl = pred.get("dl_model") or {}
    ml = pred.get("ml_model") or {}
    if dl and dl.get("status") == "OK":
        lines.append(
            f"- **Deep Learning (`{dl.get('model_version')}`):** Nhãn = `{dl.get('prediction')}`, "
            f"Điểm = `{dl.get('score')}` (ngưỡng `{dl.get('decision_threshold')}`) → **{dl.get('risk_band')}**"
        )
        top_f = (dl.get("explanation") or {}).get("top_features", [])[:4]
        if top_f:
            f_txt = ", ".join(f"{x['feature']}={x['value']} (Δ={x.get('local_delta', x['attribution_weight']):+.4f})" for x in top_f)
            lines.append(f"  - *Giải thích cục bộ (Local XAI):* {f_txt}")
    if ml and ml.get("status") == "OK":
        lines.append(
            f"- **Machine Learning (`{ml.get('selected_candidate')}`):** Nhãn = `{ml.get('predicted_label')}`, "
            f"Điểm = `{ml.get('score')}` (ngưỡng `{ml.get('decision_threshold')}`) → **{ml.get('risk_band')}**"
        )
    what_if = pred.get("what_if_scenarios") or []
    if what_if:
        lines.append("- **Mô phỏng lối sống phi dược lý (Counterfactual What-If):**")
        for sc in what_if:
            lines.append(
                f"  - {sc['description']}: điểm `{sc['baseline_score']}` → `{sc['new_score']}` "
                f"(`{sc['delta_score']:+.4f}`, {sc['relative_change_pct']:+.1f}%)"
            )

    lines.append("")
    lines.append("## 3. Suy luận Luật Lâm sàng & Cờ Kiểm duyệt (Rule-Based Agent)")
    rr = report.get("rule_results") or {}
    fired = rr.get("fired_rules") or []
    if fired:
        for r in fired:
            lines.append(f"- **[{r['rule_id']}]** ({r.get('reference_doc', '')}): {r.get('conclusion', '')}")
    else:
        lines.append("- Không có luật lâm sàng nào được kích hoạt.")
    flags = rr.get("review_flags") or []
    if flags:
        lines.append("")
        lines.append("### Cảnh báo kiểm duyệt nhân viên y tế (Human Review Flags)")
        for f in flags:
            lines.append(f"- **[{f['flag']} | {f.get('severity', 'MODERATE')}]** {f['reason']}")

    lines.append("")
    lines.append("## 4. Bằng chứng Tri thức (KG/RAG Agent)")
    ev = report.get("retrieved_evidence") or {}
    for c in (ev.get("citations") or [])[:6]:
        lines.append(f"- `[{c.get('chunk_id')}]` {c.get('title')} (tr. {c.get('page')})")
    for gf in (ev.get("neo4j_graph_facts") or [])[:4]:
        srcs = ", ".join(gf.get("source_docs", []))
        lines.append(f"- *(Neo4j kb_graph — {gf.get('category')})* **{gf.get('entity')}**: {gf.get('summary')} [{srcs}]")

    rl_sim = report.get("rl_simulation") or {}
    if rl_sim.get("plan"):
        lines.append("")
        lines.append("## 5. Lộ trình Giáo dục Mô phỏng (RL/Q-Learning — Simulation Only)")
        for step in rl_sim["plan"]:
            lines.append(f"- **Bước {step['step']}:** {step['label']} (Q={step['q_value']}) `[{step['source_doc']}]` — {step['detail']}")

    lines.append("")
    lines.append("## 6. Giới hạn & Tuyên bố Miễn trừ Trách nhiệm")
    for lim in report.get("limitations") or []:
        lines.append(f"- {lim}")
    if report.get("disclaimer"):
        lines.append("")
        lines.append(f"> {report['disclaimer']}")

    return "\n".join(lines).strip() + "\n"


def export_report_html(report: dict[str, Any]) -> str:
    """Render a print-ready HTML report (supports browser Print -> Save as PDF)."""
    md_text = export_report_markdown(report)
    req_id = escape(str(report.get("request_id") or "N/A"))
    review_badge = (
        '<span class="badge warn">CẦN CHUYÊN GIA KIỂM DUYỆT</span>'
        if report.get("requires_human_review")
        else '<span class="badge ok">KHÔNG CÓ CỜ XUNG ĐỘT</span>'
    )
    body_lines: list[str] = []
    for line in md_text.splitlines():
        if line.startswith("# "):
            body_lines.append(f"<h1>{escape(line[2:])}</h1>")
        elif line.startswith("## "):
            body_lines.append(f"<h2>{escape(line[3:])}</h2>")
        elif line.startswith("### "):
            body_lines.append(f"<h3>{escape(line[4:])}</h3>")
        elif line.startswith("> "):
            body_lines.append(f"<blockquote>{escape(line[2:])}</blockquote>")
        elif line.startswith("- ") or line.startswith("  - "):
            indent = " style='margin-left:20px'" if line.startswith("  - ") else ""
            txt = escape(line.lstrip("- ").strip())
            body_lines.append(f"<p class='li'{indent}>• {txt}</p>")
        elif line.strip():
            body_lines.append(f"<p>{escape(line)}</p>")

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <title>Báo cáo Hỗ trợ Quyết định — {req_id}</title>
  <style>
    body {{ font-family: 'Segoe UI', system-ui, sans-serif; color: #0f172a; max-width: 840px; margin: 28px auto; padding: 0 20px; line-height: 1.6; }}
    .toolbar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; padding-bottom: 10px; border-bottom: 2px solid #0f766e; }}
    .badge {{ padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: 700; }}
    .badge.ok {{ background: #dcfce7; color: #166534; }}
    .badge.warn {{ background: #fee2e2; color: #991b1b; }}
    button {{ padding: 7px 14px; border: none; border-radius: 6px; background: #0f766e; color: #fff; font-weight: 600; cursor: pointer; }}
    h1 {{ font-size: 20px; color: #0f766e; margin: 12px 0; }}
    h2 {{ font-size: 15px; color: #1e40af; border-bottom: 1px solid #e2e8f0; padding-bottom: 4px; margin-top: 18px; }}
    h3 {{ font-size: 13.5px; color: #b91c1c; margin-top: 10px; }}
    p.li {{ margin: 4px 0; font-size: 13.5px; }}
    blockquote {{ background: #fef3c7; border-left: 4px solid #d97706; padding: 10px 14px; margin-top: 14px; font-size: 13px; color: #78350f; }}
    @media print {{ .no-print {{ display: none; }} body {{ margin: 0; }} }}
  </style>
</head>
<body>
  <div class="toolbar no-print">
    <div><b>GlucoSense AI</b> · Request <code>{req_id}</code> {review_badge}</div>
    <button onclick="window.print()">🖨️ In / Lưu PDF</button>
  </div>
  {''.join(body_lines)}
</body>
</html>"""
