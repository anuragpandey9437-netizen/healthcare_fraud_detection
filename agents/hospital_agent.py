from config.llm import get_llm
from tools.hospital_graph_tool import hospital_graph_tool


def hospital_agent(state):

    claim = state["claim"]
    hospital_id = claim.get("hospital_id")

    # If hospital_id missing → return safe output
    if not hospital_id:
        print("$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$44",claim)
        return {
            "hospital_review": {
                "hospital_risk": "unknown",
                "fraud_pattern_detected": False,
                "reason": "hospital_id missing in claim"
            }
        }

    hospital_data = hospital_graph_tool(hospital_id)

    llm = get_llm()

    prompt = f"""
You are a healthcare fraud detection AI.

Analyze hospital activity and detect suspicious fraud patterns.

Hospital Data:
{hospital_data}

Claim Diagnosis:
{claim['diagnosis']}

Return the result in JSON format.

{{
  "hospital_risk": "low | medium | high",
  "fraud_pattern_detected": true or false,
  "reason": "short explanation"
}}
"""

    result = llm.invoke(prompt)

    return {"hospital_review": result.content}