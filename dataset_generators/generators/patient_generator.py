"""
patient_generator.py — Generate realistic patient demographics.

Key realism features:
  - Age distribution skewed toward middle-aged/elderly (higher claim volume)
  - Gender-aware disease prevalence
  - Comorbidity chains: if patient has disease A, conditionally assign B, C...
  - Insurance type determined by age bracket
  - Geographic clustering (state-based)
"""

from __future__ import annotations

import random
import uuid
from typing import List, Dict

import numpy as np

from config import (
    fake, OUTPUT_DIR, NUM_PATIENTS, RANDOM_SEED,
    AGE_DISTRIBUTION, GENDER_DISTRIBUTION, INSURANCE_TYPE_BY_AGE,
)
from schemas import DISEASES, COMORBIDITY_MAP


random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sample_age() -> int:
    """Sample patient age according to the configured distribution."""
    ranges = list(AGE_DISTRIBUTION.keys())
    weights = list(AGE_DISTRIBUTION.values())
    lo, hi = random.choices(ranges, weights=weights, k=1)[0]
    return random.randint(lo, hi - 1)


def _sample_gender() -> str:
    return random.choices(
        list(GENDER_DISTRIBUTION.keys()),
        weights=list(GENDER_DISTRIBUTION.values()),
        k=1,
    )[0]


def _get_insurance_type(age: int) -> str:
    bracket = (18, 65) if age < 65 else (65, 90)
    options = INSURANCE_TYPE_BY_AGE[bracket]
    return random.choices(list(options.keys()), weights=list(options.values()), k=1)[0]


def _assign_diseases(age: int, gender: str) -> List[str]:
    """
    Assign a realistic set of diseases to a patient.

    Process:
      1. For each disease, compute adjusted prevalence based on age + gender skew.
      2. Draw independently to determine primary conditions.
      3. Walk the comorbidity graph: for each assigned disease, stochastically
         assign correlated secondary diseases (avoiding duplicates).

    Returns a list of ICD-10 codes.
    """
    assigned: set[str] = set()

    # ── Step 1: primary disease draw ────────────────────────────────────────
    for icd, info in DISEASES.items():
        # find the correct age band
        base_prev = 0.0
        for (lo, hi), prev in info["prevalence_by_age"].items():
            if lo <= age < hi:
                base_prev = prev
                break

        if base_prev == 0.0:
            continue

        # apply gender skew if present
        skew = info.get("gender_skew", {}).get(gender, 1.0)
        adjusted = min(base_prev * skew, 0.95)

        if random.random() < adjusted:
            assigned.add(icd)

    # ── Step 2: comorbidity expansion ────────────────────────────────────────
    # Iterate until stable (comorbidity-induced diseases can also trigger their own)
    changed = True
    while changed:
        changed = False
        for icd in list(assigned):
            for related_icd, prob in COMORBIDITY_MAP.get(icd, {}).items():
                if related_icd not in assigned and random.random() < prob:
                    # Ensure the related disease is age-appropriate
                    rdinfo = DISEASES.get(related_icd, {})
                    age_ok = any(lo <= age < hi for (lo, hi) in rdinfo.get("prevalence_by_age", {}).keys())
                    if age_ok:
                        assigned.add(related_icd)
                        changed = True

    return list(assigned)


# ---------------------------------------------------------------------------
# US States weighted by population (simplified)
# ---------------------------------------------------------------------------

US_STATES = [
    ("CA", 0.12), ("TX", 0.09), ("FL", 0.07), ("NY", 0.06), ("PA", 0.04),
    ("IL", 0.04), ("OH", 0.04), ("GA", 0.03), ("NC", 0.03), ("MI", 0.03),
    ("NJ", 0.03), ("VA", 0.03), ("WA", 0.02), ("AZ", 0.02), ("MA", 0.02),
    ("TN", 0.02), ("IN", 0.02), ("MO", 0.02), ("MD", 0.02), ("WI", 0.02),
    ("CO", 0.02), ("MN", 0.02), ("SC", 0.02), ("AL", 0.015),("LA", 0.015),
    ("KY", 0.015),("OR", 0.015),("OK", 0.015),("CT", 0.01), ("UT", 0.01),
    ("IA", 0.01), ("NV", 0.01), ("AR", 0.01), ("MS", 0.01), ("KS", 0.01),
    ("NM", 0.008),("NE", 0.008),("WV", 0.008),("ID", 0.006),("HI", 0.004),
    ("NH", 0.004),("ME", 0.004),("MT", 0.003),("RI", 0.003),("DE", 0.003),
    ("SD", 0.003),("ND", 0.002),("AK", 0.002),("VT", 0.002),("WY", 0.002),
]
_state_names, _state_weights = zip(*US_STATES)


def _sample_state() -> str:
    return random.choices(_state_names, weights=_state_weights, k=1)[0]


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def generate_patients(n: int = NUM_PATIENTS) -> List[Dict]:
    """
    Generate `n` realistic patient records.

    Each record includes:
      - patient_id, name, dob, age, gender
      - address, state, zip
      - insurance_type, insurance_id
      - icd10_codes: list of assigned disease codes
      - risk_score: float 0–1 derived from condition count + age
    """
    patients = []

    for _ in range(n):
        age    = _sample_age()
        gender = _sample_gender()
        state  = _sample_state()

        dob = fake.date_of_birth(minimum_age=age, maximum_age=age)
        diseases = _assign_diseases(age, gender)

        # Heuristic risk score: more conditions + older age → higher risk
        risk_score = round(
            min(1.0, (len(diseases) * 0.10) + (max(0, age - 40) * 0.008)),
            3,
        )

        # Generate gender-appropriate name
        first_name = fake.first_name_male() if gender == "M" else fake.first_name_female()

        patient = {
            "patient_id":    str(uuid.uuid4()),
            "first_name":    first_name,
            "last_name":     fake.last_name(),
            "dob":           dob.isoformat(),
            "age":           age,
            "gender":        gender,
            "address":       fake.street_address(),
            "city":          fake.city(),
            "state":         state,
            "zip":           fake.zipcode(),
            "phone":         fake.phone_number(),
            "email":         fake.email(),
            "insurance_type": _get_insurance_type(age),
            "insurance_id":  fake.bothify("INS-########"),
            "icd10_codes":   diseases,
            "num_conditions": len(diseases),
            "risk_score":    risk_score,
        }
        patients.append(patient)

    print(f"[patient_gen] Generated {len(patients)} patients.")
    _print_stats(patients)
    return patients


def _print_stats(patients: List[Dict]) -> None:
    ages      = [p["age"] for p in patients]
    avg_conds = sum(p["num_conditions"] for p in patients) / len(patients)
    insur     = {}
    for p in patients:
        insur[p["insurance_type"]] = insur.get(p["insurance_type"], 0) + 1

    print(f"  Age      → mean={sum(ages)/len(ages):.1f}, min={min(ages)}, max={max(ages)}")
    print(f"  Avg conditions per patient: {avg_conds:.2f}")
    print(f"  Insurance: { {k: round(v/len(patients)*100,1) for k,v in insur.items()} }")


if __name__ == "__main__":
    import json

    patients = generate_patients()
    out_path = OUTPUT_DIR / "patients.json"
    with open(out_path, "w") as f:
        json.dump(patients, f, indent=2, default=str)
    print(f"Saved to {out_path}")
