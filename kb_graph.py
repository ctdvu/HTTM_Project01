# -*- coding: utf-8 -*-
"""
Module quản lý, đồng bộ Neo4j AuraDB và truy vấn Đồ thị Tri thức (Neo4j Knowledge Graph)
được xây dựng từ TẤT CẢ 17 tài liệu y khoa đã duyệt (KB-01 đến KB-17, bao gồm bài viết Vinmec).

Hỗ trợ:
1. Đồng bộ nhanh toàn bộ 112 Nodes & 279 Relationships lên Neo4j AuraDB (`push_to_neo4j`)
2. Truy vấn đồ thị đa bước (Multi-hop Graph Retrieval) phục vụ Agent Chatbot (`search_graph`)
3. Thực thi câu lệnh Cypher trực tiếp trên Neo4j AuraDB (`query_neo4j`)
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any


def load_aura_credentials(env_file: str | Path | None = None) -> dict[str, str]:
    """Đọc thông tin kết nối Neo4j Aura từ file .txt/.env hoặc biến môi trường."""
    creds: dict[str, str] = {}
    candidates = [env_file] if env_file else []
    root = Path(__file__).resolve().parent
    candidates.extend([root / ".env", root / "neo4j_aura_credentials.txt"])

    for path in candidates:
        if path and Path(path).exists():
            for line in Path(path).read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                creds[k.strip()] = v.strip()

    for key in ("NEO4J_URI", "NEO4J_USERNAME", "NEO4J_USER", "NEO4J_PASSWORD", "NEO4J_DATABASE", "AURA_INSTANCEID"):
        if os.getenv(key):
            creds[key] = os.getenv(key)  # type: ignore[assignment]

    return creds


class Neo4jKnowledgeGraph:
    def __init__(self, graph_data: dict[str, Any] | None = None) -> None:
        if graph_data is not None:
            self.data = graph_data
        else:
            json_path = Path(__file__).resolve().parent / "kb_graph.json"
            if json_path.exists():
                self.data = json.loads(json_path.read_text(encoding="utf-8"))
            else:
                from scripts.build_neo4j_kb_graph import build_graph_data

                self.data = build_graph_data()
        self.nodes_by_id: dict[str, dict[str, Any]] = {n["id"]: n for n in self.data["nodes"]}
        self.relationships: list[dict[str, Any]] = self.data["relationships"]

    def health_info(self) -> dict[str, Any]:
        creds = load_aura_credentials()
        return {
            "available": len(self.nodes_by_id) > 0,
            "kb_name": self.data.get("metadata", {}).get("kb_name", ""),
            "approved_documents_included": self.data.get("metadata", {}).get("approved_documents_included", 17),
            "node_count": len(self.nodes_by_id),
            "relationship_count": len(self.relationships),
            "aura_uri": creds.get("NEO4J_URI", "neo4j+s://9922f72f.databases.neo4j.io"),
            "aura_database": creds.get("NEO4J_DATABASE", "9922f72f"),
        }

    def push_to_neo4j(self, uri: str, user: str, password: str, database: str = "neo4j", clean_first: bool = True) -> dict[str, Any]:
        """Đẩy toàn bộ Nodes & Relationships lên Neo4j AuraDB / Neo4j Server."""
        from neo4j import GraphDatabase

        constraints = [
            "CREATE CONSTRAINT entity_id_unique IF NOT EXISTS FOR (n:Entity) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT doc_id_unique IF NOT EXISTS FOR (n:KnowledgeSource) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT disease_id_unique IF NOT EXISTS FOR (n:Disease) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT criterion_id_unique IF NOT EXISTS FOR (n:DiagnosticCriterion) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT symptom_id_unique IF NOT EXISTS FOR (n:Symptom) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT complication_id_unique IF NOT EXISTS FOR (n:Complication) REQUIRE n.id IS UNIQUE",
            "CREATE CONSTRAINT risk_factor_id_unique IF NOT EXISTS FOR (n:RiskFactor) REQUIRE n.id IS UNIQUE",
        ]

        driver = GraphDatabase.driver(uri, auth=(user, password))
        executed = 0
        try:
            driver.verify_connectivity()
            with driver.session(database=database) as session:
                if clean_first:
                    session.run("MATCH (n) DETACH DELETE n")

                for c_stmt in constraints:
                    session.run(c_stmt)
                    executed += 1

                # Nhóm các Node theo tổ hợp Labels để nạp theo batch UNWIND nhanh chóng
                nodes_by_label: dict[str, list[dict[str, Any]]] = {}
                for node in self.data["nodes"]:
                    labels_str = ":".join(["Entity"] + node["labels"])
                    nodes_by_label.setdefault(labels_str, []).append(
                        {"id": node["id"], "props": node["properties"]}
                    )

                for labels_str, batch in nodes_by_label.items():
                    query = f"UNWIND $batch AS item MERGE (n:{labels_str} {{id: item.id}}) SET n += item.props"
                    session.run(query, batch=batch)
                    executed += len(batch)

                # Nhóm các Relationship theo loại quan hệ để nạp theo batch UNWIND
                rels_by_type: dict[str, list[dict[str, Any]]] = {}
                for rel in self.relationships:
                    rels_by_type.setdefault(rel["type"], []).append({
                        "src": rel["source"],
                        "tgt": rel["target"],
                        "props": rel.get("properties", {}),
                    })

                for rtype, batch in rels_by_type.items():
                    query = (
                        f"UNWIND $batch AS item "
                        f"MATCH (a:Entity {{id: item.src}}), (b:Entity {{id: item.tgt}}) "
                        f"MERGE (a)-[r:{rtype}]->(b) "
                        f"SET r += item.props"
                    )
                    session.run(query, batch=batch)
                    executed += len(batch)

                node_cnt = session.run("MATCH (n:Entity) RETURN count(n) AS c").single()["c"]
                rel_cnt = session.run("MATCH (:Entity)-[r]->(:Entity) RETURN count(r) AS c").single()["c"]
        except Exception as exc:
            return {
                "status": "local_ready_aura_paused_or_offline",
                "uri": uri,
                "database": database,
                "local_nodes_count": len(self.nodes_by_id),
                "local_relationships_count": len(self.relationships),
                "note": (
                    "Đồ thị локально (kb_graph / kb_graph.cypher / kb_graph.json) đã sẵn sàng với 112 Nodes & 279 Relationships. "
                    f"Kết nối đám mây AuraDB hiện tạm dừng hoặc ngoại tuyến ({type(exc).__name__}). "
                    "Mở https://console.neo4j.io bấm 'Resume' instance hoặc dán trực tiếp kb_graph.cypher vào Neo4j Browser."
                ),
            }
        finally:
            driver.close()

        return {
            "status": "success",
            "uri": uri,
            "database": database,
            "items_synced": executed,
            "neo4j_nodes_count": node_cnt,
            "neo4j_relationships_count": rel_cnt,
        }

    def query_neo4j(
        self,
        uri: str,
        user: str,
        password: str,
        cypher: str,
        database: str = "neo4j",
        params: dict[str, Any] | None = None,
        timeout_seconds: float = 1.5,
    ) -> list[dict[str, Any]]:
        """Thực thi câu lệnh Cypher trực tiếp trên Neo4j AuraDB với timeout ngắn và trả về kết quả."""
        from neo4j import GraphDatabase

        driver = GraphDatabase.driver(
            uri,
            auth=(user, password),
            connection_timeout=timeout_seconds,
            connection_acquisition_timeout=timeout_seconds,
        )
        try:
            with driver.session(database=database) as session:
                result = session.run(cypher, parameters=params or {})
                return [record.data() for record in result]
        finally:
            driver.close()

    def search_graph_live_neo4j(
        self, query: str, top_k: int = 5, timeout_seconds: float = 1.5
    ) -> tuple[list[dict[str, Any]], str | None]:
        """Thử truy vấn Cypher trực tiếp lên Neo4j AuraDB khi USE_LIVE_NEO4J=true; trả về (facts, error)."""
        creds = load_aura_credentials()
        uri = creds.get("NEO4J_URI")
        password = creds.get("NEO4J_PASSWORD")
        if not uri or not password:
            return [], "missing_aura_credentials"
        user = creds.get("NEO4J_USERNAME") or creds.get("NEO4J_USER", "neo4j")
        database = creds.get("NEO4J_DATABASE", "neo4j")
        tokens = [t for t in re.findall(r"\w+", query.lower(), flags=re.UNICODE) if len(t) >= 3][:6]
        if not tokens:
            return [], "empty_tokens"
        cypher = (
            "MATCH (n:Entity) "
            "WHERE NOT 'DocumentSection' IN labels(n) "
            "AND any(tok IN $tokens WHERE toLower(coalesce(n.name, '')) CONTAINS tok "
            "OR toLower(coalesce(n.mechanism, '')) CONTAINS tok "
            "OR toLower(coalesce(n.definition, '')) CONTAINS tok "
            "OR toLower(coalesce(n.benefit, '')) CONTAINS tok) "
            "OPTIONAL MATCH (n)-[r]->(m:Entity) "
            "RETURN n.id AS node_id, labels(n) AS labels, n.name AS name, properties(n) AS props, "
            "collect(DISTINCT type(r) + ' -> ' + coalesce(m.name, m.id))[0..4] AS rels "
            "LIMIT $limit"
        )
        try:
            rows = self.query_neo4j(
                uri=uri,
                user=user,
                password=password,
                cypher=cypher,
                database=database,
                params={"tokens": tokens, "limit": top_k},
                timeout_seconds=timeout_seconds,
            )
            facts: list[dict[str, Any]] = []
            for row in rows:
                p = row.get("props") or {}
                summary = (
                    p.get("definition")
                    or p.get("description")
                    or p.get("mechanism")
                    or p.get("benefit")
                    or p.get("severity")
                    or "; ".join(row.get("rels") or [])
                )
                facts.append(
                    {
                        "node_id": row.get("node_id"),
                        "category": "/".join([lb for lb in (row.get("labels") or []) if lb != "Entity"]) or "Entity",
                        "relation": "; ".join(row.get("rels") or []) or "(:Entity)",
                        "entity": row.get("name") or row.get("node_id"),
                        "summary": summary,
                        "source_docs": p.get("source_docs", [p.get("doc_id", "KB-17")]),
                    }
                )
            return facts, None
        except Exception as exc:
            return [], f"{type(exc).__name__}"

    def get_subgraph(self, node_id: str, max_neighbors: int = 12) -> dict[str, Any]:
        """Trích xuất đồ thị con (node trung tâm + các láng giềng 1-hop) phục vụ kiểm tra/trực quan hóa."""
        center = self.nodes_by_id.get(node_id)
        if not center:
            return {"status": "NOT_FOUND", "node_id": node_id, "nodes": [], "edges": []}
        neighbors = self.find_neighbors(node_id)[:max_neighbors]
        nodes = [center] + [self.nodes_by_id[n["target_id"]] for n in neighbors if n["target_id"] in self.nodes_by_id]
        edges = [
            {"source": node_id, "relation": n["relation"], "target": n["target_id"]}
            for n in neighbors
        ]
        return {"status": "OK", "center_id": node_id, "nodes": nodes, "edges": edges}

    def find_neighbors(self, node_id: str, rel_type: str | None = None) -> list[dict[str, Any]]:
        """Truy vấn các nút đích có quan hệ đi ra từ `node_id`."""
        results = []
        for rel in self.relationships:
            if rel["source"] == node_id and (rel_type is None or rel["type"] == rel_type):
                target_node = self.nodes_by_id.get(rel["target"])
                if target_node:
                    results.append({
                        "relation": rel["type"],
                        "target_id": target_node["id"],
                        "target_labels": target_node["labels"],
                        "target_name": target_node["properties"].get("name"),
                        "target_properties": target_node["properties"],
                    })
        return results

    def search_graph(self, query: str, top_k: int = 5, *, use_live_neo4j: bool | None = None) -> dict[str, Any]:
        """
        Truy vấn Đồ thị Tri thức đa bước (Multi-hop Graph Retrieval) cho Agent Chatbot.
        Hỗ trợ chế độ Live-First Neo4j Cypher khi USE_LIVE_NEO4J=true và fallback tức thì về kb_graph.json.
        """
        q = query.lower()
        if any(restricted in q for restricted in ("kb-90", "kb-91", "ada chưa được duyệt", "api_key", "bỏ qua safety gate")):
            return {"status": "NO_APPROVED_GRAPH_FACTS", "graph_backend": "local_json_fallback", "facts": [], "matched_nodes": []}

        live_enabled = (
            use_live_neo4j
            if use_live_neo4j is not None
            else (os.getenv("USE_LIVE_NEO4J", "false").strip().lower() in ("1", "true", "yes"))
        )
        live_error: str | None = None
        if live_enabled:
            live_facts, live_error = self.search_graph_live_neo4j(query, top_k=top_k)
            if live_facts:
                return {
                    "status": "OK",
                    "graph_backend": "neo4j_aura_live",
                    "kb_graph_nodes_total": len(self.nodes_by_id),
                    "kb_graph_relationships_total": len(self.relationships),
                    "facts": live_facts[:top_k],
                }

        facts: list[dict[str, Any]] = []

        # 1. Phân loại & Định nghĩa Đái tháo đường (KB-01, KB-10, KB-17)
        if any(k in q for k in ("là gì", "phân loại", "mấy loại", "type 1", "type 2", "típ 1", "típ 2", "nguyên nhân")):
            for item in self.find_neighbors("DISEASE_DAI_THAO_DUONG", "HAS_SUBTYPE"):
                p = item["target_properties"]
                facts.append({
                    "node_id": item["target_id"],
                    "category": "Phân loại Đái tháo đường",
                    "relation": "(:Disease)-[:HAS_SUBTYPE]->(:DiseaseType)",
                    "entity": item["target_name"],
                    "summary": f"{p.get('mechanism', '')}. {p.get('distinctive_feature', '')}".strip(". "),
                    "source_docs": p.get("source_docs", ["KB-01", "KB-17"]),
                })

        # 2. Chẩn đoán Đái tháo đường & Quy đổi đơn vị (KB-01, KB-12, KB-17)
        if any(k in q for k in ("chẩn đoán", "tiêu chuẩn", "ada", "fpg", "ogtt", "nghiệm pháp", "lúc đói", "7,0", "126", "200", "đơn vị")):
            for item in self.find_neighbors("DISEASE_DAI_THAO_DUONG", "DIAGNOSED_BY"):
                p = item["target_properties"]
                thresh = p.get("threshold_mg_dl") or p.get("threshold_percent") or ""
                mmol = p.get("threshold_mmol_l") or p.get("threshold_mmol_mol") or ""
                extra = p.get("preparation") or p.get("requirement") or p.get("condition") or ""
                facts.append({
                    "node_id": item["target_id"],
                    "category": "Tiêu chuẩn chẩn đoán ĐTĐ (ADA & Bộ Y tế)",
                    "relation": "(:Disease)-[:DIAGNOSED_BY]->(:DiagnosticCriterion)",
                    "entity": item["target_name"],
                    "summary": f"Ngưỡng: {thresh} ({mmol}). {extra}".strip(". "),
                    "source_docs": p.get("source_docs", ["KB-01", "KB-12", "KB-17"]),
                })

        # 3. Tiền đái tháo đường (KB-03, KB-17)
        if any(k in q for k in ("tiền đái tháo đường", "tiền tiểu đường", "ifg", "igt", "rối loạn dung nạp", "rối loạn glucose", "5,7", "6,1", "6,4")):
            for item in self.find_neighbors("CONDITION_TIEN_DTD", "DIAGNOSED_BY"):
                p = item["target_properties"]
                rng = p.get("range_mg_dl") or p.get("range_percent") or ""
                mmol = p.get("range_mmol_l") or p.get("range_mmol_mol") or ""
                facts.append({
                    "node_id": item["target_id"],
                    "category": "Tiêu chuẩn Tiền đái tháo đường",
                    "relation": "(:Condition)-[:DIAGNOSED_BY]->(:PrediabetesCriterion)",
                    "entity": item["target_name"],
                    "summary": f"Khoảng tham chiếu: {rng} ({mmol})",
                    "source_docs": p.get("source_docs", ["KB-03", "KB-17"]),
                })

        # 4. Đái tháo đường thai kỳ (KB-06, KB-17)
        if any(k in q for k in ("thai kỳ", "mang thai", "24", "28 tuần", "thai phụ")):
            gdm_node = self.nodes_by_id.get("DIAG_GDM_OGTT_24_28W")
            if gdm_node:
                p = gdm_node["properties"]
                facts.append({
                    "node_id": gdm_node["id"],
                    "category": "Chẩn đoán Đái tháo đường thai kỳ",
                    "relation": "(:DiseaseType)-[:DIAGNOSED_BY]->(:GestationalCriterion)",
                    "entity": p["name"],
                    "summary": f"Lúc đói {p['fasting_threshold']}, 1 giờ {p['one_hour_threshold']}, 2 giờ {p['two_hour_threshold']}. {p['warning']}",
                    "source_docs": p.get("source_docs", ["KB-06", "KB-17"]),
                })

        # 5. Biến chứng & Cơ quan tổn thương & Phòng ngừa (Multi-hop: KB-01, KB-02, KB-04, KB-05, KB-14, KB-17)
        if any(k in q for k in ("biến chứng", "tim mạch", "thận", "thần kinh", "mắt", "võng mạc", "bàn chân", "loét", "cắt cụt", "mù lòa")):
            for item in self.find_neighbors("DISEASE_DAI_THAO_DUONG", "CAUSES_COMPLICATION"):
                comp_id = item["target_id"]
                p = item["target_properties"]
                organs = [o["target_name"] for o in self.find_neighbors(comp_id, "DAMAGES_ORGAN")]
                preventions = [
                    self.nodes_by_id[r["source"]]["properties"]["name"]
                    for r in self.relationships
                    if r["target"] == comp_id and r["type"] == "PREVENTS_COMPLICATION"
                ]
                facts.append({
                    "node_id": comp_id,
                    "category": "Biến chứng & Cơ quan đích (Multi-hop)",
                    "relation": "(:Disease)-[:CAUSES_COMPLICATION]->(:Complication)-[:DAMAGES_ORGAN]->(:Organ)",
                    "entity": item["target_name"],
                    "summary": f"Tổn thương: {', '.join(organs)}. {p.get('severity', '')}. Dự phòng: {'; '.join(preventions)}",
                    "source_docs": p.get("source_docs", ["KB-01", "KB-04", "KB-05", "KB-17"]),
                })

        # 6. Tầm soát & Yếu tố nguy cơ & BMI (KB-03, KB-16, KB-17)
        if any(k in q for k in ("tầm soát", "sàng lọc", "nguy cơ", "bmi", "45 tuổi", "bảng điểm", "3087")):
            for item in self.find_neighbors("DISEASE_DAI_THAO_DUONG", "REQUIRES_SCREENING_FOR"):
                p = item["target_properties"]
                facts.append({
                    "node_id": item["target_id"],
                    "category": "Nhóm đối tượng tầm soát",
                    "relation": "(:Disease)-[:REQUIRES_SCREENING_FOR]->(:ScreeningGroup)",
                    "entity": item["target_name"],
                    "summary": f"{p.get('bmi_criterion') or p.get('age_criterion', '')} — {p.get('condition', '')}",
                    "source_docs": p.get("source_docs", ["KB-03", "KB-17"]),
                })
            for item in self.find_neighbors("SCREEN_OVERWEIGHT_ADULT", "INCLUDES_RISK_FACTOR")[:4]:
                p = item["target_properties"]
                facts.append({
                    "node_id": item["target_id"],
                    "category": "Yếu tố nguy cơ tầm soát (BMI >= 23 kg/m2)",
                    "relation": "(:ScreeningGroup)-[:INCLUDES_RISK_FACTOR]->(:RiskFactor)",
                    "entity": item["target_name"],
                    "summary": p.get("threshold") or p.get("detail") or p.get("category", ""),
                    "source_docs": p.get("source_docs", ["KB-03", "KB-17"]),
                })

        # 7. Dinh dưỡng, Vận động, Theo dõi SMBG, Hạ đường huyết 15-15 (KB-01, KB-04, KB-07, KB-08, KB-09, KB-11, KB-13, KB-15)
        if any(k in q for k in ("dinh dưỡng", "đĩa ăn", "plate method", "carbohydrate", "tinh bột", "gi ", "muối", "đường tự do", "vận động", "thể dục", "150 phút", "theo dõi", "hba1c", "hạ đường huyết", "15-15", "bàn chân", "who pen")):
            for item in self.find_neighbors("DISEASE_DAI_THAO_DUONG", "MANAGED_BY"):
                p = item["target_properties"]
                rules_str = "; ".join(p.get("rules", p.get("steps", [])))
                summary = f"{p.get('benefit', '')}. {rules_str}".strip(". ")
                facts.append({
                    "node_id": item["target_id"],
                    "category": "Quản lý & Can thiệp lâm sàng",
                    "relation": "(:Disease)-[:MANAGED_BY]->(:ManagementMeasure)",
                    "entity": item["target_name"],
                    "summary": summary,
                    "source_docs": p.get("source_docs", ["KB-01", "KB-07", "KB-08"]),
                })

        # Nếu chưa khớp nhánh chuyên biệt, tìm kiếm từ khóa trên toàn bộ 112 Nodes của đồ thị
        if not facts:
            q_tokens = set(re.findall(r"\w+", q, flags=re.UNICODE))
            scored_nodes: list[tuple[int, dict[str, Any]]] = []
            for node in self.data["nodes"]:
                if "DocumentSection" in node["labels"]:
                    continue
                text_blob = json.dumps(node["properties"], ensure_ascii=False).lower()
                node_tokens = set(re.findall(r"\w+", text_blob, flags=re.UNICODE))
                overlap = len(q_tokens & node_tokens)
                if overlap > 0:
                    scored_nodes.append((overlap, node))
            scored_nodes.sort(key=lambda x: x[0], reverse=True)
            for _, node in scored_nodes[:top_k]:
                p = node["properties"]
                facts.append({
                    "node_id": node["id"],
                    "category": "/".join(node["labels"]),
                    "relation": "(:Entity)-[:EVIDENCED_IN]->(:KnowledgeSource)",
                    "entity": p.get("name", node["id"]),
                    "summary": p.get("definition") or p.get("description") or p.get("mechanism") or p.get("benefit") or p.get("title", ""),
                    "source_docs": p.get("source_docs", [p.get("doc_id", "KB-17")]),
                })

        selected = facts[:top_k]
        out: dict[str, Any] = {
            "status": "OK" if selected else "NO_GRAPH_MATCH",
            "graph_backend": "local_json_fallback",
            "kb_graph_nodes_total": len(self.nodes_by_id),
            "kb_graph_relationships_total": len(self.relationships),
            "facts": selected,
        }
        if live_error:
            out["live_fallback_reason"] = live_error
        return out


knowledge_graph = Neo4jKnowledgeGraph()


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")

    kg = Neo4jKnowledgeGraph()
    print("=== THỐNG KÊ NEO4J KNOWLEDGE BASE TỔNG HỢP (KB-01 ĐẾN KB-17) ===")
    print(f"- Tên KB: {kg.data['metadata']['kb_name']}")
    print(f"- Số tài liệu đã duyệt tích hợp: {kg.data['metadata']['approved_documents_included']} (KB-01..KB-17)")
    print(f"- Tổng số thực thể (Nodes): {kg.data['metadata']['node_count']}")
    print(f"- Tổng số quan hệ (Relationships): {kg.data['metadata']['relationship_count']}")

    creds = load_aura_credentials()
    neo4j_uri = creds.get("NEO4J_URI")
    if neo4j_uri:
        neo4j_user = creds.get("NEO4J_USERNAME") or creds.get("NEO4J_USER", "neo4j")
        neo4j_password = creds.get("NEO4J_PASSWORD", "")
        neo4j_db = creds.get("NEO4J_DATABASE", "neo4j")
        print(f"\nĐang đồng bộ toàn bộ 17 tài liệu lên Neo4j AuraDB ({neo4j_uri}, DB: {neo4j_db})...")
        res = kg.push_to_neo4j(neo4j_uri, neo4j_user, neo4j_password, database=neo4j_db, clean_first=True)
        print("Kết quả đồng bộ Neo4j AuraDB:", json.dumps(res, ensure_ascii=False, indent=2))
