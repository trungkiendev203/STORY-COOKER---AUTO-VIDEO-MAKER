import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.environ.get('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

for d in [4, 5, 8]:
    print(f"Testing veo-3.1 with duration {d}...")
    try:
        op = client.models.generate_videos(
            model='models/veo-3.1-fast-generate-preview',
            prompt='A cat',
            config={'duration_seconds': d}
        )
        print(f"✅ Success -> {op.name}")
    except Exception as e:
        print(f"❌ Failed: {e.message if hasattr(e, 'message') else str(e)}")
