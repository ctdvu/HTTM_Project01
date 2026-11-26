"""Reinforcement Learning Policy Agent (Tabular Q-Learning + UCB + Online Human Feedback)."""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent
from backend.app.clinical.screening import should_screen_risk

ROOT = Path(__file__).resolve().parent.parent.parent.parent
DEFAULT_QTABLE_PATH = ROOT / "data" / "rl" / "rl_q_table.json"

RL_ACTIONS: dict[str, dict[str, Any]] = {
    "RULE_FIRST_RAG": {
        "label": "Ưu tiên Luật lâm sàng + RAG kiểm chứng",
        "rag_top_k": 4,
        "graph_top_k": 3,
        "enable_coaching": True,
        "gemini_style": "clinical_clear_concise",
        "description": "Chạy Rule-Based Expert trước, đính kèm RAG/KB giải thích ngắn gọn và quy tắc lâm sàng.",
    },
    "GRAPH_DEEP_SYNTHESIS": {
        "label": "Tổng hợp sâu Đồ thị Neo4j + Hybrid RAG",
        "rag_top_k": 5,
        "graph_top_k": 6,
        "enable_coaching": False,
        "gemini_style": "structured_graph_rag",
        "description": "Ưu tiên truy vấn đa bước Neo4j kb_graph kết hợp Hybrid RAG cho câu hỏi chẩn đoán/biến chứng/phân loại.",
    },
    "ML_RISK_COACHING_PLAN": {
        "label": "Đánh giá ML + Kế hoạch lối sống cá nhân hóa",
        "rag_top_k": 4,
        "graph_top_k": 4,
        "enable_coaching": True,
        "gemini_style": "risk_coach_empathetic",
        "description": "Kết hợp dự đoán ML (GBDT+SHAP), lịch sử đường huyết và kế hoạch phòng ngừa Plate Method / WHO PEN.",
    },
    "CONCISE_KB_DIRECT": {
        "label": "Tra cứu trực tiếp KB/RAG súc tích",
        "rag_top_k": 3,
        "graph_top_k": 3,
        "enable_coaching": False,
        "gemini_style": "direct_educational",
        "description": "Phản hồi súc tích, trích dẫn trực tiếp tài liệu Bộ Y tế/WHO với độ trễ thấp.",
    },
    "DETAILED_LIFESTYLE_COACH": {
        "label": "Huấn luyện lối sống & Phòng ngừa chi tiết",
        "rag_top_k": 5,
        "graph_top_k": 4,
        "enable_coaching": True,
        "gemini_style": "coaching_step_by_step",
        "description": "Tạo lộ trình dinh dưỡng (Plate Method), vận động (WHO PEN) và chăm sóc bàn chân kèm dẫn chứng KB.",
    },
}

ACTION_NAMES = list(RL_ACTIONS.keys())


def _categorize_query(message: str, parsed: dict[str, Any]) -> str:
    norm = message.lower()
    if any(k in norm for k in ("đánh giá hồ sơ", "phân tích hồ sơ", "dự đoán nguy cơ hồ sơ", "mô hình đánh giá", "lịch sử chỉ số")):
        return "ml_profile_risk"
    if parsed.get("glucose_value") is not None or parsed.get("hba1c_value") is not None or (
        parsed.get("weight_kg") is not None and parsed.get("height_cm") is not None
    ):
        return "lab_or_bmi"
    if should_screen_risk(message):
        return "screening_qd3087"
    if any(k in norm for k in ("biến chứng", "võng mạc", "thận", "thần kinh", "tim mạch", "tiêu chuẩn", "chẩn đoán", "phân loại", "mấy loại")):
        return "diagnosis_or_complications"
    if any(k in norm for k in ("plate method", "đĩa ăn", "dinh dưỡng", "chế độ ăn", "vận động", "thể dục", "bàn chân", "tinh bột")):
        return "lifestyle_and_care"
    return "general_education"


