from langchain_openai import ChatOpenAI
from config.settings import OPENAI_API_KEY

import os
from langchain_openai import ChatOpenAI

def get_llm():

    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY environment variable not set")

    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        api_key=OPENAI_API_KEY,
        model_kwargs={"response_format": {"type": "json_object"}}
    )

    return llm
