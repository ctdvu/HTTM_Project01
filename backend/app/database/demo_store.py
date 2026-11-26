"""SQLite-backed synthetic profile store for GlucoSense AI educational demo."""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent.parent
SEED_PATH = ROOT / "data" / "demo" / "synthetic_profiles.json"
_REPO_DB_PATH = ROOT / "data" / "demo" / "glucosense_demo.sqlite3"


def _resolve_db_path() -> Path:
    if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        tmp_db = Path("/tmp") / "glucosense_demo.sqlite3"
        if not tmp_db.exists() and _REPO_DB_PATH.exists():
            try:
                shutil.copy2(_REPO_DB_PATH, tmp_db)
            except OSError:
                pass
        return tmp_db
    return _REPO_DB_PATH


DB_PATH = _resolve_db_path()


def init_demo_db(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS demo_profiles (
            profile_id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            height_cm REAL,
            weight_kg REAL,
            bmi REAL,
            hypertension INTEGER,
            heart_disease INTEGER,
            smoking_history TEXT,
            family_history_diabetes INTEGER,
            physical_activity TEXT,
            note TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS glucose_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id TEXT NOT NULL,
            recorded_at TEXT NOT NULL,
            value REAL NOT NULL,
            unit TEXT NOT NULL,
            context TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS lab_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id TEXT NOT NULL,
            test_name TEXT NOT NULL,
            value REAL NOT NULL,
            unit TEXT NOT NULL,
            recorded_at TEXT NOT NULL
        )
        """
    )
    cur.execute("SELECT COUNT(*) FROM demo_profiles")
    if cur.fetchone()[0] == 0 and SEED_PATH.exists():
        profiles = json.loads(SEED_PATH.read_text(encoding="utf-8"))
        for p in profiles:
            cur.execute(
                """
                INSERT INTO demo_profiles VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    p["profile_id"],
                    p["full_name"],
                    p["age"],
                    p["gender"],
                    p["height_cm"],
                    p["weight_kg"],
                    p["bmi"],
                    p["hypertension"],
                    p["heart_disease"],
                    p["smoking_history"],
                    int(bool(p.get("family_history_diabetes"))),
                    p.get("physical_activity"),
                    p.get("note"),
                ),
            )
            for gr in p.get("glucose_readings", []):
                cur.execute(
                    "INSERT INTO glucose_readings (profile_id, recorded_at, value, unit, context) VALUES (?, ?, ?, ?, ?)",
                    (p["profile_id"], gr["recorded_at"], gr["value"], gr["unit"], gr["context"]),
                )
            for lr in p.get("lab_results", []):
                cur.execute(
                    "INSERT INTO lab_results (profile_id, test_name, value, unit, recorded_at) VALUES (?, ?, ?, ?, ?)",
                    (p["profile_id"], lr["test_name"], lr["value"], lr["unit"], lr["recorded_at"]),
                )
    conn.commit()
    conn.close()


init_demo_db()


