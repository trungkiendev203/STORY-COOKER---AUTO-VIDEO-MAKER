import os
import google.genai as genai
from dotenv import load_dotenv

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

print("Submitting test video...")
try:
    operation = client.models.generate_videos(
        model='models/veo-2.0-generate-001',
        prompt="A calm sunset over a lake.",
        config={
            'duration_seconds': 5,
            'aspect_ratio': '16:9'
        }
    )
except Exception as e:
    print(f"Submit failed (probably rate limited): {e}")
    print("Creating a dummy test with operations.get instead...")
    # We'll just inspect the class
    import sys
    sys.exit(0)

with open("op_inspect.txt", "w") as f:
    f.write(f"type: {type(operation)}\n")
    f.write(f"name: {operation.name}\n")
    attrs = [a for a in dir(operation) if not a.startswith('_')]
    f.write(f"attrs: {attrs}\n")
    f.write(f"result type: {type(operation.result)}\n")
    f.write(f"result value: {repr(operation.result)}\n")
    if hasattr(operation, 'done'):
        f.write(f"done: {operation.done}\n")
    
    # Check operations.get
    import inspect
    sig = inspect.signature(client.operations.get)
    f.write(f"\noperations.get sig: {sig}\n")
    for p_name, p in sig.parameters.items():
        f.write(f"  param '{p_name}': kind={p.kind.name}\n")

print("Wrote to op_inspect.txt")
