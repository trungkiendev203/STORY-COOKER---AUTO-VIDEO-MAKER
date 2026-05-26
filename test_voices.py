from vieneu import Vieneu
import os

# Configuration
TTS_API_URL_BASE = "http://localhost:23333"
TTS_MODEL_ID = "pnnbao-ump/VieNeu-TTS"

def try_connect(url):
    try:
        print(f"Connecting to {url}...")
        client = Vieneu(mode='remote', api_base=url, model_name=TTS_MODEL_ID)
        # Check if list_preset_voices works (actually connects)
        voices = client.list_preset_voices()
        return client, voices
    except Exception as e:
        print(f"  Failed: {e}")
        return None, None

try:
    client = None
    voices = None
    
    # Try /v1 first then root
    for url in [f"{TTS_API_URL_BASE}/v1", TTS_API_URL_BASE]:
        client, voices = try_connect(url)
        if client:
            print(f"✅ Connected successfully to {url}")
            break
            
    if not client:
        print("❌ Could not connect to TTS Server at any endpoint.")
        exit(1)
    
    print("\n--- Available Voices ---")
    for name, key in voices:
        print(f"- {name} (Key: {key})")
        
    print(f"\nDefault Voice: {client._default_voice}")

except Exception as e:
    print(f"Error: {e}")
