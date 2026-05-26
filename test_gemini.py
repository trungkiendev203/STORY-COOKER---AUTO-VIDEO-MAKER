import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

try:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model='gemini-flash-latest',
        contents="Hello, identify yourself."
    )
    print(f"✅ Success: {response.text}")
except Exception as e:
    print(f"❌ Error: {e}")
