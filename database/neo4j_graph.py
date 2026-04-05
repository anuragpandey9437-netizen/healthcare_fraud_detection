from neo4j import GraphDatabase
from config.settings import NEO4J

driver = GraphDatabase.driver(
    NEO4J["uri"],
    auth=(NEO4J["user"], NEO4J["password"])
)

def run_query(query, params=None):

    with driver.session() as session:
        result = session.run(query, params)
        print("#####################",result)
        return [record.data() for record in result]