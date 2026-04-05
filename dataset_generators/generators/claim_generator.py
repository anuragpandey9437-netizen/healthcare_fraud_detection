"""
claim_generator.py — Generate insurance claims with realistic fraud injection.

Fraud patterns implemented:
  ┌──────────────┬─────────────────────────────────────────────────────────┐
  │ Type         │ Mechanism                                               │
  ├──────────────┼─────────────────────────────────────────────────────────┤
  │ upcoding     │ Replace E&M or procedure code with higher-complexity    │
  │              │ equivalent (e.g. 99212 → 99214)                         │
  ├──────────────┼─────────────────────────────────────────────────────────┤
  │ unbundling   │ Split a bundled procedure into separately billed        │
  │              │ components (e.g. echo + ECG billed individually)        │
  ├──────────────┼─────────────────────────────────────────────────────────┤
  │ phantom      │ Bill for a service not matching the doctor's specialty, │
  │              │ or on a date with no associated patient encounter        │
  ├──────────────┼─────────────────────────────────────────────────────────┤
  │ duplicate    │ Resubmit an identical claim with a small date shift     │
  │              │ (±1–3 days) and a new claim_id                          │
  ├──────────────┼─────────────────────────────────────────────────────────┤
  │ unnecessary  │ Bill a high-complexity / expensive procedure not        │
  │              │ indicated for the patient's diagnosis                   │
  └──────────────┴─────────────────────────────────────────────────────────┘

Each claim record carries:
  - fraud_label:     0 (legitimate) | 1 (fraudulent)
  - fraud_type:      null | "upcoding" | "unbundling" | "phantom" |
                     "duplicate" | "unnecessary"
  - fraud_indicators: dict of specific red-flag fields for agent consumption
"""

from __future__ import annotations

import random
import uuid
from datetime import date, timedelta
from typing import List, Dict, Optional, Tuple

import numpy as np

from dataset_generator.config import NUM_CLAIMS
from dataset_generators.config import CLAIM_END_YEAR, CLAIM_START_YEAR, COST_NOISE_SIGMA, DUPLICATE_DATE_JITTER_DAYS, FRAUD_TYPE_WEIGHTS, OUTPUT_DIR, OVERALL_FRAUD_RATE, RANDOM_SEED
from schemas import (
    CPT_CODES, DISEASE_TO_CPT, DISEASES,
    BUNDLED_PAIRS, SEASONALITY_WEIGHTS, UPCODE_MAP, SPECIALTIES,
)

random.seed(RANDOM_SEED + 4)
np.random.seed(RANDOM_SEED + 4)


# ---------------------------------------------------------------------------
# Cost sampling
# ---------------------------------------------------------------------------

def _sample_cost(cpt: str, bill_multiplier: float = 1.0) -> float:
    """
    Sample a billed amount for a CPT code using a lognormal distribution
    anchored to the code's base_cost range.
    """
    info = CPT_CODES.get(cpt, {})
    lo, hi = info.get("base_cost", (80, 200))
    mid    = (lo + hi) / 2
    drawn  = np.random.lognormal(mean=np.log(mid), sigma=COST_NOISE_SIGMA)
    # Clamp to a reasonable band (×0.7 – ×1.5 of range)
    clamped = max(lo * 0.70, min(hi * 1.50, drawn))
    return round(clamped * bill_multiplier, 2)


# ---------------------------------------------------------------------------
# Date sampling
# ---------------------------------------------------------------------------

def _sample_claim_date() -> date:
    """
    Sample a claim date with seasonal weighting.
    Higher-weight months are sampled more frequently.
    """
    year  = random.randint(CLAIM_START_YEAR, CLAIM_END_YEAR)
    month = random.choices(
        list(SEASONALITY_WEIGHTS.keys()),
        weights=list(SEASONALITY_WEIGHTS.values()),
        k=1,
    )[0]
    max_day = [31,28,31,30,31,30,31,31,30,31,30,31][month - 1]
    day = random.randint(1, max_day)
    return date(year, month, day)


# ---------------------------------------------------------------------------
# Fraud type selection
# ---------------------------------------------------------------------------

def _select_fraud_type() -> str:
    types   = list(FRAUD_TYPE_WEIGHTS.keys())
    weights = list(FRAUD_TYPE_WEIGHTS.values())
    return random.choices(types, weights=weights, k=1)[0]


# ---------------------------------------------------------------------------
# Legitimate claim builder
# ---------------------------------------------------------------------------

