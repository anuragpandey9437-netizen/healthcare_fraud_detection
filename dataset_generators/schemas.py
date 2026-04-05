"""
schemas.py — Medical domain knowledge base.

Covers:
  - ICD-10 disease registry with age/gender prevalence
  - CPT procedure registry with realistic cost distributions
  - Comorbidity graph (disease → disease conditional probabilities)
  - Disease → valid CPT mappings (for legitimate claims)
  - Bundled CPT pairs (targets for unbundling fraud)
  - Upcoding map (legitimate code → fraudulent higher code)
  - Specialty → CPT category constraints
  - Monthly seasonality weights
"""

from __future__ import annotations
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# ICD-10 Disease Registry
# prevalence_by_age: dict of (age_lo, age_hi) → base prevalence rate
# gender_skew: multiplier applied to base prevalence per gender (M/F)
# ---------------------------------------------------------------------------

DISEASES: Dict[str, dict] = {
    # ── Cardiovascular ──────────────────────────────────────────────────────
    "I10": {
        "name": "Essential Hypertension",
        "category": "cardiovascular",
        "prevalence_by_age": {(18, 40): 0.08, (40, 65): 0.36, (65, 90): 0.66},
    },
    "I25": {
        "name": "Chronic Ischemic Heart Disease",
        "category": "cardiovascular",
        "prevalence_by_age": {(18, 40): 0.01, (40, 65): 0.09, (65, 90): 0.24},
        "gender_skew": {"M": 1.5},
    },
    "I50": {
        "name": "Heart Failure",
        "category": "cardiovascular",
        "prevalence_by_age": {(18, 40): 0.004, (40, 65): 0.03, (65, 90): 0.13},
    },
    "I48": {
        "name": "Atrial Fibrillation",
        "category": "cardiovascular",
        "prevalence_by_age": {(18, 40): 0.003, (40, 65): 0.022, (65, 90): 0.09},
        "gender_skew": {"M": 1.3},
    },
    "I20": {
        "name": "Unstable Angina",
        "category": "cardiovascular",
        "prevalence_by_age": {(18, 40): 0.005, (40, 65): 0.04, (65, 90): 0.10},
        "gender_skew": {"M": 1.4},
    },
    # ── Metabolic ───────────────────────────────────────────────────────────
    "E11": {
        "name": "Type 2 Diabetes Mellitus",
        "category": "metabolic",
        "prevalence_by_age": {(18, 40): 0.03, (40, 65): 0.13, (65, 90): 0.26},
    },
    "E78": {
        "name": "Hyperlipidemia",
        "category": "metabolic",
        "prevalence_by_age": {(18, 40): 0.05, (40, 65): 0.22, (65, 90): 0.40},
    },
    "E66": {
        "name": "Obesity",
        "category": "metabolic",
        "prevalence_by_age": {(18, 40): 0.19, (40, 65): 0.25, (65, 90): 0.16},
    },
    "E03": {
        "name": "Hypothyroidism",
        "category": "metabolic",
        "prevalence_by_age": {(18, 40): 0.04, (40, 65): 0.08, (65, 90): 0.12},
        "gender_skew": {"F": 2.0},
    },
    # ── Respiratory ─────────────────────────────────────────────────────────
    "J44": {
        "name": "Chronic Obstructive Pulmonary Disease",
        "category": "respiratory",
        "prevalence_by_age": {(18, 40): 0.008, (40, 65): 0.07, (65, 90): 0.15},
        "gender_skew": {"M": 1.2},
    },
    "J45": {
        "name": "Asthma",
        "category": "respiratory",
        "prevalence_by_age": {(18, 40): 0.09, (40, 65): 0.07, (65, 90): 0.05},
        "gender_skew": {"F": 1.3},
    },
    "J18": {
        "name": "Pneumonia",
        "category": "respiratory",
        "prevalence_by_age": {(18, 40): 0.02, (40, 65): 0.04, (65, 90): 0.09},
    },
    # ── Musculoskeletal ─────────────────────────────────────────────────────
    "M54": {
        "name": "Back Pain / Dorsalgia",
        "category": "musculoskeletal",
        "prevalence_by_age": {(18, 40): 0.13, (40, 65): 0.24, (65, 90): 0.30},
    },
    "M17": {
        "name": "Knee Osteoarthritis",
        "category": "musculoskeletal",
        "prevalence_by_age": {(18, 40): 0.02, (40, 65): 0.11, (65, 90): 0.30},
        "gender_skew": {"F": 1.4},
    },
    "M79": {
        "name": "Fibromyalgia",
        "category": "musculoskeletal",
        "prevalence_by_age": {(18, 40): 0.03, (40, 65): 0.05, (65, 90): 0.04},
        "gender_skew": {"F": 3.0},
    },
    "M16": {
        "name": "Hip Osteoarthritis",
        "category": "musculoskeletal",
        "prevalence_by_age": {(18, 40): 0.01, (40, 65): 0.08, (65, 90): 0.22},
    },
    # ── Renal ───────────────────────────────────────────────────────────────
    "N18": {
        "name": "Chronic Kidney Disease",
        "category": "renal",
        "prevalence_by_age": {(18, 40): 0.005, (40, 65): 0.035, (65, 90): 0.12},
    },
    # ── Mental Health ────────────────────────────────────────────────────────
    "F32": {
        "name": "Major Depressive Disorder",
        "category": "mental_health",
        "prevalence_by_age": {(18, 40): 0.11, (40, 65): 0.09, (65, 90): 0.06},
        "gender_skew": {"F": 1.7},
    },
    "F41": {
        "name": "Generalized Anxiety Disorder",
        "category": "mental_health",
        "prevalence_by_age": {(18, 40): 0.15, (40, 65): 0.11, (65, 90): 0.07},
        "gender_skew": {"F": 1.5},
    },
    "F20": {
        "name": "Schizophrenia",
        "category": "mental_health",
        "prevalence_by_age": {(18, 40): 0.01, (40, 65): 0.008, (65, 90): 0.004},
    },
    # ── Oncology ────────────────────────────────────────────────────────────
    "C34": {
        "name": "Lung Cancer",
        "category": "oncology",
        "prevalence_by_age": {(18, 40): 0.001, (40, 65): 0.009, (65, 90): 0.022},
        "gender_skew": {"M": 1.2},
    },
    "C50": {
        "name": "Breast Cancer",
        "category": "oncology",
        "prevalence_by_age": {(18, 40): 0.003, (40, 65): 0.016, (65, 90): 0.026},
        "gender_skew": {"F": 15.0},
    },
    "C61": {
        "name": "Prostate Cancer",
        "category": "oncology",
        "prevalence_by_age": {(18, 40): 0.001, (40, 65): 0.009, (65, 90): 0.026},
        "gender_skew": {"M": 99.0},  # effectively male-only
    },
    "C18": {
        "name": "Colon Cancer",
        "category": "oncology",
        "prevalence_by_age": {(18, 40): 0.002, (40, 65): 0.012, (65, 90): 0.025},
    },
    # ── Neurological ────────────────────────────────────────────────────────
    "G35": {
        "name": "Multiple Sclerosis",
        "category": "neurological",
        "prevalence_by_age": {(18, 40): 0.006, (40, 65): 0.009, (65, 90): 0.005},
        "gender_skew": {"F": 2.5},
    },
    "G40": {
        "name": "Epilepsy",
        "category": "neurological",
        "prevalence_by_age": {(18, 40): 0.01, (40, 65): 0.01, (65, 90): 0.016},
    },
    "G30": {
        "name": "Alzheimer's Disease",
        "category": "neurological",
        "prevalence_by_age": {(18, 40): 0.0, (40, 65): 0.008, (65, 90): 0.13},
    },
    "G20": {
        "name": "Parkinson's Disease",
        "category": "neurological",
        "prevalence_by_age": {(18, 40): 0.0, (40, 65): 0.004, (65, 90): 0.02},
        "gender_skew": {"M": 1.5},
    },
}


