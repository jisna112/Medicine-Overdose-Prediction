"""
Synthetic Academic Dataset Generator for Medicine Overdose Risk Prediction.

Generates a clearly documented synthetic dataset of patient-medication records
for academic machine learning training and evaluation.

IMPORTANT:
This dataset is 100% synthetically generated from simplified academic heuristics.
It DOES NOT represent real patient outcomes or clinical pharmacology and MUST NOT
be used to make medical diagnoses or medication/dosage decisions.
"""

from pathlib import Path
import numpy as np
import pandas as pd

from ml.medicine_catalog import MEDICINE_CATALOG


DEFAULT_DATASET_PATH = Path(__file__).resolve().parent / "data" / "synthetic_overdose_dataset.csv"


def generate_synthetic_dataset(
    n_samples: int = 3000,
    seed: int = 42,
    output_path: Path = DEFAULT_DATASET_PATH,
) -> pd.DataFrame:
    """Create and persist a reproducible synthetic overdose risk dataset."""
    rng = np.random.default_rng(seed)
    medicines = list(MEDICINE_CATALOG.keys())

    rows = []
    for _ in range(n_samples):
        medicine_name = rng.choice(medicines)
        meta = MEDICINE_CATALOG[medicine_name]

        # Sample patient demographics and clinical history flags
        age = int(np.clip(rng.normal(46, 20), 6, 90))
        if age < 14:
            weight_kg = float(np.round(np.clip(rng.normal(34, 8), 20, 60), 1))
        else:
            weight_kg = float(np.round(np.clip(rng.normal(72, 16), 40, 140), 1))

        liver_impairment = int(rng.random() < (0.12 if age < 45 else 0.24))
        kidney_impairment = int(rng.random() < (0.10 if age < 50 else 0.26))
        alcohol_use = int(rng.random() < (0.04 if age < 18 else 0.28))
        concurrent_meds = int(rng.poisson(1.6 if age < 55 else 3.1))
        concurrent_meds = int(np.clip(concurrent_meds, 0, 9))

        # Sample dosing across low, standard, elevated, and excessive regimes
        regime_roll = rng.random()
        if regime_roll < 0.42:
            dose_multiplier = rng.uniform(0.45, 1.05)
            freq = int(rng.choice([1, 2, 3], p=[0.35, 0.45, 0.20]))
        elif regime_roll < 0.76:
            dose_multiplier = rng.uniform(0.95, 1.65)
            freq = int(rng.choice([2, 3, 4], p=[0.30, 0.45, 0.25]))
        else:
            dose_multiplier = rng.uniform(1.50, 3.10)
            freq = int(rng.choice([3, 4, 5, 6], p=[0.25, 0.35, 0.25, 0.15]))

        dosage_mg = float(np.round(meta["typical_single_mg"] * dose_multiplier, 3))
        duration_days = int(rng.choice([3, 5, 7, 10, 14, 21, 30], p=[0.14, 0.18, 0.22, 0.15, 0.14, 0.09, 0.08]))

        total_daily_dose_mg = dosage_mg * freq
        dose_ratio = total_daily_dose_mg / meta["synthetic_daily_ceiling_mg"]
        weight_factor = (70.0 / max(weight_kg, 20.0)) ** 0.45

        # Composite academic risk index (synthetic target rule + controlled noise)
        risk_score = dose_ratio * weight_factor

        if meta["narrow_therapeutic_index"]:
            risk_score *= 1.18

        if liver_impairment and meta["hepatic_sensitive"]:
            risk_score += 0.34
        elif liver_impairment:
            risk_score += 0.10

        if kidney_impairment and meta["renal_sensitive"]:
            risk_score += 0.34
        elif kidney_impairment:
            risk_score += 0.10

        if alcohol_use and meta["alcohol_interaction"]:
            risk_score += 0.28

        if age >= 65 or age < 14:
            risk_score += 0.18

        if concurrent_meds >= 4:
            risk_score += 0.22
        elif concurrent_meds >= 2:
            risk_score += 0.09

        if duration_days >= 21:
            risk_score += 0.14

        # Add stochastic noise so ML model learns probabilistic decision boundaries
        noisy_score = risk_score + float(rng.normal(0.0, 0.09))

        if noisy_score < 0.92:
            risk_category = "Low"
        elif noisy_score < 1.52:
            risk_category = "Moderate"
        else:
            risk_category = "High"

        rows.append(
            {
                "age": age,
                "weight_kg": weight_kg,
                "medicine_name": medicine_name,
                "medicine_category": meta["category"],
                "dosage_mg": dosage_mg,
                "frequency_per_day": freq,
                "duration_days": float(duration_days),
                "concurrent_medications_count": float(concurrent_meds),
                "liver_impairment": liver_impairment,
                "kidney_impairment": kidney_impairment,
                "alcohol_use": alcohol_use,
                "risk_category": risk_category,
            }
        )

    df = pd.DataFrame(rows)

    # Inject minimal realistic missingness (~1.5%) in non-target fields to exercise imputation
    missing_idx_dur = rng.choice(df.index, size=int(0.015 * n_samples), replace=False)
    missing_idx_meds = rng.choice(df.index, size=int(0.015 * n_samples), replace=False)
    df.loc[missing_idx_dur, "duration_days"] = np.nan
    df.loc[missing_idx_meds, "concurrent_medications_count"] = np.nan

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return df


if __name__ == "__main__":
    generated = generate_synthetic_dataset()
    print(f"Generated {len(generated)} synthetic records at {DEFAULT_DATASET_PATH}")
    print("Class distribution:")
    print(generated["risk_category"].value_counts())
