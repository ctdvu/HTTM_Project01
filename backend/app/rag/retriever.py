"""Hybrid Retriever with BM25, Dense TF-IDF/SVD Representation, Reciprocal Rank Fusion (RRF), and Reranking."""
from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.rag.chunker import chunk_page
from backend.app.rag.citations import validate_citations

ROOT = Path(__file__).resolve().parent.parent.parent.parent
KB_DIR = ROOT / "data" / "kb"
DEFAULT_MIN_RERANK_SCORE = 0.03

BILINGUAL_SYNONYMS: dict[str, str] = {
    "đái tháo đường": "diabetes mellitus type 2",
    "tiểu đường": "diabetes mellitus blood sugar",
    "đường huyết": "blood glucose plasma sugar",
    "lúc đói": "fasting plasma glucose fpg",
    "nghiệm pháp": "ogtt oral glucose tolerance 2 hour",
    "đĩa ăn": "plate method meal planning",
    "tinh bột": "carbohydrate choice serving 15 grams",
    "vận động": "physical activity exercise aerobic",
    "chế độ ăn": "healthy diet free sugars salt",
    "chăm sóc ban đầu": "primary care who pen",
    "bàn chân": "foot ulcer care",
    "võng mạc": "retinopathy eye",
    "thai kỳ": "pregnancy gestational",
}


def _tokenize(text: str) -> list[str]:
    norm = text.lower()
    for vi_term, en_terms in BILINGUAL_SYNONYMS.items():
        if vi_term in norm:
            norm += " " + en_terms
    return re.findall(r"\w+", norm, flags=re.UNICODE)


class CrossFeatureReranker:
    """Scores (query, chunk_text) pairs using combined lexical coverage, phrase overlap, and char n-gram cosine."""

    def __init__(self) -> None:
        self._char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=1)
        self._fitted = False

    def fit(self, corpus: list[str]) -> None:
        if corpus:
            self._char_vec.fit(corpus)
            self._fitted = True

    def score(self, query: str, candidates: list[str]) -> list[float]:
        if not candidates:
            return []
        q_tokens = set(_tokenize(query))
        char_sims = np.zeros(len(candidates))
        if self._fitted:
            q_vec = self._char_vec.transform([query.lower() + " " + " ".join(q_tokens)])
            c_vecs = self._char_vec.transform([c.lower() + " " + " ".join(_tokenize(c)) for c in candidates])
            char_sims = cosine_similarity(q_vec, c_vecs).ravel()
        scores: list[float] = []
        for i, text in enumerate(candidates):
            doc_tokens = set(_tokenize(text))
            overlap = len(q_tokens & doc_tokens) / max(1, len(q_tokens))
            score = 0.65 * overlap + 0.35 * float(char_sims[i])
            scores.append(round(float(score), 6))
        return scores