def list_profiles() -> list[dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM demo_profiles ORDER BY profile_id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_profile(db: Any, profile_id: str | None) -> dict[str, Any] | None:
    if not profile_id:
        return None
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM demo_profiles WHERE UPPER(profile_id) = UPPER(?)", (profile_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_history(db: Any, profile_id: str | None) -> dict[str, Any]:
    prof = get_profile(db, profile_id)
    if prof is None:
        return {"status": "NOT_FOUND", "message": f"Không tìm thấy hồ sơ mô phỏng '{profile_id}'."}
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    readings = [
        dict(r)
        for r in conn.execute(
            "SELECT recorded_at, value, unit, context FROM glucose_readings WHERE profile_id = ? ORDER BY recorded_at",
            (prof["profile_id"],),
        ).fetchall()
    ]
    labs = [
        dict(r)
        for r in conn.execute(
            "SELECT test_name, value, unit, recorded_at FROM lab_results WHERE profile_id = ? ORDER BY recorded_at",
            (prof["profile_id"],),
        ).fetchall()
    ]
    conn.close()
    return {
        "status": "OK",
        "profile": prof,
        "glucose_readings": readings,
        "lab_results": labs,
    }


PROTECTED_SEED_PROFILES = {"P-01", "P-02", "P-03", "P-04", "P-05"}


def _next_profile_id(conn: sqlite3.Connection) -> str:
    rows = conn.execute("SELECT profile_id FROM demo_profiles").fetchall()
    max_num = 5
    for (pid,) in rows:
        pid_str = str(pid or "").upper()
        if pid_str.startswith("P-") and pid_str[2:].isdigit():
            max_num = max(max_num, int(pid_str[2:]))
    return f"P-{max_num + 1:02d}"


def create_profile(payload: dict[str, Any], db_path: Path = DB_PATH) -> dict[str, Any]:
    """Create a new synthetic/user patient profile in SQLite with optional initial glucose/HbA1c readings."""
    from datetime import datetime, timezone

    full_name = str(payload.get("full_name", "")).strip()
    if not full_name:
        return {"status": "INVALID_INPUT", "message": "Vui lòng nhập họ tên hồ sơ."}

    def _opt_float(val: Any) -> float | None:
        if val is None or str(val).strip() == "":
            return None
        return float(val)

    def _opt_int(val: Any, default: int = 0) -> int:
        if val is None or str(val).strip() == "":
            return default
        return int(float(val))

    try:
        age = _opt_int(payload.get("age"), -1)
        if age < 1 or age > 120:
            return {"status": "INVALID_INPUT", "message": "Tuổi phải nằm trong khoảng 1 – 120."}
        height_cm = _opt_float(payload.get("height_cm"))
        weight_kg = _opt_float(payload.get("weight_kg"))
        bmi = _opt_float(payload.get("bmi"))
        if bmi is None and height_cm and weight_kg and height_cm > 0 and weight_kg > 0:
            h_m = height_cm / 100.0
            bmi = round(weight_kg / (h_m * h_m), 2)
        hypertension = 1 if _opt_int(payload.get("hypertension"), 0) else 0
        heart_disease = 1 if _opt_int(payload.get("heart_disease"), 0) else 0
        family_history = 1 if _opt_int(payload.get("family_history_diabetes"), 0) else 0
        glucose_val = _opt_float(payload.get("glucose_value"))
        hba1c_val = _opt_float(payload.get("hba1c_value"))
    except ValueError:
        return {"status": "INVALID_INPUT", "message": "Giá trị số (tuổi, chiều cao, cân nặng, chỉ số) không hợp lệ."}

    gender_raw = str(payload.get("gender", "Male")).strip().lower()
    gender = "Female" if gender_raw in ("female", "nữ", "nu", "f") else "Male"

    smoking = str(payload.get("smoking_history", "never")).strip() or "never"
    if smoking not in ("never", "former", "current", "No Info", "ever", "not current"):
        smoking = "never"

    physical_activity = str(payload.get("physical_activity", "low")).strip().lower()
    if physical_activity not in ("low", "moderate", "regular"):
        physical_activity = "low"

    note = str(payload.get("note", "")).strip() or "Hồ sơ người dùng thêm mới"
    glucose_unit = str(payload.get("glucose_unit", "mmol/L")).strip() or "mmol/L"
    glucose_context = str(payload.get("glucose_context", "fasting")).strip() or "fasting"
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    conn = sqlite3.connect(db_path)
    try:
        custom_id = str(payload.get("profile_id", "")).strip().upper()
        profile_id = custom_id if custom_id else _next_profile_id(conn)
        exists = conn.execute(
            "SELECT 1 FROM demo_profiles WHERE UPPER(profile_id) = UPPER(?)", (profile_id,)
        ).fetchone()
        if exists:
            return {"status": "ALREADY_EXISTS", "message": f"Mã hồ sơ '{profile_id}' đã tồn tại."}

        conn.execute(
            """
            INSERT INTO demo_profiles (
                profile_id, full_name, age, gender, height_cm, weight_kg, bmi,
                hypertension, heart_disease, smoking_history, family_history_diabetes,
                physical_activity, note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                profile_id,
                full_name,
                age,
                gender,
                height_cm,
                weight_kg,
                bmi,
                hypertension,
                heart_disease,
                smoking,
                family_history,
                physical_activity,
                note,
            ),
        )
        if glucose_val is not None and glucose_val > 0:
            conn.execute(
                "INSERT INTO glucose_readings (profile_id, recorded_at, value, unit, context) VALUES (?, ?, ?, ?, ?)",
                (profile_id, today, glucose_val, glucose_unit, glucose_context),
            )
        if hba1c_val is not None and hba1c_val > 0:
            conn.execute(
                "INSERT INTO lab_results (profile_id, test_name, value, unit, recorded_at) VALUES (?, ?, ?, ?, ?)",
                (profile_id, "HbA1c", hba1c_val, "%", today),
            )
        conn.commit()
    finally:
        conn.close()

    created = get_profile(None, profile_id) if db_path == DB_PATH else {"profile_id": profile_id, "full_name": full_name, "bmi": bmi}
    return {"status": "OK", "profile_id": profile_id, "profile": created}


def delete_profile(profile_id: str, db_path: Path = DB_PATH) -> dict[str, Any]:
    """Delete a user-created profile (protects built-in seed profiles P-01..P-05)."""
    pid = str(profile_id or "").strip().upper()
    if pid in PROTECTED_SEED_PROFILES:
        return {"status": "FORBIDDEN", "message": f"Không thể xóa hồ sơ mẫu mặc định '{pid}'."}
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute("DELETE FROM demo_profiles WHERE UPPER(profile_id) = UPPER(?)", (pid,))
        conn.execute("DELETE FROM glucose_readings WHERE UPPER(profile_id) = UPPER(?)", (pid,))
        conn.execute("DELETE FROM lab_results WHERE UPPER(profile_id) = UPPER(?)", (pid,))
        conn.commit()
        deleted = cur.rowcount
    finally:
        conn.close()
    if deleted == 0:
        return {"status": "NOT_FOUND", "message": f"Không tìm thấy hồ sơ '{pid}'."}
    return {"status": "OK", "profile_id": pid}


def add_profile_reading(profile_id: str, payload: dict[str, Any], db_path: Path = DB_PATH) -> dict[str, Any]:
    """Append a validated glucose and/or HbA1c measurement to an existing profile in SQLite."""
    from datetime import datetime, timezone
    from backend.app.agents.patient_data_agent import PatientDataAgent

    pid = str(profile_id or "").strip().upper()
    prof = get_profile(None, pid) if db_path == DB_PATH else None
    if db_path == DB_PATH and prof is None:
        return {"status": "NOT_FOUND", "message": f"Không tìm thấy hồ sơ '{pid}'."}

    raw_features: dict[str, Any] = {}
    if payload.get("glucose_value") not in (None, ""):
        raw_features["glucose_value"] = payload.get("glucose_value")
        raw_features["glucose_unit"] = payload.get("glucose_unit") or "mmol/L"
        raw_features["glucose_context"] = payload.get("glucose_context") or "fasting"
    if payload.get("hba1c_value") not in (None, ""):
        raw_features["hba1c_value"] = payload.get("hba1c_value")
        raw_features["hba1c_unit"] = payload.get("hba1c_unit") or "%"

    if not raw_features:
        return {"status": "INVALID_INPUT", "message": "Vui lòng nhập ít nhất một chỉ số (Glucose hoặc HbA1c)."}

    val_resp = PatientDataAgent().act({"features": raw_features, "require_model_contract": False})
    if not val_resp.data.get("valid", False):
        return {
            "status": "VALIDATION_ERROR",
            "errors": val_resp.data.get("errors", []),
            "message": val_resp.summary,
        }

    vf = val_resp.data["validated_features"]
    recorded_at = str(payload.get("recorded_at") or "").strip() or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    added: list[dict[str, Any]] = []

    conn = sqlite3.connect(db_path)
    try:
        if vf.get("glucose_value") is not None:
            unit_label = "mmol/L" if vf.get("glucose_unit") == "mmol/l" else "mg/dL"
            ctx = vf.get("glucose_context", "fasting")
            conn.execute(
                "INSERT INTO glucose_readings (profile_id, recorded_at, value, unit, context) VALUES (?, ?, ?, ?, ?)",
                (pid, recorded_at, vf["glucose_value"], unit_label, ctx),
            )
            added.append({"type": "glucose", "value": vf["glucose_value"], "unit": unit_label, "context": ctx, "recorded_at": recorded_at})
        if vf.get("hba1c_value") is not None:
            h_unit = vf.get("hba1c_unit", "%")
            conn.execute(
                "INSERT INTO lab_results (profile_id, test_name, value, unit, recorded_at) VALUES (?, ?, ?, ?, ?)",
                (pid, "HbA1c", vf["hba1c_value"], h_unit, recorded_at),
            )
            added.append({"type": "HbA1c", "value": vf["hba1c_value"], "unit": h_unit, "recorded_at": recorded_at})
        conn.commit()
    finally:
        conn.close()

    return {
        "status": "OK",
        "profile_id": pid,
        "added": added,
        "history": get_history(None, pid) if db_path == DB_PATH else {},
    }