# ---------------------------------------------------------------------------
# Comorbidity Graph
# If patient has key disease, draw each value disease with given probability.
# Applies AFTER base prevalence — represents conditional probability increase.
# ---------------------------------------------------------------------------

COMORBIDITY_MAP: Dict[str, Dict[str, float]] = {
    "E11": {"I10": 0.72, "E78": 0.66, "N18": 0.36, "I25": 0.28, "E66": 0.44, "I50": 0.18, "E03": 0.12},
    "I10": {"E11": 0.22, "E78": 0.42, "I25": 0.20, "I50": 0.14, "N18": 0.16, "I48": 0.10},
    "I25": {"I10": 0.78, "E11": 0.34, "I50": 0.42, "I48": 0.28, "E78": 0.56, "I20": 0.35},
    "I50": {"I25": 0.62, "I10": 0.72, "I48": 0.36, "N18": 0.32, "J44": 0.18},
    "I48": {"I25": 0.50, "I10": 0.60, "I50": 0.32, "E11": 0.20},
    "J44": {"I10": 0.28, "I50": 0.18, "F32": 0.22, "J18": 0.12, "E66": 0.24},
    "E66": {"E11": 0.32, "I10": 0.46, "E78": 0.52, "M17": 0.26, "M54": 0.22, "J45": 0.15},
    "G30": {"F32": 0.42, "I10": 0.34, "G20": 0.10},
    "C34": {"J44": 0.32, "F32": 0.30},
    "F32": {"F41": 0.55, "I10": 0.20, "M79": 0.18},
    "F41": {"F32": 0.50, "I10": 0.18},
    "N18": {"I10": 0.72, "E11": 0.50, "I50": 0.30, "I48": 0.18},
    "M17": {"M54": 0.40, "M16": 0.30, "E66": 0.28},
}


