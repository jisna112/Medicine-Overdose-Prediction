"""Shared feature engineering utilities for training and inference."""

import numpy as np
import pandas as pd

from ml.medicine_catalog import MEDICINE_CATALOG

NUMERIC_FEATURES = [
    "age",
    "weight_kg",
    "dosage_mg",
    "frequency_per_day",
    "duration_days",
    "concurrent_medications_count",
    "total_daily_dose_mg",
    "dose_per_kg",
    "clinical_risk_flag_count",
]

BINARY_FEATURES = [
    "liver_impairment",
    "kidney_impairment",
    "alcohol_use",
]

CATEGORICAL_FEATURES = [
    "medicine_name",
    "medicine_category",
]

MODEL_FEATURE_COLUMNS = NUMERIC_FEATURES + BINARY_FEATURES + CATEGORICAL_FEATURES
RISK_CLASSES = ["Low", "Moderate", "High"]


def prepare_feature_dataframe(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Validate and compute engineered features consistently for train & predict."""
    df = raw_df.copy()

    if "medicine_category" not in df.columns:
        df["medicine_category"] = df["medicine_name"].map(
            lambda m: MEDICINE_CATALOG.get(m, {}).get("category", "Other")
        )
    else:
        df["medicine_category"] = df.apply(
            lambda r: r["medicine_category"]
            if pd.notna(r["medicine_category"]) and str(r["medicine_category"]).strip()
            else MEDICINE_CATALOG.get(r["medicine_name"], {}).get("category", "Other"),
            axis=1,
        )

    df["dosage_mg"] = pd.to_numeric(df["dosage_mg"], errors="coerce")
    df["frequency_per_day"] = pd.to_numeric(df["frequency_per_day"], errors="coerce")
    df["weight_kg"] = pd.to_numeric(df["weight_kg"], errors="coerce")
    df["age"] = pd.to_numeric(df["age"], errors="coerce")
    df["duration_days"] = pd.to_numeric(df["duration_days"], errors="coerce")
    df["concurrent_medications_count"] = pd.to_numeric(
        df["concurrent_medications_count"], errors="coerce"
    )
    df["liver_impairment"] = pd.to_numeric(df["liver_impairment"], errors="coerce").fillna(0).astype(int)
    df["kidney_impairment"] = pd.to_numeric(df["kidney_impairment"], errors="coerce").fillna(0).astype(int)
    df["alcohol_use"] = pd.to_numeric(df["alcohol_use"], errors="coerce").fillna(0).astype(int)

    df["total_daily_dose_mg"] = df["dosage_mg"] * df["frequency_per_day"]
    safe_weight = np.clip(df["weight_kg"].fillna(70.0), 1.0, None)
    df["dose_per_kg"] = df["total_daily_dose_mg"] / safe_weight
    df["clinical_risk_flag_count"] = (
        df["liver_impairment"] + df["kidney_impairment"] + df["alcohol_use"]
    )

    return df[MODEL_FEATURE_COLUMNS]
