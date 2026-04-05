from sentence_transformers import SentenceTransformer
from database.postgres import get_connection
from config.settings import EMBEDDING_MODEL

model = SentenceTransformer(EMBEDDING_MODEL)

def embed_text(text):
    return model.encode(text).tolist()

def insert_guideline(disease, treatment, guideline):

    text = disease + " " + guideline

    vector = embed_text(text)

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT INTO medical_guidelines
        (disease, treatment, guideline, embedding)
        VALUES (%s,%s,%s,%s)
        """,
        (disease, treatment, guideline, vector)
    )

    conn.commit()
    cur.close()
    conn.close()