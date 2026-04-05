import json

def parse_json(text):

    try:
        return json.loads(text)
    except:
        return {"score":0,"reason":"parse_error"}