class DiabetesAdvisorySimEnv:
    """Offline reinforcement learning simulator modeling multi-agent strategy rewards across diabetes intents."""

    _OPTIMAL_REWARDS: dict[str, dict[str, float]] = {
        "lab_or_bmi": {
            "RULE_FIRST_RAG": 0.95,
            "GRAPH_DEEP_SYNTHESIS": 0.45,
            "ML_RISK_COACHING_PLAN": 0.55,
            "CONCISE_KB_DIRECT": 0.40,
            "DETAILED_LIFESTYLE_COACH": 0.50,
        },
        "screening_qd3087": {
            "RULE_FIRST_RAG": 0.90,
            "GRAPH_DEEP_SYNTHESIS": 0.40,
            "ML_RISK_COACHING_PLAN": 0.80,
            "CONCISE_KB_DIRECT": 0.35,
            "DETAILED_LIFESTYLE_COACH": 0.65,
        },
        "ml_profile_risk": {
            "RULE_FIRST_RAG": 0.55,
            "GRAPH_DEEP_SYNTHESIS": 0.35,
            "ML_RISK_COACHING_PLAN": 0.98,
            "CONCISE_KB_DIRECT": 0.25,
            "DETAILED_LIFESTYLE_COACH": 0.60,
        },
        "diagnosis_or_complications": {
            "RULE_FIRST_RAG": 0.50,
            "GRAPH_DEEP_SYNTHESIS": 0.96,
            "ML_RISK_COACHING_PLAN": 0.35,
            "CONCISE_KB_DIRECT": 0.65,
            "DETAILED_LIFESTYLE_COACH": 0.55,
        },
        "lifestyle_and_care": {
            "RULE_FIRST_RAG": 0.45,
            "GRAPH_DEEP_SYNTHESIS": 0.55,
            "ML_RISK_COACHING_PLAN": 0.60,
            "CONCISE_KB_DIRECT": 0.50,
            "DETAILED_LIFESTYLE_COACH": 0.96,
        },
        "general_education": {
            "RULE_FIRST_RAG": 0.50,
            "GRAPH_DEEP_SYNTHESIS": 0.78,
            "ML_RISK_COACHING_PLAN": 0.30,
            "CONCISE_KB_DIRECT": 0.90,
            "DETAILED_LIFESTYLE_COACH": 0.60,
        },
    }

    @classmethod
    def sample_state(cls, rng: random.Random) -> tuple[str, str]:
        cat = rng.choice(list(cls._OPTIMAL_REWARDS.keys()))
        has_meas = 1 if cat == "lab_or_bmi" else rng.choice([0, 0, 1])
        has_prof = 1 if cat == "ml_profile_risk" else rng.choice([0, 1])
        state_key = f"{cat}|meas={has_meas}|prof={has_prof}"
        return cat, state_key

    @classmethod
    def step(cls, cat: str, action: str, rng: random.Random) -> float:
        base = cls._OPTIMAL_REWARDS.get(cat, {}).get(action, 0.4)
        noise = rng.gauss(0.0, 0.05)
        return max(-1.0, min(1.0, base + noise))