def _build_legitimate_claim(
    patient: Dict,
    doctor:  Dict,
    hospital: Dict,
    claim_date: date,
) -> Optional[Dict]:
    """
    Build a single legitimate claim.
    Returns None if the patient has no suitable ICD-10 codes.
    """
    icd_codes = patient.get("icd10_codes", [])
    if not icd_codes:
        return None

    # Pick a disease the patient has
    icd = random.choice(icd_codes)
    options = DISEASE_TO_CPT.get(icd)
    if not options:
        return None

    codes, weights = zip(*options)
    cpt = random.choices(codes, weights=weights, k=1)[0]

    # Validate CPT category is within doctor's specialty
    cpt_cat = CPT_CODES.get(cpt, {}).get("category", "office_visit")
    valid_cats = doctor.get("valid_cpt_categories", [])
    if cpt_cat not in valid_cats:
        # Fall back to an office visit, which any clinical specialty can bill
        cpt = random.choice(["99212", "99213", "99214"])

    billed = _sample_cost(cpt, doctor.get("avg_bill_multiplier", 1.0))

    return {
        "claim_id":         str(uuid.uuid4()),
        "patient_id":       patient["patient_id"],
        "doctor_id":        doctor["doctor_id"],
        "hospital_id":      hospital["hospital_id"],
        "claim_date":       claim_date.isoformat(),
        "icd10_code":       icd,
        "diagnosis_name":   DISEASES.get(icd, {}).get("name", "Unknown"),
        "cpt_code":         cpt,
        "procedure_name":   CPT_CODES.get(cpt, {}).get("name", "Unknown"),
        "billed_amount":    billed,
        "fraud_label":      0,
        "fraud_type":       None,
        "fraud_indicators": {},
    }


# ---------------------------------------------------------------------------
# Fraud injectors
# ---------------------------------------------------------------------------

def _inject_upcoding(claim: Dict, doctor: Dict) -> Dict:
    """
    Replace the CPT code with a higher-complexity equivalent.
    Inflates the billed amount proportionally.
    """
    original_cpt  = claim["cpt_code"]
    upcoded_cpt   = UPCODE_MAP.get(original_cpt)

    if not upcoded_cpt:
        # No standard upcode path — inflate amount instead (soft upcoding)
        inflation = random.uniform(1.20, 1.60)
        claim["billed_amount"]  = round(claim["billed_amount"] * inflation, 2)
        claim["fraud_indicators"]["amount_inflation"] = round(inflation, 3)
    else:
        original_cost = claim["billed_amount"]
        upcoded_cost  = _sample_cost(upcoded_cpt, doctor.get("avg_bill_multiplier", 1.0))

        claim["cpt_code"]        = upcoded_cpt
        claim["procedure_name"]  = CPT_CODES.get(upcoded_cpt, {}).get("name", "Unknown")
        claim["billed_amount"]   = upcoded_cost

        orig_complexity  = CPT_CODES.get(original_cpt, {}).get("complexity", 1)
        fraud_complexity = CPT_CODES.get(upcoded_cpt, {}).get("complexity", 1)

        claim["fraud_indicators"] = {
            "original_cpt":       original_cpt,
            "upcoded_cpt":        upcoded_cpt,
            "complexity_jump":    fraud_complexity - orig_complexity,
            "cost_inflation":     round(upcoded_cost / max(original_cost, 1), 3),
        }

    claim["fraud_label"] = 1
    claim["fraud_type"]  = "upcoding"
    return claim


def _inject_unbundling(claim: Dict) -> List[Dict]:
    """
    If the claim's CPT is a bundled code, split it into the parent + components,
    returning multiple claim records (all fraudulent).
    """
    cpt = claim["cpt_code"]

    if cpt not in BUNDLED_PAIRS:
        # Fallback: pick a random bundled parent that is related
        fallback_parents = [p for p in BUNDLED_PAIRS if p in CPT_CODES]
        if not fallback_parents:
            claim["fraud_label"] = 1
            claim["fraud_type"]  = "unbundling"
            return [claim]
        cpt = random.choice(fallback_parents)
        claim["cpt_code"]       = cpt
        claim["procedure_name"] = CPT_CODES.get(cpt, {}).get("name", "Unknown")
        claim["billed_amount"]  = _sample_cost(cpt)

    components = BUNDLED_PAIRS[cpt]
    extra_claims = []

    for comp_cpt in components:
        comp_claim = {
            **claim,
            "claim_id":        str(uuid.uuid4()),
            "cpt_code":        comp_cpt,
            "procedure_name":  CPT_CODES.get(comp_cpt, {}).get("name", "Unknown"),
            "billed_amount":   _sample_cost(comp_cpt),
            "fraud_label":     1,
            "fraud_type":      "unbundling",
            "fraud_indicators": {
                "parent_cpt":    cpt,
                "component_cpt": comp_cpt,
                "note":          "Should not be billed separately from parent",
            },
        }
        extra_claims.append(comp_claim)

    # Mark the parent claim as fraudulent too (it's part of the scheme)
    claim["fraud_label"]      = 1
    claim["fraud_type"]       = "unbundling"
    claim["fraud_indicators"] = {
        "unbundled_components": components,
        "note": "Parent billed alongside components — should be all-inclusive",
    }
    return [claim] + extra_claims


