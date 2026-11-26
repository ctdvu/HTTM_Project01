"""Train and package a calibrated Deep Learning (MLP Neural Network) model for Diabetes Decision Support.

Documents all Section 7.1 metadata requirements:
- Model architecture (3-hidden-layer ReLU MLP + Isotonic calibration)
- Training dataset & SHA-256 provenance
- Exact feature names and order
- Preprocessing method (StandardScaler + OneHotEncoder)
- Output format & version
- Validation and test evaluation metrics + feature attributions
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.inspection import permutation_importance
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline

from ml_training.train import (
    ARTIFACT_DIR,
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    NUMERIC_FEATURES,
    RAW_CSV,
    audit_subgroups,
    build_preprocessor,
    compute_metrics,
    load_and_split_dataset,
    select_recall_threshold,
)


def build_dl_pipeline() -> Pipeline:
    """Build a calibrated 3-hidden-layer Feedforward Deep Neural Network (MLP)."""
    base_mlp = MLPClassifier(
        hidden_layer_sizes=(128, 64, 32),
        activation="relu",
        solver="adam",
        alpha=1e-3,
        batch_size=256,
        learning_rate_init=1e-3,
        max_iter=150,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=12,
        random_state=42,
    )
    calibrated_mlp = CalibratedClassifierCV(estimator=base_mlp, method="isotonic", cv=3)
    return Pipeline(
        [
            ("prep", build_preprocessor()),
            ("clf", calibrated_mlp),
        ]
    )


def train_and_export_dl_model(
    csv_path: Path = RAW_CSV,
    artifact_dir: Path = ARTIFACT_DIR,
) -> dict[str, Any]:
    artifact_dir.mkdir(parents=True, exist_ok=True)
    train_df, val_df, test_df, split_stats = load_and_split_dataset(csv_path)

    X_train, y_train = train_df[FEATURE_COLUMNS], train_df["diabetes"].astype(int)
    X_val, y_val = val_df[FEATURE_COLUMNS], val_df["diabetes"].astype(int)
    X_test, y_test = test_df[FEATURE_COLUMNS], test_df["diabetes"].astype(int)

    pipeline = build_dl_pipeline()
    pipeline.fit(X_train, y_train)

    val_probs = pipeline.predict_proba(X_val)[:, 1]
    threshold, threshold_meta = select_recall_threshold(y_val.to_numpy(), val_probs, target_recall=0.90)
    val_pred = (val_probs >= threshold).astype(int)
    val_metrics = compute_metrics(y_val.to_numpy(), val_pred, val_probs)
    val_metrics["threshold"] = threshold

    test_probs = pipeline.predict_proba(X_test)[:, 1]
    test_pred = (test_probs >= threshold).astype(int)
    test_metrics = compute_metrics(y_test.to_numpy(), test_pred, test_probs)
    test_metrics["threshold"] = threshold

    sample_X = X_test.sample(n=min(2000, len(X_test)), random_state=42)
    sample_y = y_test.loc[sample_X.index]
    perm = permutation_importance(
        pipeline, sample_X, sample_y, scoring="roc_auc", n_repeats=6, random_state=42, n_jobs=-1
    )
    attributions = dict(
        sorted(
            (
                (col, round(float(max(0.0, val)), 5))
                for col, val in zip(FEATURE_COLUMNS, perm.importances_mean)
            ),
            key=lambda kv: kv[1],
            reverse=True,
        )
    )
    subgroups = audit_subgroups(test_df, test_pred)

    model_path = artifact_dir / "dl_model.joblib"
    joblib.dump(pipeline, model_path)
    artifact_sha256 = hashlib.sha256(model_path.read_bytes()).hexdigest()
    dataset_sha256 = hashlib.sha256(csv_path.read_bytes()).hexdigest()

    metadata: dict[str, Any] = {
        "model_version": f"diabetes_dl_v1-{artifact_sha256[:12]}",
        "model_family": "Deep Learning (Calibrated Multi-Layer Perceptron Neural Network)",
        "model_architecture": {
            "type": "Feedforward Deep Neural Network (MLPClassifier + Isotonic Calibration)",
            "hidden_layers": [128, 64, 32],
            "activation": "ReLU",
            "optimizer": "Adam (lr=0.001, l2_alpha=0.001, early_stopping=True)",
            "calibration": "CalibratedClassifierCV(method='isotonic', cv=3)",
        },
        "training_dataset": {
            "name": csv_path.name,
            "dataset_sha256": dataset_sha256,
            "target_column": "diabetes",
            "split_strategy": "GroupShuffleSplit by patient fingerprint (no leakage)",
            "split_stats": split_stats,
        },
        "feature_columns": FEATURE_COLUMNS,
        "preprocessing_method": {
            "numeric_features": NUMERIC_FEATURES,
            "numeric_transform": "StandardScaler",
            "categorical_features": CATEGORICAL_FEATURES,
            "categorical_transform": "OneHotEncoder(handle_unknown='ignore')",
        },
        "output_format": {
            "prediction": "int (0 or 1 based on decision_threshold)",
            "score": "float in [0, 1] (isotonic-calibrated probability)",
            "decision_threshold": threshold,
            "risk_band": "str",
        },
        "task": "current_diabetes_classification_no_labs_dl",
        "usage": "research_and_educational_demo_only",
        "clinical_validation": False,
        "selected_candidate": "calibrated_deep_mlp",
        "decision_threshold": threshold,
        "threshold_selection": threshold_meta,
        "feature_attributions": attributions,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "model_artifact_sha256": artifact_sha256,
        "validation_metrics": val_metrics,
        "test_metrics": test_metrics,
        "subgroup_audit": subgroups,
    }
    meta_path = artifact_dir / "dl_model.json"
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    import sys

    root = Path(__file__).resolve().parent.parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    meta = train_and_export_dl_model()
    print(f"Trained DL model: {meta['model_version']}")
    print(f"Validation metrics: {meta['validation_metrics']}")
    print(f"Test metrics: {meta['test_metrics']}")
