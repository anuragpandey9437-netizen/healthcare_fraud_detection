from database.neo4j_graph import run_query

def suspicious_hospitals():

    query = """
    MATCH (h:Hospital)-[:PERFORMED]->(p:Procedure)
    WITH h, count(p) as procedures
    WHERE procedures > 100
    RETURN h.name as hospital, procedures
    """
    
    return run_query(query)