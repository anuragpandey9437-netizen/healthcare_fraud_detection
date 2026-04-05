from langgraph.graph import StateGraph, END
from typing import TypedDict

from agents.medical_agent import medical_agent
from agents.patient_agent import patient_agent
from agents.hospital_agent import hospital_agent
from agents.fraud_judge_agent import fraud_judge_agent


class FraudState(TypedDict, total=False):
    claim: dict
    medical_review: dict
    patient_review: dict
    hospital_review: dict
    final_decision: dict


def build_fraud_graph():

    builder = StateGraph(FraudState)

    builder.add_node("medical_review", medical_agent)
    builder.add_node("patient_review", patient_agent)
    builder.add_node("hospital_review", hospital_agent)
    builder.add_node("fraud_judge", fraud_judge_agent)

    # START → parallel agents
    builder.set_entry_point("medical_review")
    builder.set_entry_point("patient_review")
    builder.set_entry_point("hospital_review")

    # All agents → fraud judge
    builder.add_edge("medical_review", "fraud_judge")
    builder.add_edge("patient_review", "fraud_judge")
    builder.add_edge("hospital_review", "fraud_judge")

    builder.add_edge("fraud_judge", END)

    return builder.compile()