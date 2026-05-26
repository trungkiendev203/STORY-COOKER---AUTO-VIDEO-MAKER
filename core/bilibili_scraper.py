import os
import re
import math
import subprocess
import threading
from typing import List, Dict, Callable
import urllib.request
import urllib.parse
import json

class BilibiliScraper:
    """
    Core module for interacting with Bilibili's public search API
    and downloading videos using yt-dlp.
    """
    def __init__(self, download_dir: str):
        self.download_dir = download_dir
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir, exist_ok=True)
            
    def search_videos(self, keyword: str, page: int = 1, page_size: int = 20) -> Dict:
        """
        Search for videos on Bilibili using their public API.
        Returns a dictionary with 'videos' list and 'total' count.
        """
        url = f"https://api.bilibili.com/x/web-interface/search/all/v2?keyword={urllib.parse.quote(keyword)}&page={page}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': 'https://search.bilibili.com/'
        }
        
        req = urllib.request.Request(url, headers=headers)
        
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status != 200:
                    raise Exception(f"HTTP Error: {response.status}")
                    
                data = json.loads(response.read().decode('utf-8'))
                
                if data.get('code') != 0:
                    raise Exception(f"API Error: {data.get('message', 'Unknown')}")
                    
                results = []
                total_items = 0
                
                # Bilibili's v2 search groups results by type
                for group in data.get('data', {}).get('result', []):
                    if group.get('result_type') == 'video':
                        video_list = group.get('data', [])
                        
                        for v in video_list:
                            # Clean up title (API returns HTML markers like <em class=\"keyword\">)
                            raw_title = v.get('title', '')
                            clean_title = re.sub(r'<[^>]+>', '', raw_title).replace('&quot;', '"').replace('&amp;', '&')
                            
                            # Format duration (e.g. "03:45")
                            duration = v.get('duration', '')
                            
                            # Format views
                            views = v.get('play', 0)
                            if isinstance(views, int):
                                if views >= 10000:
                                    views_str = f"{views/10000:.1f}W"
                                else:
                                    views_str = str(views)
                            else:
                                views_str = str(views)
                                
                            results.append({
                                'bvid': v.get('bvid', ''),
                                'title': clean_title,
                                'author': v.get('author', ''),
                                'url': v.get('arcurl', ''),
                                'thumbnail': "https:" + v.get('pic', '') if v.get('pic') and not v.get('pic').startswith('http') else v.get('pic', ''),
                                'duration': duration,
                                'views': views_str,
                                'date': v.get('pubdate', 0) # Unix timestamp
                            })
                            
                return {
                    'videos': results,
                    'total': len(results) # The API doesn't always provide accurate total pages for v2 easily, so we just return what we found.
                }
                
        except Exception as e:
            raise Exception(f"Search failed: {str(e)}")

    def download_video(self, bvid: str, url: str, on_progress: Callable[[float, str], None] = None) -> str:
        """
        Download a video using yt-dlp.
        Returns the path to the downloaded file.
        on_progress is a callback taking (progress_percent_0_to_100, status_text)
        """
        # Ensure yt-dlp is available
        try:
            subprocess.run(["yt-dlp", "--version"], capture_output=True, check=True)
        except Exception:
            raise Exception("yt-dlp is not installed or not in PATH. Please run 'pip install yt-dlp'.")
            
        output_template = os.path.join(self.download_dir, f"{bvid}_%(title).60s.%(ext)s")
        
        # Build command: best quality video+audio into mp4
        # NOTE: Bilibili dùng DASH streams nên audio có thể là m4a hoặc mp4a.
        # Format selector linh hoạt: ưu tiên best video + best audio (bất kể ext),
        # fallback sang best có sẵn. Tránh fallback "best[ext=mp4]" vì đó thường là video-only.
        cmd = [
            "yt-dlp",
            "-f", "bestvideo+bestaudio/best",
            "--merge-output-format", "mp4",
            "-o", output_template,
            "--trim-filenames", "80",  # Prevent WinError 206: filename too long
            "--newline", # Important for parsing output line by line
            url
        ]
        
        if on_progress:
            on_progress(0.0, "Starting download...")
            
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            encoding='utf-8',
            errors='replace'
        )
        
        final_file = None
        
        for line in process.stdout:
            line = line.strip()
            
            # Typical yt-dlp progress line: [download]  15.3% of 50.00MiB at  1.23MiB/s ETA 00:30
            if "[download]" in line and "%" in line:
                try:
                    # Parse percentage
                    pct_match = re.search(r'([\d\.]+)%', line)
                    if pct_match:
                        percent = float(pct_match.group(1))
                        if on_progress:
                            on_progress(percent, f"Downloading: {percent:.1f}%")
                except Exception:
                    pass
            
            # Capture final merged filename
            # [Merger] Merging formats into "C:\path\to\file.mp4"
            if "[Merger] Merging formats into" in line:
                path_match = re.search(r'into "([^"]+)"', line)
                if path_match:
                    final_file = path_match.group(1)
            
            # Simple fallback if no merge happened (just single file downloaded)
            # [download] Destination: C:\path\to\file.mp4
            if "[download] Destination:" in line:
                path_match = re.search(r'Destination:\s*(.+)$', line)
                if path_match:
                    final_file = path_match.group(1).strip()
                    
        process.wait()
        
        if process.returncode != 0:
            raise Exception(f"yt-dlp failed with exit code {process.returncode}")
            
        if final_file and os.path.exists(final_file):
            if on_progress:
                on_progress(100.0, "Download complete!")
            return final_file
            
        # If we couldn't parse the filename, try to find the most recent file matching the BVID
        for f in os.listdir(self.download_dir):
            if f.startswith(bvid) and f.endswith(".mp4"):
                if on_progress:
                    on_progress(100.0, "Download complete!")
                return os.path.join(self.download_dir, f)
                
        raise Exception("Download finished but couldn't locate the output file.")

