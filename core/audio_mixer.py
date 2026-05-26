"""
STORY COOKER - Audio Mixer
Đồng bộ, mix và ghép audio lồng tiếng vào video
"""
import os
import json
import subprocess
from typing import List, Optional, Callable
from pathlib import Path


class AudioMixer:
    """
    Xử lý audio cho lồng tiếng:
    - Ghép các đoạn TTS theo timestamp
    - Stretch/compress để khớp thời lượng gốc
    - Mix với nhạc nền gốc
    - Replace audio trong video
    """
    
    @staticmethod
    def get_audio_duration(audio_path: str) -> float:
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
            return float(info.get("format", {}).get("duration", 0))
        return 0.0
    
    @staticmethod
    def adjust_audio_speed(input_path: str, output_path: str,
                           target_duration: float) -> str:
        """
        Stretch/compress audio để khớp target_duration.
        Dùng FFmpeg atempo filter (range 0.5 - 2.0).
        
        Args:
            input_path: Audio gốc
            output_path: Audio output
            target_duration: Thời lượng mục tiêu (seconds)
            
        Returns:
            Path output
        """
        actual_duration = AudioMixer.get_audio_duration(input_path)
        
        if actual_duration <= 0 or target_duration <= 0:
            # Fallback: copy as-is
            subprocess.run(["ffmpeg", "-y", "-i", input_path, "-c", "copy", output_path],
                           capture_output=True)
            return output_path
        
        ratio = actual_duration / target_duration
        
        # Clamp ratio to safe range
        # atempo chỉ hỗ trợ 0.5 - 2.0, nếu ngoài range thì chain filters
        if 0.9 <= ratio <= 1.1:
            # Sai lệch < 10%: không cần adjust
            subprocess.run(["ffmpeg", "-y", "-i", input_path, "-c", "copy", output_path],
                           capture_output=True)
            return output_path
        
        # Build atempo filter chain
        atempo_filters = AudioMixer._build_atempo_chain(ratio)
        
        cmd = [
            "ffmpeg", "-y",
            "-i", input_path,
            "-af", atempo_filters,
            "-acodec", "pcm_s16le",
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            # Fallback: copy as-is
            subprocess.run(["ffmpeg", "-y", "-i", input_path, "-c", "copy", output_path],
                           capture_output=True)
        
        return output_path
    
    @staticmethod
    def _build_atempo_chain(ratio: float) -> str:
        """
        Build atempo filter chain cho ratio ngoài 0.5-2.0.
        VD: ratio 4.0 → atempo=2.0,atempo=2.0
        """
        if ratio <= 0:
            return "atempo=1.0"
        
        filters = []
        remaining = ratio
        
        while remaining > 2.0:
            filters.append("atempo=2.0")
            remaining /= 2.0
        
        while remaining < 0.5:
            filters.append("atempo=0.5")
            remaining /= 0.5
        
        filters.append(f"atempo={remaining:.4f}")
        
        return ",".join(filters)
    
    @staticmethod
    def assemble_dubbed_audio(tts_segments: List[dict], total_duration: float,
                              output_path: str, 
                              progress_callback: Callable = None):
        """
        Ghép các đoạn TTS audio thành một file duy nhất, timing được tính lại
        dựa trên thời lượng thực của từng file TTS.
        
        OPTIMIZED: Dùng 100% pydub trong RAM, không gọi subprocess cho từng segment.
        Trước đây gọi 2400+ subprocess (ffprobe + ffmpeg) cho 1200 segment → cực chậm.
        
        Returns:
            tuple: (output_path, recalculated_timings)
            recalculated_timings: List[dict] with keys start, end, text
        """
        if not tts_segments:
            raise ValueError("Không có segment TTS nào!")
        
        from pydub import AudioSegment
        
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        
        if progress_callback:
            progress_callback("⚡ Đang ghép audio lồng tiếng (chế độ turbo)...")
        
        # ============================================================
        # PHASE 1: Load TTS segments + measure duration (100% pydub, 0 subprocess)
        # 
        # NGUYÊN TẮC VÀNG: LUÔN đặt audio tại vị trí original_start (timestamp STT gốc).
        # KHÔNG BAO GIỜ đẩy segment ra sau vì segment trước bị tràn.
        # Pydub overlay() xử lý chồng chéo tự nhiên, không cần đẩy lùi.
        #
        # Thuật toán cũ (BUG): nếu seg N tràn → đẩy seg N+1 ra sau → tích lũy drift
        # qua 1200 segment → giọng đọc chậm hơn video hàng chục giây.
        # ============================================================
        MIN_SPEED = 0.5    # Chậm tối đa 50% (cho phép kéo dài hơn)
        MAX_SPEED = 2.0    # Nhanh tối đa 200% (nén mạnh hơn để khớp slot)
        MIN_SLOT  = 0.3    # Slot ngắn hơn 0.3s → bỏ qua stretch
        
        recalculated = []
        loaded_segments = []  # Lưu AudioSegment đã load sẵn, không cần đọc lại
        
        total_input = len(tts_segments)
        
        for i, seg in enumerate(tts_segments):
            audio_path = seg["audio_path"]
            if not os.path.exists(audio_path):
                continue
            
            try:
                seg_audio = AudioSegment.from_file(audio_path)
            except Exception as e:
                print(f"⚠️ Không đọc được {audio_path}: {e}")
                continue
            
            tts_dur = len(seg_audio) / 1000.0  # ms → seconds (instant, no subprocess)
            original_start = seg["start"]
            original_end   = seg.get("end", original_start + tts_dur)
            
            # ★ LUÔN dùng original_start — không bao giờ đẩy ra sau ★
            new_start = original_start
            new_start = min(new_start, total_duration - 0.5)
            
            # ---- Stretch/Compress trong RAM ----
            # Ưu tiên nén TTS khớp slot gốc để giọng đọc đúng timing video
            original_slot = original_end - original_start
            do_stretch = (
                original_slot > MIN_SLOT
                and tts_dur > 0.1
                and abs(tts_dur - original_slot) / max(original_slot, 0.01) > 0.05
            )
            
            if do_stretch:
                ratio = tts_dur / original_slot
                ratio_clamped = max(MIN_SPEED, min(MAX_SPEED, ratio))
                
                if abs(ratio_clamped - 1.0) > 0.04:
                    # Pydub speedup: thay đổi frame_rate rồi convert lại
                    # ratio > 1 → TTS dài hơn slot → tăng tốc (frame_rate cao hơn)
                    new_frame_rate = int(seg_audio.frame_rate * ratio_clamped)
                    seg_audio = seg_audio._spawn(seg_audio.raw_data, overrides={
                        "frame_rate": new_frame_rate
                    }).set_frame_rate(24000)
                    tts_dur = len(seg_audio) / 1000.0
            
            new_end = new_start + tts_dur
            
            recalculated.append({
                "new_start":      round(new_start, 3),
                "new_end":        round(new_end, 3),
                "tts_dur":        tts_dur,
                "audio_path":     audio_path,
                "text":           seg.get("text", ""),
                "index":          i,
                "original_start": original_start,
                "original_end":   original_end,
            })
            loaded_segments.append(seg_audio)
            
            if progress_callback and i % 50 == 0:
                progress_callback(f"⚡ Đang nạp audio... ({i}/{total_input})")
        
        if not recalculated:
            raise ValueError("Không có segment TTS hợp lệ!")
        
        # ============================================================
        # PHASE 2: Overlay tất cả lên base im lặng (100% pydub)
        # ============================================================
        if progress_callback:
            progress_callback("⚡ Đang tổng hợp audio...")
        
        base_audio = AudioSegment.silent(duration=int(total_duration * 1000), frame_rate=24000)
        base_audio = base_audio.set_channels(1).set_sample_width(2)
        
        total_segs = len(recalculated)
        for k, (rec, seg_audio) in enumerate(zip(recalculated, loaded_segments)):
            try:
                pos_ms = int(rec["new_start"] * 1000)
                base_audio = base_audio.overlay(seg_audio, position=pos_ms)
            except Exception as e:
                print(f"⚠️ Lỗi đè âm thanh segment {k}: {e}")
            
            if progress_callback and k % 50 == 0:
                progress_callback(f"⚡ Đang tổng hợp audio... ({k}/{total_segs})")
        
        # ============================================================
        # PHASE 3: Xuất file WAV cuối cùng
        # ============================================================
        if progress_callback:
            progress_callback("💾 Đang lưu audio...")
        
        base_audio.export(output_path, format="wav", parameters=["-ar", "24000", "-ac", "1"])
        
        # Build recalculated timings
        recalculated_timings = [
            {"start": r["new_start"], "end": r["new_start"] + r["tts_dur"], "text": r["text"]}
            for r in recalculated
        ]
        
        return output_path, recalculated_timings
    
    @staticmethod
    def normalize_video_pts(video_path: str, output_path: str) -> str:
        """
        Normalize video PTS to start from 0.
        SMART: Kiểm tra xem video có PTS offset không. Nếu có thì re-encode,
        nếu không thì stream copy (nhanh).
        Video từ Bilibili, YouTube thường có edit-list gây lệch PTS → BẮT BUỘC phải fix.
        """
        import json as _json
        
        # Bước 1: Kiểm tra start_time của video stream
        probe_cmd = [
            "ffprobe", "-v", "quiet",
            "-select_streams", "v:0",
            "-show_entries", "stream=start_time,codec_type",
            "-of", "json",
            video_path
        ]
        probe_result = subprocess.run(probe_cmd, capture_output=True, text=True, 
                                       encoding='utf-8', errors='replace')
        
        needs_reencode = False
        if probe_result.returncode == 0:
            try:
                info = _json.loads(probe_result.stdout)
                streams = info.get("streams", [])
                if streams:
                    start_time = float(streams[0].get("start_time", "0"))
                    if abs(start_time) > 0.05:  # PTS offset > 50ms → cần fix
                        needs_reencode = True
                        print(f"⚠️ Video có PTS offset: {start_time:.3f}s → cần normalize")
            except:
                needs_reencode = True  # Không parse được → an toàn hơn thì re-encode
        
        if needs_reencode:
            # Re-encode để fix PTS (BẮT BUỘC cho sync đúng)
            cmd = [
                "ffmpeg", "-y",
                "-fflags", "+genpts",
                "-i", video_path,
                "-vf", "setpts=PTS-STARTPTS",
                "-af", "asetpts=PTS-STARTPTS",
                "-c:v", "libx264",
                "-preset", "ultrafast",
                "-crf", "18",
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                output_path
            ]
        else:
            # Stream copy (gần tức thì) - video đã có PTS chuẩn
            print("✅ Video PTS đã chuẩn → stream copy (nhanh)")
            cmd = [
                "ffmpeg", "-y",
                "-i", video_path,
                "-c", "copy",
                "-fflags", "+genpts",
                "-movflags", "+faststart",
                output_path
            ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if result.returncode != 0:
            # Fallback: just copy
            cmd2 = ["ffmpeg", "-y", "-i", video_path, "-c", "copy", output_path]
            subprocess.run(cmd2, capture_output=True, text=True, encoding='utf-8', errors='replace')
        return output_path

    @staticmethod
    def replace_video_audio(video_path: str, new_audio_path: str,
                            output_path: str, keep_original_audio: bool = False,
                            original_volume: float = 0.1,
                            progress_callback: Callable = None) -> str:
        """
        Thay thế hoặc mix audio mới vào video.
        
        Args:
            video_path: Video gốc
            new_audio_path: Audio lồng tiếng mới
            output_path: Video output
            keep_original_audio: Giữ audio gốc (giảm volume) làm nhạc nền
            original_volume: Volume audio gốc (0.0 - 1.0) khi keep_original_audio=True
            
        Returns:
            Path video output
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"Video không tồn tại: {video_path}")
        if not os.path.exists(new_audio_path):
            raise FileNotFoundError(f"Audio không tồn tại: {new_audio_path}")
        
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        
        if progress_callback:
            progress_callback("Đang chuẩn hóa video và ghép audio...")
        
        # Step 1: Normalize video PTS to avoid A/V sync offset (edit-list issue)
        temp_dir = os.path.dirname(os.path.abspath(output_path))
        norm_video = os.path.join(temp_dir, "_norm_video.mp4")
        AudioMixer.normalize_video_pts(video_path, norm_video)
        
        if progress_callback:
            progress_callback("Đang ghép audio mới vào video...")
        
        # Step 2: Replace / mix audio on normalized video 
        # Use -async 1 to sync audio timestamps to video stream
        if keep_original_audio:
            # Mix: original audio (lowered) + new dubbed audio (boosted)
            dubbed_volume = 2.5
            cmd = [
                "ffmpeg", "-y",
                "-i", norm_video,
                "-i", new_audio_path,
                "-filter_complex",
                f"[0:a]volume={original_volume}[bg];[1:a]aresample=async=1,volume={dubbed_volume}[fg];[bg][fg]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[out]",
                "-map", "0:v",
                "-map", "[out]",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                output_path
            ]
        else:
            cmd = [
                "ffmpeg", "-y",
                "-i", norm_video,
                "-i", new_audio_path,
                "-map", "0:v",
                "-map", "1:a",
                "-af", "aresample=async=1",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                output_path
            ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        
        # Cleanup normalized video
        if os.path.exists(norm_video):
            try: os.remove(norm_video)
            except: pass
        
        if result.returncode != 0:
            raise RuntimeError(f"Replace audio thất bại: {result.stderr[:500]}")
        
        return output_path


if __name__ == "__main__":
    print("🧪 Testing Audio Mixer...")
    
    # Test atempo chain
    assert AudioMixer._build_atempo_chain(1.0) == "atempo=1.0000"
    assert "atempo=2.0" in AudioMixer._build_atempo_chain(3.0)
    print("✅ Atempo chain OK")
