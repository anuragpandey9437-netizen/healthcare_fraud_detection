from config.llm import get_llm
from tools.patient_history_tool import patient_history_tool


def patient_agent(state):

    claim = state["claim"]

    history = patient_history_tool(claim["patient_id"])

    llm = get_llm()

    prompt = f"""
You are a healthcare fraud investigation AI.

Analyze the patient's medical history and claim diagnosis.

Patient History:
{history}

Claim Diagnosis:
{claim['diagnosis']}

Return the result in JSON format.

{{
  "history_consistent": true or false,
  "risk_level": "low | medium | high",
  "reason": "short explanation"
}}
"""

    result = llm.invoke(prompt)

    return {"patient_review": result.content}