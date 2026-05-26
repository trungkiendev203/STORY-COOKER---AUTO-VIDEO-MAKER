import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ.get('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

try:
    op = client.models.generate_videos(
        model='models/veo-3.1-fast-generate-preview',
        prompt='A cat playing piano',
        config={'aspect_ratio': '9:16'}
    )
    print("Success 9:16")
except Exception as e:
    print(f"Failed 9:16: {e}")
