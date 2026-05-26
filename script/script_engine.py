import os
import json
import time
from typing import List, Dict, Optional
import google.genai as genai
from google.genai import types

class ScriptEngine:
    """
    Handles script generation and breakdown into structured scenes.
    Ensures exactly 2 scenes per script.
    """
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found")
        self.client = genai.Client(api_key=self.api_key)

    def generate_script(self, idea: str, genre: str = "Đời thường", word_count: int = 800) -> str:
        """Original script generation logic."""
        prompt = f"Viết kịch bản truyện audio từ ý tưởng: {idea}. Thể loại: {genre}. Độ dài: {word_count} từ. " \
                 f"Tên nhân vật Trung Quốc. Không mô tả hành động trong ngoặc."
        response = self.client.models.generate_content(
            model='gemini-flash-latest',
            contents=prompt
        )
        return response.text.strip()

    def breakdown_to_scenes(self, script: str) -> List[Dict]:
        """
        Splits a script into exactly 2 scenes.
        Returns a list of scene objects with narration, action, mood, duration_target.
        """
        prompt = f"""
        Chia kịch bản sau thành chính xác 2 cảnh phim.
        Mỗi cảnh phải có:
        - narration (lời thuyết minh tiếng Việt)
        - action (mô tả HÌNH ẢNH trực quan để tạo video AI, PHẢI BẰNG TIẾNG ANH)
        - mood (không khí cảnh phim, tiếng Anh)
        - duration_target (số giây, mặc định 5)

        QUY TẮC QUAN TRỌNG cho trường "action":
        1. PHẢI viết bằng tiếng Anh
        2. Chỉ mô tả hình ảnh, cảnh quan, chuyển động nhân vật
        3. KHÔNG dùng từ bạo lực: kill, fight, attack, blood, sword, weapon, gun, die, death, murder, stab, slash, wound, hurt, destroy, explode, battle
        4. Thay thế bằng mô tả trung tính: "person standing", "dramatic pose", "intense expression", "running through forest", "looking at the horizon"
        5. Tập trung vào cảm xúc, phong cảnh, ánh sáng, không khí

        KỊCH BẢN:
        {script}

        Trả về kết quả dưới dạng JSON array:
        [
          {{
            "narration": "lời thuyết minh tiếng Việt...",
            "action": "English visual description only, no violence...",
            "mood": "cinematic mood in English...",
            "duration_target": 5
          }},
          ...
        ]
        """
        
        attempt = 0
        while attempt < 3:
            try:
                response = self.client.models.generate_content(
                    model='gemini-flash-latest',
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type='application/json'
                    )
                )
                text = response.text.strip()
                if text.startswith("```"):
                    lines = text.splitlines()
                    if lines[0].startswith("```"):
                        lines = lines[1:]
                    if lines and lines[-1].startswith("```"):
                        lines = lines[:-1]
                    text = "\n".join(lines).strip()
                
                scenes = json.loads(text)
                
                # Validation: exactly 2 scenes
                if len(scenes) == 2:
                    return scenes
                
                print(f"⚠️ Validation failed: {len(scenes)} scenes. Retrying...")
            except Exception as e:
                print(f"⚠️ Error breaking down scenes: {e}. Retrying...")
            
            attempt += 1
            time.sleep(2)
            
        raise Exception("Failed to break down script into 2 scenes after 3 attempts.")