# ---------------------------------------------------------------------------
# CPT Procedure Registry
# base_cost: (min, max) USD — lognormal draw within this range
# complexity: 1–5, used to validate against E&M level, detect upcoding
# category: maps to specialty constraints
# ---------------------------------------------------------------------------

CPT_CODES: Dict[str, dict] = {
    # ── E&M Office Visits — New Patient ─────────────────────────────────────
    "99202": {"name": "Office Visit New Pt – Level 2", "base_cost": (93,  150),  "complexity": 2, "category": "office_visit", "new_patient": True},
    "99203": {"name": "Office Visit New Pt – Level 3", "base_cost": (150, 230),  "complexity": 3, "category": "office_visit", "new_patient": True},
    "99204": {"name": "Office Visit New Pt – Level 4", "base_cost": (230, 340),  "complexity": 4, "category": "office_visit", "new_patient": True},
    "99205": {"name": "Office Visit New Pt – Level 5", "base_cost": (340, 500),  "complexity": 5, "category": "office_visit", "new_patient": True},
    # ── E&M Office Visits — Established Patient ──────────────────────────────
    "99211": {"name": "Office Visit Est Pt – Level 1", "base_cost": (22,  50),   "complexity": 1, "category": "office_visit"},
    "99212": {"name": "Office Visit Est Pt – Level 2", "base_cost": (55,  95),   "complexity": 2, "category": "office_visit"},
    "99213": {"name": "Office Visit Est Pt – Level 3", "base_cost": (95,  155),  "complexity": 3, "category": "office_visit"},
    "99214": {"name": "Office Visit Est Pt – Level 4", "base_cost": (155, 250),  "complexity": 4, "category": "office_visit"},
    "99215": {"name": "Office Visit Est Pt – Level 5", "base_cost": (250, 400),  "complexity": 5, "category": "office_visit"},
    # ── Cardiology ──────────────────────────────────────────────────────────
    "93000": {"name": "ECG with Interpretation",        "base_cost": (50,  110),  "complexity": 1, "category": "cardiology"},
    "93306": {"name": "Echocardiogram Complete",        "base_cost": (500, 1300), "complexity": 3, "category": "cardiology"},
    "93015": {"name": "Exercise Stress Test",           "base_cost": (400, 950),  "complexity": 3, "category": "cardiology"},
    "93458": {"name": "Left Heart Catheterization",     "base_cost": (3000,8500), "complexity": 5, "category": "cardiology"},
    "93224": {"name": "Holter Monitor 24h",             "base_cost": (150, 400),  "complexity": 2, "category": "cardiology"},
    # ── Lab Tests ───────────────────────────────────────────────────────────
    "80053": {"name": "Comprehensive Metabolic Panel",  "base_cost": (18,  65),   "complexity": 1, "category": "lab"},
    "85025": {"name": "Complete Blood Count",           "base_cost": (12,  45),   "complexity": 1, "category": "lab"},
    "83036": {"name": "Hemoglobin A1c",                 "base_cost": (18,  55),   "complexity": 1, "category": "lab"},
    "82947": {"name": "Glucose, Blood",                 "base_cost": (8,   28),   "complexity": 1, "category": "lab"},
    "80061": {"name": "Lipid Panel",                    "base_cost": (18,  55),   "complexity": 1, "category": "lab"},
    "84443": {"name": "TSH (Thyroid)",                  "base_cost": (20,  60),   "complexity": 1, "category": "lab"},
    "86900": {"name": "Blood Typing",                   "base_cost": (15,  45),   "complexity": 1, "category": "lab"},
    # ── Radiology ───────────────────────────────────────────────────────────
    "71046": {"name": "Chest X-Ray 2 Views",            "base_cost": (100, 320),  "complexity": 1, "category": "radiology"},
    "72148": {"name": "MRI Lumbar Spine w/o Contrast",  "base_cost": (800, 2600), "complexity": 3, "category": "radiology"},
    "73721": {"name": "MRI Knee w/o Contrast",          "base_cost": (700, 2300), "complexity": 3, "category": "radiology"},
    "74177": {"name": "CT Abdomen/Pelvis w/ Contrast",  "base_cost": (600, 2100), "complexity": 3, "category": "radiology"},
    "70553": {"name": "MRI Brain w/ Contrast",          "base_cost": (1200,3600), "complexity": 4, "category": "radiology"},
    "77067": {"name": "Screening Mammography",          "base_cost": (100, 350),  "complexity": 1, "category": "radiology"},
    # ── Surgery / Procedures ────────────────────────────────────────────────
    "27447": {"name": "Total Knee Arthroplasty",        "base_cost": (15000,32000),"complexity":5, "category": "surgery"},
    "27130": {"name": "Total Hip Arthroplasty",         "base_cost": (12000,28000),"complexity":5, "category": "surgery"},
    "33533": {"name": "Coronary Artery Bypass Graft",   "base_cost": (40000,85000),"complexity":5, "category": "surgery"},
    "43239": {"name": "Upper GI Endoscopy with Biopsy", "base_cost": (1500, 4200), "complexity":4, "category": "surgery"},
    "45378": {"name": "Colonoscopy Diagnostic",         "base_cost": (800, 2600),  "complexity":3, "category": "surgery"},
    "20610": {"name": "Arthrocentesis – Major Joint",   "base_cost": (140, 420),   "complexity":2, "category": "surgery"},
    "29881": {"name": "Knee Arthroscopy/Meniscectomy",  "base_cost": (5000,14000), "complexity":4, "category": "surgery"},
    # ── Physical Therapy / Rehab ─────────────────────────────────────────────
    "97110": {"name": "Therapeutic Exercise",           "base_cost": (75,  185),  "complexity": 2, "category": "rehab"},
    "97012": {"name": "Mechanical Traction",            "base_cost": (45,  120),  "complexity": 1, "category": "rehab"},
    "97140": {"name": "Manual Therapy",                 "base_cost": (75,  205),  "complexity": 2, "category": "rehab"},
    "97530": {"name": "Therapeutic Activities",         "base_cost": (80,  195),  "complexity": 2, "category": "rehab"},
    # ── Dialysis ────────────────────────────────────────────────────────────
    "90935": {"name": "Hemodialysis – Single Eval",     "base_cost": (280, 620),  "complexity": 3, "category": "dialysis"},
    "90937": {"name": "Hemodialysis – Repeated Eval",   "base_cost": (400, 850),  "complexity": 4, "category": "dialysis"},
    # ── Mental Health ─────────────────────────────────────────────────────────
    "90837": {"name": "Psychotherapy 60 min",           "base_cost": (140, 310),  "complexity": 3, "category": "mental_health"},
    "90834": {"name": "Psychotherapy 45 min",           "base_cost": (95,  225),  "complexity": 2, "category": "mental_health"},
    "90832": {"name": "Psychotherapy 30 min",           "base_cost": (65,  155),  "complexity": 1, "category": "mental_health"},
    "90853": {"name": "Group Psychotherapy",            "base_cost": (40,  100),  "complexity": 1, "category": "mental_health"},
}


