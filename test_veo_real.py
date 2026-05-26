import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)

model_name = 'models/veo-2.0-generate-001'

try:
    operation = client.models.generate_videos(
        model=model_name,
        prompt="A calm sunset over a lake.",
        config={
            'duration_seconds': 5,
            'aspect_ratio': "16:9"
        }
    )
    print(f"✅ Success with config! Operation name: {operation.name}")
except Exception as e:
    print(f"❌ Failed with config: {e}")
