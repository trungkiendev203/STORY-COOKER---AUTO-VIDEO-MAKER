"""
STORY COOKER - Dubbing Pipeline Orchestrator
Điều phối toàn bộ pipeline lồng tiếng tự động:
Video → Extract Audio → STT → Translate → TTS → Sync → Export
"""
import os
import json
import time
import threading
from dataclasses import dataclass, asdict
from typing import Optional, Callable, List
from pathlib import Path
from enum import Enum

from core.stt_service import STTService, Segment
from core.translation_service import TranslationService, TranslatedSegment
from core.subtitle_generator import SubtitleGenerator
from core.audio_mixer import AudioMixer


class PipelineStep(Enum):
    IDLE = "idle"
    EXTRACTING_AUDIO = "extract_audio"
    TRANSCRIBING = "transcribe"
    TRANSLATING = "translate"
    GENERATING_TTS = "generate_tts"
    SYNCING_AUDIO = "sync_audio"
    GENERATING_SUBTITLES = "generate_subtitles"
    EXPORTING = "export"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class DubbingJob:
    """State object cho một dubbing job"""
    input_video: str
    output_dir: str
    
    # Pipeline state
    current_step: str = "idle"
    progress_message: str = ""
    error_message: str = ""
    
    # Intermediate files
    extracted_audio: str = ""
    dubbed_audio: str = ""
    final_video: str = ""
    srt_path: str = ""
    
    # Data
    transcript_segments: list = None
    translated_segments: list = None
    tts_audio_files: list = None
    recalculated_timings: list = None  # timing tính lại theo TTS duration thực
    
    # Settings
    translation_provider: str = "google" # "google", "gemini"
    tts_provider: str = "EdgeTTS"
    tts_voice: str = "Hoài My (Nữ Nam)"
    subtitle_mode: str = "both"  # "srt", "burn_in", "both"
    keep_bg_audio: bool = True
    bg_volume: float = 0.1
    
    def __post_init__(self):
        if self.transcript_segments is None:
            self.transcript_segments = []
        if self.translated_segments is None:
            self.translated_segments = []
        if self.tts_audio_files is None:
            self.tts_audio_files = []
        if self.recalculated_timings is None:
            self.recalculated_timings = []


