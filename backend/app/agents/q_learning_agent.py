"""Q-Learning Care Pathway Agent.

True multi-step Q-Learning over a simulated Markov Decision Process (MDP) of a person's
glycemic band, BMI band and physical-activity level. The agent learns which sequence of
NON-PHARMACOLOGICAL, educational care actions (diet, exercise, self-monitoring, specialist
referral) moves a simulated person towards a healthy state, then rolls out the greedy
policy to propose a short care pathway grounded in approved KB documents.

Q(s,a) <- Q(s,a) + alpha * [ r + gamma * max_a' Q(s',a') - Q(s,a) ]

NOTE: The environment is a didactic simulator, not a clinically validated model.
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from backend.app.agents.base import AgentResponse, AgentType, BaseAgent

ROOT = Path(__file__).resolve().parent.parent.parent.parent
DEFAULT_QL_PATH = ROOT / "data" / "rl" / "q_learning_care_qtable.json"

GLYCEMIC_BANDS = ("normal", "prediabetes", "diabetes_range")
BMI_BANDS = ("normal", "overweight", "obese")
ACTIVITY_LEVELS = ("low", "moderate", "high")

GLYCEMIC_VI = {0: "Bình thường", 1: "Tiền ĐTĐ / nguy cơ", 2: "Ngưỡng ĐTĐ"}
BMI_VI = {0: "BMI < 23", 1: "Thừa cân (23–24,9)", 2: "Béo phì (≥ 25)"}
ACTIVITY_VI = {0: "Ít vận động", 1: "Vận động vừa", 2: "Vận động đều"}

CARE_ACTIONS: dict[str, dict[str, str]] = {
    "REFER_ENDOCRINOLOGIST": {
        "label": "Khám chuyên khoa & xét nghiệm xác nhận",
        "detail": "Đặt lịch khám Nội tiết để làm xét nghiệm chuẩn (FPG, OGTT 2 giờ hoặc HbA1c NGSP).",
        "source_doc": "KB-01 / KB-03",
        "domain": "Theo dõi & Tầm soát y tế",
    },
    "PLATE_METHOD_DIET": {
        "label": "Áp dụng Đĩa ăn (Plate Method)",
        "detail": "1/2 đĩa rau không tinh bột, 1/4 đạm nạc, 1/4 tinh bột giàu chất xơ; hạn chế đường tự do.",
        "source_doc": "KB-07 / KB-13",
        "domain": "Dinh dưỡng (Plate Method)",
    },
    "AEROBIC_150MIN": {
        "label": "Vận động aerobic ≥ 150 phút/tuần",
        "detail": "Đi bộ nhanh, đạp xe, bơi; chia 3–5 ngày/tuần, không nghỉ quá 2 ngày liên tiếp.",
        "source_doc": "KB-08 / KB-15",
        "domain": "Hoạt động thể lực (WHO PEN & Bộ Y tế)",
    },
    "RESISTANCE_TRAINING": {
        "label": "Bổ sung bài tập kháng lực 2 buổi/tuần",
        "detail": "Bài tập sức mạnh nhẹ–vừa giúp cải thiện độ nhạy insulin, nên làm khi đã có nền vận động.",
        "source_doc": "KB-08",
        "domain": "Hoạt động thể lực (WHO PEN & Bộ Y tế)",
    },
    "SELF_MONITORING_LOG": {
        "label": "Ghi nhật ký đường huyết & cân nặng",
        "detail": "Ghi rõ giá trị, đơn vị (mmol/L hoặc mg/dL) và thời điểm đo (lúc đói / sau ăn 2 giờ).",
        "source_doc": "KB-09 / KB-14",
        "domain": "Theo dõi & Tầm soát y tế",
    },
    "MAINTAIN_ROUTINE": {
        "label": "Duy trì lối sống & tầm soát định kỳ",
        "detail": "Giữ thói quen ăn uống, vận động hiện tại và tầm soát đường huyết định kỳ.",
        "source_doc": "KB-03 / KB-17",
        "domain": "Theo dõi & Tầm soát y tế",
    },
}
ACTIONS = list(CARE_ACTIONS.keys())

State = tuple[int, int, int, int]  # (glycemic, bmi, activity, referred)


def state_key(s: State) -> str:
    return f"{GLYCEMIC_BANDS[s[0]]}|{BMI_BANDS[s[1]]}|{ACTIVITY_LEVELS[s[2]]}|ref={s[3]}"


def all_states() -> list[State]:
    return [(g, b, a, r) for g in range(3) for b in range(3) for a in range(3) for r in range(2)]


def is_goal(s: State) -> bool:
    return s[0] == 0 and s[1] == 0 and s[2] >= 1


class GlycemicCareMDP:
    """Stochastic simulator of lifestyle-intervention effects on glycemic/BMI/activity bands."""

    max_steps = 12

    def step(self, s: State, action: str, rng: random.Random) -> tuple[State, float, bool]:
        g, b, a, r = s
        ng, nb, na, nr = g, b, a, r
        reward = -0.05  # effort cost of any intervention step
        active = action in ("PLATE_METHOD_DIET", "AEROBIC_150MIN", "RESISTANCE_TRAINING")

        if action == "PLATE_METHOD_DIET":
            if b > 0 and rng.random() < 0.35:
                nb = b - 1
            if g > 0 and rng.random() < (0.20 if g == 1 else 0.08):
                ng = g - 1
        elif action == "AEROBIC_150MIN":
            if a < 2 and rng.random() < 0.55:
                na = a + 1
            if g > 0 and rng.random() < (0.08 + 0.07 * a) * (1.0 if g == 1 else 0.5):
                ng = g - 1
            if b > 0 and rng.random() < 0.15:
                nb = b - 1
        elif action == "RESISTANCE_TRAINING":
            if a == 0:
                reward -= 0.15  # hard to sustain without an aerobic base
            else:
                if g > 0 and rng.random() < 0.12 * a * (1.0 if g == 1 else 0.5):
                    ng = g - 1
                if b > 0 and rng.random() < 0.10:
                    nb = b - 1
        elif action == "SELF_MONITORING_LOG":
            reward += 0.05 if g > 0 else 0.0
        elif action == "REFER_ENDOCRINOLOGIST":
            if not r:
                nr = 1
                reward += 0.9 if g == 2 else (0.05 if g == 1 else -0.3)
            else:
                reward -= 0.25
        elif action == "MAINTAIN_ROUTINE":
            reward += 0.15 if is_goal(s) else -0.05

        # Natural worsening drift when risk factors persist without active intervention
        drift_p = 0.03 if active else (0.05 if action == "SELF_MONITORING_LOG" else 0.10)
        if (b > 0 or a == 0) and ng == g and g < 2 and rng.random() < drift_p:
            ng = g + 1

        reward += 1.0 * (g - ng) + 0.4 * (b - nb) + 0.25 * (na - a)
        next_state: State = (ng, nb, na, nr)
        done = is_goal(next_state)
        if done:
            reward += 1.0
        return next_state, round(reward, 4), done

    @staticmethod
    def expected_next(s: State, action: str) -> State:
        """Most-likely 'primary effect' transition used for explaining the greedy pathway."""
        g, b, a, r = s
        if action == "PLATE_METHOD_DIET":
            return (g, b - 1, a, r) if b > 0 else ((g - 1, b, a, r) if g == 1 else s)
        if action == "AEROBIC_150MIN":
            return (g, b, a + 1, r) if a < 2 else ((g - 1, b, a, r) if g == 1 else s)
        if action == "RESISTANCE_TRAINING":
            return (g - 1, b, a, r) if (a > 0 and g == 1) else s
        if action == "REFER_ENDOCRINOLOGIST":
            return (g, b, a, 1)
        return s


class QLearningCareAgent(BaseAgent):
    """Multi-step Q-Learning agent that learns an educational lifestyle care pathway policy."""

    agent_id = "q_learning_care_agent"
    name = "Q-Learning Care Pathway Agent"
    agent_type = AgentType.Q_LEARNING
    role = "Học tăng cường Q-Learning nhiều bước trên MDP mô phỏng (đường huyết × BMI × vận động) để đề xuất lộ trình can thiệp lối sống"
    capabilities = (
        "multi_step_q_learning_mdp",
        "epsilon_greedy_decay_training",
        "greedy_policy_rollout_care_pathway",
        "learning_curve_tracking",
        "non_pharmacological_actions_only",
    )

    def __init__(
        self,
        qtable_path: Path = DEFAULT_QL_PATH,
        alpha: float = 0.15,
        gamma: float = 0.9,
    ) -> None:
        self.qtable_path = qtable_path
        self.alpha = alpha
        self.gamma = gamma
        self.env = GlycemicCareMDP()
        self.q_table: dict[str, dict[str, float]] = {}
        self.total_episodes = 0
        self.learning_curve: list[float] = []
        self._load_or_train()

    # ------------------------------------------------------------------ persistence
    def _init_table(self) -> None:
        for s in all_states():
            self.q_table.setdefault(state_key(s), {a: 0.0 for a in ACTIONS})

    def _load_or_train(self) -> None:
        if self.qtable_path.exists():
            try:
                payload = json.loads(self.qtable_path.read_text(encoding="utf-8"))
                self.q_table = payload.get("q_table", {})
                self.total_episodes = int(payload.get("total_episodes", 0))
                self.learning_curve = list(payload.get("learning_curve", []))
                if self.q_table:
                    self._init_table()
                    return
            except Exception:
                self.q_table = {}
        self._init_table()
        self.train(episodes=6000, save=True)

    def save(self) -> None:
        import os

        target = Path("/tmp/glucosense_rl") / self.qtable_path.name if (os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME")) else self.qtable_path
        payload = {
            "algorithm": "Multi-step Tabular Q-Learning (epsilon-greedy decay)",
            "alpha": self.alpha,
            "gamma": self.gamma,
            "total_episodes": self.total_episodes,
            "learning_curve": self.learning_curve[-80:],
            "q_table": self.q_table,
        }
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    # ------------------------------------------------------------------ learning
    def train(self, episodes: int = 2000, save: bool = True, bucket: int = 250) -> dict[str, Any]:
        rng = random.Random(7 + self.total_episodes)
        states = all_states()
        returns: list[float] = []
        for ep in range(episodes):
            epsilon = max(0.05, 1.0 * (0.9992 ** (self.total_episodes + ep)))
            s = rng.choice(states)
            while is_goal(s):
                s = rng.choice(states)
            ep_return = 0.0
            for _ in range(self.env.max_steps):
                sk = state_key(s)
                if rng.random() < epsilon:
                    action = rng.choice(ACTIONS)
                else:
                    action = max(ACTIONS, key=lambda a: self.q_table[sk][a])
                ns, reward, done = self.env.step(s, action, rng)
                nk = state_key(ns)
                target = reward + (0.0 if done else self.gamma * max(self.q_table[nk].values()))
                self.q_table[sk][action] += self.alpha * (target - self.q_table[sk][action])
                ep_return += reward
                s = ns
                if done:
                    break
            returns.append(ep_return)
            if len(returns) == bucket:
                self.learning_curve.append(round(sum(returns) / bucket, 4))
                returns = []
        self.total_episodes += episodes
        for sk in self.q_table:
            self.q_table[sk] = {a: round(v, 5) for a, v in self.q_table[sk].items()}
        if save:
            self.save()
        return {
            "status": "OK",
            "episodes_trained": episodes,
            "total_episodes": self.total_episodes,
            "learning_curve": self.learning_curve[-40:],
            "latest_avg_return": self.learning_curve[-1] if self.learning_curve else None,
        }

    def evaluate_policy(self, episodes: int = 300, seed: int = 99) -> dict[str, float]:
        """Compare greedy learned policy vs random policy on the simulator."""
        rng_g, rng_r = random.Random(seed), random.Random(seed)
        states = [s for s in all_states() if not is_goal(s)]

        def run(rng: random.Random, greedy: bool) -> tuple[float, float]:
            total, goals = 0.0, 0
            for _ in range(episodes):
                s = rng.choice(states)
                for _ in range(self.env.max_steps):
                    sk = state_key(s)
                    act = max(ACTIONS, key=lambda a: self.q_table[sk][a]) if greedy else rng.choice(ACTIONS)
                    s, r, done = self.env.step(s, act, rng)
                    total += r
                    if done:
                        goals += 1
                        break
            return total / episodes, goals / episodes

        g_ret, g_goal = run(rng_g, True)
        r_ret, r_goal = run(rng_r, False)
        return {
            "greedy_avg_return": round(g_ret, 4),
            "random_avg_return": round(r_ret, 4),
            "greedy_goal_rate": round(g_goal, 4),
            "random_goal_rate": round(r_goal, 4),
        }

    # ------------------------------------------------------------------ inference
    @staticmethod
    def infer_state(context: dict[str, Any]) -> tuple[State, list[str]]:
        """Map rule/ML/profile/message signals into the discrete MDP state; returns assumptions made."""
        assumptions: list[str] = []
        message = str(context.get("message", "")).lower()
        rule_data = context.get("rule_data") or {}
        ml_data = context.get("ml_data") or {}
        profile = context.get("profile_snapshot") or {}
        history = context.get("history") or {}

        # Glycemic band
        g: int | None = None
        lab = rule_data.get("classify_lab") or {}
        category = str(lab.get("category", "")) if lab.get("status") == "OK" else ""
        if category:
            if "Ngưỡng Đái tháo đường" in category or "Glucose bất kỳ >= 200" in category:
                g = 2
            elif any(k in category for k in ("Tiền đái tháo đường", "Rối loạn", "tăng nhẹ")):
                g = 1
            elif "Hạ đường huyết" not in category:
                g = 0
        if g is None:
            readings = history.get("glucose_readings") or []
            if readings:
                last = readings[-1]
                mg = float(last["value"]) * (18.0 if "mmol" in str(last["unit"]).lower() else 1.0)
                if str(last.get("context", "fasting")) == "fasting":
                    g = 2 if mg >= 126 else (1 if mg >= 100 else 0)
        if g is None and ml_data.get("status") == "OK":
            g = 1 if ml_data.get("predicted_label") == 1 else 0
        if g is None:
            g = 1
            assumptions.append("Chưa có số đo đường huyết → giả định nhóm nguy cơ (tiền ĐTĐ) để lập kế hoạch phòng ngừa")

        # BMI band
        bmi_val = None
        bmi_res = rule_data.get("calculate_bmi") or {}
        if bmi_res.get("status") == "OK":
            bmi_val = float(bmi_res["bmi"])
        elif profile.get("bmi") is not None:
            bmi_val = float(profile["bmi"])
        if bmi_val is None:
            b = 1
            assumptions.append("Chưa có BMI → giả định thừa cân nhẹ")
        else:
            b = 0 if bmi_val < 23.0 else (1 if bmi_val < 25.0 else 2)

        # Activity level
        pa = str(profile.get("physical_activity") or "").lower()
        if "ít vận động" in message or "không tập" in message or pa in ("low", "sedentary"):
            a = 0
        elif "vận động thường xuyên" in message or "tập thể dục đều" in message or pa in ("regular", "high"):
            a = 2
        elif pa in ("moderate",):
            a = 1
        else:
            a = 0
            assumptions.append("Chưa rõ mức vận động → giả định ít vận động")

        return (g, b, a, 0), assumptions

    def rollout(self, start: State, max_steps: int = 4) -> list[dict[str, Any]]:
        plan: list[dict[str, Any]] = []
        s = start
        used: set[str] = set()
        for step in range(1, max_steps + 1):
            if is_goal(s):
                if "MAINTAIN_ROUTINE" not in used:
                    action = "MAINTAIN_ROUTINE"
                else:
                    break
            else:
                q = self.q_table[state_key(s)]
                ranked = sorted(ACTIONS, key=lambda a: q[a], reverse=True)
                candidates = [a for a in ranked if a not in used and not (a == "REFER_ENDOCRINOLOGIST" and s[3])]
                if not candidates:
                    break
                action = candidates[0]
            spec = CARE_ACTIONS[action]
            nxt = self.env.expected_next(s, action)
            plan.append(
                {
                    "step": step,
                    "state": state_key(s),
                    "state_vi": f"{GLYCEMIC_VI[s[0]]} · {BMI_VI[s[1]]} · {ACTIVITY_VI[s[2]]}",
                    "action": action,
                    "label": spec["label"],
                    "detail": spec["detail"],
                    "source_doc": spec["source_doc"],
                    "domain": spec["domain"],
                    "q_value": round(self.q_table[state_key(s)][action], 4),
                }
            )
            used.add(action)
            s = nxt
        return plan

    def policy_grid(self, activity: int = 0, referred: int = 0) -> list[dict[str, Any]]:
        grid = []
        for g in range(3):
            row = []
            for b in range(3):
                q = self.q_table[state_key((g, b, activity, referred))]
                best = max(ACTIONS, key=lambda a: q[a])
                row.append({"bmi": BMI_VI[b], "best_action": best, "label": CARE_ACTIONS[best]["label"], "q": round(q[best], 3)})
            grid.append({"glycemic": GLYCEMIC_VI[g], "cells": row})
        return grid

    def can_handle(self, context: dict[str, Any]) -> bool:
        rule_data = context.get("rule_data") or {}
        ml_data = context.get("ml_data") or {}
        msg = str(context.get("message", "")).lower()
        return bool(
            (rule_data.get("classify_lab") or {}).get("status") == "OK"
            or (rule_data.get("calculate_bmi") or {}).get("status") == "OK"
            or (rule_data.get("screen_risk") or {}).get("status") in ("COMPLETE", "PARTIAL_RANGE")
            or ml_data.get("status") == "OK"
            or any(k in msg for k in ("lộ trình", "kế hoạch", "phòng ngừa", "giảm cân", "lối sống", "vận động", "chế độ ăn"))
        )

    def _execute(self, context: dict[str, Any]) -> AgentResponse:
        start, assumptions = self.infer_state(context)
        plan = self.rollout(start)
        q_start = self.q_table[state_key(start)]
        ranked = sorted(q_start.values(), reverse=True)
        gap = ranked[0] - ranked[1] if len(ranked) > 1 else 0.0
        confidence = round(min(0.95, 0.55 + gap), 4)
        steps_txt = " → ".join(f"{p['step']}) {p['label']} [{p['source_doc']}]" for p in plan)
        summary = (
            f"Lộ trình Q-Learning từ trạng thái ({GLYCEMIC_VI[start[0]]} · {BMI_VI[start[1]]} · {ACTIVITY_VI[start[2]]}): {steps_txt}."
            if plan
            else ""
        )
        return AgentResponse(
            agent_id=self.agent_id,
            agent_name=self.name,
            agent_type=self.agent_type.value,
            status="OK" if plan else "NO_PLAN",
            summary=summary,
            data={
                "start_state": state_key(start),
                "start_state_vi": f"{GLYCEMIC_VI[start[0]]} · {BMI_VI[start[1]]} · {ACTIVITY_VI[start[2]]}",
                "assumptions": assumptions,
                "plan": plan,
                "q_values_start": {a: round(v, 4) for a, v in q_start.items()},
                "algorithm": "Multi-step Tabular Q-Learning",
                "total_episodes": self.total_episodes,
            },
            confidence=confidence,
            actions_taken=[f"ql_rollout:{len(plan)}_steps"] + [p["action"] for p in plan],
            metadata={"alpha": self.alpha, "gamma": self.gamma, "simulator": "didactic_not_clinical"},
        )

    def get_stats(self) -> dict[str, Any]:
        return {
            "algorithm": "Multi-step Tabular Q-Learning (epsilon-greedy decay)",
            "alpha": self.alpha,
            "gamma": self.gamma,
            "states": len(self.q_table),
            "actions": ACTIONS,
            "action_labels": {a: CARE_ACTIONS[a]["label"] for a in ACTIONS},
            "total_episodes": self.total_episodes,
            "learning_curve": self.learning_curve[-40:],
            "evaluation": self.evaluate_policy(),
            "policy_grid_low_activity": self.policy_grid(activity=0, referred=0),
        }

    def health_info(self) -> dict[str, Any]:
        info = super().health_info()
        info["algorithm"] = "Multi-step Tabular Q-Learning"
        info["total_episodes"] = self.total_episodes
        info["states"] = len(self.q_table)
        return info