# ---------------------------------------------------------------------------
# Disease → Valid CPT Mappings
# Each tuple is (cpt_code, weight) — higher weight = more commonly billed
# ---------------------------------------------------------------------------

DISEASE_TO_CPT: Dict[str, List[Tuple[str, float]]] = {
    "I10":  [("99213",0.4),("99214",0.3),("93000",0.1),("80053",0.1),("80061",0.1)],
    "I25":  [("99214",0.3),("99215",0.2),("93000",0.1),("93306",0.15),("93015",0.15),("80053",0.1)],
    "I50":  [("99214",0.3),("99215",0.2),("93306",0.2),("93000",0.1),("80053",0.2)],
    "I48":  [("99214",0.35),("99215",0.2),("93306",0.2),("93000",0.1),("93224",0.15)],
    "I20":  [("99214",0.3),("99215",0.25),("93015",0.2),("93458",0.1),("93000",0.15)],
    "E11":  [("99213",0.3),("99214",0.3),("80053",0.15),("83036",0.15),("80061",0.10)],
    "E78":  [("99212",0.4),("99213",0.4),("80061",0.2)],
    "E66":  [("99213",0.35),("99214",0.25),("80053",0.15),("80061",0.15),("97110",0.10)],
    "E03":  [("99212",0.4),("99213",0.3),("84443",0.3)],
    "J44":  [("99213",0.35),("99214",0.3),("71046",0.2),("80053",0.15)],
    "J45":  [("99212",0.4),("99213",0.4),("71046",0.2)],
    "J18":  [("99214",0.35),("99215",0.25),("71046",0.2),("80053",0.1),("85025",0.1)],
    "M54":  [("99213",0.3),("99214",0.25),("72148",0.2),("97110",0.1),("97012",0.1),("97140",0.05)],
    "M17":  [("99213",0.3),("99214",0.25),("73721",0.15),("20610",0.15),("27447",0.05),("97110",0.1)],
    "M79":  [("99213",0.4),("99214",0.3),("97110",0.15),("97140",0.15)],
    "M16":  [("99213",0.3),("99214",0.25),("27130",0.05),("97110",0.2),("20610",0.2)],
    "N18":  [("99214",0.35),("99215",0.25),("80053",0.2),("90935",0.2)],
    "F32":  [("99213",0.3),("99214",0.2),("90837",0.25),("90834",0.25)],
    "F41":  [("99213",0.3),("99214",0.2),("90834",0.3),("90832",0.2)],
    "F20":  [("99214",0.3),("99215",0.3),("90837",0.2),("90853",0.2)],
    "C34":  [("99215",0.3),("71046",0.2),("74177",0.2),("70553",0.15),("80053",0.15)],
    "C50":  [("99215",0.35),("74177",0.2),("77067",0.2),("80053",0.25)],
    "C61":  [("99215",0.5),("80053",0.3),("74177",0.2)],
    "C18":  [("99215",0.35),("45378",0.3),("74177",0.2),("80053",0.15)],
    "G35":  [("99214",0.35),("99215",0.25),("70553",0.25),("80053",0.15)],
    "G40":  [("99213",0.35),("99214",0.3),("70553",0.2),("80053",0.15)],
    "G30":  [("99214",0.35),("99215",0.3),("70553",0.2),("90834",0.15)],
    "G20":  [("99214",0.3),("99215",0.3),("70553",0.15),("90837",0.25)],
}


