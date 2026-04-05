from config.llm import get_llm
import json


def fraud_judge_agent(state):

    medical_review = state.get("medical_review")
    patient_review = state.get("patient_review")
    hospital_review = state.get("hospital_review")

    llm = get_llm()

    prompt = f"""
You are a healthcare fraud detection AI.

Based on the following reports determine fraud risk.

Medical Review:
{medical_review}

Patient Review:
{patient_review}

Hospital Review:
{hospital_review}

Return the final decision in JSON format.

{{
 "fraud_score": number between 0 and 100,
 "decision": "approve | investigate | reject",
 "reasons": ["list of reasons"]
}}
"""

    result = llm.invoke(prompt)

    return {"final_decision": json.loads(result.content)}