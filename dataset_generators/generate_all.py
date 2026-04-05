"""
generate_all.py — Master entry point for dataset generation.

Run:
    python generate_all.py

Outputs (in data/generated/):
    patients.json / patients.parquet
    hospitals.json / hospitals.parquet
    doctors.json   / doctors.parquet
    history.json   / history.parquet
    claims.json    / claims.parquet

Parquet output requires `pip install pyarrow pandas`.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import List, Dict, Any

# Add parent dirs to path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / "generators"))

from config import OUTPUT_DIR, NUM_PATIENTS, NUM_HOSPITALS, NUM_DOCTORS, NUM_CLAIMS

from generators.patient_generator  import generate_patients
from generators.hospital_generator import generate_hospitals
from generators.doctor_generator   import generate_doctors
from generators.history_generator  import generate_patient_history
from generators.claim_generator    import generate_claims


# ---------------------------------------------------------------------------
# I/O helpers
# ---------------------------------------------------------------------------

def _save_json(data: List[Dict], filename: str) -> Path:
    path = OUTPUT_DIR / filename
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)
    size_kb = path.stat().st_size // 1024
    print(f"  → {path}  ({size_kb} KB)")
    return path


def _save_parquet(data: List[Dict], filename: str) -> None:
    try:
        import pandas as pd
        path = OUTPUT_DIR / filename
        df   = pd.DataFrame(data)
        # Flatten list columns (e.g. icd10_codes, valid_cpt_categories)
        for col in df.columns:
            if df[col].apply(lambda x: isinstance(x, (list, dict))).any():
                df[col] = df[col].apply(lambda x: json.dumps(x) if isinstance(x, (list, dict)) else x)
        df.to_parquet(path, index=False)
        print(f"  → {path}  ({path.stat().st_size // 1024} KB)")
    except ImportError:
        print("  [skip parquet] pip install pandas pyarrow to enable Parquet output")


def _section(title: str) -> None:
    print(f"\n{'─'*60}")
    print(f"  {title}")
    print(f"{'─'*60}")


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _validate(claims: List[Dict]) -> None:
    """Basic sanity checks on generated data."""
    _section("Validation")

    total   = len(claims)
    frauds  = [c for c in claims if c["fraud_label"] == 1]
    legit   = [c for c in claims if c["fraud_label"] == 0]

    print(f"  Total claims        : {total:>8,}")
    print(f"  Legitimate          : {len(legit):>8,}  ({len(legit)/total*100:.1f}%)")
    print(f"  Fraudulent          : {len(frauds):>8,}  ({len(frauds)/total*100:.1f}%)")

    fraud_types: Dict[str, int] = {}
    for c in frauds:
        ft = c.get("fraud_type", "unknown")
        fraud_types[ft] = fraud_types.get(ft, 0) + 1
    print("\n  Fraud type breakdown:")
    for ft, cnt in sorted(fraud_types.items(), key=lambda x: -x[1]):
        print(f"    {ft:<18} {cnt:>6,}  ({cnt/len(frauds)*100:.1f}% of fraud)")

    # Check no claim has both fraud_label=0 and fraud_type set
    inconsistent = [c for c in claims if c["fraud_label"] == 0 and c.get("fraud_type")]
    if inconsistent:
        print(f"\n  ⚠ {len(inconsistent)} claims have fraud_label=0 but fraud_type set — review injectors")
    else:
        print("\n  ✓ All fraud_label / fraud_type pairs are consistent")

    # Check billed amounts are positive
    bad_amounts = [c for c in claims if c.get("billed_amount", 0) <= 0]
    if bad_amounts:
        print(f"  ⚠ {len(bad_amounts)} claims have billed_amount ≤ 0")
    else:
        amounts = [c["billed_amount"] for c in claims]
        print(f"  ✓ Billed amounts: min=${min(amounts):.2f}  max=${max(amounts):,.2f}  mean=${sum(amounts)/len(amounts):.2f}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    start = time.time()

    print("=" * 60)
    print("  Healthcare Fraud Detection – Dataset Generator")
    print("=" * 60)
    print(f"  Target: {NUM_PATIENTS:,} patients · {NUM_HOSPITALS} hospitals "
          f"· {NUM_DOCTORS} doctors · {NUM_CLAIMS:,} claims")

    # ── 1. Hospitals (no dependencies) ────────────────────────────────────
    _section("Generating hospitals")
    hospitals = generate_hospitals(NUM_HOSPITALS)
    _save_json(hospitals, "hospitals.json")
    _save_parquet(hospitals, "hospitals.parquet")

    # ── 2. Doctors (depends on hospitals for assignment) ───────────────────
    _section("Generating doctors")
    doctors = generate_doctors(NUM_DOCTORS, hospitals)
    _save_json(doctors, "doctors.json")
    _save_parquet(doctors, "doctors.parquet")

    # ── 3. Patients ────────────────────────────────────────────────────────
    _section("Generating patients")
    patients = generate_patients(NUM_PATIENTS)
    _save_json(patients, "patients.json")
    _save_parquet(patients, "patients.parquet")

    # ── 4. Patient History ─────────────────────────────────────────────────
    _section("Generating patient history")
    history = generate_patient_history(patients)
    _save_json(history, "patient_history.json")
    _save_parquet(history, "patient_history.parquet")

    # ── 5. Claims (depends on all three) ───────────────────────────────────
    _section("Generating claims")
    claims = generate_claims(patients, doctors, hospitals, NUM_CLAIMS)
    _save_json(claims, "claims.json")
    _save_parquet(claims, "claims.parquet")

    # ── 6. Validation ──────────────────────────────────────────────────────
    _validate(claims)

    elapsed = round(time.time() - start, 1)
    print(f"\n{'='*60}")
    print(f"  Done in {elapsed}s  —  output in: {OUTPUT_DIR}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
