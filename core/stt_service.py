"""
STORY COOKER - Speech-to-Text Service
Trích xuất và nhận diện giọng nói từ audio/video sử dụng AI (Gemini hoặc OpenAI)
"""
import os
import json
import time
import subprocess
import re
from dataclasses import dataclass, asdict
from typing import List, Optional, Callable
from pathlib import Path

from core.ai_provider import get_provider_config, transcribe_audio_openai


@dataclass
class Segment:
    """Một đoạn transcript với timestamp"""
    start: float       # seconds
    end: float          # seconds
    text: str
    language: str = ""  # auto-detected


class STTService:
    """
    Speech-to-Text service sử dụng AI (Gemini hoặc OpenAI).
    
    Hỗ trợ:
    - Gemini: Upload audio trực tiếp lên Gemini
    - OpenAI: Whisper API cloud
    - Fallback: Whisper local
    - Auto-chunk audio dài (>20MB)
    - Parse transcript với timestamp chính xác
    """
    
    MAX_UPLOAD_MB = 19  # Safe limit dưới 20MB (Gemini)
    OPENAI_MAX_MB = 24  # OpenAI Whisper limit 25MB
    CHUNK_DURATION_SEC = 600  # 10 phút mỗi chunk
    
    # Model cho STT Gemini — dùng alias ổn định để tránh 404
    MODELS = [
        'gemini-2.0-flash',          # Primary (hỗ trợ audio upload)
        'gemini-flash-latest',        # Stable alias fallback
    ]
    
    def __init__(self, api_key: Optional[str] = None, provider: Optional[str] = None):
        cfg = get_provider_config()
        # Ưu tiên STT provider cụ thể, nếu không truyền thì dùng config
        self.provider = provider or cfg.get("stt_provider", "local")
        
        # Chỉ kiểm tra API key nếu KHÔNG dùng local
        if self.provider != "local":
            if api_key:
                self.api_key = api_key
            else:
                self.api_key = cfg.get("openai_key") if self.provider == "openai" else cfg.get("gemini_key")
            
            if not self.api_key:
                provider_name = "OpenAI" if self.provider == "openai" else "Gemini"
                raise ValueError(f"Thiếu API key cho {provider_name} STT!")
        else:
            self.api_key = None
        
        # Only init Gemini client when needed
        self._gemini_client = None
    
    def extract_audio(self, video_path: str, output_path: str = None,
                      progress_callback: Callable = None) -> str:
        """
        Trích xuất audio từ video bằng FFmpeg.
        
        Returns:
            Path tới file audio WAV
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video không tồn tại: {video_path}")
        
        if output_path is None:
            base = os.path.splitext(video_path)[0]
            output_path = f"{base}_audio.wav"
        
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        
        if progress_callback:
            progress_callback("Đang trích xuất audio từ video...")
        
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vn",                    # no video
            "-acodec", "pcm_s16le",   # PCM 16-bit
            "-ar", "16000",           # 16kHz (tốt cho STT)
            "-ac", "1",               # mono
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg extract audio thất bại: {result.stderr[:500]}")
        
        if not os.path.exists(output_path):
            raise RuntimeError("FFmpeg không tạo được file audio!")
        
        return output_path
    
    def _get_audio_duration(self, audio_path: str) -> float:
        """Lấy thời lượng audio bằng ffprobe"""
        cmd = [
            "ffprobe", "-v", "quiet",
            "-show_entries", "format=duration",
            "-of", "json",
            audio_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode == 0:
            info = json.loads(result.stdout)
            return float(info["format"]["duration"])
        return 0.0
    
    def _split_audio_chunks(self, audio_path: str, chunk_duration: int = None) -> List[str]:
        """
        Chia audio thành chunks nếu file quá lớn.
        
        Returns:
            List paths tới các chunk files
        """
        if chunk_duration is None:
            chunk_duration = self.CHUNK_DURATION_SEC
        
        file_size_mb = os.path.getsize(audio_path) / (1024 * 1024)
        
        if file_size_mb <= self.MAX_UPLOAD_MB:
            return [audio_path]
        
        # Cần chia chunks
        duration = self._get_audio_duration(audio_path)
        chunks = []
        start = 0.0
        chunk_idx = 0
        
        base = os.path.splitext(audio_path)[0]
        
        while start < duration:
            chunk_path = f"{base}_chunk{chunk_idx:03d}.wav"
            end = min(start + chunk_duration, duration)
            
            cmd = [
                "ffmpeg", "-y",
                "-i", audio_path,
                "-ss", str(start),
                "-t", str(end - start),
                "-acodec", "pcm_s16le",
                "-ar", "16000",
                "-ac", "1",
                chunk_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode == 0 and os.path.exists(chunk_path):
                chunks.append(chunk_path)
            
            start = end
            chunk_idx += 1
        
        return chunks
    
    def transcribe(self, audio_path: str, 
                   progress_callback: Callable = None) -> List[Segment]:
        """
        Transcribe audio thành text với timestamps.
        Luôn ưu tiên dùng Gemini API (tốc độ cao). Nếu Gemini lỗi hoặc trả về rỗng,
        Rớt thẳng xuống Whisper Local. Không thử đi thử lại mất thời gian.
        """
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio không tồn tại: {audio_path}")
            
        from config import GEMINI_MODEL
        chunks = self._split_audio_chunks(audio_path)
        all_segments = []
        chunk_offset = 0.0
        
        for i, chunk_path in enumerate(chunks):
            chunk_duration = self._get_audio_duration(chunk_path)
            
            # 1. Thử dùng Gemini (1-Shot)
            if progress_callback:
                progress_callback(f"Đang nhận diện giọng nói (Gemini API)... ({i+1}/{len(chunks)})")
            
            try:
                segments = self._transcribe_chunk_once(chunk_path, chunk_offset, GEMINI_MODEL)
                if not segments:
                    raise Exception("Kết quả Gemini trả về rỗng")
                all_segments.extend(segments)
                print(f"✅ Gemini STT thành công chunk {i+1}")
            except Exception as e:
                # 2. Ngã về Whisper Local ngay lập tức nếu lỗi
                print(f"⚠️ Gemini STT thất bại ({e}). Chuyển sang Whisper Local...")
                if progress_callback:
                    progress_callback(f"Đang nhận diện giọng nói (Whisper Local)... ({i+1}/{len(chunks)})")
                fallback_segs = self._transcribe_whisper_fallback(chunk_path, chunk_offset)
                all_segments.extend(fallback_segs)
                
            chunk_offset += chunk_duration
            
        # Cleanup temp chunks
        if len(chunks) > 1:
            for chunk_path in chunks:
                if chunk_path != audio_path and os.path.exists(chunk_path):
                    try: os.remove(chunk_path)
                    except: pass
                    
        # Post-processing: split any oversized segments (>6s)
        return self._split_long_segments(all_segments, max_duration=6.0)

    def _transcribe_chunk_once(self, audio_path: str, time_offset: float, model_name: str) -> List[Segment]:
        """Gọi API Gemini 1 lần duy nhất, không rườm rà retry."""
        client = self._get_gemini_client()
        uploaded_file = client.files.upload(file=audio_path)
        
        prompt = """Bạn là chuyên gia nhận diện giọng nói. Hãy transcribe CHÍNH XÁC toàn bộ nội dung audio này.

