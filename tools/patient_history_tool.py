from database.postgres import get_patient_history

def patient_history_tool(patient_id):

    history = get_patient_history(patient_id)

    return history