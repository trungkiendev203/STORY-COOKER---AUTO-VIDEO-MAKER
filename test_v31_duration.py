import os
import google.genai as genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ.get('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

print("Testing veo-3.1 without config...")
try:
    op = client.models.generate_videos(
        model='models/veo-3.1-fast-generate-preview',
        prompt='A cat playing piano'
    )
    print("Success")
except Exception as e:
    print(f"Failed: {e}")
