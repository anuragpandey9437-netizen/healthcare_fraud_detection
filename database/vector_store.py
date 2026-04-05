from database.postgres import get_connection

def vector_similarity_search(vector):

    conn = get_connection()
    cur = conn.cursor()

    # Convert python list → pgvector string
    vector_str = "[" + ",".join(map(str, vector)) + "]"

    cur.execute(
        """
        SELECT guideline, treatment
        FROM medical_guidelines
        ORDER BY embedding <-> %s::vector
        LIMIT 5
        """,
        (vector_str,)
    )

    rows = cur.fetchall()

    cur.close()
    conn.close()

    return rows