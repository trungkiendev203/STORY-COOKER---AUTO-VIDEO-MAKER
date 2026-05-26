import google.genai as genai
import inspect

client = genai.Client(api_key="dummy")
print("Full Signature of generate_videos:")
sig = inspect.signature(client.models.generate_videos)
for name, param in sig.parameters.items():
    print(f"  {name}: {param.annotation}")
