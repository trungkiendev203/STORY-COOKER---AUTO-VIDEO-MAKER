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
except Exception as e:
    print(e.message)
