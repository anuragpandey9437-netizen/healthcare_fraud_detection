from vector.guideline_search import search_guidelines

def medical_guideline_tool(diagnosis):

    guidelines = search_guidelines(diagnosis)

    return guidelines