import os
from dotenv import load_dotenv

load_dotenv()

from core.ai_provider import get_text_completion

try:
    print("Testing DeepSeek via ai_provider...")
    prompt = "Translate to Vietnamese: Hello, how are you today?"
    response = get_text_completion(
        prompt=prompt,
        provider="deepseek",
        max_retries=1
    )
    print("Response:", response)
    print("✅ DeepSeek API setup appears correct.")
except Exception as e:
    print("❌ Error:", e)
