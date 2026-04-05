from agents.investigation_agent import get_investigation_agent


def run_agentic_pipeline(claim):

    agent = get_investigation_agent()

    prompt = f"""
Investigate this healthcare claim for possible fraud.

Claim:
{claim}

Use available tools if necessary and provide reasoning.
"""

    result = agent.invoke(
        {"messages": [{"role": "user", "content": prompt}]}
    )

    return result