from typing import TypedDict


class FraudState(TypedDict):
    claim: dict
    medical_review: str
    patient_review: str
    hospital_review: str
    final_decision: str