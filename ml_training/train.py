"""GlucoSense AI - Tabular ML Training, Calibration, Subgroup Audit & Chart Generation."""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    auc,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "raw" / "diabetes_prediction_dataset.csv"
ARTIFACT_DIR = ROOT / "backend" / "app" / "ml" / "artifacts"
FIGURES_DIR = ROOT / "docs" / "figures"

FEATURE_COLUMNS = [
    "age",
    "gender",
    "bmi",
    "hypertension",
    "heart_disease",
    "smoking_history",
]
NUMERIC_FEATURES = ["age", "bmi", "hypertension", "heart_disease"]
CATEGORICAL_FEATURES = ["gender", "smoking_history"]


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray) -> dict[str, float]:
    """Compute binary classification metrics including specificity and Brier score."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    recall = float(tp / max(1, tp + fn))
    specificity = float(tn / max(1, tn + fp))
    precision = float(tp / max(1, tp + fp))
    f1 = float(2 * precision * recall / max(1e-12, precision + recall))
    roc_auc = float(roc_auc_score(y_true, y_prob))
    pr_auc = float(average_precision_score(y_true, y_prob))
    brier = float(brier_score_loss(y_true, y_prob))
    return {
        "precision": round(precision, 4),
        "recall_sensitivity": round(recall, 4),
        "specificity": round(specificity, 4),
        "f1": round(f1, 4),
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
        "brier": round(brier, 4),
        "tp": int(tp),
        "fp": int(fp),
        "tn": int(tn),
        "fn": int(fn),
    }


def select_recall_threshold(
    y_true: np.ndarray, probabilities: np.ndarray, target_recall: float = 0.90
) -> tuple[float, dict[str, Any]]:
    """Select the highest validation cutoff that still meets the research recall target."""
    labels = pd.Series(y_true).astype(int).to_numpy()
    scores = pd.Series(probabilities, dtype="float64").to_numpy()
    if not 0 <= target_recall <= 1 or not len(labels) or len(labels) != len(scores):
        raise ValueError("Threshold selection requires aligned validation labels and probabilities.")
    positive_scores = sorted(scores[labels == 1], reverse=True)
    if not positive_scores:
        raise ValueError("Threshold selection requires positive validation examples.")
    required_positives = max(1, int(math.ceil(target_recall * len(positive_scores))))
    threshold = float(positive_scores[required_positives - 1])
    prediction = (scores >= threshold).astype(int)
    threshold_metrics = compute_metrics(labels, prediction, scores)
    return round(threshold, 4), {
        "target_recall": target_recall,
        "validation_recall": threshold_metrics["recall_sensitivity"],
        "validation_specificity": threshold_metrics["specificity"],
        "target_met": threshold_metrics["recall_sensitivity"] >= target_recall,
        "threshold": round(threshold, 4),
    }


def build_preprocessor() -> ColumnTransformer:
    """Create tabular preprocessing transformer for numeric and categorical features."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )


def research_candidate_estimators(y_train: pd.Series) -> dict[str, Pipeline]:
    """Build candidate models including calibrated gradient boosting and neural network."""
    labels = pd.Series(y_train).astype(int)
    positives = max(1, int((labels == 1).sum()))
    negatives = int((labels == 0).sum())
    pos_weight = negatives / positives

    base_gbdt = HistGradientBoostingClassifier(
        max_iter=320,
        max_depth=5,
        learning_rate=0.05,
        l2_regularization=1.2,
        class_weight={0: 1.0, 1: pos_weight},
        random_state=42,
    )
    calibrated_gbdt = CalibratedClassifierCV(estimator=base_gbdt, method="isotonic", cv=3)

    return {
        "logistic_regression": Pipeline(
            [
                ("prep", build_preprocessor()),
                ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42)),
            ]
        ),
        "random_forest": Pipeline(
            [
                ("prep", build_preprocessor()),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=300,
                        max_depth=12,
                        min_samples_leaf=4,
                        class_weight="balanced_subsample",
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "calibrated_gbdt": Pipeline(
            [
                ("prep", build_preprocessor()),
                ("clf", calibrated_gbdt),
            ]
        ),
        "mlp_neural_net": Pipeline(
            [
                ("prep", build_preprocessor()),
                (
                    "clf",
                    MLPClassifier(
                        hidden_layer_sizes=(64, 32),
                        activation="relu",
                        alpha=1e-3,
                        max_iter=120,
                        early_stopping=True,
                        random_state=42,
                    ),
                ),
            ]
        ),
    }


def load_and_split_dataset(csv_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Load raw CSV, audit label leakage, deduplicate adults, and split by fingerprint group."""
    raw_df = pd.read_csv(csv_path)
    raw_count = len(raw_df)

    adults_raw = raw_df[raw_df["age"] >= 18.0].copy()
    pos_adults = adults_raw[adults_raw["diabetes"] == 1]
    leakage_hits = ((pos_adults["HbA1c_level"] >= 6.5) | (pos_adults["blood_glucose_level"] >= 126)).mean()

    dedup_df = adults_raw.drop_duplicates().reset_index(drop=True)
    duplicates_removed = len(adults_raw) - len(dedup_df)

    fp_cols = FEATURE_COLUMNS + ["HbA1c_level", "blood_glucose_level"]
    dedup_df["fingerprint"] = dedup_df[fp_cols].astype(str).agg("|".join, axis=1)
    n_fingerprints = dedup_df["fingerprint"].nunique()

    gss_outer = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    train_val_idx, test_idx = next(gss_outer.split(dedup_df, dedup_df["diabetes"], groups=dedup_df["fingerprint"]))
    train_val_df = dedup_df.iloc[train_val_idx].reset_index(drop=True)
    test_df = dedup_df.iloc[test_idx].reset_index(drop=True)

    gss_inner = GroupShuffleSplit(n_splits=1, test_size=0.1875, random_state=42)
    train_idx, val_idx = next(
        gss_inner.split(train_val_df, train_val_df["diabetes"], groups=train_val_df["fingerprint"])
    )
    train_df = train_val_df.iloc[train_idx].reset_index(drop=True)
    val_df = train_val_df.iloc[val_idx].reset_index(drop=True)

    stats = {
        "raw_rows": int(raw_count),
        "adult_rows_before_dedup": int(len(adults_raw)),
        "duplicates_removed": int(duplicates_removed),
        "adult_rows_after_dedup": int(len(dedup_df)),
        "train_rows": int(len(train_df)),
        "val_rows": int(len(val_df)),
        "test_rows": int(len(test_df)),
        "fingerprint_groups": int(n_fingerprints),
        "positive_rate_adults": round(float(dedup_df["diabetes"].mean()), 4),
        "lab_proxy_coverage_on_positives": round(float(leakage_hits), 4),
        "seed": 42,
    }
    return train_df, val_df, test_df, stats


def audit_subgroups(test_df: pd.DataFrame, y_pred: np.ndarray) -> list[dict[str, Any]]:
    """Audit recall and specificity across gender and age bands on the held-out test split."""
    df = test_df.copy()
    df["pred"] = y_pred
    df["age_band"] = pd.cut(
        df["age"],
        bins=[17.9, 29.9, 44.9, 59.9, 120.0],
        labels=["18-29", "30-44", "45-59", "60+"],
    )
    rows: list[dict[str, Any]] = []
    for col in ["gender", "age_band"]:
        for group_val, sub in df.groupby(col, observed=False):
            n = len(sub)
            if n < 10 or sub["diabetes"].nunique() < 2:
                rows.append(
                    {
                        "variable": col,
                        "group": str(group_val),
                        "n": int(n),
                        "recall": "Thiếu mẫu",
                        "specificity": "Thiếu mẫu",
                    }
                )
                continue
            tn, fp, fn, tp = confusion_matrix(sub["diabetes"], sub["pred"], labels=[0, 1]).ravel()
            rec = round(float(tp / max(1, tp + fn)), 3)
            spec = round(float(tn / max(1, tn + fp)), 3)
            rows.append(
                {
                    "variable": col,
                    "group": str(group_val),
                    "n": int(n),
                    "recall": rec,
                    "specificity": spec,
                }
            )
    return rows


def plot_training_pipeline_diagram(out_path: Path) -> None:
    """Generate Figure 4.1: ML Training and Packaging Pipeline diagram."""
    fig, ax = plt.subplots(figsize=(11, 3.2), dpi=180)
    ax.axis("off")
    steps = [
        ("1. CSV Gốc\n(100.000 dòng)", "#e0f2fe", "#0369a1"),
        ("2. Lọc người lớn >=18t\n& Khử trùng lặp", "#dcfce7", "#15803d"),
        ("3. Chia theo Fingerprint\nTrain / Val / Test", "#fef9c3", "#a16207"),
        ("4. Huấn luyện 4 ứng viên\n& Isotonic Calibration", "#f3e8ff", "#7e22ce"),
        ("5. Khóa ngưỡng Recall>=0.90\n& Ký SHA-256 Artifact", "#ffe4e6", "#be123c"),
    ]
    x_positions = [0.1, 0.3, 0.5, 0.7, 0.9]
    for i, ((label, bg, border), x) in enumerate(zip(steps, x_positions)):
        ax.text(
            x,
            0.5,
            label,
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.65", facecolor=bg, edgecolor=border, linewidth=2),
        )
        if i < len(steps) - 1:
            ax.annotate(
                "",
                xy=(x_positions[i + 1] - 0.075, 0.5),
                xytext=(x + 0.075, 0.5),
                arrowprops=dict(arrowstyle="->", lw=2, color="#334155"),
            )
    ax.set_title("Hình 4.1: Pipeline huấn luyện, hiệu chỉnh xác suất và đóng gói Artifact", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_raw_distributions(raw_df: pd.DataFrame, out_path: Path) -> None:
    """Generate Figure 4.2: Distribution summary on raw CSV before filtering."""
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), dpi=180)
    axes[0, 0].hist(raw_df["age"], bins=30, color="#0284c7", edgecolor="white", alpha=0.85)
    axes[0, 0].set_title("Phân bố Tuổi (Age)", fontweight="bold")
    axes[0, 0].set_xlabel("Tuổi (năm)")
    axes[0, 0].set_ylabel("Số bản ghi")

    bmi_clipped = raw_df["bmi"].clip(10, 60)
    axes[0, 1].hist(bmi_clipped, bins=30, color="#059669", edgecolor="white", alpha=0.85)
    axes[0, 1].set_title("Phân bố BMI (giới hạn hiển thị 10-60 kg/m²)", fontweight="bold")
    axes[0, 1].set_xlabel("BMI (kg/m²)")
    axes[0, 1].set_ylabel("Số bản ghi")

    smoke_counts = raw_df["smoking_history"].value_counts()
    axes[1, 0].barh(smoke_counts.index, smoke_counts.values, color="#7c3aed", alpha=0.85)
    axes[1, 0].set_title("Phân bố Lịch sử hút thuốc (Smoking History)", fontweight="bold")
    axes[1, 0].set_xlabel("Số bản ghi")

    label_counts = raw_df["diabetes"].value_counts().sort_index()
    bars = axes[1, 1].bar(["Âm tính (0)", "Dương tính (1)"], label_counts.values, color=["#64748b", "#e11d48"], width=0.5)
    axes[1, 1].set_title("Phân bố Nhãn Đái tháo đường (Diabetes Label)", fontweight="bold")
    axes[1, 1].set_ylabel("Số bản ghi")
    for bar in bars:
        axes[1, 1].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1000, f"{int(bar.get_height()):,}", ha="center")

    fig.suptitle("Hình 4.2: Phân bố tổng hợp trên tập CSV gốc (100.000 bản ghi) trước khi lọc", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_test_evaluation_panels(
    y_test: np.ndarray,
    test_probs_by_model: dict[str, np.ndarray],
    selected_name: str,
    selected_pred: np.ndarray,
    out_path: Path,
) -> None:
    """Generate Figure 4.3: ROC, PR, Calibration curve, and Confusion Matrix on test split."""
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 8.5), dpi=180)
    palette = {
        "logistic_regression": "#2563eb",
        "random_forest": "#16a34a",
        "calibrated_gbdt": "#e11d48",
        "mlp_neural_net": "#9333ea",
    }

    for name, probs in test_probs_by_model.items():
        fpr, tpr, _ = roc_curve(y_test, probs)
        roc_val = auc(fpr, tpr)
        axes[0, 0].plot(fpr, tpr, label=f"{name} (AUC={roc_val:.3f})", color=palette.get(name, "#333"), lw=2)

        prec, rec, _ = precision_recall_curve(y_test, probs)
        pr_val = average_precision_score(y_test, probs)
        axes[0, 1].plot(rec, prec, label=f"{name} (AP={pr_val:.3f})", color=palette.get(name, "#333"), lw=2)

        prob_true, prob_pred = calibration_curve(y_test, probs, n_bins=10)
        axes[1, 0].plot(prob_pred, prob_true, marker="o", label=name, color=palette.get(name, "#333"), lw=1.8)

    axes[0, 0].plot([0, 1], [0, 1], "k--", alpha=0.4)
    axes[0, 0].set_title("Đường cong ROC trên tập Test", fontweight="bold")
    axes[0, 0].set_xlabel("False Positive Rate (1 - Specificity)")
    axes[0, 0].set_ylabel("True Positive Rate (Recall)")
    axes[0, 0].legend(fontsize=8.5)
    axes[0, 0].grid(alpha=0.25)

    axes[0, 1].set_title("Đường cong Precision-Recall trên tập Test", fontweight="bold")
    axes[0, 1].set_xlabel("Recall")
    axes[0, 1].set_ylabel("Precision")
    axes[0, 1].legend(fontsize=8.5)
    axes[0, 1].grid(alpha=0.25)

    axes[1, 0].plot([0, 1], [0, 1], "k--", alpha=0.5, label="Hiệu chỉnh hoàn hảo")
    axes[1, 0].set_title("Đường cong Hiệu chỉnh Xác suất (Calibration Curve)", fontweight="bold")
    axes[1, 0].set_xlabel("Xác suất dự đoán trung bình theo bin")
    axes[1, 0].set_ylabel("Tỷ lệ dương tính thực tế")
    axes[1, 0].legend(fontsize=8.5)
    axes[1, 0].grid(alpha=0.25)

    cm = confusion_matrix(y_test, selected_pred, labels=[0, 1])
    im = axes[1, 1].imshow(cm, cmap="Blues")
    axes[1, 1].set_title(f"Ma trận nhầm lẫn ({selected_name})", fontweight="bold")
    axes[1, 1].set_xticks([0, 1], labels=["Dự đoán Âm (0)", "Dự đoán Dương (1)"])
    axes[1, 1].set_yticks([0, 1], labels=["Thực tế Âm (0)", "Thực tế Dương (1)"])
    for i in range(2):
        for j in range(2):
            axes[1, 1].text(j, i, f"{cm[i, j]:,}", ha="center", va="center", fontsize=12, fontweight="bold", color="#0f172a")
    fig.colorbar(im, ax=axes[1, 1], fraction=0.046, pad=0.04)

    fig.suptitle("Hình 4.3: Đánh giá ROC, PR, Hiệu chỉnh xác suất và Ma trận nhầm lẫn trên tập Test", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def compute_and_plot_feature_attributions(
    model: Pipeline, X_test: pd.DataFrame, y_test: np.ndarray, out_path: Path
) -> dict[str, float]:
    """Compute feature attribution magnitudes on test split and plot Figure 4.4."""
    sample_X = X_test.sample(n=min(2500, len(X_test)), random_state=42)
    sample_y = y_test.loc[sample_X.index]
    perm = permutation_importance(
        model, sample_X, sample_y, scoring="roc_auc", n_repeats=8, random_state=42, n_jobs=-1
    )
    importances = {
        col: round(float(max(0.0, val)), 5)
        for col, val in zip(FEATURE_COLUMNS, perm.importances_mean)
    }
    sorted_items = sorted(importances.items(), key=lambda kv: kv[1], reverse=True)

    fig, ax = plt.subplots(figsize=(8.5, 4.5), dpi=180)
    labels = [k for k, _ in sorted_items][::-1]
    vals = [v for _, v in sorted_items][::-1]
    bars = ax.barh(labels, vals, color="#0d9488", edgecolor="#115e59", height=0.6)
    ax.set_title("Hình 4.4: Đóng góp độ quan trọng đặc trưng (SHAP / Permutation Attribution) trên tập Test", fontweight="bold")
    ax.set_xlabel("Độ đóng góp trung bình vào hiệu năng phân biệt (Δ ROC-AUC)")
    ax.grid(axis="x", alpha=0.3)
    for bar in bars:
        ax.text(bar.get_width() + 0.002, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.4f}", va="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return dict(sorted_items)


def main() -> None:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(RAW_CSV)
    plot_training_pipeline_diagram(FIGURES_DIR / "fig_4_1_ml_pipeline.png")
    plot_raw_distributions(raw_df, FIGURES_DIR / "fig_4_2_raw_distributions.png")

    train_df, val_df, test_df, split_stats = load_and_split_dataset(RAW_CSV)
    X_train, y_train = train_df[FEATURE_COLUMNS], train_df["diabetes"].astype(int)
    X_val, y_val = val_df[FEATURE_COLUMNS], val_df["diabetes"].astype(int)
    X_test, y_test = test_df[FEATURE_COLUMNS], test_df["diabetes"].astype(int)

    candidates = research_candidate_estimators(y_train)
    val_table: dict[str, dict[str, Any]] = {}
    test_table: dict[str, dict[str, Any]] = {}
    thresholds: dict[str, float] = {}
    test_probs_by_model: dict[str, np.ndarray] = {}

    for name, pipeline in candidates.items():
        pipeline.fit(X_train, y_train)
        val_probs = pipeline.predict_proba(X_val)[:, 1]
        cutoff, cutoff_meta = select_recall_threshold(y_val.to_numpy(), val_probs, target_recall=0.90)
        thresholds[name] = cutoff
        val_pred = (val_probs >= cutoff).astype(int)
        val_table[name] = compute_metrics(y_val.to_numpy(), val_pred, val_probs)
        val_table[name]["threshold"] = cutoff

        test_probs = pipeline.predict_proba(X_test)[:, 1]
        test_probs_by_model[name] = test_probs
        test_pred = (test_probs >= cutoff).astype(int)
        test_table[name] = compute_metrics(y_test.to_numpy(), test_pred, test_probs)
        test_table[name]["threshold"] = cutoff

    selected_name = max(
        val_table.keys(),
        key=lambda k: (val_table[k]["recall_sensitivity"] >= 0.90, val_table[k]["pr_auc"], -val_table[k]["brier"]),
    )
    selected_model = candidates[selected_name]
    selected_threshold = thresholds[selected_name]
    selected_test_pred = (test_probs_by_model[selected_name] >= selected_threshold).astype(int)

    plot_test_evaluation_panels(
        y_test.to_numpy(),
        test_probs_by_model,
        selected_name,
        selected_test_pred,
        FIGURES_DIR / "fig_4_3_test_roc_pr_calibration_cm.png",
    )
    attributions = compute_and_plot_feature_attributions(
        selected_model, X_test, y_test, FIGURES_DIR / "fig_4_4_feature_attribution.png"
    )
    subgroups = audit_subgroups(test_df, selected_test_pred)

    model_path = ARTIFACT_DIR / "risk_model.joblib"
    joblib.dump(selected_model, model_path)
    artifact_sha256 = hashlib.sha256(model_path.read_bytes()).hexdigest()
    dataset_sha256 = hashlib.sha256(RAW_CSV.read_bytes()).hexdigest()

    metadata = {
        "model_version": f"glucosense-no-labs-v1-{artifact_sha256[:12]}",
        "task": "current_diabetes_classification_no_labs",
        "usage": "research_and_educational_demo_only",
        "clinical_validation": False,
        "selected_candidate": selected_name,
        "decision_threshold": selected_threshold,
        "feature_columns": FEATURE_COLUMNS,
        "feature_attributions": attributions,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "model_artifact_sha256": artifact_sha256,
        "dataset_sha256": dataset_sha256,
        "split_stats": split_stats,
        "validation_metrics": val_table,
        "test_metrics": test_table,
        "subgroup_audit": subgroups,
    }
    meta_path = ARTIFACT_DIR / "risk_model.json"
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Selected model: {selected_name} (threshold={selected_threshold})")
    print(f"Validation metrics: {val_table[selected_name]}")
    print(f"Test metrics: {test_table[selected_name]}")


if __name__ == "__main__":
    main()
