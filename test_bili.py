import requests
import json
import urllib.parse
from bs4 import BeautifulSoup
import re

def search_bilibili(keyword):
    print(f"Searching for: {keyword}")
    url = f"https://search.bilibili.com/all?keyword={urllib.parse.quote(keyword)}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        # Extract window.__INITIAL_STATE__
        content = response.text
        match = re.search(r'window\.__INITIAL_STATE__=(.+?);\(function\(\)', content)
        if match:
            state_js = match.group(1)
            try:
                state = json.loads(state_js)
                
                # Check results
                video_list = state.get('videoData', [])
                if not video_list and 'flow' in state:
                    video_list = state.get('flow', {}).get('result', [])
                
                print(f"Found {len(video_list)} videos directly from state.")
                for v in video_list[:5]: # Show first 5
                    print(f"- {v.get('title', 'Unknown')} ({v.get('bvid', 'Unknown')})")
                    
            except json.JSONDecodeError:
                print("Could not parse JSON state.")
        else:
            print("INITIAL_STATE not found in HTML.")
            
    except Exception as e:
        print(f"Error scraping Bilibili: {e}")

if __name__ == "__main__":
    search_bilibili("cooking")
