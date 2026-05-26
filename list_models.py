import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

try:
    client = genai.Client(api_key=api_key)
    models = client.models.list()
    found_veo = False
    for m in models:
        if "veo" in m.name.lower() or "video" in m.name.lower():
            print(f"✅ Found Video Model: {m.name}")
            print(f"   Actions: {m.supported_actions}")
            found_veo = True
    
    if not found_veo:
        print("❌ No 'veo' or 'video' models found in your model list.")
        # List first 10 models for context
        print("\nFirst 10 models available:")
        for i, m in enumerate(models):
            if i >= 10: break
            print(f"- {m.name}")
except Exception as e:
    print(f"❌ Error: {e}")
