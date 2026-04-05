"""
config.py — Global dataset generation configuration.
"""

from __future__ import annotations
import os
from pathlib import Path
from faker import Faker

# ── Faker ────────────────────────────────────────────────────────────────────
fake = Faker("en_US")
Faker.seed(42)

# ── Output Paths ─────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent
OUTPUT_DIR = BASE_DIR / "data" / "generated"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ── Dataset Sizes (medium staging tier: 10K–100K claims) ─────────────────────
NUM_PATIENTS    = 8_000
NUM_HOSPITALS   = 120
NUM_DOCTORS     = 600
NUM_CLAIMS      = 60_000      # ~7.5 claims per patient on average
HISTORY_YEARS   = 5           # years of patient history to generate

# ── Temporal Span ─────────────────────────────────────────────────────────────
CLAIM_START_YEAR  = 2020
CLAIM_END_YEAR    = 2024      # inclusive

# ── Fraud Configuration ───────────────────────────────────────────────────────
OVERALL_FRAUD_RATE = 0.28     # 28% of claims are fraudulent

# Relative weights among fraud types (must sum to 1.0)
FRAUD_TYPE_WEIGHTS = {
    "upcoding":    0.40,   # most common — inflate E&M level
    "unbundling":  0.22,   # split bundled procedures
    "phantom":     0.20,   # bill for service not rendered
    "duplicate":   0.12,   # resubmit same claim
    "unnecessary": 0.06,   # procedure not indicated for diagnosis
}

# ── Patient Demographics (US population approximation) ────────────────────────
# Age distribution: weighted toward middle-aged/elderly (more claims)
AGE_DISTRIBUTION = {
    (18, 30): 0.12,
    (30, 45): 0.18,
    (45, 55): 0.20,
    (55, 65): 0.22,
    (65, 75): 0.18,
    (75, 90): 0.10,
}

GENDER_DISTRIBUTION = {"M": 0.49, "F": 0.51}

INSURANCE_TYPE_BY_AGE = {
    # age_range: {insurance_type: probability}
    (18, 65): {"private": 0.55, "medicaid": 0.25, "medicare": 0.05, "uninsured": 0.15},
    (65, 90): {"medicare": 0.85, "private": 0.10, "medicaid": 0.05},
}

# ── Hospital Configuration ────────────────────────────────────────────────────
HOSPITAL_TYPES = {
    "general":     {"weight": 0.45, "bed_range": (100, 500)},
    "specialty":   {"weight": 0.20, "bed_range": (30,  200)},
    "rural":       {"weight": 0.20, "bed_range": (20,  120)},
    "teaching":    {"weight": 0.10, "bed_range": (300, 900)},
    "outpatient":  {"weight": 0.05, "bed_range": (0,   30)},
}

# ── Claim Amount Noise ────────────────────────────────────────────────────────
# Amounts are drawn from lognormal(mu, sigma) scaled to CPT base_cost range.
COST_NOISE_SIGMA = 0.18   # controls spread within CPT cost band

# ── Duplicate Claim Config ────────────────────────────────────────────────────
DUPLICATE_DATE_JITTER_DAYS = (-3, 3)   # days offset from original claim date

# ── Visit Gaps (days between consecutive visits for same diagnosis) ───────────
VISIT_GAP_BY_CONDITION = {
    "chronic":   (21, 120),   # chronic disease: 3 weeks – 4 months between visits
    "acute":     (1,  14),    # acute illness: few days
    "surgical":  (7,  60),    # post-op follow-up
    "mental_health": (7, 30), # therapy: weekly to monthly
    "rehab":     (1,   7),    # PT: several times per week
    "dialysis":  (2,   4),    # dialysis: every 2–4 days
}

# Category → condition_type mapping (for gap selection)
CPT_CATEGORY_TO_CONDITION_TYPE = {
    "office_visit": "chronic",
    "lab":          "chronic",
    "cardiology":   "chronic",
    "radiology":    "chronic",
    "surgery":      "surgical",
    "rehab":        "rehab",
    "dialysis":     "dialysis",
    "mental_health":"mental_health",
}

# ── Random Seed ───────────────────────────────────────────────────────────────
RANDOM_SEED = 42
