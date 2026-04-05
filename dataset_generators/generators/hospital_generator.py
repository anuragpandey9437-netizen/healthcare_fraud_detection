"""
hospital_generator.py — Generate hospitals with realistic fraud profiles.

Each hospital gets:
  - A fraud_profile (clean / moderate / high_risk) affecting claim generation
  - A hospital_type that constrains which specialties operate there
  - Realistic procedure volume ranges
  - Geographic state assignment
"""

from __future__ import annotations

import random
import uuid
from typing import List, Dict

from config import fake, OUTPUT_DIR, NUM_HOSPITALS, RANDOM_SEED
from schemas import HOSPITAL_FRAUD_PROFILES, SPECIALTIES

random.seed(RANDOM_SEED + 1)

# ── Hospital type → allowed specialty groups ──────────────────────────────────
HOSPITAL_TYPE_SPECIALTIES = {
    "general":    list(SPECIALTIES.keys()),
    "specialty":  ["Cardiology", "Orthopedics", "Oncology", "Neurology", "Gastroenterology"],
    "rural":      ["Family Medicine", "Internal Medicine", "General Surgery", "Radiology"],
    "teaching":   list(SPECIALTIES.keys()),
    "outpatient": ["Family Medicine", "Internal Medicine", "Physical Therapy", "Psychiatry", "Endocrinology"],
}

HOSPITAL_TYPE_WEIGHTS = {
    "general":   0.45,
    "specialty": 0.20,
    "rural":     0.20,
    "teaching":  0.10,
    "outpatient":0.05,
}

HOSPITAL_NAME_TEMPLATES = [
    "{city} General Hospital",
    "{city} Medical Center",
    "St. {saint} {city} Hospital",
    "{city} Regional Health",
    "{region} Medical Group",
    "{city} Community Hospital",
    "University of {city} Health System",
    "{city} Specialty Care Center",
    "{city} Outpatient Clinic",
]

SAINTS = ["Mary", "Joseph", "Luke", "Francis", "Vincent", "Anthony", "Catherine", "Michael"]
REGIONS = ["North", "South", "East", "West", "Central", "Metro", "Valley", "Riverside"]


def _hospital_name(hospital_type: str) -> str:
    city   = fake.city()
    saint  = random.choice(SAINTS)
    region = random.choice(REGIONS)
    tpl    = random.choice(HOSPITAL_NAME_TEMPLATES)
    return tpl.format(city=city, saint=saint, region=region)


def generate_hospitals(n: int = NUM_HOSPITALS) -> List[Dict]:
    """Generate hospital records with fraud profile assignments."""
    profile_names  = list(HOSPITAL_FRAUD_PROFILES.keys())
    profile_weights = [HOSPITAL_FRAUD_PROFILES[p]["weight"] for p in profile_names]

    hosp_types   = list(HOSPITAL_TYPE_WEIGHTS.keys())
    hosp_weights = list(HOSPITAL_TYPE_WEIGHTS.values())

    hospitals = []
    for _ in range(n):
        h_type   = random.choices(hosp_types, weights=hosp_weights, k=1)[0]
        profile  = random.choices(profile_names, weights=profile_weights, k=1)[0]
        pdata    = HOSPITAL_FRAUD_PROFILES[profile]

        bed_range = {
            "general":   (100, 500), "specialty": (30, 200),
            "rural":     (20, 120),  "teaching":  (300, 900),
            "outpatient":(0, 30),
        }[h_type]

        vol_lo, vol_hi = pdata["avg_procedure_vol"]

        hospital = {
            "hospital_id":          str(uuid.uuid4()),
            "name":                 _hospital_name(h_type),
            "hospital_type":        h_type,
            "address":              fake.street_address(),
            "city":                 fake.city(),
            "state":                fake.state_abbr(),
            "zip":                  fake.zipcode(),
            "phone":                fake.phone_number(),
            "num_beds":             random.randint(*bed_range),
            "npi":                  fake.numerify("##########"),
            "tax_id":               fake.bothify("##-#######"),
            "fraud_profile":        profile,
            "fraud_rate":           pdata["fraud_rate"],
            "upcode_rate":          pdata["upcode_rate"],
            "unbundle_rate":        pdata["unbundle_rate"],
            "phantom_rate":         pdata["phantom_rate"],
            "duplicate_rate":       pdata["duplicate_rate"],
            "avg_monthly_procedures": random.randint(vol_lo, vol_hi),
            "allowed_specialties":  HOSPITAL_TYPE_SPECIALTIES[h_type],
        }
        hospitals.append(hospital)

    # Distribution summary
    profile_counts = {}
    for h in hospitals:
        profile_counts[h["fraud_profile"]] = profile_counts.get(h["fraud_profile"], 0) + 1
    print(f"[hospital_gen] Generated {n} hospitals → profiles: {profile_counts}")
    return hospitals


if __name__ == "__main__":
    import json
    hospitals = generate_hospitals()
    out = OUTPUT_DIR / "hospitals.json"
    with open(out, "w") as f:
        json.dump(hospitals, f, indent=2)
    print(f"Saved to {out}")
