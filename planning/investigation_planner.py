from langgraph.prebuilt import create_tool_calling_agent
from langchain_core.tools import tool

from config.llm import get_llm

from tools.medical_guideline_tool import medical_guideline_tool
from tools.patient_history_tool import patient_history_tool
from tools.hospital_graph_tool import hospital_graph_tool


@tool
def medical_guideline_search(diagnosis: str):
    """Search medical guidelines for a diagnosis"""
    return medical_guideline_tool(diagnosis)


@tool
def patient_history(patient_id: str):
    """Retrieve patient medical history"""
    return patient_history_tool(patient_id)


@tool
def hospital_graph_analysis():
    """Analyze hospital fraud patterns"""
    return hospital_graph_tool()


def get_investigation_agent():
    llm = get_llm()

    tools = [
        medical_guideline_search,
        patient_history,
        hospital_graph_analysis
    ]

    # Correct function call
    agent = create_tool_calling_agent(
        llm=llm,
        tools=tools
    )

    return agent
