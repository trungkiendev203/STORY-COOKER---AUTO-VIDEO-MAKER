import os
import time
import requests
from typing import Dict, Optional
import google.genai as genai
from google.genai import types

class VeoClient:
    """
    Wrapper for Google Veo API.
    Uses generate_videos() to submit, then manually polls via operations.get().
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY (Veo) not found")
        self.client = genai.Client(api_key=self.api_key)

    def generate_and_download(self, prompt: str, save_path: str, duration: int = 5, aspect_ratio: str = "16:9") -> str:
        """
        All-in-one: submit prompt, poll until done, download video.
        Returns path to saved video file.
        """
        # Sanitize aspect ratio (Veo 2.0 only supports 16:9 and 9:16)
        supported_ratios = ["16:9", "9:16"]
        if aspect_ratio not in supported_ratios:
            print(f"⚠️ [VeoAPI] Aspect ratio '{aspect_ratio}' not supported. Falling back to 16:9")
            aspect_ratio = "16:9"

        # Sanitize duration (Veo 2.0 supports 5 or 8 seconds)
        if duration not in [5, 8]:
            duration = 5

        print(f"🚀 [VeoAPI] Generating video with veo-3.1-fast-generate-preview...")
        print(f"   Prompt: {prompt[:80]}...")
        print(f"   Duration: Auto (Default 5s), Aspect: Auto")

        # 1. Submit job
        try:
            operation = self.client.models.generate_videos(
                model='models/veo-3.1-fast-generate-preview',
                prompt=prompt,
                config={
                    'aspect_ratio': aspect_ratio
                }
            )
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                raise Exception(
                    "QUOTA ERROR: Google Veo API currently strictly requires a paid account "
                    "(Billing Enabled) for video generation. Your Free Tier API Key "
                    "does not have video quota. Please enable billing in Google AI Studio."
                )
            raise e
        print(f"✅ [VeoAPI] Job submitted. Operation: {operation.name}")
        print(f"⏳ [VeoAPI] Polling for completion (this may take 2-5 minutes)...")

        # 2. Poll until done (max 10 minutes)
        # NOTE: operations.get() expects the operation OBJECT (not string name)
        # because internally the SDK calls .name on the parameter
        max_wait = 600
        poll_interval = 15
        start_time = time.time()

        while time.time() - start_time < max_wait:
            op = self.client.operations.get(operation)
            
            if op.done:
                if op.error:
                    raise Exception(f"Video generation failed: {op.error}")
                
                print(f"✅ [VeoAPI] Video generation completed!")
                return self._extract_and_save(op, save_path)
            
            elapsed = int(time.time() - start_time)
            print(f"   ⏳ Still generating... ({elapsed}s elapsed)")
            time.sleep(poll_interval)

        raise Exception("Video generation timed out after 10 minutes")

    def _extract_and_save(self, operation, save_path: str) -> str:
        """Extract video from completed operation and save to disk."""
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        
        # The operation response contains generated_videos
        # Try multiple ways to access the response data
        resp = operation.response if hasattr(operation, 'response') else None
        result = operation.result if hasattr(operation, 'result') else None
        
        # Try getting videos from different possible locations
        videos = None
        for source in [resp, result, operation]:
            if source is None:
                continue
            if hasattr(source, 'generated_videos') and source.generated_videos:
                videos = source.generated_videos
                break
            if isinstance(source, dict) and 'generated_videos' in source:
                videos = source['generated_videos']
                break
        
        if not videos:
            # Dump what we have for debugging
            op_dict = operation.to_json_dict() if hasattr(operation, 'to_json_dict') else str(operation)
            raise Exception(f"No video found in response. Operation data: {op_dict}")

        video = videos[0]
        
        # Try to get video bytes or URI
        # Case 1: video has a nested video object with bytes
        if hasattr(video, 'video') and video.video:
            vid = video.video
            if hasattr(vid, 'video_bytes') and vid.video_bytes:
                with open(save_path, 'wb') as f:
                    f.write(vid.video_bytes)
                print(f"✅ [VeoAPI] Video saved (from bytes): {save_path}")
                return save_path
            if hasattr(vid, 'uri') and vid.uri:
                return self._download_uri(vid.uri, save_path)
        
        # Case 2: video has direct video_uri
        if hasattr(video, 'video_uri') and video.video_uri:
            return self._download_uri(video.video_uri, save_path)
        
        # Case 3: dict-style access
        if isinstance(video, dict):
            uri = video.get('video_uri') or (video.get('video', {}) or {}).get('uri')
            if uri:
                return self._download_uri(uri, save_path)

        # Dump video object for debugging
        video_info = video.to_json_dict() if hasattr(video, 'to_json_dict') else str(video)
        raise Exception(f"Could not extract video data. Video object: {video_info}")

    def _download_uri(self, uri: str, save_path: str) -> str:
        """Download video from URI to local path (with API key auth)."""
        print(f"📥 [VeoAPI] Downloading video...")
        # Google API download URLs require API key authentication
        separator = '&' if '?' in uri else '?'
        authed_uri = f"{uri}{separator}key={self.api_key}"
        resp = requests.get(authed_uri, stream=True)
        resp.raise_for_status()
        with open(save_path, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"✅ [VeoAPI] Video saved: {save_path}")
        return save_path
