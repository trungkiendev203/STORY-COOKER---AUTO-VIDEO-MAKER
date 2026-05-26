import requests

def probe(port):
    base_url = f"http://127.0.0.1:{port}"
    print(f"--- Probing {base_url} ---")
    endpoints = ["/", "/v1", "/voices", "/v1/voices", "/tts", "/v1/tts", "/docs", "/v1/audio/speech", "/v1/models"]
    for ep in endpoints:
        url = f"{base_url}{ep}"
        try:
            resp = requests.get(url, timeout=1)
            print(f"GET {ep:15} -> {resp.status_code}")
        except Exception as e:
            print(f"GET {ep:15} -> {type(e).__name__}")

probe(23333)
probe(23334)
