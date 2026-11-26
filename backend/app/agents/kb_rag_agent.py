"""Knowledge Graph + Hybrid RAG Agent integrating Neo4j kb_graph (112 nodes) and 17 approved KB documents."""
from __future__ import annotations

from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent
from backend.app.rag.citations import validate_citations
from backend.app.rag.retriever import knowledge_base
from kb_graph import knowledge_graph


class KnowledgeGraphRAGAgent(BaseAgent):
    """Autonomous retrieval agent combining Hybrid Document RAG (BM25+Dense+RRF+Reranker) with Neo4j Knowledge Graph."""

    agent_id = "kb_graph_rag_agent"
    name = "Knowledge Graph & Hybrid RAG Agent"
    agent_type = AgentType.KNOWLEDGE_RAG
    role = "Truy xuất lai Hybrid RAG (17 tài liệu Bộ Y tế/WHO/Vinmec) kết hợp Đồ thị Tri thức Neo4j kb_graph (multi-hop)"
    capabilities = (
        "hybrid_bm25_dense_rrf_rag",
        "cross_feature_reranking",
        "neo4j_multihop_graph_retrieval",
        "strict_citation_verification",
        "restricted_source_filtering",
    )

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        query = str(context.get("message", ""))
        topic = context.get("topic")
        rag_top_k = int(context.get("rag_top_k", 5))
        graph_top_k = int(context.get("graph_top_k", 5))

        rag_res = knowledge_base.search(query=query, topic=topic, top_k=rag_top_k)
        graph_res = knowledge_graph.search_graph(query=query, top_k=graph_top_k)

        evidence = list(rag_res.get("evidence", []))
        raw_citations = list(rag_res.get("citations", []))
        verified_citations = validate_citations(evidence, raw_citations)
        graph_facts = graph_res.get("facts", []) if graph_res.get("status") == "OK" else []

        parts: list[str] = []
        if evidence:
            top_ev = evidence[0]
            parts.append(f"[{top_ev['doc_id']} - {top_ev['title']}, tr. {top_ev['page']}]: {top_ev['excerpt']}")
        if graph_facts:
            f0 = graph_facts[0]
            src_list = ", ".join(f0.get("source_docs", []))
            parts.append(
                f"[Đồ thị Tri thức Neo4j kb_graph ({f0['category']})]: {f0['entity']} — {f0['summary']} (Nguồn liên kết: {src_list})."
            )

        status = "OK" if (evidence or graph_facts) else "NO_APPROVED_EVIDENCE"
        top_rerank = float(evidence[0].get("rerank_score") or 0.0) if evidence else 0.0
        confidence = min(1.0, round(0.5 * min(1.0, top_rerank * 2.0) + 0.5 * (1.0 if graph_facts else 0.0), 4))
        if evidence and not graph_facts:
            confidence = min(1.0, round(max(0.55, top_rerank * 2.0), 4))

        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status=status,
            summary="\n\n".join(parts),
            data={
                "search_kb": rag_res,
                "query_kb_graph": graph_res,
                "graph_backend": graph_res.get("graph_backend", "local_json_fallback"),
                "rag_evidence_count": len(evidence),
                "graph_facts_count": len(graph_facts),
                "top_rerank_score": top_rerank,
            },
            evidence=evidence,
            citations=verified_citations,
            confidence=confidence,
            actions_taken=[
                f"hybrid_rag:top_{rag_top_k}:hits_{len(evidence)}",
                f"neo4j_kb_graph:{graph_res.get('graph_backend', 'local_json_fallback')}:facts_{len(graph_facts)}",
            ],
            metadata={
                "retrieval_mode": rag_res.get("mode", "hybrid-rrf-bm25-dense"),
                "graph_backend": graph_res.get("graph_backend", "local_json_fallback"),
                "kb_graph_nodes": len(knowledge_graph.nodes_by_id),
                "kb_graph_relationships": len(knowledge_graph.relationships),
            },
        )

    def health_info(self) -> dict[str, Any]:
        info = super().health_info()
        info["approved_sources"] = knowledge_base.manifest.get("approved_sources", 0)
        info["indexed_chunks"] = len(knowledge_base.chunks)
        info["neo4j_graph"] = knowledge_graph.health_info()
        return info
