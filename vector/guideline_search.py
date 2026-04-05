from sentence_transformers import SentenceTransformer
from config.settings import EMBEDDING_MODEL
from database.vector_store import vector_similarity_search

model = SentenceTransformer(EMBEDDING_MODEL)

def search_guidelines(query):

    vector = model.encode(query).tolist()

    results = vector_similarity_search(vector)

    print("######################333",results);
    return results