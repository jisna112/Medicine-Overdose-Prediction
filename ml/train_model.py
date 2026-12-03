"""
Training and Evaluation Pipeline for the Medicine Overdose Risk Prediction Model.

Preprocesses the synthetic dataset with Scikit-learn ColumnTransformer
(median/mode imputation, StandardScaler, OneHotEncoder), compares multiple
classifiers using stratified cross-validation and a held-out test split,
and persists the best pipeline plus evaluation metrics.
"""

from datetime import datetime, timezone
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.features import (
    BINARY_FEATURES,
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    RISK_CLASSES,
    prepare_feature_dataframe,
)
from ml.generate_dataset import DEFAULT_DATASET_PATH, generate_synthetic_dataset


ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "overdose_risk_model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "model_metrics.json"
MODEL_VERSION = "1.0.0-academic-synthetic"


def build_preprocessor() -> ColumnTransformer:
    """Create the Scikit-learn preprocessing pipeline."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    binary_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("bin", binary_transformer, BINARY_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )


def extract_top_feature_importances(pipeline: Pipeline, top_n: int = 12) -> list[dict]:
    """Extract sorted feature importances or coefficient magnitudes from the fitted pipeline."""
    preprocessor = pipeline.named_steps["preprocessor"]
    classifier = pipeline.named_steps["classifier"]

    feature_names = []
    for name, trans, cols in preprocessor.transformers_:
        if name == "cat":
            encoder = trans.named_steps["encoder"]
            feature_names.extend(encoder.get_feature_names_out(cols).tolist())
        else:
            feature_names.extend(cols)

    if hasattr(classifier, "feature_importances_"):
        raw_scores = classifier.feature_importances_
    elif hasattr(classifier, "coef_"):
        raw_scores = np.mean(np.abs(classifier.coef_), axis=0)
        raw_scores = raw_scores / np.sum(raw_scores)
    else:
        return []

    pairs = sorted(
        zip(feature_names, raw_scores),
        key=lambda item: float(item[1]),
        reverse=True,
    )[:top_n]

    return [
        {"feature": str(feat), "importance": round(float(score), 4)}
        for feat, score in pairs
    ]


def train_and_evaluate(
    dataset_path: Path = DEFAULT_DATASET_PATH,
    model_path: Path = MODEL_PATH,
    metrics_path: Path = METRICS_PATH,
) -> dict:
    """Train candidate models, evaluate on stratified test set, and save the winner."""
    if not dataset_path.exists():
        generate_synthetic_dataset(output_path=dataset_path)

    raw_df = pd.read_csv(dataset_path)
    X = prepare_feature_dataframe(raw_df)
    y = raw_df["risk_category"].astype(str)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    candidates = {
        "Logistic Regression": LogisticRegression(max_iter=1500, random_state=42),
        "Random Forest": RandomForestClassifier(
            n_estimators=220,
            max_depth=14,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=1,
        ),
        "Gradient Boosting": GradientBoostingClassifier(
            n_estimators=180,
            learning_rate=0.08,
            max_depth=4,
            random_state=42,
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    comparison_results = []
    best_name = None
    best_pipeline = None
    best_macro_f1 = -1.0
    best_report = None
    best_cm = None

    for name, clf in candidates.items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("classifier", clf),
            ]
        )

        cv_scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="f1_macro")
        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)

        acc = float(accuracy_score(y_test, y_pred))
        macro_f1 = float(f1_score(y_test, y_pred, average="macro"))
        weighted_f1 = float(f1_score(y_test, y_pred, average="weighted"))
        precision_macro = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
        recall_macro = float(recall_score(y_test, y_pred, average="macro", zero_division=0))

        comparison_results.append(
            {
                "model_name": name,
                "cv_macro_f1_mean": round(float(cv_scores.mean()), 4),
                "cv_macro_f1_std": round(float(cv_scores.std()), 4),
                "test_accuracy": round(acc, 4),
                "test_macro_f1": round(macro_f1, 4),
                "test_weighted_f1": round(weighted_f1, 4),
                "test_precision_macro": round(precision_macro, 4),
                "test_recall_macro": round(recall_macro, 4),
            }
        )

        if macro_f1 > best_macro_f1:
            best_macro_f1 = macro_f1
            best_name = name
            best_pipeline = pipeline
            best_report = classification_report(
                y_test, y_pred, labels=RISK_CLASSES, output_dict=True, zero_division=0
            )
            best_cm = confusion_matrix(y_test, y_pred, labels=RISK_CLASSES).tolist()

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_pipeline, model_path)

    class_counts = y.value_counts().to_dict()
    metrics_payload = {
        "model_version": MODEL_VERSION,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "selected_model": best_name,
        "dataset_summary": {
            "path": str(dataset_path.name),
            "total_records": int(len(raw_df)),
            "train_records": int(len(X_train)),
            "test_records": int(len(X_test)),
            "missing_values_imputed": int(raw_df.isna().sum().sum()),
            "class_distribution": {k: int(class_counts.get(k, 0)) for k in RISK_CLASSES},
        },
        "model_comparison": comparison_results,
        "best_model_metrics": {
            "labels": RISK_CLASSES,
            "confusion_matrix": best_cm,
            "classification_report": best_report,
            "top_feature_importances": extract_top_feature_importances(best_pipeline),
        },
        "disclaimer": (
            "Academic demonstration model trained exclusively on synthetic data. "
            "Synthetic data does not produce clinically reliable predictions."
        ),
    }

    with open(metrics_path, "w", encoding="utf-8") as fh:
        json.dump(metrics_payload, fh, indent=2)

    return metrics_payload


if __name__ == "__main__":
    results = train_and_evaluate()
    print(f"Selected Model: {results['selected_model']}")
    for row in results["model_comparison"]:
        print(
            f" - {row['model_name']}: "
            f"Accuracy={row['test_accuracy']:.4f}, "
            f"Macro-F1={row['test_macro_f1']:.4f}, "
            f"CV-F1={row['cv_macro_f1_mean']:.4f}"
        )
    print(f"Saved model to {MODEL_PATH}")
    print(f"Saved metrics to {METRICS_PATH}")