def _inject_phantom(
    claim: Dict,
    doctor: Dict,
    all_cpt_codes: List[str],
) -> Dict:
    """
    Phantom billing: bill for a procedure that either:
      (a) is outside the doctor's specialty (specialty mismatch), or
      (b) uses a CPT code entirely unrelated to the patient's diagnosis.
    """
    valid_cats = set(doctor.get("valid_cpt_categories", []))
    original_cpt = claim["cpt_code"]

    # Find a CPT from a category the doctor should NOT be billing
    phantom_candidates = [
        code for code, info in CPT_CODES.items()
        if info.get("category") not in valid_cats
        and code != original_cpt
    ]

    if phantom_candidates:
        phantom_cpt = random.choice(phantom_candidates)
        phantom_cat = CPT_CODES[phantom_cpt]["category"]

        claim["cpt_code"]       = phantom_cpt
        claim["procedure_name"] = CPT_CODES[phantom_cpt]["name"]
        claim["billed_amount"]  = _sample_cost(phantom_cpt, 1.0)
        claim["fraud_indicators"] = {
            "doctor_specialty":    doctor["specialty"],
            "doctor_valid_cats":   list(valid_cats),
            "phantom_cpt":         phantom_cpt,
            "phantom_category":    phantom_cat,
            "specialty_mismatch":  True,
        }
    else:
        # Fallback: inflate a high-cost procedure not indicated for diagnosis
        expensive = max(
            CPT_CODES.items(),
            key=lambda kv: kv[1]["base_cost"][1],
        )
        claim["cpt_code"]       = expensive[0]
        claim["procedure_name"] = expensive[1]["name"]
        claim["billed_amount"]  = _sample_cost(expensive[0], 1.5)
        claim["fraud_indicators"] = {
            "note": "High-cost procedure billed without clinical indication",
            "cpt":   expensive[0],
        }

    claim["fraud_label"] = 1
    claim["fraud_type"]  = "phantom"
    return claim


def _inject_duplicate(claim: Dict) -> Tuple[Dict, Dict]:
    """
    Create a duplicate claim: same content, slightly different date,
    new claim_id. Returns (original, duplicate).
    """
    original_date = date.fromisoformat(claim["claim_date"])
    jitter = random.randint(*DUPLICATE_DATE_JITTER_DAYS)
    while jitter == 0:
        jitter = random.randint(*DUPLICATE_DATE_JITTER_DAYS)

    dup_date = original_date + timedelta(days=jitter)

    duplicate = {
        **claim,
        "claim_id":   str(uuid.uuid4()),
        "claim_date": dup_date.isoformat(),
        "fraud_label": 1,
        "fraud_type":  "duplicate",
        "fraud_indicators": {
            "original_claim_id": claim["claim_id"],
            "original_date":     claim["claim_date"],
            "duplicate_date":    dup_date.isoformat(),
            "date_offset_days":  jitter,
        },
    }
    return claim, duplicate


