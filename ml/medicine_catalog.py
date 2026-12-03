"""
Academic reference catalog of representative medications for the synthetic dataset.

IMPORTANT DISCLAIMER:
The threshold values in this file are simplified academic reference parameters
used strictly to generate synthetic demonstration data and explain model inputs.
They MUST NOT be used for clinical dosing, medical diagnosis, or treatment decisions.
"""

MEDICINE_CATALOG = {
    "Acetaminophen": {
        "category": "Analgesic",
        "typical_single_mg": 500.0,
        "synthetic_daily_ceiling_mg": 3000.0,
        "hepatic_sensitive": True,
        "renal_sensitive": False,
        "alcohol_interaction": True,
        "narrow_therapeutic_index": False,
    },
    "Ibuprofen": {
        "category": "NSAID",
        "typical_single_mg": 400.0,
        "synthetic_daily_ceiling_mg": 2400.0,
        "hepatic_sensitive": False,
        "renal_sensitive": True,
        "alcohol_interaction": True,
        "narrow_therapeutic_index": False,
    },
    "Aspirin": {
        "category": "NSAID",
        "typical_single_mg": 325.0,
        "synthetic_daily_ceiling_mg": 2600.0,
        "hepatic_sensitive": False,
        "renal_sensitive": True,
        "alcohol_interaction": True,
        "narrow_therapeutic_index": False,
    },
    "Morphine": {
        "category": "Opioid",
        "typical_single_mg": 15.0,
        "synthetic_daily_ceiling_mg": 90.0,
        "hepatic_sensitive": True,
        "renal_sensitive": True,
        "alcohol_interaction": True,
        "narrow_therapeutic_index": True,
    },
    "Codeine": {
        "category": "Opioid",
        "typical_single_mg": 30.0,
        "synthetic_daily_ceiling_mg": 240.0,
        "hepatic_sensitive": True,
        "renal_sensitive": True,
        "alcohol_interaction": True,
        "narrow_therapeutic_index": True,
    },
    "Diazepam": {
        "category": "Benzodiazepine",
        "typical_single_mg": 5.0,
        "synthetic_daily_ceiling_mg": 30.0,
        "hepatic_sensitive": True,
        "renal_sensitive": False,
        "alcohol_interaction": True,
        "narrow_therapeutic_index": True,
    },
    "Metformin": {
        "category": "Antidiabetic",
        "typical_single_mg": 500.0,
        "synthetic_daily_ceiling_mg": 2000.0,
        "hepatic_sensitive": True,
        "renal_sensitive": True,
        "alcohol_interaction": True,
        "narrow_therapeutic_index": False,
    },
    "Amoxicillin": {
        "category": "Antibiotic",
        "typical_single_mg": 500.0,
        "synthetic_daily_ceiling_mg": 1500.0,
        "hepatic_sensitive": False,
        "renal_sensitive": True,
        "alcohol_interaction": False,
        "narrow_therapeutic_index": False,
    },
    "Digoxin": {
        "category": "Cardiac Glycoside",
        "typical_single_mg": 0.125,
        "synthetic_daily_ceiling_mg": 0.25,
        "hepatic_sensitive": False,
        "renal_sensitive": True,
        "alcohol_interaction": False,
        "narrow_therapeutic_index": True,
    },
    "Warfarin": {
        "category": "Anticoagulant",
        "typical_single_mg": 5.0,
        "synthetic_daily_ceiling_mg": 10.0,
        "hepatic_sensitive": True,
        "renal_sensitive": False,
        "alcohol_interaction": True,
        "narrow_therapeutic_index": True,
    },
    "Lisinopril": {
        "category": "Antihypertensive",
        "typical_single_mg": 10.0,
        "synthetic_daily_ceiling_mg": 40.0,
        "hepatic_sensitive": False,
        "renal_sensitive": True,
        "alcohol_interaction": False,
        "narrow_therapeutic_index": False,
    },
    "Atorvastatin": {
        "category": "Statin",
        "typical_single_mg": 20.0,
        "synthetic_daily_ceiling_mg": 80.0,
        "hepatic_sensitive": True,
        "renal_sensitive": False,
        "alcohol_interaction": True,
        "narrow_therapeutic_index": False,
    },
}


def get_medicine_choices():
    """Return sorted (name, label) pairs for UI dropdowns and Django forms."""
    return [
        (name, f"{name} ({meta['category']})")
        for name, meta in sorted(MEDICINE_CATALOG.items())
    ]
