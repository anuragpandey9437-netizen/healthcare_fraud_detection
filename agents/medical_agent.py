from config.llm import get_llm
from tools.medical_guideline_tool import medical_guideline_tool


def medical_agent(state):

    claim = state["claim"]

    diagnosis = claim["diagnosis"]

    guideline = medical_guideline_tool(diagnosis)

    llm = get_llm()

    prompt = f"""
    You are a medical fraud investigation AI.

    Analyze the claim and respond in JSON.

    Diagnosis: {diagnosis}
    Procedure: {claim['procedure']}

    Guideline:
    {guideline}

    Return JSON with:

    {{
    "medical_necessity": "necessary | suspicious",
    "reason": "short explanation"
    }}
    """

    result = llm.invoke(prompt)

    return {"medical_review": result.content}