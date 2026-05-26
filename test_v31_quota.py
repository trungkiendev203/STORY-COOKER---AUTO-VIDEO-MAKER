import os
import google.genai as genai
from dotenv import load_dotenv
import json

load_dotenv()
api_key = os.environ.get('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

try:
    op = client.models.generate_videos(
        model='models/veo-3.1-fast-generate-preview',
        prompt='test',
        config={'duration_seconds': 5}
    )
    print("Success")
except Exception as e:
    if hasattr(e, 'message'):
        print(f"Message: {e.message}")
    if hasattr(e, 'resp') and hasattr(e.resp, 'json'):
        print(f"JSON Output: {json.dumps(e.resp.json(), indent=2)}")
    else:
        print(f"Raw: {e}")