YÊU CẦU QUAN TRỌNG:
1. Transcribe TỪNG CÂU NGẮN với timestamp chính xác (giây)
2. Giữ nguyên ngôn ngữ gốc, KHÔNG dịch
3. Auto-detect ngôn ngữ đang nói
4. **MỖI SEGMENT TỐI ĐA 5 GIÂY** - KHÔNG ĐƯỢC gộp nhiều câu thành 1 segment dài
5. Nếu 1 câu dài > 5 giây, TÁCH thành nhiều segment nhỏ tại dấu phẩy hoặc chỗ ngắt nhịp
6. Mỗi segment chỉ chứa 1 ý/1 mệnh đề ngắn

Trả về CHÍNH XÁC format JSON (không thêm markdown):
[
  {"start": 0.0, "end": 2.5, "text": "first short phrase", "language": "en"},
  {"start": 2.5, "end": 4.8, "text": "next short phrase", "language": "en"}
]

CHÚ Ý:
- start/end là số giây (float)
- Đảm bảo không bỏ sót bất kỳ câu nói nào
- Timestamp phải liên tục và chính xác
- TUYỆT ĐỐI KHÔNG tạo segment dài hơn 5 giây
- Nếu có nhiều ngôn ngữ, ghi đúng language cho từng câu
- Ưu tiên nhiều segment ngắn hơn là ít segment dài"""

        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[uploaded_file, prompt],
                config={
                    'max_output_tokens': 8192,
                    'temperature': 0.1,
                }
            )

            if not response or not response.text:
                raise Exception("Không có response text")

            return self._parse_transcript_response(response.text, time_offset)
        finally:
            try: client.files.delete(name=uploaded_file.name)
            except: pass
    
    def _transcribe_whisper_fallback(self, audio_path: str, 
                                      time_offset: float = 0.0) -> List[Segment]:
        """
        Fallback STT dùng Whisper local khi cả 2 provider đều bị rate limit.
        Chạy offline, không cần API key, không giới hạn.
        """
        try:
            import whisper
            import torch
        except ImportError:
            print("⚠️ Whisper chưa cài. Chạy: pip install openai-whisper")
            return []
        
        # Auto-detect GPU
        device = "cuda" if torch.cuda.is_available() else "cpu"
        device_label = "GPU 🚀" if device == "cuda" else "CPU"
        
        # Cache model trong instance để không load lại mỗi chunk
        if not hasattr(self, '_whisper_model') or self._whisper_model is None:
            print(f"🎙️ Whisper đang tải model lần đầu trên {device_label}...")
            # 'tiny' là model nhỏ gọn sơ cấp trần (~39MB), cho tốc độ xé gió
            self._whisper_model = whisper.load_model("tiny", device=device)
        else:
            print(f"🎙️ Whisper đang nhận diện giọng nói trên {device_label}...")
        
        model = self._whisper_model
        
        # Thêm fp16=True nếu xài GPU để chạy nhanh hơn (half-precision)
        use_fp16 = device == "cuda"
        
        result = model.transcribe(
            audio_path,
            word_timestamps=True,
            verbose=False,
            temperature=0.0,
            fp16=use_fp16
        )
        
        segments = []
        for seg in result.get("segments", []):
            start = float(seg["start"]) + time_offset
            end = float(seg["end"]) + time_offset
            text = seg["text"].strip()
            lang = result.get("language", "unknown")
            
            if not text:
                continue
            
            # Tách segment dài thành nhiều segment nhỏ ≤ 5s
            duration = end - start
            if duration > 5.0 and seg.get("words"):
                # Dùng word-level timestamps để tách chính xác
                words = seg["words"]
                chunk_words = []
                chunk_start = start
                
                for w in words:
                    chunk_words.append(w["word"])
                    w_end = float(w["end"]) + time_offset
                    if w_end - chunk_start >= 4.5 or w is words[-1]:
                        segments.append(Segment(
                            start=round(chunk_start, 2),
                            end=round(w_end, 2),
                            text=" ".join(chunk_words).strip(),
                            language=lang
                        ))
                        chunk_words = []
                        chunk_start = w_end
            else:
                segments.append(Segment(
                    start=round(start, 2),
                    end=round(end, 2),
                    text=text,
                    language=lang
                ))
        
        print(f"✅ Whisper hoàn tất: {len(segments)} segments")
        return segments
    
    def _split_long_segments(self, segments: List[Segment],
                              max_duration: float = 6.0) -> List[Segment]:
        """
        Tách các segment quá dài thành nhiều segment nhỏ.
        Tách tại dấu câu (. ! ? ,) và phân bổ thời gian theo tỷ lệ số từ.
        """
        result = []
        for seg in segments:
            duration = seg.end - seg.start
            if duration <= max_duration:
                result.append(seg)
                continue
            
            # Split text into sentences/clauses
            sub_texts = self._split_text_at_punctuation(seg.text)
            if len(sub_texts) <= 1:
                # Can't split further, keep as-is
                result.append(seg)
                continue
            
            # Distribute time proportionally by word count
            word_counts = [max(len(t.split()), 1) for t in sub_texts]
            total_words = sum(word_counts)
            
            current_start = seg.start
            for i, (text, wc) in enumerate(zip(sub_texts, word_counts)):
                proportion = wc / total_words
                sub_duration = duration * proportion
                sub_end = current_start + sub_duration
                
                # Last segment: snap to original end
                if i == len(sub_texts) - 1:
                    sub_end = seg.end
                
                result.append(Segment(
                    start=round(current_start, 2),
                    end=round(sub_end, 2),
                    text=text.strip(),
                    language=seg.language
                ))
                current_start = sub_end
        
        return result
    
    @staticmethod
    def _split_text_at_punctuation(text: str) -> List[str]:
        """
        Tách text tại dấu câu thành các mệnh đề ngắn.
        Ưu tiên tách tại: . ! ? rồi đến , ; :
        """
        # First try splitting at sentence boundaries
        parts = re.split(r'(?<=[.!?])\s+', text)
        if len(parts) > 1:
            return [p for p in parts if p.strip()]
        
        # Fallback: split at commas, semicolons
        parts = re.split(r'(?<=[,;:])\s+', text)
        if len(parts) > 1:
            return [p for p in parts if p.strip()]
        
        # Last resort: split roughly in half by words
        words = text.split()
        if len(words) >= 4:
            mid = len(words) // 2
            return [' '.join(words[:mid]), ' '.join(words[mid:])]
        
        return [text]

    def _get_gemini_client(self):
        """Lazy-init Gemini client."""
        if self._gemini_client is None:
            import google.genai as genai
            self._gemini_client = genai.Client(api_key=self.api_key)
        return self._gemini_client

    def _repair_truncated_json(self, text: str) -> str:
        """
        Cố gắng sửa JSON bị cắt giữa chừng.
        Tìm object cuối cùng hoàn chỉnh trong mảng và đóng lại.
        """
        # Tìm vị trí đóng ngoặc } cuối cùng hợp lệ
        last_close = text.rfind('}')
        if last_close == -1:
            return text

        # Cắt phần dư sau } cuối và đóng mảng
        repaired = text[:last_close + 1].rstrip().rstrip(',') + '\n]'
        return repaired

    def _parse_transcript_response(self, response_text: str,
                                    time_offset: float = 0.0) -> List[Segment]:
        """Parse JSON response từ Gemini thành list Segment"""
        # Clean response - remove markdown code fences if present
        text = response_text.strip()
        text = re.sub(r'^```(?:json)?\s*', '', text)
        text = re.sub(r'\s*```$', '', text)
        text = text.strip()

        data = None

        # Lần 1: parse trực tiếp
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            pass

        # Lần 2: tìm mảng JSON trong text
        if data is None:
            match = re.search(r'\[.*\]', text, re.DOTALL)
            if match:
                try:
                    data = json.loads(match.group())
                except json.JSONDecodeError:
                    text = match.group()  # gữ lại phần match để repair

        # Lần 3: repair JSON bị truncate rồi parse lại
        if data is None:
            try:
                repaired = self._repair_truncated_json(text)
                data = json.loads(repaired)
                print(f"⚠️ Transcript JSON bị cắt, đã tự sửa → được {len(data)} segments")
            except Exception:
                raise ValueError(f"Không parse được transcript JSON: {response_text[:300]}")

        segments = []
        for item in data:
            try:
                seg = Segment(
                    start=float(item.get("start", 0)) + time_offset,
                    end=float(item.get("end", 0)) + time_offset,
                    text=str(item.get("text", "")).strip(),
                    language=str(item.get("language", "unknown"))
                )
                if seg.text:  # skip empty
                    segments.append(seg)
            except Exception:
                continue  # bỏ qua item lỗi, giữ phần hợp lệ

        return segments
    
    def segments_to_dict(self, segments: List[Segment]) -> List[dict]:
        """Convert segments to serializable dicts"""
        return [asdict(s) for s in segments]
    
    def segments_from_dict(self, data: List[dict]) -> List[Segment]:
        """Restore segments from dicts"""
        return [Segment(**d) for d in data]


if __name__ == "__main__":
    print("🧪 Testing STT Service...")
    try:
        stt = STTService()
        print("✅ Khởi tạo thành công!")
    except Exception as e:
        print(f"❌ Lỗi: {e}")
