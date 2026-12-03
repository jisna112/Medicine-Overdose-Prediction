# Synthetic Overdose Risk Dataset Card

## Overview
- **File**: `ml/data/synthetic_overdose_dataset.csv`
- **Records**: 3,000 synthetically generated patient-medication scenarios
- **License**: CC0 1.0 Universal (Public Domain Academic Demonstration Data)
- **Generator**: `ml/generate_dataset.py` (fixed seed `42` for reproducibility)

## Features
| Column | Type | Description |
|---|---|---|
| `age` | Integer | Patient age in years (6–90) |
| `weight_kg` | Float | Patient body weight in kilograms (20–140) |
| `medicine_name` | Categorical | Representative medicine name from `MEDICINE_CATALOG` |
| `medicine_category` | Categorical | Pharmacological class (Analgesic, NSAID, Opioid, etc.) |
| `dosage_mg` | Float | Single dose amount in milligrams |
| `frequency_per_day` | Integer | Number of doses per day (1–6) |
| `duration_days` | Float | Course duration in days (includes ~1.5% missing values for imputation testing) |
| `concurrent_medications_count` | Float | Count of other concurrent medications (includes ~1.5% missing values) |
| `liver_impairment` | Binary (0/1) | Simulated hepatic impairment flag |
| `kidney_impairment` | Binary (0/1) | Simulated renal impairment flag |
| `alcohol_use` | Binary (0/1) | Simulated regular alcohol consumption flag |
| `risk_category` | Target | Synthetic risk label: `Low`, `Moderate`, or `High` |

## Limitations & Safety Warning
This dataset is **entirely synthetic** and created strictly to demonstrate data preprocessing,
classification modeling, and healthcare web integration in an academic environment.
**Synthetic data does NOT produce clinically reliable predictions.** Do not use this dataset
or any model trained on it for medical diagnosis, treatment, or dosage adjustments.
