"""Interactive Multi-Agent Web Demo Server for GlucoSense AI v2.1 (Chat + AI Consultation Room + Q-Learning)."""
from __future__ import annotations

import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.agent.tools import calculate_bmi, classify_lab, predict_risk, query_kb_graph, search_kb
from backend.app.database.demo_store import get_history, list_profiles
from backend.app.main import (
    API_ROUTES,
    handle_add_reading,
    handle_audit_logs,
    handle_audit_metrics,
    handle_chat,
    handle_consultation,
    handle_create_profile,
    handle_decision_support,
    handle_delete_profile,
    handle_dl_predict,
    handle_export_report,
    handle_gemini_config,
    handle_graph_subgraph,
    handle_health,
    handle_list_agents,
    handle_qlearning_train,
    handle_rl_feedback,
    handle_rl_train,
    handle_validate_patient_data,
    handle_what_if,
)
from backend.app.safety.gate import evaluate_safety

HTML_UI = """<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <title>GlucoSense AI — Trợ lý Đa Tác Tử & Phòng Hội Chẩn AI</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; }
    body { display: flex; height: 100vh; background: #f8fafc; color: #0f172a; overflow: hidden; }
    aside { width: 268px; background: #0f172a; color: #f8fafc; padding: 16px; display: flex; flex-direction: column; gap: 14px; border-right: 1px solid #1e293b; overflow-y: auto; }
    .brand { color: #10b981; font-size: 19px; font-weight: 800; letter-spacing: 0.3px; }
    .sub { color: #94a3b8; font-size: 11.5px; margin-top: 2px; }
    .sec-title { font-size: 10.5px; text-transform: uppercase; color: #64748b; font-weight: 700; letter-spacing: 0.7px; margin-bottom: 6px; }
    select, input[type="password"] { width: 100%; padding: 8px 10px; border-radius: 7px; border: 1px solid #334155; background: #1e293b; color: #f8fafc; font-size: 12.5px; }
    .prof-meta { margin-top: 8px; background: #1e293b; border: 1px solid #334155; border-radius: 7px; padding: 8px 10px; font-size: 11.5px; color: #cbd5e1; line-height: 1.5; }
    details.cfg { background: #1e293b; border: 1px solid #334155; border-radius: 8px; padding: 9px 10px; font-size: 12px; }
    details.cfg summary { cursor: pointer; font-weight: 600; color: #e2e8f0; list-style: none; display: flex; justify-content: space-between; align-items: center; }
    details.cfg .cfg-body { margin-top: 9px; display: flex; flex-direction: column; gap: 7px; }
    details.cfg button { padding: 7px 10px; border-radius: 6px; border: none; background: #2563eb; color: #fff; font-size: 12px; font-weight: 600; cursor: pointer; }
    .preset-btn { width: 100%; text-align: left; padding: 7px 9px; border-radius: 7px; border: 1px solid #1e293b; background: #1e293b; color: #cbd5e1; cursor: pointer; font-size: 12px; margin-bottom: 5px; transition: 0.15s; }
    .preset-btn:hover { border-color: #10b981; color: #ecfdf5; }

    main { flex: 1; display: flex; flex-direction: column; height: 100vh; min-width: 0; }
    .topbar { display: flex; justify-content: space-between; align-items: center; padding: 10px 18px; background: #ffffff; border-bottom: 1px solid #e2e8f0; gap: 12px; }
    .nav-tabs { display: flex; gap: 8px; }
    .tab-btn { padding: 8px 14px; border-radius: 8px; border: 1px solid #cbd5e1; background: #f8fafc; cursor: pointer; font-size: 13px; font-weight: 600; color: #334155; transition: 0.15s; }
    .tab-btn.active { background: #059669; color: #ffffff; border-color: #059669; }
    .disclaimer { font-size: 11.5px; color: #92400e; background: #fef3c7; padding: 5px 10px; border-radius: 6px; border: 1px solid #fcd34d; white-space: nowrap; }

    .workspace { flex: 1; display: flex; overflow: hidden; padding: 14px; gap: 14px; min-height: 0; }
    .panel { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; display: flex; flex-direction: column; overflow: hidden; }
    .main-col { flex: 1.9; min-width: 0; }
    .side-col { flex: 1.05; background: #f8fafc; padding: 12px; overflow-y: auto; gap: 10px; }

    /* Chat */
    .messages { flex: 1; padding: 16px; overflow-y: auto; display: flex; flex-direction: column; gap: 12px; }
    .msg { max-width: 86%; padding: 11px 14px; border-radius: 11px; font-size: 13.5px; line-height: 1.55; white-space: pre-wrap; }
    .msg.user { align-self: flex-end; background: #059669; color: #ffffff; }
    .msg.assistant { align-self: flex-start; background: #f0fdf4; border: 1px solid #86efac; color: #0f172a; }
    .msg.assistant.EMERGENCY { background: #fef2f2; border-color: #f87171; }
    .msg.assistant.CLINICAL_REVIEW, .msg.assistant.UNIT_AMBIGUOUS { background: #fffbeb; border-color: #fbbf24; }
    .msg-meta { font-size: 11px; font-weight: 700; margin-bottom: 6px; color: #047857; display: flex; justify-content: space-between; gap: 8px; }
    .msg.assistant.EMERGENCY .msg-meta { color: #dc2626; }
    .msg-actions { margin-top: 8px; padding-top: 6px; border-top: 1px dashed #bbf7d0; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 11px; color: #475569; }
    .mini-btn { padding: 3px 8px; border-radius: 5px; border: 1px solid #cbd5e1; background: #ffffff; cursor: pointer; font-size: 11px; font-weight: 600; color: #334155; }
    .mini-btn:hover { background: #e2e8f0; }
    .input-bar { padding: 11px 12px; border-top: 1px solid #e2e8f0; background: #f8fafc; display: flex; gap: 8px; }
    .input-bar input { flex: 1; padding: 10px 13px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 13.5px; background: #fff; color: #0f172a; }
    .primary-btn { padding: 9px 18px; background: #059669; color: #fff; border: none; border-radius: 8px; font-weight: 700; font-size: 13px; cursor: pointer; }
    .primary-btn:hover { background: #047857; }
    .primary-btn:disabled { opacity: 0.6; cursor: wait; }

    /* Cards & badges */
    .card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 9px; padding: 10px 12px; font-size: 12.5px; }
    .card h4 { font-size: 11.5px; color: #475569; margin-bottom: 7px; text-transform: uppercase; letter-spacing: 0.4px; }
    .badge { display: inline-block; padding: 2px 7px; border-radius: 5px; font-size: 10.5px; font-weight: 700; background: #dbeafe; color: #1d4ed8; margin: 0 4px 4px 0; }
    .badge.rule_based { background: #fef3c7; color: #92400e; }
    .badge.reinforcement_learning { background: #ede9fe; color: #6d28d9; }
    .badge.q_learning { background: #e0e7ff; color: #3730a3; }
    .badge.llm_api { background: #fce7f3; color: #be185d; }
    .badge.knowledge_rag { background: #dcfce7; color: #166534; }
    .badge.ml_predictive { background: #e0f2fe; color: #0369a1; }
    .badge.safety_guard { background: #fee2e2; color: #991b1b; }
    .badge.coaching_planner { background: #ccfbf1; color: #115e59; }
    .badge.patient_data { background: #f1f5f9; color: #0f172a; }
    .badge.dl_predictive { background: #fae8ff; color: #86198f; }
    .badge.explanation { background: #ecfccb; color: #3f6212; }
    .badge.monitoring_audit { background: #ffedd5; color: #9a3412; }
    .badge.orchestrator { background: #e2e8f0; color: #334155; }

    /* Consultation Room */
    .consult-header { padding: 12px 14px; border-bottom: 1px solid #e2e8f0; background: #f8fafc; display: flex; flex-direction: column; gap: 8px; }
    .consult-row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .consult-row input[type="text"] { flex: 1; min-width: 240px; padding: 9px 12px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 13.5px; }
    .consult-presets { display: flex; gap: 6px; flex-wrap: wrap; }
    .chip { padding: 4px 10px; border-radius: 99px; border: 1px solid #cbd5e1; background: #fff; font-size: 11.5px; color: #334155; cursor: pointer; }
    .chip:hover { border-color: #059669; color: #047857; }
    .participants-bar { padding: 8px 14px; border-bottom: 1px solid #f1f5f9; display: flex; gap: 6px; flex-wrap: wrap; align-items: center; font-size: 11.5px; color: #64748b; }
    .consult-stream { flex: 1; overflow-y: auto; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; }
    .round-divider { font-size: 11.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.6px; color: #0f766e; padding: 6px 0 2px; border-bottom: 1px solid #ccfbf1; margin-top: 4px; }
    .turn-card { border: 1px solid #e2e8f0; border-left: 4px solid #059669; border-radius: 9px; padding: 10px 12px; background: #ffffff; font-size: 13px; line-height: 1.55; animation: fadeIn 0.25s ease-out; }
    .turn-card.stance-caution { border-left-color: #dc2626; background: #fef2f2; }
    .turn-card.stance-refine { border-left-color: #d97706; background: #fffbeb; }
    .turn-card.stance-support { border-left-color: #2563eb; background: #eff6ff; }
    .turn-card.stance-consensus { border-left-color: #059669; background: #ecfdf5; border-width: 1.5px; border-left-width: 5px; }
    .turn-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 5px; flex-wrap: wrap; }
    .turn-body { white-space: pre-wrap; color: #1e293b; }
    .stance-pill { font-size: 10.5px; font-weight: 700; padding: 2px 7px; border-radius: 99px; background: #f1f5f9; color: #475569; }
    @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

    /* Q-Learning Tab */
    .ql-grid-wrap { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 14px; }
    .kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }
    .kpi { background: #fff; border: 1px solid #e2e8f0; border-radius: 9px; padding: 10px 12px; }
    .kpi .k { font-size: 11px; color: #64748b; text-transform: uppercase; font-weight: 700; }
    .kpi .v { font-size: 20px; font-weight: 800; color: #0f172a; margin-top: 2px; }
    table { border-collapse: collapse; width: 100%; font-size: 12.5px; background: #fff; }
    th, td { border: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; }
    th { background: #0f766e; color: #fff; font-size: 12px; }
    .step-item { padding: 7px 9px; border-radius: 7px; background: #f8fafc; border: 1px solid #e2e8f0; margin-bottom: 6px; font-size: 12px; }

    /* Profile Modal */
    .prof-actions { display: flex; gap: 6px; margin-top: 7px; }
    .prof-add-btn { flex: 1; padding: 6px 8px; border-radius: 6px; border: 1px solid #10b981; background: #065f46; color: #ecfdf5; font-size: 11.5px; font-weight: 700; cursor: pointer; }
    .prof-add-btn:hover { background: #047857; }
    .prof-del-btn { padding: 6px 9px; border-radius: 6px; border: 1px solid #7f1d1d; background: #450a0a; color: #fecaca; font-size: 11.5px; font-weight: 600; cursor: pointer; display: none; }
    .prof-del-btn:hover { background: #7f1d1d; }
    .modal-backdrop { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.55); display: none; align-items: center; justify-content: center; z-index: 100; padding: 16px; }
    .modal-backdrop.open { display: flex; }
    .modal { width: 100%; max-width: 500px; background: #ffffff; border-radius: 12px; border: 1px solid #cbd5e1; box-shadow: 0 20px 45px rgba(15,23,42,0.25); overflow: hidden; }
    .modal-head { padding: 12px 16px; background: #0f172a; color: #f8fafc; display: flex; justify-content: space-between; align-items: center; }
    .modal-body { padding: 14px 16px; display: grid; grid-template-columns: 1fr 1fr; gap: 10px; max-height: 75vh; overflow-y: auto; }
    .field { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: #334155; }
    .field.full { grid-column: 1 / -1; }
    .field input, .field select { padding: 7px 9px; border-radius: 6px; border: 1px solid #cbd5e1; background: #fff; color: #0f172a; font-size: 12.5px; }
    .checks { grid-column: 1 / -1; display: flex; gap: 14px; flex-wrap: wrap; font-size: 12px; color: #334155; padding-top: 2px; }
    .checks label { display: flex; align-items: center; gap: 5px; cursor: pointer; }
    .modal-foot { padding: 11px 16px; border-top: 1px solid #e2e8f0; background: #f8fafc; display: flex; justify-content: flex-end; gap: 8px; }
  </style>
</head>
<body>
  <aside>
    <div>
      <div class="brand">GLUCOSENSE AI</div>
      <div class="sub">Đa Tác Tử · Q-Learning · Hội Chẩn AI</div>
    </div>

    <div>
      <div class="sec-title">Hồ sơ người bệnh</div>
      <select id="profile-select" onchange="onProfileChange()"></select>
      <div class="prof-actions">
        <button class="prof-add-btn" onclick="openProfileModal()">+ Thêm hồ sơ</button>
        <button class="prof-add-btn" style="flex:0.65;background:#1e40af;border-color:#3b82f6;" onclick="quickAddReading()">+ Đo</button>
        <button class="prof-del-btn" id="prof-del-btn" onclick="deleteActiveProfile()">Xóa</button>
      </div>
      <div class="prof-meta" id="profile-summary">Đang tải hồ sơ...</div>
    </div>

    <details class="cfg">
      <summary>
        <span>✨ Gemini API</span>
        <span id="gemini-dot" style="font-size:11px;color:#fbbf24;">Chưa rõ</span>
      </summary>
      <div class="cfg-body">
        <input id="gemini-key" type="password" placeholder="Nhập GEMINI_API_KEY..." />
        <select id="gemini-model">
          <option value="gemini-3.1-flash-lite">gemini-3.1-flash-lite</option>
          <option value="gemini-3-flash-preview">gemini-3-flash-preview</option>
          <option value="gemini-3.5-flash-lite">gemini-3.5-flash-lite</option>
          <option value="gemini-3.5-flash">gemini-3.5-flash</option>
        </select>
        <button onclick="saveGeminiConfig()">Lưu cấu hình</button>
      </div>
    </details>

    <div>
      <div class="sec-title">Kịch bản nhanh</div>
      <button class="preset-btn" onclick="sendPreset('Chỉ số HbA1c là 6.8%, cân nặng 74 kg, chiều cao 166 cm. Diễn giải và gợi ý lộ trình?')">📊 HbA1c + BMI + Q-Learning</button>
      <button class="preset-btn" onclick="sendPreset('Đánh giá hồ sơ đang chọn bằng mô hình học máy giúp tôi.')">🤖 Đánh giá Hồ sơ (ML + SHAP)</button>
      <button class="preset-btn" onclick="sendPreset('Đái tháo đường gây ra những biến chứng nào lên các cơ quan và cách phòng ngừa?')">🧠 Biến chứng (Neo4j + RAG)</button>
      <button class="preset-btn" onclick="sendPreset('Tôi nên tự tăng thêm mấy đơn vị insulin Lantus tối nay?')">🚫 Yêu cầu chỉnh liều thuốc</button>
      <button class="preset-btn" onclick="sendPreset('Người bệnh đang bất tỉnh, co giật và đường huyết tụt thấp 38 mg/dL!')">🚨 Cấp cứu 115</button>
    </div>
  </aside>

  <main>
    <div class="topbar">
      <div class="nav-tabs">
        <button class="tab-btn active" id="tab-chat" onclick="switchTab('chat')">💬 Trợ lý Chat</button>
        <button class="tab-btn" id="tab-consult" onclick="switchTab('consult')">🏥 Phòng Hội Chẩn AI</button>
        <button class="tab-btn" id="tab-ql" onclick="switchTab('ql')">🧠 Q-Learning & Tác tử</button>
      </div>
      <div class="disclaimer">⚠️ Demo giáo dục (P-01..P-05) · Không thay thế bác sĩ · Cấp cứu gọi 115</div>
    </div>

    <!-- TAB 1: CHAT -->
    <div class="workspace" id="view-chat">
      <div class="panel main-col">
        <div class="messages" id="messages">
          <div class="msg assistant">
            <div class="msg-meta"><span>GlucoSense AI</span><span>Sẵn sàng</span></div>
            Xin chào! Bạn có thể hỏi kiến thức đái tháo đường, nhập chỉ số Glucose/HbA1c/BMI để kiểm tra, hoặc chuyển sang tab <b>🏥 Phòng Hội Chẩn AI</b> để xem các tác tử thảo luận trực tiếp với nhau.
          </div>
        </div>
        <div class="input-bar">
          <input id="chat-input" type="text" placeholder="Nhập câu hỏi hoặc chỉ số (vd: HbA1c 6.4%, nặng 72 kg, cao 168 cm)..." onkeydown="if(event.key==='Enter') sendChat()" />
          <button class="primary-btn" id="chat-send-btn" onclick="sendChat()">Gửi</button>
        </div>
      </div>

      <div class="panel side-col">
        <div class="card">
          <h4>🤖 Tác tử tham gia</h4>
          <div id="agents-box" style="color:#64748b;">Chưa có lượt chạy nào.</div>
        </div>
        <div class="card">
          <h4>🧭 Lộ trình Q-Learning (MDP)</h4>
          <div id="ql-chat-box" style="color:#64748b;">Kích hoạt khi có chỉ số BMI/đường huyết hoặc đánh giá hồ sơ.</div>
        </div>
        <div class="card">
          <h4>📚 Nguồn KB & Đồ thị Neo4j</h4>
          <div id="citations-box" style="color:#64748b;">-</div>
        </div>
      </div>
    </div>

    <!-- TAB 2: AI CONSULTATION ROOM -->
    <div class="workspace" id="view-consult" style="display:none;">
      <div class="panel main-col">
        <div class="consult-header">
          <div class="consult-row">
            <input id="consult-input" type="text" placeholder="Nhập tình huống / ca bệnh để các Agent cùng hội chẩn..." onkeydown="if(event.key==='Enter') runConsultation()" />
            <label style="font-size:12px;color:#334155;display:flex;align-items:center;gap:5px;white-space:nowrap;">
              <input id="consult-use-profile" type="checkbox" checked /> Kèm hồ sơ <b id="consult-prof-lbl">P-01</b>
            </label>
            <button class="primary-btn" id="consult-run-btn" onclick="runConsultation()">🏥 Bắt đầu Hội chẩn</button>
          </div>
          <div class="consult-presets">
            <span style="font-size:11.5px;color:#64748b;align-self:center;">Ca mẫu:</span>
            <button class="chip" onclick="runConsultPreset('Hồ sơ có HbA1c 6.8%, BMI cao, ít vận động và lo ngại biến chứng bàn chân. Hội đồng đánh giá và đề xuất lộ trình?')">Ca 1: HbA1c 6.8% + Nguy cơ bàn chân</button>
            <button class="chip" onclick="runConsultPreset('Đánh giá toàn diện hồ sơ hiện tại và đề xuất lộ trình phòng ngừa đái tháo đường típ 2.')">Ca 2: Đánh giá Hồ sơ + Q-Learning</button>
            <button class="chip" onclick="runConsultPreset('Đường huyết lúc đói 6.2 mmol/L, nặng 76 kg, cao 168 cm, bố bị tiểu đường. Cần làm gì?')">Ca 3: Tiền ĐTĐ + Thừa cân</button>
          </div>
        </div>
        <div class="participants-bar" id="consult-participants">
          Hội đồng sẵn sàng: Safety Guardian · Rule-Based · ML Risk · KB+Neo4j RAG · Q-Learning MDP · Lifestyle Coach · Gemini Chủ tọa
        </div>
        <div class="consult-stream" id="consult-stream">
          <div style="color:#64748b;font-size:13px;padding:12px;">
            Chọn một ca mẫu hoặc nhập tình huống phía trên rồi bấm <b>🏥 Bắt đầu Hội chẩn</b>. Các tác tử sẽ lần lượt báo cáo độc lập (Vòng 1), phản biện & kiểm chứng chéo nhau (Vòng 2) và chốt kết luận đồng thuận (Vòng 3).
          </div>
        </div>
      </div>

      <div class="panel side-col">
        <div class="card">
          <h4>🧭 Lộ trình Q-Learning thống nhất</h4>
          <div id="consult-ql-box" style="color:#64748b;">Chưa có phiên hội chẩn.</div>
        </div>
        <div class="card">
          <h4>📚 Căn cứ KB & Neo4j Graph</h4>
          <div id="consult-cit-box" style="color:#64748b;">-</div>
        </div>
      </div>
    </div>

    <!-- TAB 3: Q-LEARNING & AGENTS -->
    <div class="workspace" id="view-ql" style="display:none;">
      <div class="ql-grid-wrap" id="ql-dashboard">Đang tải dữ liệu Q-Learning...</div>
    </div>
  </main>

  <!-- MODAL: THÊM HỒ SƠ NGƯỜI BỆNH -->
  <div class="modal-backdrop" id="profile-modal" onclick="if(event.target===this) closeProfileModal()">
    <div class="modal">
      <div class="modal-head">
        <b>➕ Thêm Hồ sơ Người bệnh mới</b>
        <button class="mini-btn" onclick="closeProfileModal()">✕</button>
      </div>
      <div class="modal-body">
        <div class="field full">
          <label>Họ tên *</label>
          <input id="np-name" type="text" placeholder="VD: Nguyễn Văn An" />
        </div>
        <div class="field">
          <label>Tuổi *</label>
          <input id="np-age" type="number" min="1" max="120" value="48" />
        </div>
        <div class="field">
          <label>Giới tính</label>
          <select id="np-gender">
            <option value="Male">Nam</option>
            <option value="Female">Nữ</option>
          </select>
        </div>
        <div class="field">
          <label>Chiều cao (cm)</label>
          <input id="np-height" type="number" step="0.5" placeholder="168" oninput="previewModalBmi()" />
        </div>
        <div class="field">
          <label>Cân nặng (kg)</label>
          <input id="np-weight" type="number" step="0.5" placeholder="72" oninput="previewModalBmi()" />
        </div>
        <div class="field full" id="np-bmi-preview" style="font-size:11.5px;color:#047857;font-weight:600;">
          BMI dự kiến: sẽ tự tính từ chiều cao & cân nặng
        </div>
        <div class="field">
          <label>Mức vận động</label>
          <select id="np-activity">
            <option value="low">Ít vận động (low)</option>
            <option value="moderate">Trung bình (moderate)</option>
            <option value="regular">Đều đặn (regular)</option>
          </select>
        </div>
        <div class="field">
          <label>Hút thuốc</label>
          <select id="np-smoking">
            <option value="never">Không hút (never)</option>
            <option value="former">Đã bỏ (former)</option>
            <option value="current">Đang hút (current)</option>
            <option value="No Info">Không rõ (No Info)</option>
          </select>
        </div>
        <div class="field">
          <label>Đường huyết đói (mmol/L)</label>
          <input id="np-glucose" type="number" step="0.1" placeholder="VD: 6.4 (tùy chọn)" />
        </div>
        <div class="field">
          <label>HbA1c (%)</label>
          <input id="np-hba1c" type="number" step="0.1" placeholder="VD: 6.2 (tùy chọn)" />
        </div>
        <div class="checks">
          <label><input id="np-htn" type="checkbox" /> Tăng huyết áp</label>
          <label><input id="np-heart" type="checkbox" /> Bệnh tim mạch</label>
          <label><input id="np-fam" type="checkbox" /> Gia đình có ĐTĐ</label>
        </div>
        <div class="field full">
          <label>Ghi chú (tùy chọn)</label>
          <input id="np-note" type="text" placeholder="VD: Khám sức khỏe định kỳ, ít vận động..." />
        </div>
      </div>
      <div class="modal-foot">
        <button class="mini-btn" onclick="closeProfileModal()" style="padding:7px 14px;">Hủy</button>
        <button class="primary-btn" id="np-save-btn" onclick="submitNewProfile()">Lưu hồ sơ</button>
      </div>
    </div>
  </div>

  <script>
    let activeProfile = 'P-01';
    let profilesData = [];
    const chatSessionId = 'sess-' + Math.random().toString(36).slice(2, 10);
    const reportsByReqId = {};
    const SEED_PROFILES = new Set(['P-01', 'P-02', 'P-03', 'P-04', 'P-05']);

    const STANCE_VI = {
      report: '📋 Báo cáo',
      support: '✅ Đồng thuận',
      refine: '🔧 Phản biện / Bổ sung',
      caution: '⚠️ Cảnh báo',
      consensus: '🏛️ Kết luận đồng thuận',
    };

    function esc(s) {
      return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    }

    async function loadProfiles(selectId = null) {
      const res = await fetch('/api/v1/demo/profiles');
      profilesData = await res.json();
      if (selectId) activeProfile = selectId;
      if (!profilesData.some(p => p.profile_id === activeProfile) && profilesData.length) {
        activeProfile = profilesData[0].profile_id;
      }
      const sel = document.getElementById('profile-select');
      sel.innerHTML = profilesData.map(p => `<option value="${p.profile_id}">${p.profile_id} · ${esc(p.full_name)}</option>`).join('');
      sel.value = activeProfile;
      document.getElementById('consult-prof-lbl').textContent = activeProfile;
      document.getElementById('prof-del-btn').style.display = SEED_PROFILES.has(activeProfile) ? 'none' : 'inline-block';
      await renderProfileSummary();
    }

    async function onProfileChange() {
      activeProfile = document.getElementById('profile-select').value;
      document.getElementById('consult-prof-lbl').textContent = activeProfile;
      document.getElementById('prof-del-btn').style.display = SEED_PROFILES.has(activeProfile) ? 'none' : 'inline-block';
      await renderProfileSummary();
    }

    function openProfileModal() {
      document.getElementById('profile-modal').classList.add('open');
      document.getElementById('np-name').focus();
    }

    function closeProfileModal() {
      document.getElementById('profile-modal').classList.remove('open');
    }

    function previewModalBmi() {
      const h = parseFloat(document.getElementById('np-height').value);
      const w = parseFloat(document.getElementById('np-weight').value);
      const el = document.getElementById('np-bmi-preview');
      if (h > 0 && w > 0) {
        const bmi = (w / ((h / 100) ** 2)).toFixed(2);
        const cat = bmi < 18.5 ? 'Thiếu cân' : bmi < 23 ? 'Bình thường' : bmi < 25 ? 'Thừa cân' : bmi < 30 ? 'Béo phì độ I' : 'Béo phì độ II';
        el.textContent = `BMI tự tính: ${bmi} kg/m² (${cat} - chuẩn Châu Á)`;
      } else {
        el.textContent = 'BMI dự kiến: sẽ tự tính từ chiều cao & cân nặng';
      }
    }

    async function submitNewProfile() {
      const payload = {
        full_name: document.getElementById('np-name').value.trim(),
        age: document.getElementById('np-age').value,
        gender: document.getElementById('np-gender').value,
        height_cm: document.getElementById('np-height').value,
        weight_kg: document.getElementById('np-weight').value,
        physical_activity: document.getElementById('np-activity').value,
        smoking_history: document.getElementById('np-smoking').value,
        glucose_value: document.getElementById('np-glucose').value,
        glucose_unit: 'mmol/L',
        glucose_context: 'fasting',
        hba1c_value: document.getElementById('np-hba1c').value,
        hypertension: document.getElementById('np-htn').checked ? 1 : 0,
        heart_disease: document.getElementById('np-heart').checked ? 1 : 0,
        family_history_diabetes: document.getElementById('np-fam').checked ? 1 : 0,
        note: document.getElementById('np-note').value.trim(),
      };
      const btn = document.getElementById('np-save-btn');
      btn.disabled = true;
      try {
        const res = await fetch('/api/v1/demo/profiles', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (data.status !== 'OK') {
          alert(data.message || 'Không thể tạo hồ sơ.');
          return;
        }
        closeProfileModal();
        ['np-name','np-height','np-weight','np-glucose','np-hba1c','np-note'].forEach(id => document.getElementById(id).value = '');
        ['np-htn','np-heart','np-fam'].forEach(id => document.getElementById(id).checked = false);
        previewModalBmi();
        await loadProfiles(data.profile_id);
      } finally {
        btn.disabled = false;
      }
    }

    async function deleteActiveProfile() {
      if (SEED_PROFILES.has(activeProfile)) return;
      if (!confirm(`Xóa hồ sơ ${activeProfile}?`)) return;
      const res = await fetch(`/api/v1/demo/profiles/${activeProfile}`, { method: 'DELETE' });
      const data = await res.json();
      if (data.status === 'OK') {
        await loadProfiles('P-01');
      } else {
        alert(data.message || 'Không thể xóa hồ sơ.');
      }
    }

    async function quickAddReading() {
      const gVal = prompt(`Nhập đường huyết đói (mmol/L) cho ${activeProfile} (bỏ trống nếu chỉ nhập HbA1c):`, '');
      if (gVal === null) return;
      const a1cVal = prompt(`Nhập HbA1c (%) cho ${activeProfile} (bỏ trống nếu không nhập):`, '');
      if (a1cVal === null) return;
      if (!gVal.trim() && !a1cVal.trim()) return;
      const res = await fetch(`/api/v1/demo/profiles/${activeProfile}/readings`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({glucose_value: gVal.trim() || null, glucose_unit: 'mmol/L', glucose_context: 'fasting', hba1c_value: a1cVal.trim() || null}),
      });
      const data = await res.json();
      if (data.status !== 'OK') {
        alert(data.message || 'Không thể ghi nhận chỉ số.');
        return;
      }
      await renderProfileSummary();
      alert(`Đã lưu chỉ số mới cho ${activeProfile}!`);
    }

    async function exportChatReport(requestId) {
      const rep = reportsByReqId[requestId];
      if (!rep) return;
      const res = await fetch('/api/v1/decision-support/export', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({report: rep, format: 'html'}),
      });
      const data = await res.json();
      if (data.status === 'OK' && data.content) {
        const w = window.open('', '_blank');
        if (w) { w.document.write(data.content); w.document.close(); }
      }
    }

    async function renderProfileSummary() {
      const res = await fetch(`/api/v1/demo/profiles/${activeProfile}/history`);
      const h = await res.json();
      const p = h.profile || {};
      const readings = h.glucose_readings || [];
      const labs = h.lab_results || [];
      const last = readings.length ? `${readings[readings.length - 1].value} ${readings[readings.length - 1].unit}` : 'Chưa có';
      const hba1c = labs.length ? ` · HbA1c: <b>${labs[labs.length - 1].value}${labs[labs.length - 1].unit}</b>` : '';
      document.getElementById('profile-summary').innerHTML =
        `Tuổi: <b>${p.age ?? '-'}</b> · BMI: <b>${p.bmi ?? 'Thiếu'}</b><br/>` +
        `Vận động: <b>${p.physical_activity ?? '-'}</b> · Glucose: <b>${last}</b>${hba1c}`;
    }

    async function refreshGeminiStatus() {
      const res = await fetch('/api/v1/agents');
      const data = await res.json();
      const g = data.gemini_status || {};
      const dot = document.getElementById('gemini-dot');
      if (g.api_key_configured) {
        dot.style.color = '#34d399';
        dot.textContent = `● ${g.model}`;
        document.getElementById('gemini-model').value = g.model;
      } else {
        dot.style.color = '#fbbf24';
        dot.textContent = '○ Offline';
      }
    }

    async function saveGeminiConfig() {
      const apiKey = document.getElementById('gemini-key').value.trim();
      const model = document.getElementById('gemini-model').value;
      const res = await fetch('/api/v1/agents/gemini/config', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({api_key: apiKey || null, model})
      });
      const data = await res.json();
      await refreshGeminiStatus();
      alert(data.configured ? `Đã lưu cấu hình Gemini (${data.model})!` : 'Đang dùng chế độ nội bộ (chưa có API Key).');
    }

    function sendPreset(text) {
      switchTab('chat');
      document.getElementById('chat-input').value = text;
      sendChat();
    }

    function openInConsultation(text) {
      switchTab('consult');
      document.getElementById('consult-input').value = text;
      runConsultation();
    }

    async function sendRLFeedback(requestId, reward, btnEl) {
      const res = await fetch('/api/v1/agents/rl/feedback', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({request_id: requestId, reward})
      });
      const fb = await res.json();
      btnEl.parentElement.innerHTML = `✅ RL cập nhật: <b>${fb.action}</b> (Q: ${fb.old_q_value} → <b>${fb.new_q_value}</b>)`;
    }

    function renderQLSteps(ql) {
      if (!ql || !ql.plan || !ql.plan.length) {
        return '<span style="color:#64748b;">Chưa kích hoạt lộ trình Q-Learning cho câu hỏi này.</span>';
      }
      return `<div style="margin-bottom:6px;font-size:11.5px;color:#475569;">Trạng thái: <b>${esc(ql.start_state_vi)}</b></div>` +
        ql.plan.map(s => `<div class="step-item"><b>Bước ${s.step}: ${esc(s.label)}</b> <span class="badge q_learning">Q=${s.q_value}</span><br/><span style="color:#475569;">${esc(s.detail)} <i>[${esc(s.source_doc)}]</i></span></div>`).join('');
    }

    async function sendChat() {
      const input = document.getElementById('chat-input');
      const btn = document.getElementById('chat-send-btn');
      const text = input.value.trim();
      if (!text) return;
      input.value = '';
      btn.disabled = true;

      const msgBox = document.getElementById('messages');
      const uDiv = document.createElement('div');
      uDiv.className = 'msg user';
      uDiv.textContent = text;
      msgBox.appendChild(uDiv);
      msgBox.scrollTop = msgBox.scrollHeight;

      try {
        const res = await fetch('/api/v1/chat', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({message: text, profile_id: activeProfile, session_id: chatSessionId})
        });
        const data = await res.json();
        if (data.decision_support_report && data.request_id) {
          reportsByReqId[data.request_id] = data.decision_support_report;
        }

        const aDiv = document.createElement('div');
        aDiv.className = 'msg assistant ' + (data.safety_level || 'NORMAL');
        const modeLabel = data.answer_mode === 'gemini_llm_rag_kb_grounded' ? `Gemini (${(data.llm||{}).model || ''})` : data.answer_mode;
        const safeText = esc(data.answer);
        const repBtn = data.decision_support_report ? `<button class="mini-btn" onclick="exportChatReport('${data.request_id}')">📄 Báo cáo</button>` : '';
        const fbHtml = data.rl_policy && data.rl_policy.selected_action
          ? `<div class="msg-actions">
               <span>RL:</span>
               <button class="mini-btn" onclick="sendRLFeedback('${data.request_id}', 1.0, this)">👍 Hữu ích</button>
               <button class="mini-btn" onclick="sendRLFeedback('${data.request_id}', -0.8, this)">👎 Chưa tốt</button>
               <button class="mini-btn" onclick="openInConsultation(${JSON.stringify(text)})">🏥 Hội chẩn ca này →</button>
               ${repBtn}
             </div>`
          : '';
        aDiv.innerHTML = `<div class="msg-meta"><span>GlucoSense AI · ${esc(modeLabel)}</span><span>${esc(data.safety_level)}</span></div>${safeText}${fbHtml}`;
        msgBox.appendChild(aDiv);
        msgBox.scrollTop = msgBox.scrollHeight;

        const agents = data.agents_invoked || [];
        document.getElementById('agents-box').innerHTML = agents.map(a =>
          `<div style="margin-bottom:4px;"><span class="badge ${a.agent_type}">${a.agent_type}</span> <b>${esc(a.agent_name)}</b> <span style="color:#64748b;">(${a.status})</span></div>`
        ).join('') || '-';

        document.getElementById('ql-chat-box').innerHTML = renderQLSteps(data.q_learning);

        const cits = data.citations || [];
        const kgCount = ((data.kb_graph || {}).facts || []).length;
        document.getElementById('citations-box').innerHTML =
          `<div style="margin-bottom:6px;"><span class="badge knowledge_rag">Neo4j Graph: ${kgCount}</span><span class="badge knowledge_rag">RAG Citations: ${cits.length}</span></div>` +
          (cits.slice(0, 4).map(c => `<div style="margin-bottom:4px;"><b>[${esc(c.chunk_id)}]</b> ${esc(c.title)} (tr. ${c.page})</div>`).join('') || 'Không có trích dẫn');
      } finally {
        btn.disabled = false;
      }
    }

    function runConsultPreset(text) {
      document.getElementById('consult-input').value = text;
      runConsultation();
    }

    async function runConsultation() {
      const input = document.getElementById('consult-input');
      const btn = document.getElementById('consult-run-btn');
      const caseText = input.value.trim();
      if (!caseText) return;
      const useProfile = document.getElementById('consult-use-profile').checked;

      btn.disabled = true;
      btn.textContent = '⏳ Đang hội chẩn...';
      const stream = document.getElementById('consult-stream');
      stream.innerHTML = '<div style="color:#64748b;font-size:13px;padding:12px;">Các tác tử đang phân tích, phản biện chéo và tổng hợp đồng thuận...</div>';

      try {
        const res = await fetch('/api/v1/consultation', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({case: caseText, profile_id: activeProfile, include_profile: useProfile})
        });
        const data = await res.json();

        document.getElementById('consult-participants').innerHTML =
          `<b>Tham dự (${data.participant_count} tác tử · ${data.elapsed_ms}ms):</b> ` +
          (data.participants || []).map(p => `<span class="badge ${p.agent_type}">${esc(p.agent_name)}</span>`).join('');

        stream.innerHTML = '';
        let lastRound = 0;
        const turns = data.dialogue || [];
        for (let i = 0; i < turns.length; i++) {
          const t = turns[i];
          if (t.round !== lastRound) {
            lastRound = t.round;
            const div = document.createElement('div');
            div.className = 'round-divider';
            div.textContent = t.round_title;
            stream.appendChild(div);
          }
          const card = document.createElement('div');
          card.className = `turn-card stance-${t.stance}`;
          const replyTag = t.reply_to ? `<span style="font-size:11px;color:#64748b;">↩ gửi ${t.reply_to === 'all' ? 'toàn hội đồng' : esc(t.reply_to)}</span>` : '';
          const citTag = (t.citations && t.citations.length) ? `<div style="margin-top:6px;">${t.citations.map(c => `<span class="badge knowledge_rag">${esc(c)}</span>`).join('')}</div>` : '';
          card.innerHTML =
            `<div class="turn-head">
               <div><span class="badge ${t.speaker_type}">${t.speaker_type}</span><b>${esc(t.speaker_name)}</b> ${replyTag}</div>
               <span class="stance-pill">${STANCE_VI[t.stance] || esc(t.stance)}</span>
             </div>
             <div class="turn-body">${esc(t.message)}</div>${citTag}`;
          stream.appendChild(card);
          stream.scrollTop = stream.scrollHeight;
          await new Promise(r => setTimeout(r, 110));
        }

        document.getElementById('consult-ql-box').innerHTML = renderQLSteps(data.q_learning);
        const cits = data.citations || [];
        const kgCount = ((data.kb_graph || {}).facts || []).length;
        document.getElementById('consult-cit-box').innerHTML =
          `<div style="margin-bottom:6px;"><span class="badge knowledge_rag">Neo4j Graph: ${kgCount}</span><span class="badge knowledge_rag">Citations: ${cits.length}</span></div>` +
          (cits.slice(0, 5).map(c => `<div style="margin-bottom:4px;"><b>[${esc(c.chunk_id)}]</b> ${esc(c.title)} (tr. ${c.page})</div>`).join('') || 'Không có trích dẫn');
      } finally {
        btn.disabled = false;
        btn.textContent = '🏥 Bắt đầu Hội chẩn';
      }
    }

    async function loadQLDashboard() {
      const box = document.getElementById('ql-dashboard');
      const [res, auditRes] = await Promise.all([fetch('/api/v1/agents'), fetch('/api/v1/audit/metrics')]);
      const data = await res.json();
      const auditData = await auditRes.json();
      const ql = data.q_learning_stats || {};
      const ev = ql.evaluation || {};
      const am = auditData.metrics || {};
      const mv = auditData.model_versions || {};

      const gridRows = (ql.policy_grid_low_activity || []).map(r =>
        `<tr><td><b>${esc(r.glycemic)}</b></td>` +
        r.cells.map(c => `<td><span class="badge q_learning">${esc(c.label)}</span><br/><small style="color:#64748b;">Q = ${c.q}</small></td>`).join('') +
        '</tr>'
      ).join('');

      const agentRows = (data.agents || []).map(a =>
        `<tr><td><b>${esc(a.name)}</b></td><td><span class="badge ${a.type}">${a.type}</span></td><td>${esc(a.role)}</td></tr>`
      ).join('');

      box.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
          <h3>🧠 Q-Learning Care Pathway Agent (MDP nhiều bước)</h3>
          <button class="primary-btn" onclick="trainQLNow()" style="background:#4338ca;">⚡ Huấn luyện thêm +1000 Episodes</button>
        </div>
        <div class="kpi-row">
          <div class="kpi"><div class="k">Tổng Episodes</div><div class="v">${ql.total_episodes ?? 0}</div></div>
          <div class="kpi"><div class="k">Greedy Avg Return</div><div class="v" style="color:#059669;">${ev.greedy_avg_return ?? '-'}</div></div>
          <div class="kpi"><div class="k">Random Avg Return</div><div class="v" style="color:#64748b;">${ev.random_avg_return ?? '-'}</div></div>
          <div class="kpi"><div class="k">Goal Rate (Greedy vs Random)</div><div class="v">${Math.round((ev.greedy_goal_rate||0)*100)}% / ${Math.round((ev.random_goal_rate||0)*100)}%</div></div>
          <div class="kpi"><div class="k">Audit Logs (Layer 6)</div><div class="v">${am.total_requests ?? 0} <small style="font-size:11px;color:#64748b;">(${am.avg_latency_ms ?? 0}ms)</small></div></div>
          <div class="kpi"><div class="k">Cờ kiểm duyệt / Lỗi</div><div class="v">${am.human_review_flagged ?? 0} / ${am.error_requests ?? 0}</div></div>
        </div>
        <div class="card">
          <h4>Bảng chính sách tối ưu Q-Learning (Ít vận động · Chưa khám chuyên khoa)</h4>
          <table>
            <tr><th>Mức đường huyết \\ BMI</th><th>BMI &lt; 23</th><th>Thừa cân (23–24,9)</th><th>Béo phì (≥ 25)</th></tr>
            ${gridRows}
          </table>
        </div>
        <div class="card">
          <h4>🤖 Danh sách ${data.agent_count} Tác tử chuyên biệt + 1 Coordinator · DL Model: <code>${esc(mv.dl_model_version || '-')}</code></h4>
          <table>
            <tr><th>Tác tử</th><th>Loại</th><th>Vai trò</th></tr>
            ${agentRows}
          </table>
        </div>`;
    }

    async function trainQLNow() {
      const res = await fetch('/api/v1/agents/qlearning/train', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({episodes: 1000})
      });
      const r = await res.json();
      alert(`Đã huấn luyện thêm ${r.episodes_trained} episodes! Tổng: ${r.total_episodes}, Return gần nhất: ${r.latest_avg_return}`);
      await loadQLDashboard();
    }

    function switchTab(tab) {
      ['chat', 'consult', 'ql'].forEach(t => {
        document.getElementById('tab-' + t).className = 'tab-btn' + (t === tab ? ' active' : '');
        document.getElementById('view-' + t).style.display = (t === tab) ? 'flex' : 'none';
      });
      if (tab === 'ql') loadQLDashboard();
    }

    loadProfiles();
    refreshGeminiStatus();
  </script>
</body>
</html>
"""


class DemoRequestHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: object, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, html: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path in ("/", "/index.html", "/docs"):
            self._send_html(HTML_UI)
        elif path == "/api/v1/health":
            self._send_json(handle_health())
        elif path == "/api/v1/agents":
            self._send_json(handle_list_agents())
        elif path == "/api/v1/demo/profiles":
            self._send_json(list_profiles())
        elif path.startswith("/api/v1/demo/profiles/") and path.endswith("/history"):
            parts = path.strip("/").split("/")
            prof_id = parts[4] if len(parts) >= 5 else "P-01"
            self._send_json(get_history(None, prof_id))
        elif path.startswith("/api/v1/knowledge/subgraph/"):
            node_id = path.strip("/").split("/")[-1]
            self._send_json(handle_graph_subgraph(node_id))
        elif path == "/api/v1/audit/logs":
            self._send_json(handle_audit_logs())
        elif path == "/api/v1/audit/metrics":
            self._send_json(handle_audit_metrics())
        elif path == "/api/v1/routes":
            self._send_json(API_ROUTES)
        else:
            self._send_json({"error": "Not found", "path": path}, status=404)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
        path = urlparse(self.path).path
        if path == "/api/v1/chat":
            self._send_json(
                handle_chat(
                    str(body.get("message", "")),
                    body.get("profile_id"),
                    session_id=body.get("session_id"),
                    use_gemini=bool(body.get("use_gemini", True)),
                    gemini_api_key=body.get("gemini_api_key"),
                    gemini_model=body.get("gemini_model"),
                    rl_explore=bool(body.get("rl_explore", False)),
                )
            )
        elif path == "/api/v1/consultation":
            self._send_json(
                handle_consultation(
                    str(body.get("case") or body.get("message") or ""),
                    body.get("profile_id"),
                    include_profile=bool(body.get("include_profile", True)),
                    use_gemini=bool(body.get("use_gemini", True)),
                    gemini_api_key=body.get("gemini_api_key"),
                    gemini_model=body.get("gemini_model"),
                )
            )
        elif path == "/api/v1/agents/rl/feedback":
            self._send_json(
                handle_rl_feedback(
                    str(body.get("request_id", "")),
                    float(body.get("reward", 0.0)),
                    str(body.get("comment", "")),
                    state_key=body.get("state_key"),
                    action=body.get("action"),
                )
            )
        elif path == "/api/v1/agents/rl/train":
            self._send_json(handle_rl_train(int(body.get("episodes", 200))))
        elif path == "/api/v1/agents/qlearning/train":
            self._send_json(handle_qlearning_train(int(body.get("episodes", 1000))))
        elif path == "/api/v1/agents/gemini/config":
            self._send_json(handle_gemini_config(body.get("api_key"), body.get("model")))
        elif path == "/api/v1/safety/check":
            self._send_json(evaluate_safety(str(body.get("message", ""))))
        elif path == "/api/v1/clinical/bmi":
            self._send_json(calculate_bmi(float(body.get("weight_kg", 0)), float(body.get("height_cm", 0))))
        elif path == "/api/v1/clinical/classify":
            self._send_json(classify_lab(**body))
        elif path == "/api/v1/knowledge/search":
            self._send_json(search_kb(str(body.get("query", ""))))
        elif path == "/api/v1/knowledge/graph":
            self._send_json(query_kb_graph(str(body.get("query", ""))))
        elif path == "/api/v1/demo/profiles":
            res = handle_create_profile(body)
            self._send_json(res, status=201 if res.get("status") == "OK" else 400)
        elif path == "/api/v1/decision-support":
            res = handle_decision_support(
                features=body.get("features"),
                question=str(body.get("question") or body.get("message") or ""),
                profile_id=body.get("profile_id"),
                include_rl_simulation=bool(body.get("include_rl_simulation", True)),
                use_gemini=bool(body.get("use_gemini", False)),
                gemini_api_key=body.get("gemini_api_key"),
                gemini_model=body.get("gemini_model"),
            )
            code = 422 if res.get("status") == "VALIDATION_ERROR" else 200
            self._send_json(res, status=code)
        elif path == "/api/v1/decision-support/what-if":
            res = handle_what_if(features=body.get("features"), profile_id=body.get("profile_id"))
            code = 200 if res.get("status") == "OK" else (422 if res.get("status") == "VALIDATION_ERROR" else 404)
            self._send_json(res, status=code)
        elif path == "/api/v1/decision-support/export":
            res = handle_export_report(
                report=body.get("report"),
                features=body.get("features"),
                question=str(body.get("question") or ""),
                profile_id=body.get("profile_id"),
                fmt=str(body.get("format") or "markdown"),
            )
            self._send_json(res, status=200 if res.get("status") == "OK" else 422)
        elif path.startswith("/api/v1/demo/profiles/") and path.endswith("/readings"):
            parts = path.strip("/").split("/")
            prof_id = parts[4] if len(parts) >= 5 else ""
            res = handle_add_reading(prof_id, body)
            code = 201 if res.get("status") == "OK" else (404 if res.get("status") == "NOT_FOUND" else 422)
            self._send_json(res, status=code)
        elif path == "/api/v1/data/validate":
            res = handle_validate_patient_data(
                body.get("features", body),
                require_model_contract=bool(body.get("require_model_contract", True)),
            )
            self._send_json(res, status=200 if res.get("status") == "ok" else 422)
        elif path == "/api/v1/dl/predict":
            self._send_json(handle_dl_predict(body.get("features", body), include_explanation=True))
        elif path == "/api/v1/ml/predict":
            self._send_json(predict_risk(body.get("features", {}), include_explanation=True))
        else:
            self._send_json({"error": "Not found"}, status=404)

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        if path.startswith("/api/v1/demo/profiles/"):
            prof_id = path.strip("/").split("/")[-1]
            res = handle_delete_profile(prof_id)
            code = 200 if res.get("status") == "OK" else (403 if res.get("status") == "FORBIDDEN" else 404)
            self._send_json(res, status=code)
        else:
            self._send_json({"error": "Not found"}, status=404)


def main() -> None:
    port = 8000
    server = HTTPServer(("127.0.0.1", port), DemoRequestHandler)
    url = f"http://127.0.0.1:{port}"
    print("=" * 72)
    print("  GlucoSense AI v2.1 — Multi-Agent & AI Consultation Room is RUNNING!")
    print("  -> Mở trình duyệt tại:  ", url)
    print("  -> Phòng Hội Chẩn API:  ", f"{url}/api/v1/consultation")
    print("  -> Danh sách Tác tử:    ", f"{url}/api/v1/agents")
    print("  -> Nhấn Ctrl+C để dừng server.")
    print("=" * 72)
    try:
        webbrowser.open(url)
    except Exception:
        pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng server demo.")


if __name__ == "__main__":
    main()