# ---------------------------------------------------------------------------
# Bundled CPT Pairs
# Key = parent (comprehensive) code.
# Value = list of component codes that must NOT appear separately on same claim.
# ---------------------------------------------------------------------------

BUNDLED_PAIRS: Dict[str, List[str]] = {
    "93306": ["93000"],                    # Echo includes ECG interpretation
    "43239": ["45378"],                    # Upper GI endoscopy + biopsy bundle
    "27447": ["20610", "29881"],           # Total knee replacement includes joint injection
    "27130": ["20610"],                    # Total hip replacement includes injection
    "80053": ["82947", "80061", "84443"],  # CMP includes glucose, lipid, TSH components
    "33533": ["93458"],                    # CABG includes cath in global period
    "72148": ["97012"],                    # MRI lumbar + traction = separate encounters
}


# ---------------------------------------------------------------------------
# Upcoding Map  (legitimate code → fraudulent higher-complexity code)
# ---------------------------------------------------------------------------

UPCODE_MAP: Dict[str, str] = {
    # Established patient E&M
    "99211": "99213",
    "99212": "99214",
    "99213": "99214",
    "99214": "99215",
    # New patient E&M
    "99202": "99204",
    "99203": "99205",
    "99204": "99205",
    # Mental health
    "90832": "90837",
    "90834": "90837",
    # Dialysis
    "90935": "90937",
}


# ---------------------------------------------------------------------------
# Doctor Specialties
# valid_categories: CPT categories this specialty legitimately bills
# avg_claims_per_month: realistic billing volume (used to flag outliers)
# ---------------------------------------------------------------------------

