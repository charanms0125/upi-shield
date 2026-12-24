"""
UPI SHIELD - Machine Learning Model Training & Honest Evaluation
Trains and evaluates:
1. Multilingual Word + Char TF-IDF + Logistic Regression Scam Classifier (with 5-fold CV & holdout ROC-AUC)
2. Isolation Forest Transaction Anomaly Detector (evaluated against synthetic anomaly labels)
Saves artifacts to app/ml/artifacts/ and writes transparent metrics.json.
"""

import json
import os
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold, cross_val_score, train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

from app.ml.synthetic_data import generate_synthetic_messages, generate_synthetic_transactions

ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "artifacts")

MODEL_VERSION_NLP = "nlp-v2.0"
MODEL_VERSION_ANOMALY = "iso-v2.0"


def _build_tfidf_union() -> FeatureUnion:
    """Combine word n-grams and char_wb n-grams to capture English, Indic scripts, and Hinglish."""
    return FeatureUnion(
        [
            ("word", TfidfVectorizer(ngram_range=(1, 2), max_features=3500, sublinear_tf=True)),
            (
                "char",
                TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=3500, sublinear_tf=True),
            ),
        ]
    )


def train_message_classifier(seed: int = 42):
    print("[ML] Generating synthetic message dataset with hard negatives & ambiguous cases...")
    raw_data = generate_synthetic_messages(count=1500, seed=seed)
    df = pd.DataFrame(raw_data)

    X = df["message"]
    y = df["is_scam"]
    groups = df["template_id"]

    # Leakage-free holdout split grouped by base template_id so unseen templates are evaluated!
    gss = GroupShuffleSplit(n_splits=1, test_size=0.28, random_state=seed)
    train_idx, test_idx = next(gss.split(X, y, groups=groups))
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    groups_train = groups.iloc[train_idx]

    pipeline = Pipeline(
        [
            ("features", _build_tfidf_union()),
            ("clf", LogisticRegression(C=1.5, max_iter=1000, class_weight="balanced", random_state=seed)),
        ]
    )

    sgkf = StratifiedGroupKFold(n_splits=5)
    cv_scores = cross_val_score(pipeline, X_train, y_train, groups=groups_train, cv=sgkf, scoring="f1")

    # Evaluate on unseen template holdout split
    eval_vec = _build_tfidf_union()
    X_train_vec = eval_vec.fit_transform(X_train)
    X_test_vec = eval_vec.transform(X_test)
    eval_model = LogisticRegression(C=1.5, max_iter=1000, class_weight="balanced", random_state=seed)
    eval_model.fit(X_train_vec, y_train)

    y_pred = eval_model.predict(X_test_vec)
    y_proba = eval_model.predict_proba(X_test_vec)[:, 1]

    # Fit final production-demo artifact on the full synthetic corpus AFTER holdout evaluation
    vectorizer = _build_tfidf_union()
    X_full_vec = vectorizer.fit_transform(X)
    model = LogisticRegression(C=1.5, max_iter=1000, class_weight="balanced", random_state=seed)
    model.fit(X_full_vec, y)

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))
    auc = float(roc_auc_score(y_test, y_proba))
    cm = confusion_matrix(y_test, y_pred).tolist()

    # Check empirical distribution against illustrative score tiers (0-29, 30-69, 70-100)
    scores_pct = y_proba * 100.0
    tier_summary = {
        "low_0_29_count": int(np.sum(scores_pct < 30)),
        "low_0_29_scam_rate": round(float(np.mean(y_test.values[scores_pct < 30])) if np.any(scores_pct < 30) else 0.0, 4),
        "suspicious_30_69_count": int(np.sum((scores_pct >= 30) & (scores_pct < 70))),
        "suspicious_30_69_scam_rate": round(
            float(np.mean(y_test.values[(scores_pct >= 30) & (scores_pct < 70)]))
            if np.any((scores_pct >= 30) & (scores_pct < 70))
            else 0.0,
            4,
        ),
        "high_70_100_count": int(np.sum(scores_pct >= 70)),
        "high_70_100_scam_rate": round(float(np.mean(y_test.values[scores_pct >= 70])) if np.any(scores_pct >= 70) else 0.0, 4),
    }

    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    joblib.dump(vectorizer, os.path.join(ARTIFACTS_DIR, "tfidf_vectorizer.joblib"))
    joblib.dump(model, os.path.join(ARTIFACTS_DIR, "message_classifier.joblib"))

    print(
        f"[ML] Message Classifier ({MODEL_VERSION_NLP}): "
        f"Acc={acc:.3f} Prec={prec:.3f} Rec={rec:.3f} F1={f1:.3f} AUC={auc:.3f} "
        f"CV_F1={cv_scores.mean():.3f}+/-{cv_scores.std():.3f}"
    )

    return {
        "version": MODEL_VERSION_NLP,
        "model_name": "Multilingual NLP Scam Classifier",
        "model_type": "Word+Char TF-IDF FeatureUnion + Balanced Logistic Regression",
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "roc_auc": round(auc, 4),
        "cv_f1_mean": round(float(cv_scores.mean()), 4),
        "cv_f1_std": round(float(cv_scores.std()), 4),
        "confusion_matrix": {
            "tn": int(cm[0][0]),
            "fp": int(cm[0][1]),
            "fn": int(cm[1][0]),
            "tp": int(cm[1][1]),
        },
        "threshold_calibration": tier_summary,
        "training_sample_count": int(len(df)),
        "test_sample_count": int(len(y_test)),
        "trained_at": datetime.utcnow().isoformat() + "Z",
        "dataset_summary": "Synthetic corpus (en/hi/kn/te/ta/mr) with hard negatives, code-mixed lures, and overlapping boundary texts. Evaluated using leakage-free GroupShuffleSplit & 5-fold StratifiedGroupKFold on template_id.",
        "calibration_notes": "Illustrative risk bands: 0-29 Low Risk, 30-69 Suspicious, 70-100 High Risk. Must be re-calibrated against real labeled production data before commercial deployment.",
        "synthetic_disclaimer": (
            "All metrics reported here are evaluated on a synthetic holdout dataset generated in-repo "
            "and do NOT represent real-world production fraud-detection accuracy."
        ),
    }