def _inject_unnecessary(claim: Dict, patient: Dict) -> Dict:
    """
    Unnecessary procedure: high-complexity or expensive CPT code that is
    not in the valid procedure list for the patient's diagnoses.
    """
    patient_icds  = set(patient.get("icd10_codes", []))
    valid_cpts_for_patient: set[str] = set()
    for icd in patient_icds:
        for code, _ in DISEASE_TO_CPT.get(icd, []):
            valid_cpts_for_patient.add(code)

    # Find CPTs that are expensive AND not indicated for this patient
    unnecessary_candidates = [
        (code, info)
        for code, info in CPT_CODES.items()
        if code not in valid_cpts_for_patient
        and info["base_cost"][1] > 500   # target expensive procedures
    ]

    if not unnecessary_candidates:
        # Fallback: pick any high-complexity code
        unnecessary_candidates = [
            (c, i) for c, i in CPT_CODES.items()
            if i.get("complexity", 1) >= 4
        ]

    if unnecessary_candidates:
        cpt, cpt_info = random.choice(unnecessary_candidates)
        claim["cpt_code"]       = cpt
        claim["procedure_name"] = cpt_info["name"]
        claim["billed_amount"]  = _sample_cost(cpt, 1.0)
        claim["fraud_indicators"] = {
            "patient_diagnoses":    list(patient_icds),
            "unnecessary_cpt":      cpt,
            "cpt_category":         cpt_info.get("category"),
            "indicated_for_patient": False,
            "cost_above_threshold":  cpt_info["base_cost"][1] > 500,
        }

    claim["fraud_label"] = 1
    claim["fraud_type"]  = "unnecessary"
    return claim


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def generate_claims(
    patients:  List[Dict],
    doctors:   List[Dict],
    hospitals: List[Dict],
    n:         int = NUM_CLAIMS,
) -> List[Dict]:
    """
    Generate `n` insurance claims mixing legitimate and fraudulent records.

    Fraud probability is modulated by:
      - hospital.fraud_rate (hospital-level risk)
      - doctor.fraud_propensity (doctor-level risk)
      Combined as:  p_fraud = 1 - (1-h_rate)*(1-d_prop)  (independent risks)
    """
    # Build lookups
    doctor_map   = {d["doctor_id"]:   d for d in doctors}
    hospital_map = {h["hospital_id"]: h for h in hospitals}

    # Pre-build doctor → hospital pairing for fast selection
    hosp_list   = hospitals
    doctor_list = doctors

    claims: List[Dict] = []
    target_fraud = int(n * OVERALL_FRAUD_RATE)
    fraud_count  = 0

    for i in range(n):
        patient  = random.choice(patients)
        doctor   = random.choice(doctor_list)
        hospital = hospital_map.get(
            doctor.get("hospital_id"),
            random.choice(hosp_list),
        )

        claim_date = _sample_claim_date()

        # ── Build base legitimate claim ────────────────────────────────────
        base = _build_legitimate_claim(patient, doctor, hospital, claim_date)
        if base is None:
            continue   # skip patients with no conditions

        # ── Determine if this claim should be fraudulent ──────────────────
        h_rate = hospital.get("fraud_rate",  0.02)
        d_prop = doctor.get("fraud_propensity", 0.05)
        combined_prob = 1 - (1 - h_rate) * (1 - d_prop)

        # Gradually adjust to hit target overall rate
        remaining_claims = n - i
        remaining_fraud  = max(0, target_fraud - fraud_count)
        dynamic_prob = combined_prob
        if remaining_claims > 0:
            dynamic_prob = max(combined_prob, remaining_fraud / remaining_claims)
        dynamic_prob = min(dynamic_prob, 0.90)

        is_fraud = (fraud_count < target_fraud) and (random.random() < dynamic_prob)

        if is_fraud:
            fraud_type = _select_fraud_type()

            if fraud_type == "upcoding":
                base = _inject_upcoding(base, doctor)
                claims.append(base)
                fraud_count += 1

            elif fraud_type == "unbundling":
                unbundled = _inject_unbundling(base)
                claims.extend(unbundled)
                fraud_count += len(unbundled)

            elif fraud_type == "phantom":
                base = _inject_phantom(base, doctor, list(CPT_CODES.keys()))
                claims.append(base)
                fraud_count += 1

            elif fraud_type == "duplicate":
                original, dup = _inject_duplicate(base)
                claims.append(original)
                claims.append(dup)
                fraud_count += 1   # count the duplicate as the fraud event

            elif fraud_type == "unnecessary":
                base = _inject_unnecessary(base, patient)
                claims.append(base)
                fraud_count += 1

        else:
            claims.append(base)

    actual_rate = round(sum(1 for c in claims if c["fraud_label"]) / len(claims) * 100, 2)
    print(f"[claim_gen] Generated {len(claims)} claims | fraud rate: {actual_rate}%")
    _print_fraud_breakdown(claims)
    return claims


def _print_fraud_breakdown(claims: List[Dict]) -> None:
    counts: Dict[str, int] = {}
    for c in claims:
        ft = c.get("fraud_type") or "legitimate"
        counts[ft] = counts.get(ft, 0) + 1
    for ftype, count in sorted(counts.items(), key=lambda x: -x[1]):
        pct = round(count / len(claims) * 100, 1)
        print(f"  {ftype:<16} {count:>6} ({pct}%)")


if __name__ == "__main__":
    import json, sys
    sys.path.insert(0, "..")

    from dataset_generators.generators.patient_generator  import generate_patients
    from dataset_generators.generators.hospital_generator import generate_hospitals
    from dataset_generators.generators.doctor_generator   import generate_doctors

    patients  = generate_patients(500)
    hospitals = generate_hospitals(20)
    doctors   = generate_doctors(50, hospitals)
    claims    = generate_claims(patients, doctors, hospitals, n=2000)

    out = OUTPUT_DIR / "claims.json"
    with open(out, "w") as f:
        json.dump(claims, f, indent=2, default=str)
    print(f"Saved to {out}")
