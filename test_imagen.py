"""Find which image-capable models are available on current API key."""
import os
from dotenv import load_dotenv
load_dotenv()

import google.genai as genai

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY", ""))

print("=== Available models that support generateContent or images ===\n")
for m in client.models.list():
    name = m.name
    # Filter for relevant models
    if any(x in name.lower() for x in ['imagen', 'gemini-2', 'flash', 'pro']):
        supported = getattr(m, 'supported_actions', []) or []
        print(f"  {name}")
        print(f"    supported_actions: {supported}")
        print()
