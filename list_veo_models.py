import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)

try:
    for m in client.models.list():
        if "veo" in m.name.lower():
            print(f"FOUND_VEO_MODEL:{m.name}")
except Exception as e:
    print(f"Error: {e}")
