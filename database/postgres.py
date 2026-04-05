import psycopg2
from config.settings import POSTGRES

def get_connection():
    return psycopg2.connect(
        host=POSTGRES["host"],
        database=POSTGRES["database"],
        user=POSTGRES["user"],
        password=POSTGRES["password"]
    )

def get_patient_history(patient_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT diagnosis FROM patient_history WHERE patient_id = %s",
        (patient_id,)
    )

    rows = cursor.fetchall()

    return [r[0] for r in rows]