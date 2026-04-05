"""
history_generator.py — Generate temporally consistent patient medical history.

Each history entry is a past encounter tied to one of the patient's
assigned ICD-10 conditions. Encounter dates are spaced realistically
using condition-type-appropriate visit gap distributions.

Key realism:
  - Chronic conditions produce regular, spread-out encounters
  - Acute conditions cluster within short windows
  - Seasonal weighting: more encounters in winter months
  - Conditions diagnosed earlier in history have more entries
"""

from __future__ import annotations

import random
import uuid
from datetime import date, timedelta
from typing import List, Dict

import numpy as np

from dataset_generators.config import CLAIM_END_YEAR, HISTORY_YEARS, OUTPUT_DIR, RANDOM_SEED, VISIT_GAP_BY_CONDITION
from schemas import DISEASES, DISEASE_TO_CPT, CPT_CODES, SEASONALITY_WEIGHTS

random.seed(RANDOM_SEED + 3)
np.random.seed(RANDOM_SEED + 3)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _condition_type(icd: str) -> str:
    """Map ICD-10 code to a condition type for visit gap selection."""
    category = DISEASES.get(icd, {}).get("category", "chronic")
    category_map = {
        "cardiovascular": "chronic",
        "metabolic":      "chronic",
        "respiratory":    "chronic",
        "musculoskeletal":"chronic",
        "renal":          "dialysis" if icd == "N18" else "chronic",
        "mental_health":  "mental_health",
        "oncology":       "chronic",
        "neurological":   "chronic",
    }
    return category_map.get(category, "chronic")


def _seasonal_jitter(base_date: date) -> date:
    """
    Apply a small seasonal offset: winter months get more encounters.
    Returns the same or an adjusted date within ±7 days.
    """
    weight = SEASONALITY_WEIGHTS.get(base_date.month, 1.0)
    if random.random() < (weight - 0.80):
        offset = random.randint(-4, 4)
        return base_date + timedelta(days=offset)
    return base_date


def _sample_cpt_for_disease(icd: str) -> str:
    """Sample a CPT code for a given ICD-10, weighted by clinical frequency."""
    options = DISEASE_TO_CPT.get(icd)
    if not options:
        return "99213"   # fallback: established patient visit
    codes, weights = zip(*options)
    return random.choices(codes, weights=weights, k=1)[0]


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def generate_patient_history(patients: List[Dict]) -> List[Dict]:
    """
    For each patient, generate a sequence of past encounters for each of
    their assigned ICD-10 conditions.

    Returns a flat list of history records, each representing one encounter.
    """
    history_end   = date(CLAIM_END_YEAR, 12, 31)
    history_start = date(CLAIM_END_YEAR - HISTORY_YEARS, 1, 1)

    records = []

    for patient in patients:
        icd_codes = patient.get("icd10_codes", [])
        if not icd_codes:
            continue

        for icd in icd_codes:
            ctype = _condition_type(icd)
            gap_range = VISIT_GAP_BY_CONDITION.get(ctype, (30, 120))

            # Conditions diagnosed longer ago → more history entries
            # Randomly backdate diagnosis within history window
            dx_offset_days = random.randint(0, HISTORY_YEARS * 365)
            dx_date = history_end - timedelta(days=dx_offset_days)
            dx_date = max(dx_date, history_start)

            # Walk forward from diagnosis date, creating encounters
            current_date = dx_date
            while current_date <= history_end:
                gap_days = random.randint(*gap_range)
                encounter_date = _seasonal_jitter(current_date)

                if encounter_date > history_end:
                    break

                cpt = _sample_cpt_for_disease(icd)
                cpt_info = CPT_CODES.get(cpt, {})
                cost_lo, cost_hi = cpt_info.get("base_cost", (80, 200))
                billed_amount = round(
                    np.random.lognormal(
                        mean=np.log((cost_lo + cost_hi) / 2),
                        sigma=0.15,
                    ), 2
                )
                billed_amount = max(cost_lo * 0.8, min(cost_hi * 1.3, billed_amount))

                record = {
                    "history_id":     str(uuid.uuid4()),
                    "patient_id":     patient["patient_id"],
                    "encounter_date": encounter_date.isoformat(),
                    "icd10_code":     icd,
                    "diagnosis_name": DISEASES.get(icd, {}).get("name", "Unknown"),
                    "cpt_code":       cpt,
                    "procedure_name": cpt_info.get("name", "Unknown"),
                    "billed_amount":  billed_amount,
                    "condition_type": ctype,
                }
                records.append(record)
                current_date += timedelta(days=gap_days)

    # Sort chronologically
    records.sort(key=lambda r: r["encounter_date"])
    print(f"[history_gen] Generated {len(records)} history records for {len(patients)} patients.")
    return records


if __name__ == "__main__":
    import json
    from dataset_generators.generators.patient_generator import generate_patients

    patients = generate_patients(200)   # small test run
    history  = generate_patient_history(patients)
    out = OUTPUT_DIR / "patient_history.json"
    with open(out, "w") as f:
        json.dump(history, f, indent=2)
    print(f"Saved to {out}")
