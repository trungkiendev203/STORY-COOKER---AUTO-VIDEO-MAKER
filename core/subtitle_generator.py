"""
STORY COOKER - Subtitle Generator
Tạo phụ đề SRT và burn-in subtitle vào video
"""
import os
import subprocess
from typing import List, Optional
from pathlib import Path


class SubtitleGenerator:
    """
    Tạo file phụ đề .srt và burn-in subtitle vào video bằng FFmpeg.
    """
    
    @staticmethod
    def _format_srt_time(seconds: float) -> str:
        """Convert seconds → SRT timestamp format (HH:MM:SS,mmm)"""
        if seconds < 0:
            seconds = 0
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
    
    @staticmethod
    def generate_srt(segments: list, output_path: str,
                     use_optimized: bool = True,
                     max_chars_per_entry: int = 60) -> str:
        """
        Tạo file .srt từ danh sách TranslatedSegment.
        Tự động tách entry dài thành nhiều entry ngắn.
        
        Args:
            segments: List[TranslatedSegment]
            output_path: Path xuất file .srt
            use_optimized: True = dùng bản optimized, False = dùng bản translated
            max_chars_per_entry: Giới hạn ký tự mỗi entry
            
        Returns:
            Path tới file .srt
        """
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        
        # First, expand segments: split long text into sub-entries
        expanded = []
        for seg in segments:
            text = seg.optimized if use_optimized and seg.optimized else seg.translated
            if not text:
                continue
            
            duration = seg.end - seg.start
            
            if len(text) <= max_chars_per_entry or duration <= 2.0:
                expanded.append((seg.start, seg.end, text))
            else:
                # Split text into shorter chunks
                sub_texts = SubtitleGenerator._split_subtitle_text(text, max_chars_per_entry)
                if len(sub_texts) <= 1:
                    expanded.append((seg.start, seg.end, text))
                else:
                    # Distribute time by character count
                    char_counts = [max(len(t), 1) for t in sub_texts]
                    total_chars = sum(char_counts)
                    current_start = seg.start
                    
                    for i, (sub_text, cc) in enumerate(zip(sub_texts, char_counts)):
                        proportion = cc / total_chars
                        sub_dur = duration * proportion
                        sub_end = current_start + sub_dur
                        
                        if i == len(sub_texts) - 1:
                            sub_end = seg.end
                        
                        expanded.append((
                            round(current_start, 3),
                            round(sub_end, 3),
                            sub_text.strip()
                        ))
                        current_start = sub_end
        
        # Write SRT
        lines = []
        for i, (start, end, text) in enumerate(expanded, 1):
            start_time = SubtitleGenerator._format_srt_time(start)
            end_time = SubtitleGenerator._format_srt_time(end)
            
            lines.append(str(i))
            lines.append(f"{start_time} --> {end_time}")
            lines.append(text)
            lines.append("")  # blank line separator
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        
        return output_path
    
    @staticmethod
    def generate_srt_from_timings(timings: list, output_path: str,
                                   max_chars_per_entry: int = 60) -> str:
        """
        Tạo file .srt từ recalculated timings (đã tính lại theo TTS duration thực).
        
        Args:
            timings: List[dict] with keys: start, end, text
            output_path: Path xuất file .srt
            
        Returns:
            Path tới file .srt
        """
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        
        expanded = []
        for t in timings:
            text = t.get("text", "").strip()
            if not text:
                continue
            
            start = t["start"]
            end = t["end"]
            duration = end - start
            
            if len(text) <= max_chars_per_entry or duration <= 2.0:
                expanded.append((start, end, text))
            else:
                sub_texts = SubtitleGenerator._split_subtitle_text(text, max_chars_per_entry)
                if len(sub_texts) <= 1:
                    expanded.append((start, end, text))
                else:
                    char_counts = [max(len(t_), 1) for t_ in sub_texts]
                    total_chars = sum(char_counts)
                    current_start = start
                    
                    for i, (sub_text, cc) in enumerate(zip(sub_texts, char_counts)):
                        proportion = cc / total_chars
                        sub_dur = duration * proportion
                        sub_end = current_start + sub_dur
                        
                        if i == len(sub_texts) - 1:
                            sub_end = end
                        
                        expanded.append((
                            round(current_start, 3),
                            round(sub_end, 3),
                            sub_text.strip()
                        ))
                        current_start = sub_end
        
        # Write SRT
        lines = []
        for i, (start, end, text) in enumerate(expanded, 1):
            start_time = SubtitleGenerator._format_srt_time(start)
            end_time = SubtitleGenerator._format_srt_time(end)
            
            lines.append(str(i))
            lines.append(f"{start_time} --> {end_time}")
            lines.append(text)
            lines.append("")
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        
        return output_path
    
    @staticmethod
    def _split_subtitle_text(text: str, max_chars: int = 60) -> list:
        """
        Tách text dài thành các đoạn ngắn cho phụ đề.
        Tách tại dấu câu hoặc giữa câu nếu cần.
        """
        import re
        
        if len(text) <= max_chars:
            return [text]
        
        result = []
        
        # Split at sentence boundaries first
        sentences = re.split(r'(?<=[.!?])\s+', text)
        if len(sentences) > 1:
            current = ""
            for sent in sentences:
                if current and len(current + " " + sent) > max_chars:
                    result.append(current.strip())
                    current = sent
                else:
                    current = (current + " " + sent).strip() if current else sent
            if current:
                result.append(current.strip())
            
            if len(result) > 1:
                return result
        
        # Split at commas/semicolons
        clauses = re.split(r'(?<=[,;:])\s+', text)
        if len(clauses) > 1:
            current = ""
            for clause in clauses:
                if current and len(current + " " + clause) > max_chars:
                    result.append(current.strip())
                    current = clause
                else:
                    current = (current + " " + clause).strip() if current else clause
            if current:
                result.append(current.strip())
            
            if len(result) > 1:
                return result
        
        # Last resort: split by words at midpoint
        words = text.split()
        if len(words) >= 4:
            mid = len(words) // 2
            return [' '.join(words[:mid]), ' '.join(words[mid:])]
        
        return [text]
    
    @staticmethod
    def burn_subtitles(video_path: str, srt_path: str, output_path: str,
                       font_size: int = 24, font_name: str = "Arial",
                       margin_v: int = 30, progress_callback=None) -> str:
        """
        Burn-in subtitle vào video bằng FFmpeg subtitles filter.
        
        Args:
            video_path: Video gốc
            srt_path: File .srt
            output_path: Video output
            font_size: Cỡ chữ
            font_name: Font chữ
            margin_v: Khoảng cách dưới (pixel)
            
        Returns:
            Path video output
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video không tồn tại: {video_path}")
        if not os.path.exists(srt_path):
            raise FileNotFoundError(f"SRT không tồn tại: {srt_path}")
        
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        
        if progress_callback:
            progress_callback("Đang burn-in phụ đề vào video...")
        
        # Escape path for FFmpeg subtitles filter (Windows needs special handling)
        srt_escaped = srt_path.replace("\\", "/").replace(":", "\\:")
        
        style = f"FontSize={font_size},FontName={font_name},MarginV={margin_v},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2"
        
        # When burning subtitles, the input video must already have PTS=0 (from normalize_video_pts)
        # The subtitles filter uses video PTS as reference, so this is critical for sync
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vf", f"subtitles='{srt_escaped}':force_style='{style}'",
            "-c:a", "copy",
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "18",
            "-movflags", "+faststart",
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            raise RuntimeError(f"Burn subtitle thất bại: {result.stderr[:500]}")
        
        return output_path


if __name__ == "__main__":
    print("🧪 Testing Subtitle Generator...")
    
    # Test SRT time formatting
    assert SubtitleGenerator._format_srt_time(0) == "00:00:00,000"
    assert SubtitleGenerator._format_srt_time(61.5) == "00:01:01,500"
    assert SubtitleGenerator._format_srt_time(3661.123) == "01:01:01,123"
    print("✅ SRT time format OK")