def train_anomaly_detector(seed: int = 42):
    print("[ML] Generating synthetic transaction dataset with overlapping edge cases...")
    raw_txns = generate_synthetic_transactions(count=5000, seed=seed)
    df_txns = pd.DataFrame(raw_txns)

    features = ["amount", "hour", "is_new_recipient", "location_change", "device_change", "frequency_today"]
    X = df_txns[features].values
    y = df_txns["is_anomaly"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=seed, stratify=y
    )

    iso_forest = IsolationForest(
        n_estimators=150,
        contamination=0.10,
        random_state=seed,
        n_jobs=-1,
    )
    iso_forest.fit(X_train)

    # Evaluate unsupervised detector on held-out synthetic labels
    raw_scores = -iso_forest.decision_function(X_test)  # higher => more anomalous
    y_pred = (iso_forest.predict(X_test) == -1).astype(int)

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))
    auc = float(roc_auc_score(y_test, raw_scores))

    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    joblib.dump(iso_forest, os.path.join(ARTIFACTS_DIR, "anomaly_detector.joblib"))
    print(
        f"[ML] Anomaly Detector ({MODEL_VERSION_ANOMALY}): "
        f"Acc={acc:.3f} Prec={prec:.3f} Rec={rec:.3f} F1={f1:.3f} AUC={auc:.3f}"
    )

    return {
        "version": MODEL_VERSION_ANOMALY,
        "algorithm": "Isolation Forest (unsupervised, 150 trees, contamination=0.10)",
        "features": features,
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(f1, 4),
        "roc_auc": round(auc, 4),
        "training_sample_count": int(len(X_train)),
        "test_sample_count": int(len(X_test)),
    }


def train_all():
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    print("=== Training UPI SHIELD Machine Learning Models ===")
    msg_metrics = train_message_classifier()
    anom_metrics = train_anomaly_detector()
    msg_metrics["anomaly_model"] = anom_metrics

    metrics_path = os.path.join(ARTIFACTS_DIR, "metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(msg_metrics, f, indent=2)

    print(f"[ML] All models and honest synthetic metrics saved to: {ARTIFACTS_DIR}")
    return msg_metrics


if __name__ == "__main__":
    train_all()