class DubbingPipeline:
    """
    Orchestrator chính cho pipeline lồng tiếng.
    
    Mỗi bước lưu output riêng → crash-recovery friendly.
    Hỗ trợ progress callback cho UI.
    """
    
    def __init__(self, api_key: Optional[str] = None, provider: Optional[str] = None):
        self.api_key = api_key
        self.provider = provider
        self.stt = STTService(api_key=self.api_key, provider=self.provider)
        self.translator = TranslationService(api_key=self.api_key, provider=self.provider)
        self.subtitle_gen = SubtitleGenerator()
        self.audio_mixer = AudioMixer()
        
        self._current_job: Optional[DubbingJob] = None
        self._cancel_flag = False
        self._progress_callback: Optional[Callable] = None
    
    @property
    def current_job(self) -> Optional[DubbingJob]:
        return self._current_job
    
    def set_progress_callback(self, callback: Callable):
        """Set callback(step: str, message: str)"""
        self._progress_callback = callback
    
    def _notify(self, step: str, message: str):
        """Update job state và notify UI"""
        if self._current_job:
            self._current_job.current_step = step
            self._current_job.progress_message = message
        if self._progress_callback:
            self._progress_callback(step, message)
    
    def cancel(self):
        """Cancel pipeline đang chạy"""
        self._cancel_flag = True
    
    def _check_cancel(self):
        if self._cancel_flag:
            raise InterruptedError("Pipeline đã bị hủy bởi người dùng.")
    
    def create_job(self, input_video: str, output_dir: str = None,
                   **settings) -> DubbingJob:
        """Tạo dubbing job mới"""
        if not os.path.exists(input_video):
            raise FileNotFoundError(f"Video không tồn tại: {input_video}")
        
        if output_dir is None:
            video_name = Path(input_video).stem
            output_dir = str(Path(input_video).parent / f"{video_name}_dubbed")
        
        os.makedirs(output_dir, exist_ok=True)
        
        job = DubbingJob(
            input_video=input_video,
            output_dir=output_dir,
            **settings
        )
        
        self._current_job = job
        self._cancel_flag = False
        
        return job
    
    def run_full_pipeline(self, job: DubbingJob = None) -> DubbingJob:
        """
        Chạy toàn bộ pipeline lồng tiếng từ đầu đến cuối.
        
        Returns:
            DubbingJob with final state
        """
        if job is None:
            job = self._current_job
        if job is None:
            raise ValueError("Chưa tạo job!")
        
        self._current_job = job
        self._cancel_flag = False
        
        try:
            # Step 1: Extract audio
            self.step_extract_audio(job)
            self._check_cancel()
            
            # Step 2: Transcribe (STT)
            self.step_transcribe(job)
            self._check_cancel()
            
            # Step 3: Translate + Optimize
            self.step_translate(job)
            self._check_cancel()
            
            # Step 4: Generate TTS
            self.step_generate_tts(job)
            self._check_cancel()
            
            # Step 5: Sync audio
            self.step_sync_audio(job)
            self._check_cancel()
            
            # Step 6: Generate subtitles
            self.step_generate_subtitles(job)
            self._check_cancel()
            
            # Step 7: Export final video
            self.step_export(job)
            
            job.current_step = PipelineStep.COMPLETED.value
            self._notify("completed", "✅ Lồng tiếng hoàn tất!")
            
        except InterruptedError:
            job.current_step = "cancelled"
            job.error_message = "Pipeline đã bị hủy."
            self._notify("cancelled", "⚠️ Pipeline đã bị hủy.")
            
        except Exception as e:
            job.current_step = PipelineStep.FAILED.value
            job.error_message = str(e)
            self._notify("failed", f"❌ Lỗi: {str(e)}")
            raise
        
        return job
    
    def run_full_pipeline_async(self, job: DubbingJob = None):
        """Chạy pipeline trong background thread"""
        thread = threading.Thread(
            target=self.run_full_pipeline,
            args=(job,),
            daemon=True
        )
        thread.start()
        return thread
    
    # ========================================================================
    # Individual Steps (có thể gọi riêng lẻ)
    # ========================================================================
    
    def step_extract_audio(self, job: DubbingJob):
        """Step 1: Trích xuất audio từ video"""
        self._notify("extract_audio", "🔧 Đang trích xuất audio từ video...")
        
        output_path = os.path.join(job.output_dir, "extracted_audio.wav")
        job.extracted_audio = self.stt.extract_audio(
            job.input_video, output_path,
            progress_callback=lambda msg: self._notify("extract_audio", msg)
        )
        
        self._save_job_state(job)
    
    def step_transcribe(self, job: DubbingJob):
        """Step 2: Speech-to-Text"""
        self._notify("transcribe", "🎤 Đang nhận diện giọng nói...")
        
        segments = self.stt.transcribe(
            job.extracted_audio,
            progress_callback=lambda msg: self._notify("transcribe", msg)
        )
        
        job.transcript_segments = self.stt.segments_to_dict(segments)
        
        # Export original transcript with timestamps and SRT for user reference
        try:
            txt_path = os.path.join(job.output_dir, "original_transcript.txt")
            with open(txt_path, 'w', encoding='utf-8') as f:
                for seg in segments:
                    start_str = self.subtitle_gen._format_srt_time(seg.start)
                    end_str = self.subtitle_gen._format_srt_time(seg.end)
                    f.write(f"[{start_str} --> {end_str}] {seg.text}\n")
            
            srt_path = os.path.join(job.output_dir, "original_transcript.srt")
            # We construct a mock segment structure for the subtitle generator since it expects objects with 'start', 'end', and 'translated/optimized'
            # For the raw transcript export, we just map 'text' to 'optimized' to trick the SRT generator.
            class DummySeg:
                def __init__(self, s):
                    self.start = s.start
                    self.end = s.end
                    self.optimized = s.text
            
            dummy_segments = [DummySeg(s) for s in segments]
            self.subtitle_gen.generate_srt(dummy_segments, srt_path)
            
            print(f"📄 Đã lưu kịch bản gốc vào:\n - {txt_path}\n - {srt_path}")
        except Exception as e:
            print(f"⚠️ Lỗi khi xuất kịch bản gốc: {e}")
            
        self._save_job_state(job)
    
    def step_translate(self, job: DubbingJob):
        """Step 3: Dịch + tối ưu cho TTS"""
        self._notify("translate", "🌐 Đang dịch sang tiếng Việt...")
        
        # Convert dicts back to Segment objects
        segments = self.stt.segments_from_dict(job.transcript_segments)
        
        # Sử dụng provider đã cài đặt từ UI (hoặc fallback default)
        from core.translation_service import TranslationService
        provider = getattr(job, "translation_provider", "google")
        translator = TranslationService(provider=provider)
        
        translated = translator.translate_segments(
            segments,
            progress_callback=lambda msg: self._notify("translate", msg)
        )
        
        job.translated_segments = translator.segments_to_dict(translated)
        self._save_job_state(job)
    
    def step_generate_tts(self, job: DubbingJob):
        """Step 4: Tạo giọng đọc tiếng Việt — 3 luồng song song"""
        self._notify("generate_tts", "🔊 Đang tạo giọng đọc tiếng Việt (đa luồng)...")
        
        from core.tts_service import TTSService
        from concurrent.futures import ThreadPoolExecutor, as_completed
        import threading
        
        translated = self.translator.segments_from_dict(job.translated_segments)
        tts_dir = os.path.join(job.output_dir, "tts_segments")
        os.makedirs(tts_dir, exist_ok=True)
        
        # Chuẩn bị danh sách tasks
        tasks = []
        for i, seg in enumerate(translated):
            text = seg.optimized if seg.optimized else seg.translated
            if not text.strip():
                continue
            output_path = os.path.join(tts_dir, f"seg_{i:03d}.wav")
            tasks.append({
                "index": i,
                "text": text,
                "output_path": output_path,
                "start": seg.start,
                "end": seg.end,
                "provider": job.tts_provider,
                "voice_name": job.tts_voice,
            })
        
        total = len(tasks)
        results = [None] * total
        done_count = 0
        failed_count = 0
        lock = threading.Lock()
        
        def _generate_one(task_info):
            """Generate TTS cho 1 segment (chạy trong thread riêng)"""
            tts_local = TTSService()
            params = {
                "provider": task_info["provider"],
                "mode": "Giọng có sẵn",
                "text": task_info["text"],
                "output_path": task_info["output_path"],
                "voice_name": task_info["voice_name"],
            }
            try:
                success, result_path = tts_local.generate_audio(params)
                if success:
                    return {
                        "audio_path": result_path,
                        "start": task_info["start"],
                        "end": task_info["end"],
                        "text": task_info["text"],
                    }
                else:
                    return None
            except Exception as e:
                print(f"⚠️ TTS lỗi segment {task_info['index']}: {e}")
                return None
        
        # === CHẠY SONG SONG NHIỀU LUỒNG ĐỂ TĂNG TỐC TỐI ĐA ===
        # Tăng mạnh số luồng từ 3 lên 15 để cạnh tranh tốc độ, EdgeTTS cloud có thể tải tốt.
        MAX_WORKERS = 15
        
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_idx = {
                executor.submit(_generate_one, task): idx
                for idx, task in enumerate(tasks)
            }
            
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                try:
                    result = future.result()
                    if result:
                        results[idx] = result
                    else:
                        with lock:
                            failed_count += 1
                except Exception as e:
                    with lock:
                        failed_count += 1
                    print(f"⚠️ Thread TTS lỗi: {e}")
                
                with lock:
                    done_count += 1
                    if done_count % 10 == 0 or done_count == total:
                        self._notify("generate_tts", f"⚡ TTS song song... ({done_count}/{total})")
        
        # Lọc kết quả thành công (giữ thứ tự)
        tts_audio_files = [r for r in results if r is not None]
        
        # Tổng kết
        print(f"\n📊 TTS Tổng kết: {len(tts_audio_files)}/{total} thành công, {failed_count} thất bại")
        
        if not tts_audio_files:
            raise ValueError(
                f"TTS thất bại toàn bộ {total} segments! "
                f"Provider: {job.tts_provider}, Voice: {job.tts_voice}. "
                f"Kiểm tra kết nối mạng (EdgeTTS) hoặc Docker server (VieNeu-TTS)."
            )
        
        job.tts_audio_files = tts_audio_files
        self._save_job_state(job)
    
    def step_sync_audio(self, job: DubbingJob):
        """Step 5: Đồng bộ và ghép audio"""
        self._notify("sync_audio", "🔄 Đang đồng bộ audio...")
        
        # Lấy tổng thời lượng video
        total_duration = AudioMixer.get_audio_duration(job.extracted_audio)
        
        dubbed_audio_path = os.path.join(job.output_dir, "dubbed_audio.wav")
        
        dubbed_path, recalculated_timings = AudioMixer.assemble_dubbed_audio(
            job.tts_audio_files,
            total_duration,
            dubbed_audio_path,
            progress_callback=lambda msg: self._notify("sync_audio", msg)
        )
        
        job.dubbed_audio = dubbed_path
        job.recalculated_timings = recalculated_timings
        self._save_job_state(job)
    
    def step_generate_subtitles(self, job: DubbingJob):
        """Step 6: Tạo file phụ đề dựa trên timing thực tế của TTS"""
        self._notify("generate_subtitles", "📝 Đang tạo phụ đề...")
        
        srt_path = os.path.join(job.output_dir, "subtitles_vi.srt")
        
        if job.recalculated_timings:
            # Dùng timing tính lại theo TTS duration thực
            SubtitleGenerator.generate_srt_from_timings(
                job.recalculated_timings, srt_path
            )
        else:
            # Fallback: dùng timing gốc
            translated = self.translator.segments_from_dict(job.translated_segments)
            SubtitleGenerator.generate_srt(translated, srt_path, use_optimized=True)
        
        job.srt_path = srt_path
        self._save_job_state(job)
    
    def step_export(self, job: DubbingJob):
        """Step 7: Xuất video hoàn chỉnh"""
        self._notify("export", "🎬 Đang xuất video cuối cùng...")
        
        video_name = Path(job.input_video).stem
        
        # Replace(mix) audio in video
        temp_video = os.path.join(job.output_dir, f"{video_name}_dubbed_temp.mp4")
        AudioMixer.replace_video_audio(
            job.input_video,
            job.dubbed_audio,
            temp_video,
            keep_original_audio=job.keep_bg_audio,
            original_volume=job.bg_volume,
            progress_callback=lambda msg: self._notify("export", msg)
        )
        
        # Handle subtitles based on mode
        if job.subtitle_mode in ("burn_in", "both"):
            # Burn-in subtitles
            burn_output = os.path.join(job.output_dir, f"{video_name}_dubbed_final.mp4")
            SubtitleGenerator.burn_subtitles(
                temp_video, job.srt_path, burn_output,
                progress_callback=lambda msg: self._notify("export", msg)
            )
            job.final_video = burn_output
            
            # Clean temp
            if job.subtitle_mode == "burn_in" and os.path.exists(temp_video):
                try: os.remove(temp_video)
                except: pass
        else:
            # SRT only - rename temp to final
            final_path = os.path.join(job.output_dir, f"{video_name}_dubbed_final.mp4")
            os.rename(temp_video, final_path)
            job.final_video = final_path
        
        self._save_job_state(job)
    
    # ========================================================================
    # Job State Persistence
    # ========================================================================
    
    def _save_job_state(self, job: DubbingJob):
        """Lưu state ra file JSON (crash recovery)"""
        state_path = os.path.join(job.output_dir, "job_state.json")
        state = asdict(job)
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    
    def load_job_state(self, output_dir: str) -> Optional[DubbingJob]:
        """Load state từ file (resume sau crash)"""
        state_path = os.path.join(output_dir, "job_state.json")
        if not os.path.exists(state_path):
            return None
        
        with open(state_path, "r", encoding="utf-8") as f:
            state = json.load(f)
        
        job = DubbingJob(**state)
        self._current_job = job
        return job


if __name__ == "__main__":
    print("🧪 Testing Dubbing Pipeline...")
    try:
        pipeline = DubbingPipeline()
        print("✅ Khởi tạo pipeline thành công!")
    except Exception as e:
        print(f"❌ Lỗi: {e}")
