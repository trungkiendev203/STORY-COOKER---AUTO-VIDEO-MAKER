import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ.get('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

models = [m.name for m in client.models.list() if 'video' in m.name.lower() or 'veo' in m.name.lower()]
print(f"Found Veo models: {models}")

working = []
for m in models:
    print(f"\nTesting {m}...")
    try:
        op = client.models.generate_videos(
            model=m,
            prompt='A futuristic city at night',
            config={'duration_seconds': 5}
        )
        print(f"✅ Success: {m} -> {op.name}")
        working.append(m)
    except Exception as e:
        print(f"❌ Failed {m}: {str(e)[:150]}")

print(f"\nWorking models on free tier: {working}")