SPECIALTIES: Dict[str, dict] = {
    "Cardiology":         {"valid_categories": ["cardiology", "office_visit", "lab"],           "avg_claims_per_month": 180, "weight": 0.08},
    "Internal Medicine":  {"valid_categories": ["office_visit", "lab", "radiology"],            "avg_claims_per_month": 220, "weight": 0.13},
    "Family Medicine":    {"valid_categories": ["office_visit", "lab"],                         "avg_claims_per_month": 250, "weight": 0.16},
    "Orthopedics":        {"valid_categories": ["surgery", "radiology", "rehab", "office_visit"],"avg_claims_per_month": 140, "weight": 0.08},
    "Nephrology":         {"valid_categories": ["dialysis", "lab", "office_visit"],             "avg_claims_per_month": 160, "weight": 0.04},
    "Pulmonology":        {"valid_categories": ["radiology", "office_visit", "lab"],            "avg_claims_per_month": 130, "weight": 0.05},
    "Oncology":           {"valid_categories": ["radiology", "lab", "office_visit"],            "avg_claims_per_month": 120, "weight": 0.05},
    "Neurology":          {"valid_categories": ["radiology", "office_visit", "lab"],            "avg_claims_per_month": 150, "weight": 0.06},
    "Psychiatry":         {"valid_categories": ["mental_health", "office_visit"],               "avg_claims_per_month": 200, "weight": 0.07},
    "Gastroenterology":   {"valid_categories": ["surgery", "office_visit", "lab"],             "avg_claims_per_month": 140, "weight": 0.06},
    "Physical Therapy":   {"valid_categories": ["rehab"],                                       "avg_claims_per_month": 280, "weight": 0.10},
    "Radiology":          {"valid_categories": ["radiology"],                                   "avg_claims_per_month": 300, "weight": 0.08},
    "General Surgery":    {"valid_categories": ["surgery", "office_visit", "lab"],             "avg_claims_per_month": 100, "weight": 0.04},
    "Endocrinology":      {"valid_categories": ["office_visit", "lab"],                         "avg_claims_per_month": 130, "weight": 0.05},
}


# ---------------------------------------------------------------------------
# Seasonality Weights  (by calendar month 1–12)
# Multiplied against base claim probability when sampling claim dates.
# ---------------------------------------------------------------------------

SEASONALITY_WEIGHTS: Dict[int, float] = {
    1:  1.28,   # January   – peak flu/respiratory season
    2:  1.22,   # February  – flu season
    3:  1.10,   # March     – winding down
    4:  1.00,   # April     – baseline
    5:  0.96,   # May
    6:  0.90,   # June      – summer dip
    7:  0.84,   # July      – summer low
    8:  0.87,   # August
    9:  0.94,   # September – back-to-school illness surge
    10: 1.00,   # October
    11: 1.10,   # November  – early winter
    12: 1.16,   # December  – holiday + cold weather
}


# ---------------------------------------------------------------------------
# Hospital Fraud Profiles
# Used by hospital_generator to assign risk archetype.
# ---------------------------------------------------------------------------

HOSPITAL_FRAUD_PROFILES: Dict[str, dict] = {
    "clean": {
        "fraud_rate":        0.02,
        "upcode_rate":       0.01,
        "unbundle_rate":     0.004,
        "phantom_rate":      0.003,
        "duplicate_rate":    0.002,
        "weight":            0.65,
        "avg_procedure_vol": (80, 200),
    },
    "moderate": {
        "fraud_rate":        0.14,
        "upcode_rate":       0.09,
        "unbundle_rate":     0.03,
        "phantom_rate":      0.025,
        "duplicate_rate":    0.015,
        "weight":            0.25,
        "avg_procedure_vol": (200, 500),
    },
    "high_risk": {
        "fraud_rate":        0.48,
        "upcode_rate":       0.30,
        "unbundle_rate":     0.12,
        "phantom_rate":      0.14,
        "duplicate_rate":    0.08,
        "weight":            0.10,
        "avg_procedure_vol": (500, 1200),
    },
}


# ---------------------------------------------------------------------------
# Doctor Billing Archetypes
# ---------------------------------------------------------------------------

DOCTOR_BILLING_ARCHETYPES: Dict[str, dict] = {
    "conservative": {
        "fraud_propensity":    0.01,
        "upcode_tendency":     0.005,
        "avg_bill_multiplier": 0.90,
        "weight":              0.55,
    },
    "average": {
        "fraud_propensity":    0.05,
        "upcode_tendency":     0.03,
        "avg_bill_multiplier": 1.00,
        "weight":              0.35,
    },
    "aggressive": {
        "fraud_propensity":    0.35,
        "upcode_tendency":     0.25,
        "avg_bill_multiplier": 1.45,
        "weight":              0.08,
    },
    "extreme": {
        "fraud_propensity":    0.75,
        "upcode_tendency":     0.60,
        "avg_bill_multiplier": 1.90,
        "weight":              0.02,
    },
}
