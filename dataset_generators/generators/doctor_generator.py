"""
doctor_generator.py — Generate doctors with realistic specialty and billing profiles.

Each doctor gets:
  - A medical specialty (with CPT category constraints)
  - A billing archetype (conservative / average / aggressive / extreme)
  - A fraud_propensity score that is used by claim_generator
  - Realistic NPI number and credential
"""

from __future__ import annotations

import random
import uuid
from typing import List, Dict

from config import fake, OUTPUT_DIR, NUM_DOCTORS, RANDOM_SEED
from schemas import SPECIALTIES, DOCTOR_BILLING_ARCHETYPES

random.seed(RANDOM_SEED + 2)

CREDENTIALS = {
    "Cardiology":        "MD",
    "Internal Medicine": "MD",
    "Family Medicine":   "MD",
    "Orthopedics":       "MD",
    "Nephrology":        "MD",
    "Pulmonology":       "MD",
    "Oncology":          "MD",
    "Neurology":         "MD",
    "Psychiatry":        "MD",
    "Gastroenterology":  "MD",
    "Physical Therapy":  "DPT",
    "Radiology":         "MD",
    "General Surgery":   "MD",
    "Endocrinology":     "MD",
}

MEDICAL_SCHOOLS = [
    "Harvard Medical School", "Johns Hopkins SOM", "Mayo Clinic Alix SOM",
    "Stanford University SOM", "UCSF SOM", "Columbia Vagelos P&S",
    "University of Michigan Medical School", "NYU Grossman SOM",
    "Emory University SOM", "Vanderbilt University SOM",
    "University of Pittsburgh SOM", "Ohio State University CCOM",
    "Georgetown University SOM", "Tulane University SOM",
    "University of Arizona COM", "Texas A&M COM", "Boston University CAMED",
]


def generate_doctors(
    n: int = NUM_DOCTORS,
    hospitals: List[Dict] | None = None,
) -> List[Dict]:
    """
    Generate doctor records.

    If `hospitals` is provided, each doctor is assigned to a hospital that
    allows their specialty; otherwise hospital_id is set to None.
    """
    specialty_names   = list(SPECIALTIES.keys())
    specialty_weights = [SPECIALTIES[s]["weight"] for s in specialty_names]

    archetype_names   = list(DOCTOR_BILLING_ARCHETYPES.keys())
    archetype_weights = [DOCTOR_BILLING_ARCHETYPES[a]["weight"] for a in archetype_names]

    # Build a lookup: specialty → list of hospitals that allow it
    hosp_by_specialty: Dict[str, List[str]] = {}
    if hospitals:
        for hosp in hospitals:
            for spec in hosp["allowed_specialties"]:
                hosp_by_specialty.setdefault(spec, []).append(hosp["hospital_id"])

    doctors = []
    for _ in range(n):
        specialty  = random.choices(specialty_names, weights=specialty_weights, k=1)[0]
        archetype  = random.choices(archetype_names, weights=archetype_weights, k=1)[0]
        adata      = DOCTOR_BILLING_ARCHETYPES[archetype]
        sdata      = SPECIALTIES[specialty]
        credential = CREDENTIALS.get(specialty, "MD")

        # Assign to a compatible hospital
        hospital_id = None
        if hosp_by_specialty.get(specialty):
            hospital_id = random.choice(hosp_by_specialty[specialty])

        # Monthly claim volume: ± 20% around specialty average
        avg_monthly = sdata["avg_claims_per_month"]
        monthly_vol = max(10, int(random.gauss(avg_monthly, avg_monthly * 0.20)))

        # Jitter fraud_propensity slightly per doctor (adds individuality)
        base_fraud = adata["fraud_propensity"]
        fraud_prop = round(min(1.0, max(0.0, random.gauss(base_fraud, base_fraud * 0.15))), 4)

        gender  = random.choice(["M", "F"])
        f_name  = fake.first_name_male() if gender == "M" else fake.first_name_female()

        doctor = {
            "doctor_id":            str(uuid.uuid4()),
            "first_name":           f_name,
            "last_name":            fake.last_name(),
            "credential":           credential,
            "specialty":            specialty,
            "valid_cpt_categories": sdata["valid_categories"],
            "hospital_id":          hospital_id,
            "npi":                  fake.numerify("##########"),
            "license_number":       fake.bothify("MD-?#####"),
            "medical_school":       random.choice(MEDICAL_SCHOOLS),
            "years_experience":     random.randint(2, 35),
            "billing_archetype":    archetype,
            "fraud_propensity":     fraud_prop,
            "upcode_tendency":      round(adata["upcode_tendency"] * random.uniform(0.8, 1.2), 4),
            "avg_bill_multiplier":  round(adata["avg_bill_multiplier"] * random.uniform(0.95, 1.05), 3),
            "monthly_claim_volume": monthly_vol,
        }
        doctors.append(doctor)

    archetype_counts = {}
    for d in doctors:
        archetype_counts[d["billing_archetype"]] = archetype_counts.get(d["billing_archetype"], 0) + 1
    print(f"[doctor_gen] Generated {n} doctors → archetypes: {archetype_counts}")
    return doctors


if __name__ == "__main__":
    import json
    doctors = generate_doctors()
    out = OUTPUT_DIR / "doctors.json"
    with open(out, "w") as f:
        json.dump(doctors, f, indent=2)
    print(f"Saved to {out}")