class RLPolicyAgent(BaseAgent):
    """Tabular Q-Learning + UCB Reinforcement Learning Agent optimizing multi-agent orchestration & coaching."""

    agent_id = "rl_policy_agent"
    name = "RL Policy Agent (Q-Learning)"
    agent_type = AgentType.REINFORCEMENT_LEARNING
    role = "Tác tử Học tăng cường (Q-Learning + UCB) tối ưu chiến lược điều phối đa tác tử, truy xuất KB/RAG và huấn luyện lối sống theo phản hồi"
    capabilities = (
        "tabular_q_learning",
        "ucb_exploration",
        "adaptive_rag_graph_routing",
        "online_feedback_reinforcement",
        "persistent_q_table",
    )

    def __init__(
        self,
        qtable_path: Path = DEFAULT_QTABLE_PATH,
        alpha: float = 0.2,
        gamma: float = 0.85,
        epsilon: float = 0.08,
        ucb_c: float = 0.35,
    ) -> None:
        self.qtable_path = qtable_path
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.ucb_c = ucb_c
        self.q_table: dict[str, dict[str, float]] = {}
        self.visit_counts: dict[str, dict[str, int]] = {}
        self.total_episodes: int = 0
        self.online_updates: int = 0
        self.cumulative_reward: float = 0.0
        self.recent_episodes: dict[str, dict[str, Any]] = {}
        self._rng = random.Random(42)
        self._load_or_bootstrap()

    def _ensure_state(self, state_key: str) -> None:
        if state_key not in self.q_table:
            self.q_table[state_key] = {a: 0.0 for a in ACTION_NAMES}
        if state_key not in self.visit_counts:
            self.visit_counts[state_key] = {a: 0 for a in ACTION_NAMES}

    def _load_or_bootstrap(self) -> None:
        if self.qtable_path.exists():
            try:
                payload = json.loads(self.qtable_path.read_text(encoding="utf-8"))
                self.q_table = payload.get("q_table", {})
                self.visit_counts = payload.get("visit_counts", {})
                self.total_episodes = int(payload.get("total_episodes", 0))
                self.online_updates = int(payload.get("online_updates", 0))
                self.cumulative_reward = float(payload.get("cumulative_reward", 0.0))
                if self.q_table:
                    return
            except Exception:
                pass
        self.train_offline(episodes=1000, save=True)

    def save(self) -> None:
        import os

        target = Path("/tmp/glucosense_rl") / self.qtable_path.name if (os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME")) else self.qtable_path
        payload = {
            "algorithm": "Tabular Q-Learning + UCB",
            "alpha": self.alpha,
            "gamma": self.gamma,
            "epsilon": self.epsilon,
            "total_episodes": self.total_episodes,
            "online_updates": self.online_updates,
            "cumulative_reward": round(self.cumulative_reward, 4),
            "q_table": self.q_table,
            "visit_counts": self.visit_counts,
        }
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    def train_offline(self, episodes: int = 800, save: bool = True) -> dict[str, Any]:
        """Train the Q-table on the offline simulated diabetes multi-agent environment using UCB + Q-Learning."""
        rng = random.Random(42 + self.total_episodes)
        ep_rewards: list[float] = []
        for ep in range(episodes):
            cat, state_key = DiabetesAdvisorySimEnv.sample_state(rng)
            self._ensure_state(state_key)
            counts = self.visit_counts[state_key]
            q_vals = self.q_table[state_key]
            unvisited = [a for a in ACTION_NAMES if counts[a] == 0]
            if unvisited:
                action = unvisited[0]
            else:
                total_v = sum(counts.values()) + 1
                c_decay = max(0.05, 0.7 * (0.996 ** ep))
                action = max(
                    ACTION_NAMES,
                    key=lambda a: q_vals[a] + c_decay * math.sqrt(math.log(total_v) / counts[a]),
                )
            reward = DiabetesAdvisorySimEnv.step(cat, action, rng)
            self.update_q(state_key, action, reward, next_state_key=None, is_online=False)
            ep_rewards.append(reward)

        if save:
            self.save()
        avg_first = sum(ep_rewards[: max(1, len(ep_rewards) // 5)]) / max(1, len(ep_rewards) // 5)
        avg_last = sum(ep_rewards[-max(1, len(ep_rewards) // 5) :]) / max(1, len(ep_rewards) // 5)
        return {
            "status": "OK",
            "episodes_trained": episodes,
            "total_episodes": self.total_episodes,
            "states_learned": len(self.q_table),
            "early_avg_reward": round(avg_first, 4),
            "late_avg_reward": round(avg_last, 4),
            "improvement": round(avg_last - avg_first, 4),
        }

    def encode_state(self, context: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        message = str(context.get("message", ""))
        parsed = context.get("parsed", {})
        cat = _categorize_query(message, parsed)
        has_meas = int(
            parsed.get("glucose_value") is not None
            or parsed.get("hba1c_value") is not None
            or (parsed.get("weight_kg") is not None and parsed.get("height_cm") is not None)
        )
        has_prof = int(bool(parsed.get("profile_id") or context.get("profile_id")))
        state_key = f"{cat}|meas={has_meas}|prof={has_prof}"
        features = {"category": cat, "has_measurements": bool(has_meas), "has_profile": bool(has_prof)}
        return state_key, features

    def select_action(self, state_key: str, *, explore: bool = False) -> tuple[str, dict[str, float]]:
        self._ensure_state(state_key)
        q_vals = self.q_table[state_key]
        counts = self.visit_counts[state_key]
        total_visits = sum(counts.values()) + 1

        if explore and self._rng.random() < self.epsilon:
            # UCB-guided exploration
            def ucb_score(a: str) -> float:
                n = counts[a]
                if n == 0:
                    return 1e6
                return q_vals[a] + self.ucb_c * math.sqrt(math.log(total_visits) / n)

            chosen = max(ACTION_NAMES, key=ucb_score)
        else:
            chosen = max(ACTION_NAMES, key=lambda a: q_vals[a])
        return chosen, {k: round(v, 4) for k, v in q_vals.items()}

    def update_q(
        self,
        state_key: str,
        action: str,
        reward: float,
        next_state_key: str | None = None,
        *,
        is_online: bool = True,
    ) -> float:
        """Apply Bellman Temporal-Difference Q-learning update: Q(s,a) <- Q(s,a) + alpha * (r + gamma*max Q(s',a') - Q(s,a))."""
        self._ensure_state(state_key)
        old_q = self.q_table[state_key].get(action, 0.0)
        max_next_q = 0.0
        if next_state_key:
            self._ensure_state(next_state_key)
            max_next_q = max(self.q_table[next_state_key].values())
        td_target = reward + self.gamma * max_next_q
        new_q = old_q + self.alpha * (td_target - old_q)
        self.q_table[state_key][action] = round(float(new_q), 6)
        self.visit_counts[state_key][action] = self.visit_counts[state_key].get(action, 0) + 1
        self.total_episodes += 1
        self.cumulative_reward += float(reward)
        if is_online:
            self.online_updates += 1
        return self.q_table[state_key][action]

    def record_episode_context(self, request_id: str, state_key: str, action: str, intrinsic_reward: float) -> None:
        self.recent_episodes[request_id] = {
            "state_key": state_key,
            "action": action,
            "intrinsic_reward": round(intrinsic_reward, 4),
        }
        # Keep memory bounded
        if len(self.recent_episodes) > 200:
            oldest = next(iter(self.recent_episodes))
            self.recent_episodes.pop(oldest, None)

    def apply_user_feedback(
        self,
        request_id: str,
        reward: float,
        comment: str = "",
        *,
        state_key: str | None = None,
        action: str | None = None,
    ) -> dict[str, Any]:
        """Online reinforcement update from explicit user/evaluator feedback (+1 positive, -1 negative)."""
        clipped_reward = max(-1.0, min(1.0, float(reward)))
        ep = self.recent_episodes.get(request_id)
        s_key = state_key or (ep["state_key"] if ep else "general_education|meas=0|prof=0")
        act = action or (ep["action"] if ep else "CONCISE_KB_DIRECT")
        if act not in RL_ACTIONS:
            return {"status": "INVALID_ACTION", "message": f"Hành động RL không hợp lệ: {act}"}

        old_q = self.q_table.get(s_key, {}).get(act, 0.0)
        new_q = self.update_q(s_key, act, clipped_reward, next_state_key=None, is_online=True)
        self.save()
        return {
            "status": "OK",
            "request_id": request_id,
            "state_key": s_key,
            "action": act,
            "reward": clipped_reward,
            "old_q_value": round(old_q, 4),
            "new_q_value": round(new_q, 4),
            "online_updates": self.online_updates,
            "comment": comment,
        }

    def compute_intrinsic_reward(
        self,
        *,
        safety_level: str,
        evidence_count: int,
        citations_count: int,
        graph_facts_count: int,
        fired_rules_count: int,
        ml_ok: bool,
        gemini_used: bool,
    ) -> float:
        """Compute automatic reward signal from grounding quality, citation validity, and specialist synergy."""
        if safety_level != "NORMAL":
            return 0.5
        reward = 0.2
        if evidence_count > 0:
            reward += 0.25
        if citations_count > 0:
            reward += 0.20
        if graph_facts_count > 0:
            reward += 0.15
        if fired_rules_count > 0 or ml_ok:
            reward += 0.12
        if gemini_used:
            reward += 0.08
        return round(min(1.0, reward), 4)

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        state_key, features = self.encode_state(context)
        explore = bool(context.get("rl_explore", False))
        action, q_values = self.select_action(state_key, explore=explore)
        spec = RL_ACTIONS[action]
        best_q = q_values.get(action, 0.0)
        confidence = max(0.1, min(1.0, round((best_q + 1.0) / 2.0, 4)))

        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status="OK",
            summary=f"RL Q-Learning chọn chiến lược '{action}' ({spec['label']}) cho trạng thái '{state_key}' với Q={best_q:.3f}.",
            data={
                "state_key": state_key,
                "state_features": features,
                "selected_action": action,
                "action_label": spec["label"],
                "action_config": spec,
                "q_values": q_values,
                "best_q_value": best_q,
                "algorithm": "Tabular Q-Learning + UCB",
                "total_episodes": self.total_episodes,
                "online_updates": self.online_updates,
            },
            confidence=confidence,
            actions_taken=[f"q_policy:{action}", f"state:{state_key}"],
            metadata={"alpha": self.alpha, "gamma": self.gamma, "epsilon": self.epsilon},
        )

    def get_policy_stats(self) -> dict[str, Any]:
        learned_policy = {
            state: {
                "best_action": max(actions, key=lambda a: actions[a]),
                "best_q": round(max(actions.values()), 4),
                "visits": sum(self.visit_counts.get(state, {}).values()),
            }
            for state, actions in sorted(self.q_table.items())
        }
        return {
            "algorithm": "Tabular Q-Learning + UCB",
            "alpha": self.alpha,
            "gamma": self.gamma,
            "epsilon": self.epsilon,
            "total_episodes": self.total_episodes,
            "online_updates": self.online_updates,
            "avg_reward": round(self.cumulative_reward / max(1, self.total_episodes), 4),
            "states_count": len(self.q_table),
            "actions_count": len(ACTION_NAMES),
            "qtable_path": str(self.qtable_path),
            "learned_policy": learned_policy,
        }

    def health_info(self) -> dict[str, Any]:
        info = super().health_info()
        info["algorithm"] = "Tabular Q-Learning + UCB"
        info["total_episodes"] = self.total_episodes
        info["online_updates"] = self.online_updates
        info["states_learned"] = len(self.q_table)
        info["actions"] = ACTION_NAMES
        return info
