import requests
import json
import base64
import os

url = 'http://127.0.0.1:23333/v1/audio/speech'

def test_api():
    headers = {'Content-Type': 'application/json'}
    
    # We need to know how to pass ref_audio and ref_text to /v1/audio/speech
    # Usually it's in the extra fields or voice parameter, or maybe the API doesn't support cloning via REST?
    # Let's check OpenAPI schema if possible
    try:
        resp = requests.get('http://127.0.0.1:23333/openapi.json')
        if resp.status_code == 200:
            schema = resp.json()
            with open('openapi_schema.json', 'w') as f:
                json.dump(schema, f, indent=2)
            print("Saved openapi_schema.json")
    except Exception as e:
        print("Could not get openapi.json:", e)

if __name__ == '__main__':
    test_api()
