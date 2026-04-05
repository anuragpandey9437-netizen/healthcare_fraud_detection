from database.postgres import get_connection

def policy_check(policy_id):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT waiting_period, status
        FROM policies
        WHERE policy_id = %s
        """,
        (policy_id,)
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    if not row:
        return {"score":20,"reason":"policy missing"}

    waiting, status = row

    if status != "active":
        return {"score":30,"reason":"policy inactive"}

    return {"score":0}