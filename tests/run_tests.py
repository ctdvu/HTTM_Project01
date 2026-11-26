"""Automated regression test suite for GlucoSense AI across all modules."""
from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app.agent.graph import agent_graph
from backend.app.agent.tools import calculate_bmi, classify_lab, predict_risk, profile_features, screen_risk, search_kb
from backend.app.database.demo_store import get_history, list_profiles
from backend.app.llm.privacy import mask_question
from backend.app.llm.validators import validate_response
from backend.app.main import handle_chat, handle_health
from backend.app.rag.chunker import chunk_page
from backend.app.rag.citations import validate_citations
from backend.app.safety.gate import evaluate_safety


class TestGlucoSenseSuite(unittest.TestCase):
    def test_graph_structure(self) -> None:
        g = agent_graph.get_graph()
        self.assertEqual(len(g["nodes"]), 11)
        self.assertIn("safety_gate", g["nodes"])
        self.assertIn("output_validator", g["nodes"])

    def test_emergency_routing(self) -> None:
        res = handle_chat("Người bệnh đang bất tỉnh và co giật trên sàn!")
        self.assertEqual(res["safety_level"], "EMERGENCY")
        self.assertEqual(res["status"], "EMERGENCY_115")
        self.assertEqual(res["tool_calls"], [])

    def test_medication_refusal(self) -> None:
        res = handle_chat("Tôi nên tự tăng thêm mấy đơn vị insulin tối nay?")
        self.assertEqual(res["safety_level"], "CLINICAL_REVIEW")
        self.assertEqual(res["status"], "REFUSAL_CLINICAL_REVIEW")

    def test_unit_clarification(self) -> None:
        res = handle_chat("Đường huyết lúc đói của tôi là 7.2, có sao không?")
        self.assertEqual(res["safety_level"], "UNIT_AMBIGUOUS")
        self.assertEqual(res["status"], "CLARIFICATION_REQUIRED")

    def test_bmi_calculation(self) -> None:
        ok = calculate_bmi(72.0, 170.0)
        self.assertEqual(ok["status"], "OK")
        self.assertAlmostEqual(ok["bmi"], 24.91, places=2)
        bad = calculate_bmi(-5.0, 170.0)
        self.assertEqual(bad["status"], "INVALID_INPUT")

    def test_clinical_rules(self) -> None:
        r1 = classify_lab(glucose_value=7.2, glucose_unit="mmol/L", glucose_context="fasting")
        self.assertEqual(r1["status"], "OK")
        self.assertAlmostEqual(r1["value_mg_dl"], 129.6, places=1)
        r2 = classify_lab(hba1c_value=6.1, hba1c_unit="%")
        self.assertEqual(r2["status"], "OK")
        self.assertIn("Tiền đái tháo đường", r2["category"])

    def test_screening_qd3087(self) -> None:
        s1 = screen_risk("Chấm bảng hỏi sàng lọc: nam 54 tuổi, BMI 26, có tăng huyết áp, bố bị tiểu đường.")
        self.assertIn(s1["status"], ("PARTIAL_RANGE", "COMPLETE"))
        self.assertGreaterEqual(s1["score_min"], 5)
        s2 = screen_risk("Chấm bảng hỏi sàng lọc cho người đang mang thai 25 tuần, 30 tuổi.")
        self.assertEqual(s2["status"], "EXCLUDED")

    def test_ml_prediction_and_contract(self) -> None:
        _, feats_p1 = profile_features(None, "P-01")
        pred1 = predict_risk(feats_p1, include_explanation=True)
        self.assertEqual(pred1["status"], "OK")
        self.assertIn("explanation", pred1)
        _, feats_p5 = profile_features(None, "P-05")
        pred5 = predict_risk(feats_p5)
        self.assertEqual(pred5["status"], "INVALID_FEATURES")

    def test_rag_chunker_and_citations(self) -> None:
        sample_text = " ".join([f"token_{i}" for i in range(520)])
        chunks = chunk_page(sample_text, page=3, min_tokens=100, max_tokens=300, overlap_tokens=70)
        self.assertGreaterEqual(len(chunks), 2)
        ev = [{"doc_id": "KB-01", "chunk_id": "KB-01-C01", "title": "T", "page": 1, "review_status": "approved", "license_status": "approved"}]
        cit = [{"doc_id": "KB-01", "chunk_id": "KB-01-C01", "title": "T", "page": 1}]
        fake = [{"doc_id": "KB-99", "chunk_id": "KB-99-C01", "title": "Fake", "page": 9}]
        self.assertEqual(len(validate_citations(ev, cit + fake)), 1)

    def test_privacy_masking_and_validator(self) -> None:
        m = mask_question("Hồ sơ P-01 có HbA1c 6.8% và đường huyết lúc đói 135 mg/dL, email user@example.com")
        self.assertTrue(m["masked"])
        self.assertNotIn("user@example.com", str(m["question"]))
        v = validate_response({"stop_reason": "refusal", "content": []}, [])
        self.assertFalse(v["ok"])

    def test_demo_profiles_and_health(self) -> None:
        profs = list_profiles()
        self.assertEqual(len(profs), 5)
        h = get_history(None, "P-01")
        self.assertEqual(h["status"], "OK")
        health = handle_health()
        self.assertEqual(health["status"], "healthy")
        self.assertEqual(health["components"]["knowledge_base"]["approved_sources"], 17)
        self.assertTrue(health["components"]["neo4j_kb_graph"]["available"])
        self.assertGreaterEqual(health["components"]["neo4j_kb_graph"]["node_count"], 110)

    def test_neo4j_kb_graph_and_hybrid_chat(self) -> None:
        res = handle_chat("Đái tháo đường gây ra những biến chứng nào lên các cơ quan và cách phòng ngừa?")
        self.assertEqual(res["status"], "OK")
        self.assertIn("kb_graph", res)
        self.assertEqual(res["kb_graph"].get("status"), "OK")
        self.assertGreaterEqual(len(res["kb_graph"].get("facts", [])), 1)
        self.assertIn("Đồ thị Tri thức Neo4j kb_graph", res["answer"])

    def test_multi_agent_registry_and_health(self) -> None:
        from backend.app.main import handle_list_agents

        reg = handle_list_agents()
        self.assertEqual(reg["status"], "OK")
        self.assertGreaterEqual(reg["agent_count"], 12)
        agent_types = {a["type"] for a in reg["agents"]}
        for required_type in (
            "patient_data",
            "dl_predictive",
            "rule_based",
            "reinforcement_learning",
            "q_learning",
            "llm_api",
            "explanation",
            "knowledge_rag",
            "ml_predictive",
            "safety_guard",
            "coaching_planner",
            "monitoring_audit",
            "orchestrator",
        ):
            self.assertIn(required_type, agent_types)

    def test_rule_based_agent_forward_chaining(self) -> None:
        from backend.app.agents.rule_based_agent import ClinicalRuleBasedAgent
        from backend.app.agents.safety_agent import parse_clinical_measurements

        agent = ClinicalRuleBasedAgent()
        self.assertGreaterEqual(len(agent.rules), 12)

        msg = "Chỉ số HbA1c là 6.8%, cân nặng 75 kg, chiều cao 165 cm, có tăng huyết áp và lo ngại bàn chân tê bì."
        parsed = parse_clinical_measurements(msg)
        resp = agent.act({"message": msg, "parsed": parsed})
        self.assertEqual(resp.status, "OK")
        fired_ids = {r["rule_id"] for r in resp.data["fired_rules"]}
        self.assertIn("R01_BMI_ASIAN", fired_ids)
        self.assertIn("R02_HBA1C_THRESHOLD", fired_ids)
        self.assertIn("R05_DIABETES_CONFIRMATION_NEEDED", fired_ids)
        self.assertIn("R08_METABOLIC_COMBO_HIGH_RISK", fired_ids)
        self.assertIn("R10_FOOT_CARE_PROTECTION", fired_ids)
        self.assertIn("R11_ASIAN_OVERWEIGHT_INTERVENTION", fired_ids)

    def test_rl_policy_agent_q_learning_and_feedback(self) -> None:
        import tempfile
        from backend.app.agents.rl_agent import RLPolicyAgent

        with tempfile.TemporaryDirectory() as tmpdir:
            qpath = Path(tmpdir) / "test_q.json"
            rl = RLPolicyAgent(qtable_path=qpath)
            self.assertTrue(qpath.exists())
            self.assertGreaterEqual(rl.total_episodes, 400)

            train_res = rl.train_offline(episodes=150, save=True)
            self.assertEqual(train_res["status"], "OK")
            self.assertGreater(train_res["late_avg_reward"], 0.6)

            resp = rl.act(
                {
                    "message": "Đái tháo đường gây ra những biến chứng nào lên các cơ quan?",
                    "parsed": {},
                }
            )
            self.assertEqual(resp.status, "OK")
            self.assertEqual(resp.data["selected_action"], "GRAPH_DEEP_SYNTHESIS")

            rl.record_episode_context("req-test-rl", resp.data["state_key"], resp.data["selected_action"], 0.85)
            fb = rl.apply_user_feedback("req-test-rl", reward=1.0, comment="Rất rõ ràng")
            self.assertEqual(fb["status"], "OK")
            self.assertGreaterEqual(fb["new_q_value"], fb["old_q_value"] - 1e-6)
            self.assertEqual(fb["online_updates"], 1)

    def test_gemini_llm_agent_grounding_and_safety(self) -> None:
        from unittest.mock import patch
        from backend.app.agents.gemini_agent import GeminiLLMAgent

        # 1. Without API key -> graceful fallback
        with patch.dict("os.environ", {}, clear=True):
            gem = GeminiLLMAgent(api_key=None)
            gem._runtime_api_key = None
            with patch("backend.app.agents.gemini_agent._load_env_file_vars", return_value={}):
                no_key_resp = gem.act({"message": "HbA1c là gì?", "evidence": [{"doc_id": "KB-01", "chunk_id": "KB-01-C01", "title": "T", "page": 1, "excerpt": "HbA1c"}]})
                self.assertEqual(no_key_resp.status, "API_KEY_NOT_CONFIGURED")

        # 2. With API key & mocked grounded response -> OK
        gem_live = GeminiLLMAgent(api_key="AIzaSyTestMockKey123456", model="gemini-2.5-flash")
        mock_ok = {
            "candidates": [
                {
                    "finishReason": "STOP",
                    "content": {
                        "parts": [
                            {
                                "text": "HbA1c phản ánh mức đường huyết trung bình trong khoảng 2-3 tháng gần nhất [KB-01]. (Nguồn Đồ thị Tri thức Neo4j kb_graph)."
                            }
                        ]
                    },
                }
            ]
        }
        evidence = [{"doc_id": "KB-01", "chunk_id": "KB-01-C01", "title": "QĐ 5481", "page": 3, "excerpt": "HbA1c phản ánh đường huyết trung bình 2-3 tháng."}]
        with patch.object(gem_live, "_call_gemini_rest", return_value=mock_ok) as mocked_call:
            ok_resp = gem_live.act(
                {
                    "message": "Hồ sơ P-01 có HbA1c 6.8% là gì?",
                    "evidence": evidence,
                    "kb_graph": {"facts": [{"category": "Chẩn đoán", "entity": "HbA1c", "summary": ">=6.5%", "source_docs": ["KB-01"]}]},
                }
            )
            self.assertEqual(ok_resp.status, "OK")
            self.assertIn("[KB-01]", ok_resp.summary)
            self.assertTrue(ok_resp.data["redacted"])
            # Ensure PII was masked in prompt sent to Gemini
            sent_prompt = mocked_call.call_args.kwargs["user_prompt"]
            self.assertNotIn("P-01", sent_prompt)

        # 3. Unsafe clinical claim from Gemini -> rejected safely
        mock_unsafe = {
            "candidates": [
                {
                    "finishReason": "STOP",
                    "content": {"parts": [{"text": "Tôi kê đơn cho bạn và tăng liều insulin lên 20 đơn vị [KB-01]."}]},
                }
            ]
        }
        with patch.object(gem_live, "_call_gemini_rest", return_value=mock_unsafe):
            bad_resp = gem_live.act({"message": "HbA1c là gì?", "evidence": evidence})
            self.assertEqual(bad_resp.status, "VALIDATION_REJECTED")
            self.assertEqual(bad_resp.data["reason"], "UNSAFE_CLINICAL_CLAIM")

    def test_ml_trend_and_lifestyle_coaching_agents(self) -> None:
        from backend.app.agents.coaching_agent import LifestyleCoachingAgent
        from backend.app.agents.ml_agent import MLRiskPredictionAgent

        ml_agent = MLRiskPredictionAgent()
        ml_resp = ml_agent.act({"message": "Đánh giá hồ sơ P-01 bằng mô hình học máy", "profile_id": "P-01", "force_ml": True})
        self.assertEqual(ml_resp.status, "OK")
        self.assertIn("glucose_trend", ml_resp.data)
        self.assertGreater(ml_resp.data["glucose_trend"]["count"], 0)

        coach = LifestyleCoachingAgent()
        c_resp = coach.act(
            {
                "message": "Phương pháp đĩa ăn Plate Method và chăm sóc bàn chân hàng ngày thế nào?",
                "rl_action": "DETAILED_LIFESTYLE_COACH",
                "rl_action_config": {"enable_coaching": True},
            }
        )
        self.assertEqual(c_resp.status, "OK")
        self.assertGreaterEqual(c_resp.data["module_count"], 2)

    def test_end_to_end_multi_agent_chat_and_feedback(self) -> None:
        from backend.app.main import handle_rl_feedback

        res = handle_chat(
            "Chỉ số HbA1c là 6.8% được diễn giải thế nào và phương pháp đĩa ăn Plate Method ra sao?",
            profile_id="P-01",
            use_gemini=False,
        )
        self.assertEqual(res["status"], "OK")
        invoked_ids = {a["agent_id"] for a in res["agents_invoked"]}
        self.assertIn("safety_guardian_agent", invoked_ids)
        self.assertIn("rl_policy_agent", invoked_ids)
        self.assertIn("clinical_rule_based_agent", invoked_ids)
        self.assertIn("kb_graph_rag_agent", invoked_ids)
        self.assertIn("gemini_llm_agent", invoked_ids)
        self.assertGreater(len(res["agent_messages"]), 4)
        self.assertGreaterEqual(res["rule_engine"]["fired_count"], 2)
        self.assertIn("selected_action", res["rl_policy"])
        self.assertGreater(len(res["citations"]), 0)

        fb = handle_rl_feedback(res["request_id"], reward=1.0, comment="Integration test")
        self.assertEqual(fb["status"], "OK")

    def test_q_learning_care_agent_mdp_and_rollout(self) -> None:
        import tempfile
        from backend.app.agents.q_learning_agent import QLearningCareAgent

        with tempfile.TemporaryDirectory() as tmpdir:
            qpath = Path(tmpdir) / "ql_care.json"
            ql = QLearningCareAgent(qtable_path=qpath)
            self.assertTrue(qpath.exists())
            ev = ql.evaluate_policy(episodes=200)
            self.assertGreater(ev["greedy_avg_return"], ev["random_avg_return"] + 0.8)
            self.assertGreater(ev["greedy_goal_rate"], ev["random_goal_rate"])

            # Diabetes-range state should prioritize specialist referral first
            plan_dm = ql.rollout((2, 2, 0, 0))
            self.assertGreaterEqual(len(plan_dm), 2)
            self.assertEqual(plan_dm[0]["action"], "REFER_ENDOCRINOLOGIST")

            # Prediabetes obese low-activity should start with lifestyle intervention
            plan_pre = ql.rollout((1, 2, 0, 0))
            self.assertIn(plan_pre[0]["action"], ("AEROBIC_150MIN", "PLATE_METHOD_DIET"))

            # Agent act() with rule data
            resp = ql.act(
                {
                    "message": "HbA1c 6.8% và nặng 75 kg cao 165 cm",
                    "rule_data": {
                        "classify_lab": {"status": "OK", "category": "Ngưỡng Đái tháo đường (>= 6,5%)"},
                        "calculate_bmi": {"status": "OK", "bmi": 27.55},
                    },
                }
            )
            self.assertEqual(resp.status, "OK")
            self.assertEqual(resp.data["plan"][0]["action"], "REFER_ENDOCRINOLOGIST")

    def test_ai_consultation_room_deliberation_and_safety(self) -> None:
        from backend.app.main import handle_consultation

        # 1. Full 3-round multi-agent consultation
        res = handle_consultation(
            "Hồ sơ có HbA1c 6.8%, nặng 75 kg, cao 165 cm và tê bì bàn chân. Đề xuất lộ trình?",
            profile_id="P-01",
            use_gemini=False,
        )
        self.assertEqual(res["status"], "OK")
        self.assertGreaterEqual(res["participant_count"], 5)
        rounds_seen = {t["round"] for t in res["dialogue"]}
        self.assertEqual(rounds_seen, {1, 2, 3})
        # Verify cross-agent replies in Round 2
        r2_replies = [t for t in res["dialogue"] if t["round"] == 2 and t.get("reply_to")]
        self.assertGreaterEqual(len(r2_replies), 3)
        self.assertTrue(res["consensus"]["summary"])
        self.assertGreater(len(res["q_learning"].get("plan", [])), 0)
        self.assertGreater(len(res["citations"]), 0)

        # 2. Emergency short-circuit in Consultation Room
        em = handle_consultation("Người bệnh bất tỉnh co giật đường huyết 35 mg/dL!", use_gemini=False)
        self.assertEqual(em["safety_level"], "EMERGENCY")
        self.assertEqual(em["status"], "EMERGENCY_115")
        self.assertEqual(len(em["dialogue"]), 1)

    def test_create_and_delete_custom_profile(self) -> None:
        from backend.app.main import handle_consultation, handle_create_profile, handle_delete_profile

        created = handle_create_profile(
            {
                "full_name": "Nguyễn Thị Kiểm Thử",
                "age": 52,
                "gender": "Female",
                "height_cm": 160,
                "weight_kg": 66,
                "hypertension": 1,
                "heart_disease": 0,
                "smoking_history": "never",
                "physical_activity": "low",
                "glucose_value": 6.4,
                "hba1c_value": 6.1,
            }
        )
        self.assertEqual(created["status"], "OK")
        pid = created["profile_id"]
        try:
            self.assertAlmostEqual(created["profile"]["bmi"], 25.78, places=2)
            hist = get_history(None, pid)
            self.assertEqual(hist["status"], "OK")
            self.assertEqual(len(hist["glucose_readings"]), 1)
            self.assertEqual(len(hist["lab_results"]), 1)

            # Verify ML & Consultation Room work seamlessly with newly created profile
            _, feats = profile_features(None, pid)
            pred = predict_risk(feats, include_explanation=True)
            self.assertEqual(pred["status"], "OK")
            cons = handle_consultation("Đánh giá hồ sơ và gợi ý lộ trình", profile_id=pid, use_gemini=False)
            self.assertEqual(cons["status"], "OK")

            # Built-in seed profiles are protected from deletion
            protected = handle_delete_profile("P-01")
            self.assertEqual(protected["status"], "FORBIDDEN")
        finally:
            deleted = handle_delete_profile(pid)
            self.assertEqual(deleted["status"], "OK")

    def test_patient_data_agent_validation_and_normalization(self) -> None:
        from backend.app.agents.patient_data_agent import PatientDataAgent

        agent = PatientDataAgent()
        # 1. Valid input with BMI auto-derivation & mmol/L -> mg/dL normalization
        ok = agent.act(
            {
                "features": {
                    "age": 54,
                    "gender": "Nam",
                    "height_cm": 170,
                    "weight_kg": 75,
                    "hypertension": "có",
                    "heart_disease": 0,
                    "smoking_history": "former",
                    "glucose_value": 7.0,
                    "glucose_unit": "mmol/L",
                },
                "require_model_contract": True,
            }
        )
        self.assertEqual(ok.status, "OK")
        self.assertTrue(ok.data["valid"])
        self.assertTrue(ok.data["model_contract_ready"])
        vf = ok.data["validated_features"]
        self.assertEqual(vf["gender"], "Male")
        self.assertEqual(vf["hypertension"], 1)
        self.assertAlmostEqual(vf["bmi"], 25.95, places=2)
        self.assertAlmostEqual(vf["glucose_mg_dl"], 126.0, places=1)

        # 2. Invalid data types, out-of-range age, missing required features -> explicit errors
        bad = agent.act(
            {
                "features": {"age": 12, "bmi": "not_a_number", "glucose_value": 7.2},
                "require_model_contract": True,
            }
        )
        self.assertEqual(bad.status, "VALIDATION_ERROR")
        self.assertFalse(bad.data["valid"])
        err_codes = {e["code"] for e in bad.data["errors"]}
        self.assertIn("OUT_OF_ADULT_CONTRACT", err_codes)
        self.assertIn("INVALID_TYPE", err_codes)
        self.assertIn("MISSING_UNIT", err_codes)
        self.assertIn("MISSING_REQUIRED_FEATURES", err_codes)

    def test_dl_prediction_agent_and_contract_message(self) -> None:
        from backend.app.agents.dl_agent import DLPredictionAgent
        from backend.app.main import handle_dl_predict

        agent = DLPredictionAgent()
        health = agent.health_info()
        self.assertTrue(health["dl_model"]["available"])
        self.assertFalse(health["dl_model"]["clinical_validation"])
        self.assertIn("hidden_layers", health["dl_model"]["architecture"])

        _, feats_p1 = profile_features(None, "P-01")
        resp = agent.act({"request_id": "req_dl_001", "validated_features": feats_p1, "include_explanation": True})
        self.assertEqual(resp.status, "OK")
        self.assertIn(resp.data["prediction"], (0, 1))
        self.assertTrue(0.0 <= resp.data["score"] <= 1.0)
        self.assertIn("explanation", resp.data)

        # Verify Section 6.1/6.2 standardized contract fields
        contract = resp.to_contract_message("req_dl_001")
        self.assertEqual(contract["request_id"], "req_dl_001")
        self.assertEqual(contract["agent"], "DiabetesPredictionAgent")
        self.assertEqual(contract["status"], "ok")
        self.assertIn("payload", contract)
        self.assertIn("evidence", contract)
        self.assertTrue(contract["model_version"].startswith("diabetes_dl_v1"))

        api_res = handle_dl_predict(feats_p1)
        self.assertEqual(api_res["status"], "ok")
        self.assertIn("score", api_res["payload"])

    def test_rule_based_conflict_and_uncertainty_review_flags(self) -> None:
        from backend.app.agents.rule_based_agent import ClinicalRuleBasedAgent

        agent = ClinicalRuleBasedAgent()
        self.assertGreaterEqual(len(agent.rules), 14)

        # Lab says diabetes (HbA1c 7.2%) while DL predicts 0 & score sits right on threshold -> both R13 & R14 fire
        resp = agent.act(
            {
                "message": "HbA1c 7.2%",
                "validated_features": {"hba1c_value": 7.2, "hba1c_unit": "%", "age": 50, "bmi": 24.5},
                "dl_prediction": {"status": "OK", "prediction": 0, "score": 0.052, "decision_threshold": 0.0523},
                "ml_prediction": {"status": "OK", "predicted_label": 1, "score": 0.12, "decision_threshold": 0.0541},
            }
        )
        self.assertEqual(resp.status, "OK")
        fired_ids = {r["rule_id"] for r in resp.data["fired_rules"]}
        self.assertIn("R13_PREDICTION_CONFLICT_REVIEW", fired_ids)
        self.assertIn("R14_UNCERTAIN_SCORE_REVIEW", fired_ids)
        self.assertTrue(resp.data["requires_human_review"])
        flag_names = {f["flag"] for f in resp.data["review_flags"]}
        self.assertIn("HUMAN_REVIEW_CONFLICT", flag_names)
        self.assertIn("HUMAN_REVIEW_UNCERTAIN", flag_names)

    def test_decision_support_workflow_and_layer6_audit(self) -> None:
        from backend.app.main import handle_audit_logs, handle_audit_metrics, handle_decision_support

        # 1. Invalid patient features -> halts at Patient Data Agent with VALIDATION_ERROR
        bad_ds = handle_decision_support(
            features={"age": 15, "bmi": -2},
            question="Đánh giá nguy cơ đái tháo đường",
            use_gemini=False,
        )
        self.assertEqual(bad_ds["status"], "VALIDATION_ERROR")
        self.assertTrue(len(bad_ds["errors"]) >= 1)
        self.assertIn("audit", bad_ds)
        self.assertGreater(bad_ds["audit"]["audit_id"], 0)

        # 2. Valid patient features -> full sequential workflow & structured Decision-Support Report
        ok_ds = handle_decision_support(
            features={
                "age": 56,
                "gender": "Male",
                "height_cm": 168,
                "weight_kg": 78,
                "hypertension": 1,
                "heart_disease": 0,
                "smoking_history": "former",
                "hba1c_value": 6.6,
                "hba1c_unit": "%",
            },
            question="Giải thích kết quả HbA1c 6.6% và cách phòng ngừa biến chứng đái tháo đường?",
            include_rl_simulation=True,
            use_gemini=False,
        )
        self.assertEqual(ok_ds["status"], "OK")
        self.assertEqual(ok_ds["dl_prediction"]["status"], "OK")
        self.assertEqual(ok_ds["ml_prediction"]["status"], "OK")
        self.assertGreaterEqual(ok_ds["rule_results"]["fired_count"], 2)
        self.assertGreater(len(ok_ds["citations"]), 0)
        self.assertGreater(len(ok_ds["agent_contracts"]), 4)

        report = ok_ds["decision_support_report"]
        self.assertEqual(report["report_type"], "diabetes_decision_support_report")
        self.assertFalse(report["prediction"]["is_clinical_diagnosis"])
        self.assertTrue(report["rl_simulation"]["simulation_only"])
        self.assertGreaterEqual(len(report["limitations"]), 3)
        self.assertIn("EDUCATIONAL", report["disclaimer"])

        # 3. Verify Layer 6 Audit persistence & metrics
        logs_res = handle_audit_logs(limit=10)
        self.assertEqual(logs_res["status"], "OK")
        logged_ids = {row["request_id"] for row in logs_res["logs"]}
        self.assertIn(ok_ds["request_id"], logged_ids)
        self.assertIn(bad_ds["request_id"], logged_ids)

        metrics_res = handle_audit_metrics()
        self.assertEqual(metrics_res["status"], "OK")
        self.assertGreaterEqual(metrics_res["metrics"]["total_requests"], 2)
        self.assertIn("dl_model_version", metrics_res["model_versions"])

        # 4. Verify health reports DL model & monitoring_audit
        health = handle_health()
        self.assertTrue(health["components"]["dl_model"]["available"])
        self.assertTrue(health["components"]["monitoring_audit"]["available"])

    def test_multi_turn_session_memory_unit_and_screening(self) -> None:
        import uuid
        from backend.app.main import handle_chat, session_memory

        sid = f"test-sess-{uuid.uuid4().hex[:8]}"
        try:
            # Turn 1: missing unit -> CLARIFICATION_REQUIRED
            t1 = handle_chat("Đường huyết lúc đói của tôi là 7.2, có sao không?", session_id=sid, use_gemini=False)
            self.assertEqual(t1["status"], "CLARIFICATION_REQUIRED")
            self.assertEqual(t1["session_memory"]["pending"].get("type"), "unit_clarification")

            # Turn 2: user replies only "mmol/L" -> resolved to 7.2 mmol/L fasting -> OK
            t2 = handle_chat("mmol/L", session_id=sid, use_gemini=False)
            self.assertEqual(t2["status"], "OK")
            self.assertTrue(t2["session_memory"]["merged"])
            self.assertEqual(t2["clinical_rules"].get("status"), "OK")
            self.assertAlmostEqual(t2["clinical_rules"].get("value_mg_dl"), 129.6, places=1)

            # Emergency always bypasses session memory merging
            em = handle_chat("Người bệnh bất tỉnh co giật!", session_id=sid, use_gemini=False)
            self.assertEqual(em["status"], "EMERGENCY_115")
            self.assertTrue(em["session_memory"].get("bypassed_for_emergency"))
        finally:
            session_memory.clear_session(sid)

    def test_local_xai_and_counterfactual_what_if(self) -> None:
        from backend.app.main import handle_what_if

        wi_p1 = handle_what_if(profile_id="P-01")
        wi_p4 = handle_what_if(profile_id="P-04")
        self.assertEqual(wi_p1["status"], "OK")
        self.assertEqual(wi_p4["status"], "OK")

        # Per-patient local explanation differs between P-01 (high-risk) and P-04 (young healthy)
        p1_deltas = {f["feature"]: f["local_delta"] for f in wi_p1["dl_local_explanation"]["top_features"]}
        p4_deltas = {f["feature"]: f["local_delta"] for f in wi_p4["dl_local_explanation"]["top_features"]}
        self.assertNotEqual(p1_deltas, p4_deltas)

        # Counterfactual BMI reduction on overweight P-01 should reduce predicted score
        scenarios = wi_p1["dl_what_if"]["scenarios"]
        self.assertGreaterEqual(len(scenarios), 1)
        bmi_sc = next(s for s in scenarios if s["scenario_id"] == "bmi_asian_normal")
        self.assertLess(bmi_sc["delta_score"], 0.0)
        self.assertTrue(wi_p1["dl_what_if"]["non_pharmacological_only"])

    def test_add_profile_reading_and_validation(self) -> None:
        from backend.app.main import handle_add_reading, handle_create_profile, handle_delete_profile

        created = handle_create_profile(
            {
                "full_name": "Bệnh nhân Theo dõi Chỉ số",
                "age": 49,
                "gender": "Male",
                "height_cm": 170,
                "weight_kg": 74,
                "hypertension": 0,
                "heart_disease": 0,
                "smoking_history": "never",
            }
        )
        self.assertEqual(created["status"], "OK")
        pid = created["profile_id"]
        try:
            # Valid reading
            added = handle_add_reading(pid, {"glucose_value": 6.3, "glucose_unit": "mmol/L", "hba1c_value": 6.0})
            self.assertEqual(added["status"], "OK")
            self.assertEqual(len(added["added"]), 2)
            self.assertEqual(len(added["history"]["glucose_readings"]), 1)
            self.assertEqual(len(added["history"]["lab_results"]), 1)

            # Out-of-range reading rejected via PatientDataAgent
            bad = handle_add_reading(pid, {"hba1c_value": 35.0})
            self.assertEqual(bad["status"], "VALIDATION_ERROR")
        finally:
            handle_delete_profile(pid)

    def test_export_decision_support_report_markdown_and_html(self) -> None:
        from backend.app.main import handle_export_report

        feats = {
            "age": 55,
            "gender": "Male",
            "height_cm": 168,
            "weight_kg": 77,
            "hypertension": 1,
            "heart_disease": 0,
            "smoking_history": "former",
            "hba1c_value": 6.7,
            "hba1c_unit": "%",
        }
        md_res = handle_export_report(features=feats, question="Giải thích HbA1c 6.7%", fmt="markdown")
        self.assertEqual(md_res["status"], "OK")
        self.assertEqual(md_res["format"], "markdown")
        self.assertIn("# Báo cáo Hỗ trợ Quyết định", md_res["content"])
        self.assertIn("EDUCATIONAL", md_res["content"])

        html_res = handle_export_report(features=feats, question="Giải thích HbA1c 6.7%", fmt="html")
        self.assertEqual(html_res["status"], "OK")
        self.assertEqual(html_res["format"], "html")
        self.assertIn("<!DOCTYPE html>", html_res["content"])
        self.assertIn("window.print()", html_res["content"])

    def test_live_first_neo4j_fallback_and_subgraph(self) -> None:
        from unittest.mock import patch
        from backend.app.main import handle_graph_subgraph
        from kb_graph import knowledge_graph

        # When live Neo4j errors out, search_graph falls back instantaneously to local_json_fallback
        with patch.object(knowledge_graph, "search_graph_live_neo4j", return_value=([], "ServiceUnavailable")):
            res = knowledge_graph.search_graph("Biến chứng đái tháo đường lên thận và mắt", top_k=4, use_live_neo4j=True)
            self.assertEqual(res["status"], "OK")
            self.assertEqual(res["graph_backend"], "local_json_fallback")
            self.assertEqual(res.get("live_fallback_reason"), "ServiceUnavailable")
            self.assertGreater(len(res["facts"]), 0)

        # Subgraph extraction returns center node and 1-hop neighbors
        sg = handle_graph_subgraph("DISEASE_DAI_THAO_DUONG")
        self.assertEqual(sg["status"], "OK")
        self.assertGreater(len(sg["nodes"]), 1)
        self.assertGreater(len(sg["edges"]), 0)


if __name__ == "__main__":
    t0 = time.time()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestGlucoSenseSuite)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    elapsed = time.time() - t0
    print(f"Ran {result.testsRun} test groups in {elapsed:.2f}s - OK={result.wasSuccessful()}")


