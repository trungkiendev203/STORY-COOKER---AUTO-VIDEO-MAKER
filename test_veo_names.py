import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)

model_names = ['veo-2.0-v-alpha', 'models/veo-2.0-v-alpha']

for name in model_names:
    print(f"\n--- Testing model name: {name} ---")
    try:
        operation = client.models.generate_videos(
            model=name,
            prompt="A calm sunset over a lake.",
            config={'duration_seconds': 5}
        )
        print(f"✅ Success with {name}! Operation: {operation.name}")
        # If success, we can stop
        break
    except Exception as e:
        print(f"❌ Failed with {name}: {e}")

print("\nListing all models again to be sure:")
try:
    for m in client.models.list():
        if "veo" in m.name.lower():
            print(f"- {m.name} (Actions: {m.supported_actions})")
except Exception as e:
    print(f"Error listing: {e}")
