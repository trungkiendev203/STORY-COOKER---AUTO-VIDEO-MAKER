import requests

base_url = "http://127.0.0.1:23333"
endpoints = [
    "/",
    "/v1",
    "/voices",
    "/v1/voices",
    "/tts",
    "/v1/tts",
    "/docs",
    "/openapi.json",
    "/health",
    "/v1/models",
    "/v1/tts/voices"
]

print(f"Probing {base_url}...")
for ep in endpoints:
    url = f"{base_url}{ep}"
    try:
        resp = requests.get(url, timeout=2)
        print(f"GET {ep:15} -> {resp.status_code}")
        if resp.status_code == 200:
            print(f"   [OK] Found active endpoint!")
            try:
                print(f"   Response: {str(resp.json())[:100]}...")
            except:
                print(f"   Response (text): {resp.text[:100]}...")
    except Exception as e:
        print(f"GET {ep:15} -> Error: {e}")
