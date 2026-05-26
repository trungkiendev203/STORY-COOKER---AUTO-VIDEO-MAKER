import os
import google.genai as genai
import json
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.environ.get('GEMINI_API_KEY'))

try:
    op = client.models.generate_videos(
        model='models/veo-3.1-fast-generate-preview',
        prompt='test'
    )
    print("Success")
except Exception as e:
    if hasattr(e, 'resp') and hasattr(e.resp, 'json'):
        print(json.dumps(e.resp.json(), indent=2))
    else:
        print(e)
