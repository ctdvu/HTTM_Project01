import React from 'react';
import { ShieldCheck, Activity, BookOpen, Cpu } from 'lucide-react';

export default function ChatPage({
    messages,
    busy,
    draft,
    setDraft,
    onSend,
    activeProfile,
    onSelectProfile,
    textareaRef,
    bottomRef,
}) {
    const latestAssistant = [...messages].reverse().find((m) => m.role === 'assistant');
    const composerNote =
        latestAssistant?.answer_mode === 'llm_cited'
            ? 'Phần giải thích do LLM Composer tổng hợp từ nguồn đã duyệt.'
            : latestAssistant?.answer_mode === 'emergency_fixed'
            ? 'Cảnh báo cấp cứu 115 trực tiếp từ Safety Gate (bỏ qua LLM/RAG).'
            : 'Nội dung hợp nhất tất định (Deterministic Fusion) từ quy tắc và bằng chứng KB.';
    const conversationStarted = messages.length > 1;

    return (
        <div className="glucosense-workspace">
            <aside className="profile-sidebar" aria-label="Hồ sơ mô phỏng">
                <div className="brand-header">
                    <ShieldCheck size={22} />
                    <div>
                        <strong>GlucoSense AI</strong>
                        <small>Multi-Agent Diabetes Demo</small>
                    </div>
                </div>
                <div className="profile-selector">
                    <span>Hồ sơ đang chọn: {activeProfile?.profile_id || 'P-01'}</span>
                </div>
            </aside>
            <section className="chat-main-panel" aria-label="Hội thoại">
                <header className="chat-banner">
                    <div className="session-title">
                        <Activity size={19} />
                        <strong>Trợ lý Đa tác tử Sàng lọc & Tra cứu Đái tháo đường</strong>
                    </div>
                    <span className="status-pill">
                        {conversationStarted ? 'Phiên đang hoạt động' : 'Sẵn sàng'}
                    </span>
                </header>
                <div className="message-stream">
                    {messages.map((msg, idx) => (
                        <div key={idx} className={`msg-bubble ${msg.role}`}>
                            <p>{msg.content}</p>
                        </div>
                    ))}
                    {busy && (
                        <div className="typing-indicator" role="status">
                            <Cpu size={16} />
                            <span>Safety Gate & Đồ thị tác tử đang xử lý...</span>
                        </div>
                    )}
                    <div ref={bottomRef} />
                </div>
                <footer className="composer-footer">
                    <small className="provenance-note">
                        <BookOpen size={14} /> {composerNote}
                    </small>
                    <div className="input-row">
                        <textarea
                            ref={textareaRef}
                            value={draft}
                            onChange={(e) => setDraft(e.target.value)}
                            placeholder="Nhập câu hỏi, số đo Glucose/HbA1c hoặc yêu cầu đánh giá hồ sơ..."
                        />
                        <button type="button" disabled={busy} onClick={onSend}>
                            Gửi
                        </button>
                    </div>
                </footer>
            </section>
        </div>
    );
}