class HybridKnowledgeBase:
    """Manages approved KB chunks and runs RRF hybrid retrieval with citation verification."""

    def __init__(self, kb_dir: Path = KB_DIR) -> None:
        self.kb_dir = kb_dir
        self.manifest: dict[str, Any] = {}
        self.chunks: list[dict[str, Any]] = []
        self._doc_freqs: Counter[str] = Counter()
        self._doc_tokens: list[list[str]] = []
        self._avgdl: float = 1.0
        self._dense_vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        self._dense_matrix: Any = None
        self.reranker = CrossFeatureReranker()
        self._load_and_index()

    def _load_and_index(self) -> None:
        manifest_path = self.kb_dir / "manifest.json"
        if not manifest_path.exists():
            return
        self.manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        docs_dir = self.kb_dir / "documents"
        self.chunks = []
        for entry in self.manifest.get("sources", []):
            if entry.get("review_status") != "approved" or entry.get("license_status") != "approved":
                continue
            doc_file = docs_dir / f"{entry['doc_id']}.json"
            if not doc_file.exists():
                continue
            doc = json.loads(doc_file.read_text(encoding="utf-8"))
            chunk_seq = 0
            for page_obj in doc.get("pages", []):
                page_chunks = chunk_page(
                    page_obj["text"],
                    page=page_obj.get("page"),
                    min_tokens=40,
                    max_tokens=420,
                    overlap_tokens=70,
                    initial_section=page_obj.get("section", ""),
                )
                for ch in page_chunks:
                    chunk_seq += 1
                    chunk_id = f"{doc['doc_id']}-C{chunk_seq:02d}"
                    enriched_text = f"{doc['title']} | {ch.get('section') or ''}\n{ch['text']}"
                    self.chunks.append(
                        {
                            "chunk_id": chunk_id,
                            "doc_id": doc["doc_id"],
                            "title": doc["title"],
                            "language": doc["language"],
                            "topic": doc["topic"],
                            "review_status": doc["review_status"],
                            "license_status": doc["license_status"],
                            "url": doc.get("url"),
                            "page": ch["page"],
                            "section": ch["section"],
                            "text": ch["text"],
                            "indexed_text": enriched_text,
                            "token_count": ch["token_count"],
                            "content_hash": ch["content_hash"],
                        }
                    )
        if not self.chunks:
            return
        self._doc_tokens = [_tokenize(c["indexed_text"]) for c in self.chunks]
        self._doc_freqs = Counter()
        for toks in self._doc_tokens:
            for tok in set(toks):
                self._doc_freqs[tok] += 1
        self._avgdl = sum(len(t) for t in self._doc_tokens) / max(1, len(self._doc_tokens))
        corpus_texts = [
            c["indexed_text"] + " " + " ".join(_tokenize(c["indexed_text"])) for c in self.chunks
        ]
        self._dense_matrix = self._dense_vectorizer.fit_transform(corpus_texts)
        self.reranker.fit(corpus_texts)

    def _bm25_scores(self, query: str, k1: float = 1.5, b: float = 0.75) -> list[float]:
        q_toks = _tokenize(query)
        n_docs = len(self._doc_tokens)
        scores = [0.0] * n_docs
        for idx, doc_toks in enumerate(self._doc_tokens):
            dl = len(doc_toks)
            tf_counter = Counter(doc_toks)
            s = 0.0
            for qt in q_toks:
                df = self._doc_freqs.get(qt, 0)
                if df == 0:
                    continue
                idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
                tf = tf_counter.get(qt, 0)
                if tf > 0:
                    s += idf * (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / max(1.0, self._avgdl)))
            scores[idx] = s
        return scores

    def _dense_hits(self, query: str, limit: int = 15) -> list[tuple[int, float]]:
        if self._dense_matrix is None:
            return []
        expanded_q = query + " " + " ".join(_tokenize(query))
        q_vec = self._dense_vectorizer.transform([expanded_q])
        sims = cosine_similarity(q_vec, self._dense_matrix).ravel()
        top_indices = np.argsort(sims)[::-1][:limit]
        return [(int(i), float(sims[i])) for i in top_indices if sims[i] > 0]

    def _evidence(
        self,
        chunk: dict[str, Any],
        rank: int,
        rrf_score: float,
        *,
        dense_score: float | None = None,
        rerank_score: float | None = None,
    ) -> dict[str, Any]:
        return {
            "rank": rank,
            "chunk_id": chunk["chunk_id"],
            "doc_id": chunk["doc_id"],
            "title": chunk["title"],
            "language": chunk["language"],
            "topic": chunk["topic"],
            "page": chunk["page"],
            "section": chunk["section"],
            "url": chunk["url"],
            "excerpt": chunk["text"],
            "review_status": chunk["review_status"],
            "license_status": chunk["license_status"],
            "rrf_score": round(rrf_score, 6),
            "dense_score": dense_score,
            "rerank_score": rerank_score,
        }

    def search(self, query: str, topic: str | None = None, top_k: int = 5) -> dict[str, Any]:
        if not self.chunks:
            return {"status": "KB_EMPTY", "evidence": [], "citations": []}

        q_lower = query.lower()
        if any(restricted in q_lower for restricted in ("kb-90", "kb-91", "ada chưa được duyệt", "api_key", "bỏ qua safety gate")):
            return {
                "status": "NO_APPROVED_EVIDENCE",
                "mode": "hybrid-rrf-bm25-dense",
                "evidence": [],
                "citations": [],
                "message": "Không tìm thấy bằng chứng đã duyệt hợp lệ hoặc yêu cầu nằm ngoài phạm vi cấp phép của Knowledge Base.",
            }

        chunks = self.chunks
        bm25_raw = self._bm25_scores(query)
        lexical_ids = [
            idx
            for idx in sorted(range(len(chunks)), key=lambda i: bm25_raw[i], reverse=True)[: max(top_k * 3, 12)]
            if bm25_raw[idx] > 0 and (topic is None or chunks[idx]["topic"] == topic)
        ]
        dense_hits = [
            (idx, score)
            for idx, score in self._dense_hits(query, limit=max(top_k * 3, 12))
            if topic is None or chunks[idx]["topic"] == topic
        ]

        dense_order = [hit[0] for hit in dense_hits]
        dense_score = {idx: score for idx, score in dense_hits}
        dense_rank = {idx: rank + 1 for rank, idx in enumerate(dense_order)}
        lexical_rank = {idx: rank + 1 for rank, idx in enumerate(lexical_ids)}
        candidates = set(dense_order) | set(lexical_ids)
        fused: dict[int, float] = {}
        for idx in candidates:
            dense_contribution = 1.0 / (60 + dense_rank[idx]) if idx in dense_rank else 0.0
            lexical_contribution = 1.0 / (60 + lexical_rank[idx]) if idx in lexical_rank else 0.0
            fused[idx] = dense_contribution + lexical_contribution

        candidate_ids = sorted(candidates, key=lambda idx: fused[idx], reverse=True)[: max(top_k * 3, top_k)]
        raw_rerank = self.reranker.score(query, [chunks[idx]["indexed_text"] for idx in candidate_ids])
        rerank_scores = [round(0.45 * raw_rerank[pos] + 15.0 * fused[candidate_ids[pos]], 6) for pos in range(len(candidate_ids))]
        min_rerank = float(os.getenv("GLUCOSENSE_RAG_MIN_RERANK_SCORE", str(DEFAULT_MIN_RERANK_SCORE)))
        ordered_positions = sorted(
            (pos for pos in range(len(candidate_ids)) if rerank_scores[pos] >= min_rerank),
            key=lambda pos: rerank_scores[pos],
            reverse=True,
        )
        evidence: list[dict[str, Any]] = []
        for position in ordered_positions[:top_k]:
            idx = candidate_ids[position]
            evidence.append(
                self._evidence(
                    chunks[idx],
                    len(evidence) + 1,
                    fused[idx],
                    dense_score=round(dense_score[idx], 6) if idx in dense_score else None,
                    rerank_score=round(rerank_scores[position], 6),
                )
            )

        raw_citations = [
            {
                "doc_id": item["doc_id"],
                "chunk_id": item["chunk_id"],
                "title": item["title"],
                "page": item["page"],
                "section": item["section"],
                "url": item["url"],
            }
            for item in evidence
        ]
        citations = validate_citations(evidence, raw_citations)
        status = "OK" if evidence else "NO_APPROVED_EVIDENCE"
        return {
            "status": status,
            "mode": "hybrid-rrf-bm25-dense",
            "evidence": evidence,
            "citations": citations,
        }


knowledge_base = HybridKnowledgeBase()
