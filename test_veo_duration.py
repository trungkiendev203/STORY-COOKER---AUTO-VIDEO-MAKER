import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ.get('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

model = 'models/veo-3.1-fast-generate-preview'

for duration in [1, 2, 3, 4, 5, 8, 10]:
    print(f"\nTesting {model} with duration: {duration}s...")
    try:
        op = client.models.generate_videos(
            model=model,
            prompt='A futuristic city at night',
            config={'duration_seconds': duration}
        )
        print(f"✅ Success! Duration {duration}s works -> {op.name}")
    except Exception as e:
        print(f"❌ Failed: {str(e)[:300]}")
