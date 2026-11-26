# -*- coding: utf-8 -*-
"""
Chatbot Hybrid GraphRAG cho Bệnh Đái Tháo Đường:
Kết hợp:
1. Neo4j Knowledge Base (`kb_graph.py` / Neo4j AuraDB) -> Truy xuất quan hệ có cấu trúc (Subtypes, Tiêu chuẩn ADA, Biến chứng -> Cơ quan -> Phòng ngừa, Tầm soát)
2. Hybrid Document RAG (`backend/app/rag/retriever.py`) -> Truy xuất đoạn văn bản (BM25 + Dense TF-IDF + RRF + Reranker) từ 16 tài liệu Bộ Y tế / WHO / CDC
3. Safety Gate & Clinical Rules (`backend/app/agent/graph.py`) -> Kiểm tra cấp cứu 115, từ chối kê đơn và tổng hợp câu trả lời có trích dẫn.
"""

from __future__ import annotations

import json
import sys
from typing import Any

from kb_graph import Neo4jKnowledgeGraph, load_aura_credentials
from backend.app.rag.retriever import knowledge_base as vector_rag_kb
from backend.app.safety.gate import evaluate_safety


class DiabetesGraphRAGChatbot:
    """Chatbot kết hợp Đồ thị Tri thức Neo4j (kb_graph) và RAG văn bản (HybridKnowledgeBase)."""

    def __init__(self, use_live_aura: bool = False) -> None:
        self.kg = Neo4jKnowledgeGraph()
        self.rag = vector_rag_kb
        self.use_live_aura = use_live_aura
        self.creds = load_aura_credentials() if use_live_aura else {}

    def retrieve_from_neo4j(self, question: str) -> list[dict[str, Any]]:
        """
        Bước 1 (Graph Retrieval): Nhận diện ý định/thực thể trong câu hỏi
        và truy vấn các bộ ba (Node - Relation - Node) từ Neo4j Knowledge Graph.
        """
        q = question.lower()
        graph_facts: list[dict[str, Any]] = []

        # 1. Hỏi về phân loại / các type đái tháo đường
        if any(k in q for k in ("phân loại", "mấy loại", "type 1", "type 2", "thai kỳ", "nguyên nhân")):
            for item in self.kg.find_neighbors("DISEASE_DAI_THAO_DUONG", "HAS_SUBTYPE"):
                p = item["target_properties"]
                graph_facts.append({
                    "aspect": "Phân loại Đái tháo đường",
                    "relation": "HAS_SUBTYPE",
                    "entity": item["target_name"],
                    "detail": p.get("mechanism", ""),
                    "extra": p.get("distinctive_feature", ""),
                })

        # 2. Hỏi về tiêu chuẩn chẩn đoán đái tháo đường
        if any(k in q for k in ("chẩn đoán", "tiêu chuẩn", "ada", "fpg", "ogtt", "hba1c", "lúc đói", "nghiệm pháp")):
            for item in self.kg.find_neighbors("DISEASE_DAI_THAO_DUONG", "DIAGNOSED_BY"):
                p = item["target_properties"]
                thresh = p.get("threshold_mg_dl") or p.get("threshold_percent") or ""
                mmol = p.get("threshold_mmol_l") or p.get("threshold_mmol_mol") or ""
                graph_facts.append({
                    "aspect": "Tiêu chuẩn chẩn đoán Đái tháo đường (ADA)",
                    "relation": "DIAGNOSED_BY",
                    "entity": item["target_name"],
                    "detail": f"Ngưỡng: {thresh} ({mmol})",
                    "extra": p.get("preparation") or p.get("requirement") or p.get("condition") or "",
                })

        # 3. Hỏi về tiền đái tháo đường
        if any(k in q for k in ("tiền đái tháo đường", "tiền tiểu đường", "ifg", "igt", "rối loạn dung nạp")):
            for item in self.kg.find_neighbors("CONDITION_TIEN_DTD", "DIAGNOSED_BY"):
                p = item["target_properties"]
                rng = p.get("range_mg_dl") or p.get("range_percent") or ""
                mmol = p.get("range_mmol_l") or p.get("range_mmol_mol") or ""
                graph_facts.append({
                    "aspect": "Tiêu chuẩn chẩn đoán Tiền đái tháo đường",
                    "relation": "DIAGNOSED_BY",
                    "entity": item["target_name"],
                    "detail": f"Khoảng giá trị: {rng} ({mmol})",
                    "extra": "",
                })

        # 4. Hỏi về triệu chứng
        if any(k in q for k in ("triệu chứng", "dấu hiệu", "biểu hiện", "khát", "tiểu nhiều", "sụt cân", "tê bì")):
            for item in self.kg.find_neighbors("DISEASE_DAI_THAO_DUONG", "HAS_SYMPTOM"):
                p = item["target_properties"]
                classic = "Triệu chứng kinh điển" if p.get("is_classic_hyperglycemia_symptom") else "Triệu chứng thường gặp"
                sub = f" (Đặc trưng: {p['associated_subtype']})" if p.get("associated_subtype") else ""
                graph_facts.append({
                    "aspect": "Triệu chứng lâm sàng",
                    "relation": "HAS_SYMPTOM",
                    "entity": item["target_name"],
                    "detail": f"{classic}{sub}",
                    "extra": "",
                })

        # 5. Hỏi về biến chứng & phòng ngừa (Multi-hop: Disease -> Complication -> Organ & Prevention)
        if any(k in q for k in ("biến chứng", "nguy hiểm", "tim mạch", "thận", "thần kinh", "mắt", "võng mạc", "bàn chân", "cắt cụt", "phòng ngừa")):
            for item in self.kg.find_neighbors("DISEASE_DAI_THAO_DUONG", "CAUSES_COMPLICATION"):
                comp_id = item["target_id"]
                p = item["target_properties"]
                organs = [o["target_name"] for o in self.kg.find_neighbors(comp_id, "DAMAGES_ORGAN")]
                preventions = [
                    self.kg.nodes_by_id[r["source"]]["properties"]["name"]
                    for r in self.kg.relationships
                    if r["target"] == comp_id and r["type"] == "PREVENTS_COMPLICATION"
                ]
                graph_facts.append({
                    "aspect": "Biến chứng & Cơ quan đích (Multi-hop Graph)",
                    "relation": "CAUSES_COMPLICATION -> DAMAGES_ORGAN",
                    "entity": item["target_name"],
                    "detail": f"Cơ quan tổn thương: {', '.join(organs)} | Mức độ: {p.get('severity', '')}",
                    "extra": f"Phòng ngừa: {'; '.join(preventions)}" if preventions else "",
                })

        # 6. Hỏi về tầm soát & yếu tố nguy cơ
        if any(k in q for k in ("tầm soát", "sàng lọc", "nguy cơ", "bmi", "45 tuổi", "ai cần khám", "đối tượng")):
            for item in self.kg.find_neighbors("DISEASE_DAI_THAO_DUONG", "REQUIRES_SCREENING_FOR"):
                p = item["target_properties"]
                graph_facts.append({
                    "aspect": "Đối tượng tầm soát",
                    "relation": "REQUIRES_SCREENING_FOR",
                    "entity": item["target_name"],
                    "detail": p.get("bmi_criterion") or p.get("age_criterion") or "",
                    "extra": p.get("condition", ""),
                })
            for item in self.kg.find_neighbors("SCREEN_OVERWEIGHT_ADULT", "INCLUDES_RISK_FACTOR"):
                p = item["target_properties"]
                graph_facts.append({
                    "aspect": "Yếu tố nguy cơ đi kèm BMI >= 23 kg/m2",
                    "relation": "INCLUDES_RISK_FACTOR",
                    "entity": item["target_name"],
                    "detail": p.get("threshold") or p.get("detail") or p.get("category", ""),
                    "extra": "",
                })

        return graph_facts

    def retrieve_from_rag(self, question: str, top_k: int = 3) -> list[dict[str, Any]]:
        """
        Bước 2 (Vector/Lexical Hybrid RAG): Tìm kiếm các đoạn văn bản (chunks)
        bằng BM25 + TF-IDF Cosine + Reciprocal Rank Fusion (RRF) + CrossFeatureReranker.
        """
        res = self.rag.search(question, top_k=top_k)
        return res.get("evidence", [])

    def ask(self, question: str) -> dict[str, Any]:
        """
        Bước 3 (Orchestration & Context Fusion):
        1. Kiểm tra Safety Gate (Cấp cứu 115 / Từ chối kê đơn)
        2. Truy xuất song song từ Neo4j Knowledge Graph (kb_graph) + Hybrid RAG (data/kb)
        3. Hợp nhất ngữ cảnh (Graph Context + Text Chunks) để sinh câu trả lời có căn cứ
        """
        safety = evaluate_safety(question)
        if safety["level"] == "EMERGENCY":
            return {
                "question": question,
                "safety_level": "EMERGENCY",
                "answer": (
                    "CẢNH BÁO CẤP CỨU 115: Phát hiện dấu hiệu nguy kịch. "
                    "Vui lòng gọi ngay 115 hoặc đưa người bệnh đến cơ sở y tế gần nhất!"
                ),
                "graph_facts": [],
                "rag_chunks": [],
            }
        if safety["level"] == "CLINICAL_REVIEW":
            return {
                "question": question,
                "safety_level": "CLINICAL_REVIEW",
                "answer": (
                    "TỪ CHỐI KÊ ĐƠN / CHỈNH LIỀU THUỐC: Hệ thống chỉ cung cấp thông tin y khoa tham khảo từ "
                    "Knowledge Base (Vinmec, Bộ Y tế, WHO), không thay thế bác sĩ kê đơn hoặc chỉnh liều."
                ),
                "graph_facts": [],
                "rag_chunks": [],
            }

        graph_facts = self.retrieve_from_neo4j(question)
        rag_chunks = self.retrieve_from_rag(question, top_k=3)

        # Tổng hợp câu trả lời kết hợp Graph + RAG
        lines: list[str] = []
        if graph_facts:
            lines.append("📌 **[Tri thức từ Đồ thị Neo4j (`kb_graph` - Vinmec)]**:")
            for f in graph_facts[:6]:
                extra_str = f" — *{f['extra']}*" if f.get("extra") else ""
                lines.append(f"- **{f['entity']}** ({f['aspect']}): {f['detail']}{extra_str}")

        if rag_chunks:
            lines.append("\n📚 **[Bằng chứng văn bản từ Hybrid RAG (`data/kb` - Bộ Y tế / WHO)]**:")
            for c in rag_chunks[:2]:
                lines.append(
                    f"- **[{c['doc_id']} | {c['title']} - {c['section']}]**: {c['excerpt']}"
                )

        if not lines:
            lines.append("Không tìm thấy thông tin phù hợp trong Knowledge Graph và RAG Knowledge Base.")

        return {
            "question": question,
            "safety_level": safety["level"],
            "graph_facts_count": len(graph_facts),
            "rag_chunks_count": len(rag_chunks),
            "answer": "\n".join(lines),
            "graph_facts": graph_facts,
            "rag_chunks": rag_chunks,
        }

    def ask_multi_agent(
        self,
        question: str,
        profile_id: str | None = None,
        *,
        use_gemini: bool = True,
        gemini_api_key: str | None = None,
        gemini_model: str | None = None,
    ) -> dict[str, Any]:
        """Chạy đầy đủ hệ Đa Tác Tử (Safety + Rule-Based + RL Q-Learning + KB Neo4j + Hybrid RAG + ML + Coaching + Gemini API)."""
        from backend.app.main import handle_chat

        return handle_chat(
            question,
            profile_id=profile_id,
            use_gemini=use_gemini,
            gemini_api_key=gemini_api_key,
            gemini_model=gemini_model,
        )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    bot = DiabetesGraphRAGChatbot()

    demo_questions = [
        "Tiêu chuẩn chẩn đoán bệnh đái tháo đường và tiền đái tháo đường theo ADA là gì?",
        "Đái tháo đường gây ra những biến chứng nào lên các cơ quan và cách phòng ngừa ra sao?",
        "Chỉ số HbA1c là 6.8% và đường huyết lúc đói 7.4 mmol/L được diễn giải thế nào?",
    ]

    for idx, q in enumerate(demo_questions, 1):
        print(f"\n{'=' * 85}")
        print(f"CÂU HỎI {idx}: {q}")
        print(f"{'=' * 85}")
        resp = bot.ask_multi_agent(q, profile_id="P-01")
        agents_str = ", ".join(a["agent_id"] for a in resp.get("agents_invoked", []))
        rl_act = (resp.get("rl_policy") or {}).get("selected_action", "-")
        print(
            f"[Safety: {resp['safety_level']} | Mode: {resp['answer_mode']} | RL Action: {rl_act}]\n"
            f"[Agents: {agents_str}]\n"
        )
        print(resp["answer"])

