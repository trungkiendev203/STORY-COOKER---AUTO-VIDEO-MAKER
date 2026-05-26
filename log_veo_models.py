import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)

with open("veo_models.txt", "w", encoding="utf-8") as f:
    for m in client.models.list():
        if "veo" in m.name.lower() or "video" in m.name.lower():
            f.write(f"{m.name}\n")
            print(f"Logged: {m.name}")
