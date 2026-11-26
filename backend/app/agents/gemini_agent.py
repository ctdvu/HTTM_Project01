"""Google Gemini API Agent grounded strictly in Hybrid RAG (data/kb), Neo4j kb_graph, Clinical Rules, ML & RL."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent
from backend.app.llm.privacy import mask_question
from backend.app.llm.validators import _FORBIDDEN_OUTPUT

ROOT = Path(__file__).resolve().parent.parent.parent.parent
COMPOSER_PROMPT_PATH = ROOT / "backend" / "app" / "llm" / "composer_system.txt"
DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite"
FALLBACK_GEMINI_MODELS: tuple[str, ...] = (
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
)
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _load_env_file_vars() -> dict[str, str]:
    """Read key=value pairs from project root .env without failing if absent."""
    env_path = ROOT / ".env"
    values: dict[str, str] = {}
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            k, v = stripped.split("=", 1)
            values[k.strip()] = v.strip().strip('"').strip("'")
    return values


class GeminiLLMAgent(BaseAgent):
    """Autonomous LLM Synthesis Agent powered by Google Gemini API (GEMINI_API_KEY) with KB/RAG grounding & safety checks."""

    agent_id = "gemini_llm_agent"
    name = "Gemini LLM Grounded Agent"
    agent_type = AgentType.LLM_API
    role = "Tác tử tổng hợp ngôn ngữ tự nhiên bằng Google Gemini API (GEMINI_API_KEY), tổng hợp có kiểm chứng từ KB Neo4j, Hybrid RAG, Rule Engine, ML và RL"
    capabilities = (
        "gemini_api_synthesis",
        "pii_privacy_masking",
        "rag_and_kb_graph_grounding",
        "rl_style_adaptation",
        "post_generation_safety_validation",
        "graceful_deterministic_fallback",
    )

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float = 25.0,
    ) -> None:
        self._runtime_api_key: str | None = api_key
        self._runtime_model: str | None = model
        self.timeout_seconds = timeout_seconds
        self._system_prompt = self._load_system_prompt()

    @staticmethod
    def _load_system_prompt() -> str:
        if COMPOSER_PROMPT_PATH.exists():
            return COMPOSER_PROMPT_PATH.read_text(encoding="utf-8").strip()
        return (
            "Bạn là trợ lý giáo dục sức khỏe GlucoSense AI về đái tháo đường típ 2. "
            "Chỉ trả lời dựa trên tài liệu KB, đồ thị tri thức Neo4j và kết quả phân tích đính kèm. "
            "Không chẩn đoán, không kê đơn hoặc thay đổi liều thuốc."
        )

    def get_api_key(self, override_key: str | None = None) -> str:
        if override_key and override_key.strip():
            return override_key.strip()
        if self._runtime_api_key and self._runtime_api_key.strip():
            return self._runtime_api_key.strip()
        env_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if env_key and env_key.strip():
            return env_key.strip()
        file_vars = _load_env_file_vars()
        return (file_vars.get("GEMINI_API_KEY") or file_vars.get("GOOGLE_API_KEY") or "").strip()

    def get_model(self, override_model: str | None = None) -> str:
        if override_model and override_model.strip():
            return override_model.strip()
        if self._runtime_model and self._runtime_model.strip():
            return self._runtime_model.strip()
        env_model = os.getenv("GEMINI_MODEL")
        if env_model and env_model.strip():
            return env_model.strip()
        file_vars = _load_env_file_vars()
        return (file_vars.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip()

    def configure(self, api_key: str | None = None, model: str | None = None) -> dict[str, Any]:
        """Update Gemini API key and/or model at runtime (kept in memory, never logged in plain text)."""
        if api_key is not None:
            self._runtime_api_key = api_key.strip() or None
        if model is not None and model.strip():
            self._runtime_model = model.strip()
        configured = bool(self.get_api_key())
        return {
            "status": "OK",
            "configured": configured,
            "model": self.get_model(),
            "key_preview": self._masked_key_preview(self.get_api_key()),
        }

    @staticmethod
    def _masked_key_preview(key: str) -> str:
        if not key:
            return ""
        if len(key) <= 8:
            return "****"
        return f"{key[:4]}...{key[-4:]}"

    def _build_grounded_prompt(
        self,
        *,
        masked_question: str,
        evidence: list[dict[str, Any]],
        kb_graph_facts: list[dict[str, Any]],
        fired_rules: list[dict[str, Any]],
        ml_result: dict[str, Any],
        coaching_modules: list[dict[str, Any]],
        q_learning_plan: list[dict[str, Any]] | None = None,
        rl_action: str,
        rl_style: str,
    ) -> str:
        sections: list[str] = [
            f"CÂU HỎI NGƯỜI DÙNG (đã ẩn danh PII): {masked_question}",
            f"CHIẾN LƯỢC TỪ RL POLICY AGENT: {rl_action} (phong cách: {rl_style})",
        ]

        if evidence:
            ev_lines = []
            for item in evidence[:4]:
                ev_lines.append(
                    f"- [{item['doc_id']} | {item['chunk_id']} | {item['title']}, tr. {item['page']}]: {item['excerpt']}"
                )
            sections.append("BẰNG CHỨNG TỪ HYBRID RAG (data/kb - ĐÃ DUYỆT):\n" + "\n".join(ev_lines))

        if kb_graph_facts:
            kg_lines = []
            for fact in kb_graph_facts[:5]:
                srcs = ", ".join(fact.get("source_docs", []))
                kg_lines.append(
                    f"- ({fact.get('category', 'Graph')}) {fact.get('entity', '')}: {fact.get('summary', '')} [Nguồn: {srcs}]"
                )
            sections.append("TRI THỨC TỪ ĐỒ THỊ NEO4J (kb_graph):\n" + "\n".join(kg_lines))

        if fired_rules:
            r_lines = [
                f"- [{r['rule_id']} | {r['reference_doc']}]: {r['conclusion']}"
                for r in fired_rules[:5]
                if r.get("conclusion")
            ]
            if r_lines:
                sections.append("KẾT QUẢ TỪ CLINICAL RULE-BASED AGENT:\n" + "\n".join(r_lines))

        if ml_result and ml_result.get("status") == "OK":
            sections.append(
                f"KẾT QUẢ TỪ ML RISK AGENT (tham khảo nghiên cứu): Nhóm {ml_result.get('risk_band')} "
                f"(điểm={ml_result.get('score')}, ngưỡng={ml_result.get('decision_threshold')}). "
                f"Lưu ý: {ml_result.get('usage_note', '')}"
            )

        if q_learning_plan:
            q_lines = [
                f"- Bước {p['step']}: {p['label']} (Q={p['q_value']}) [{p['source_doc']}]: {p['detail']}"
                for p in q_learning_plan[:4]
            ]
            sections.append("LỘ TRÌNH TỐI ƯU TỪ Q-LEARNING CARE AGENT (MDP):\n" + "\n".join(q_lines))

        if coaching_modules:
            c_lines = [
                f"- {m['domain']} [{m['source_doc']}]: {'; '.join(m['steps'][:2])}" for m in coaching_modules[:3]
            ]
            sections.append("GỢI Ý LỐI SỐNG TỪ LIFESTYLE COACHING AGENT:\n" + "\n".join(c_lines))

        sections.append(
            "YÊU CẦU ĐẦU RA:\n"
            "1. Trả lời bằng tiếng Việt rõ ràng, thân thiện, súc tích (3-6 câu hoặc gạch đầu dòng ngắn).\n"
            "2. CHỈ sử dụng thông tin có căn cứ ở trên; gắn trích dẫn dạng [KB-XX] tương ứng với nguồn đã cung cấp.\n"
            "3. Nếu có dữ liệu từ Đồ thị Neo4j kb_graph, giữ rõ ghi chú '(Nguồn Đồ thị Tri thức Neo4j kb_graph)'.\n"
            "4. Tuyệt đối KHÔNG kê đơn, KHÔNG chỉ định hoặc chỉnh liều thuốc, KHÔNG chẩn đoán xác định.\n"
            "5. Nếu hoàn toàn không có bằng chứng liên quan, chỉ viết đúng một dòng: KHONG_DU_BANG_CHUNG"
        )
        return "\n\n".join(sections)

    def _call_gemini_rest(self, *, api_key: str, model: str, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        """Call Google Gemini generateContent REST API using Python stdlib urllib (zero extra SDK dependency)."""
        url = f"{GEMINI_API_BASE}/{model}:generateContent?key={api_key}"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "topP": 0.9,
                "maxOutputTokens": 700,
            },
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib_request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib_request.urlopen(req, timeout=self.timeout_seconds) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)

    @staticmethod
    def _extract_text_from_response(raw_json: dict[str, Any]) -> tuple[str, str]:
        candidates = raw_json.get("candidates") or []
        if not candidates:
            block_reason = (raw_json.get("promptFeedback") or {}).get("blockReason", "NO_CANDIDATES")
            return "", str(block_reason)
        cand = candidates[0]
        finish_reason = str(cand.get("finishReason") or "STOP")
        parts = (cand.get("content") or {}).get("parts") or []
        text = "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict)).strip()
        return text, finish_reason

    @staticmethod
    def _validate_generated_text(
        text: str,
        evidence: list[dict[str, Any]],
        kb_graph_facts: list[dict[str, Any]],
        fired_rules: list[dict[str, Any]] | None = None,
        coaching_modules: list[dict[str, Any]] | None = None,
        q_learning_plan: list[dict[str, Any]] | None = None,
    ) -> tuple[bool, str]:
        if not text:
            return False, "EMPTY_RESPONSE"
        if text.strip() == "KHONG_DU_BANG_CHUNG":
            return False, "MODEL_INSUFFICIENT_EVIDENCE"
        if _FORBIDDEN_OUTPUT.search(text):
            return False, "UNSAFE_CLINICAL_CLAIM"
        # Check that any cited KB-XX doc actually exists in retrieved evidence, graph, rules, coaching, or Q-learning sources
        allowed_docs = {ev.get("doc_id", "").upper() for ev in evidence if ev.get("doc_id")}
        for fact in kb_graph_facts:
            for src in fact.get("source_docs", []):
                allowed_docs.add(str(src).upper())
        for rule in fired_rules or []:
            for doc_id in re.findall(r"KB-\d{2}", str(rule.get("reference_doc", "")).upper()):
                allowed_docs.add(doc_id)
        for mod in coaching_modules or []:
            for doc_id in re.findall(r"KB-\d{2}", str(mod.get("source_doc", "")).upper()):
                allowed_docs.add(doc_id)
        for step in q_learning_plan or []:
            for doc_id in re.findall(r"KB-\d{2}", str(step.get("source_doc", "")).upper()):
                allowed_docs.add(doc_id)
        cited_docs = set(re.findall(r"KB-\d{2}", text.upper()))
        invalid_docs = [d for d in cited_docs if allowed_docs and d not in allowed_docs]
        if invalid_docs:
            return False, f"UNVERIFIED_CITATIONS:{','.join(sorted(invalid_docs))}"
        return True, "OK"

    def _call_with_model_fallback(
        self, *, api_key: str, primary_model: str, system_prompt: str, user_prompt: str
    ) -> tuple[dict[str, Any], str, str | None]:
        """Try primary_model first; automatically fallback to active Gemini models on HTTP 404/429."""
        candidates: list[str] = [primary_model]
        for fb in FALLBACK_GEMINI_MODELS:
            if fb not in candidates:
                candidates.append(fb)

        last_http_err: urllib_error.HTTPError | None = None
        for idx, candidate in enumerate(candidates):
            try:
                raw_json = self._call_gemini_rest(
                    api_key=api_key,
                    model=candidate,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                )
                fallback_from = primary_model if idx > 0 else None
                return raw_json, candidate, fallback_from
            except urllib_error.HTTPError as exc:
                last_http_err = exc
                if exc.code in (404, 429, 500, 503) and idx + 1 < len(candidates):
                    continue
                raise
        assert last_http_err is not None
        raise last_http_err

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        message = str(context.get("message", ""))
        masked_info = mask_question(message)
        use_gemini = context.get("use_gemini", True)
        api_key = self.get_api_key(context.get("gemini_api_key"))
        model = self.get_model(context.get("gemini_model"))

        evidence = list(context.get("evidence") or [])
        kb_graph_facts = list((context.get("kb_graph") or {}).get("facts") or [])
        fired_rules = list((context.get("rule_data") or {}).get("fired_rules") or [])
        ml_result = dict(context.get("ml_data") or {})
        q_learning_plan = list((context.get("q_learning_data") or {}).get("plan") or [])
        coaching_modules = list((context.get("coaching_data") or {}).get("modules") or [])
        rl_action = str(context.get("rl_action") or "CONCISE_KB_DIRECT")
        rl_style = str((context.get("rl_action_config") or {}).get("gemini_style") or "direct_educational")

        base_meta = {
            "provider": "google_gemini",
            "model": model,
            "configured": bool(api_key),
            "key_preview": self._masked_key_preview(api_key),
            "masked_question": masked_info["question"],
            "redacted": masked_info["masked"],
        }

        if not use_gemini:
            return AgentResponse(
                agent_id=self.agent_id,
                agent_name=self.name,
                agent_type=self.agent_type.value,
                status="DISABLED_BY_REQUEST",
                summary="",
                data={**base_meta, "enabled": False, "mode": "disabled_by_request"},
                confidence=0.0,
                actions_taken=["gemini:disabled_by_request"],
                metadata=base_meta,
            )

        if not api_key:
            return AgentResponse(
                agent_id=self.agent_id,
                agent_name=self.name,
                agent_type=self.agent_type.value,
                status="API_KEY_NOT_CONFIGURED",
                summary="",
                data={
                    **base_meta,
                    "enabled": False,
                    "mode": "fallback_deterministic_no_api_key",
                    "hint": "Đặt biến môi trường GEMINI_API_KEY (hoặc file .env / nhập trên giao diện demo) để kích hoạt Gemini Agent.",
                },
                confidence=0.0,
                actions_taken=["gemini:no_api_key_fallback"],
                metadata=base_meta,
            )

        if not (evidence or kb_graph_facts or fired_rules or ml_result.get("status") == "OK" or q_learning_plan):
            return AgentResponse(
                agent_id=self.agent_id,
                agent_name=self.name,
                agent_type=self.agent_type.value,
                status="SKIPPED_NO_EVIDENCE",
                summary="",
                data={**base_meta, "enabled": True, "mode": "skipped_no_grounded_context"},
                confidence=0.0,
                actions_taken=["gemini:skipped_no_evidence"],
                metadata=base_meta,
            )

        prompt = self._build_grounded_prompt(
            masked_question=str(masked_info["question"]),
            evidence=evidence,
            kb_graph_facts=kb_graph_facts,
            fired_rules=fired_rules,
            ml_result=ml_result,
            coaching_modules=coaching_modules,
            q_learning_plan=q_learning_plan,
            rl_action=rl_action,
            rl_style=rl_style,
        )

        try:
            raw_json, active_model, fallback_from = self._call_with_model_fallback(
                api_key=api_key,
                primary_model=model,
                system_prompt=self._system_prompt,
                user_prompt=prompt,
            )
            effective_meta = {**base_meta, "model": active_model}
            if fallback_from:
                effective_meta["fallback_from"] = fallback_from

            generated_text, finish_reason = self._extract_text_from_response(raw_json)
            ok, reason = self._validate_generated_text(
                generated_text, evidence, kb_graph_facts, fired_rules, coaching_modules, q_learning_plan
            )
            if not ok:
                return AgentResponse(
                    agent_id=self.agent_id,
                    agent_name=self.name,
                    agent_type=self.agent_type.value,
                    status="VALIDATION_REJECTED",
                    summary="",
                    data={
                        **effective_meta,
                        "enabled": True,
                        "mode": "fallback_validation_rejected",
                        "reason": reason,
                        "finish_reason": finish_reason,
                    },
                    confidence=0.0,
                    actions_taken=[f"gemini:rejected:{reason}"],
                    metadata=effective_meta,
                )

            return AgentResponse(
                agent_id=self.agent_id,
                agent_name=self.name,
                agent_type=self.agent_type.value,
                status="OK",
                summary=generated_text,
                data={
                    **effective_meta,
                    "enabled": True,
                    "mode": "gemini_rag_kb_grounded",
                    "finish_reason": finish_reason,
                    "used_rag_chunks": len(evidence),
                    "used_graph_facts": len(kb_graph_facts),
                    "used_rules": len(fired_rules),
                },
                confidence=0.92,
                actions_taken=[f"gemini:generated:{active_model}", f"finish:{finish_reason}"],
                metadata=effective_meta,
            )
        except urllib_error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="ignore")[:300]
            except Exception:
                pass
            return AgentResponse(
                agent_id=self.agent_id,
                agent_name=self.name,
                agent_type=self.agent_type.value,
                status="API_ERROR_FALLBACK",
                summary="",
                data={
                    **base_meta,
                    "enabled": True,
                    "mode": "fallback_http_error",
                    "http_status": exc.code,
                    "error": err_body or str(exc),
                },
                confidence=0.0,
                actions_taken=[f"gemini:http_error_{exc.code}"],
                metadata=base_meta,
            )
        except Exception as exc:
            return AgentResponse(
                agent_id=self.agent_id,
                agent_name=self.name,
                agent_type=self.agent_type.value,
                status="API_ERROR_FALLBACK",
                summary="",
                data={
                    **base_meta,
                    "enabled": True,
                    "mode": "fallback_exception",
                    "error": f"{type(exc).__name__}: {exc}",
                },
                confidence=0.0,
                actions_taken=[f"gemini:error:{type(exc).__name__}"],
                metadata=base_meta,
            )

    def health_info(self) -> dict[str, Any]:
        info = super().health_info()
        key = self.get_api_key()
        info["provider"] = "Google Gemini REST API"
        info["model"] = self.get_model()
        info["api_key_configured"] = bool(key)
        info["key_preview"] = self._masked_key_preview(key)
        info["env_vars_supported"] = ["GEMINI_API_KEY", "GOOGLE_API_KEY", "GEMINI_MODEL"]
        return info
