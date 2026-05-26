import os
from vieneu import Vieneu

class TTSService:
    def __init__(self, api_base="http://localhost:23333/v1", model_name="pnnbao-ump/VieNeu-TTS"):
        """
        Khởi tạo TTSService.
        Lazy-load Vieneu chỉ khi thực sự cần dùng để tránh tốn VRAM/log rác nếu dùng EdgeTTS.
        """
        self.api_base = api_base
        self.model_name = model_name
        self._tts_instance = None
        
        from core.voice_engine import VoiceEngine
        self.edge_engine = VoiceEngine(discover_on_init=False)
        
    @property
    def tts(self):
        """Khởi tạo Vieneu client khi thực sự cần thiết"""
        if self._tts_instance is None:
            from vieneu import Vieneu
            self._tts_instance = Vieneu(mode='remote', api_base=self.api_base, model_name=self.model_name)
        return self._tts_instance
        
    def generate_audio(self, params: dict) -> tuple[bool, str]:
        """
        Unified Dispatcher cho TTS.
        Trả về: (success: bool, path_or_error: str)
        """
        provider = params.get("provider", "VieNeu-TTS")
        mode = params.get("mode", "Giọng có sẵn")
        text = params.get("text", "")
        output_path = params.get("output_path", "output.wav")
        voice_name = params.get("voice_name")
        ref_audio_path = params.get("ref_audio_path")
        ref_text = params.get("ref_text")
        
        if not text:
            return False, "Kịch bản trống."
            
        try:
            if provider == "EdgeTTS":
                result_path = self.edge_engine.generate_audio(
                    text,
                    output_path,
                    voice_name=voice_name,
                    ref_audio_path=ref_audio_path,
                    ref_text=ref_text,
                    provider="EdgeTTS"
                )
                if result_path and os.path.exists(result_path):
                    return True, result_path
                return False, "EdgeTTS sinh giọng thất bại (Lỗi không xác định)."

            elif provider == "VieNeu-TTS" or provider == "VieNeu-TTS (AI Máy tính)":
                if mode == "Clone giọng mới":
                    if not ref_audio_path or not ref_text:
                        return False, "Thiếu thông tin mẫu (Audio hoặc Text) để Clone giọng."
                    result_path = self.clone_voice(text, ref_audio_path, ref_text, output_path)
                else:
                    result_path = self.generate_standard_voice(text, output_path, voice_name=voice_name)
                    
                if result_path and os.path.exists(result_path):
                    return True, result_path
                return False, "VieNeu-TTS sinh giọng thất bại."
            else:
                return False, f"Không hỗ trợ Provider: {provider}"
                
        except Exception as e:
            import traceback
            traceback.print_exc()
            return False, f"Lỗi hệ thống: {str(e)}"
    
    def check_connection(self) -> bool:
        """Kiểm tra xem Server TTS có đang phản hồi không"""
        try:
            voices = self.tts.list_preset_voices()
            return len(voices) > 0
        except Exception as e:
            print(f"Lỗi kết nối tới TTS Server: {e}")
            return False
            
    def get_voices(self):
        """Lấy danh sách các giọng có sẵn từ Server"""
        try:
            preset_voices = self.tts.list_preset_voices()
            # Returns list of names if formatted as [(desc, id), ...]
            if preset_voices and isinstance(preset_voices[0], tuple):
                return [desc for desc, vid in preset_voices]
            return preset_voices
        except Exception:
            return []
            
    def get_voice_id_by_name(self, name: str):
        """Tìm ID của giọng theo tên hiển thị"""
        try:
            preset_voices = self.tts.list_preset_voices()
            for desc, vid in preset_voices:
                if desc == name:
                    return vid
        except:
            pass
        return None
    
    def generate_standard_voice(self, text, output_path="output.wav", voice_name=None):
        """
        Tạo giọng nói mặc định của hệ thống bằng chunking
        """
        import soundfile as sf
        from vieneu_utils.core_utils import split_text_into_chunks, join_audio_chunks
        
        print("Đang gọi tạo giọng nói từ API...")
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        
        v_data = None
        ref_codes = None
        ref_text_raw = None
        
        if voice_name:
            vid = self.get_voice_id_by_name(voice_name)
            if vid:
                v_data = self.tts.get_preset_voice(vid)
                ref_codes = v_data.get('codes')
                ref_text_raw = v_data.get('text')
                
        text_chunks = split_text_into_chunks(text, max_chars=256)
        all_wavs = []
        sr = 24000
        
        for i, chunk in enumerate(text_chunks):
            # Pass ref_codes directly if from preset
            chunk_wav = self.tts.infer(
                text=chunk, 
                ref_codes=ref_codes,
                ref_text=ref_text_raw,
                temperature=0.7
            )
            if chunk_wav is not None and len(chunk_wav) > 0:
                all_wavs.append(chunk_wav)
                
        if not all_wavs:
            raise RuntimeError("Voice generation failed.")
            
        final_wav = join_audio_chunks(all_wavs, sr=sr, silence_p=0.15)
        sf.write(output_path, final_wav, sr)
        return output_path
        
    def clone_voice(self, text, ref_audio_path, ref_text, output_path="cloned_output.wav"):
        """
        Clone giọng nói dựa trên file âm thanh mẫu.
        Sử dụng kỹ thuật encode trước và chunking.
        """
        import soundfile as sf
        from vieneu_utils.core_utils import split_text_into_chunks, join_audio_chunks
        
        if not os.path.exists(ref_audio_path):
            raise FileNotFoundError(f"Không tìm thấy file mẫu: {ref_audio_path}")
            
        # Kỹ thuật dùng Audio câu trước mồi cho Câu sau (Tránh vấp đĩa)
        import soundfile as temp_sf
        
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        text_chunks = split_text_into_chunks(text, max_chars=256)
        all_wavs = []
        sr = 24000
        
        current_ref_audio = ref_audio_path
        current_ref_text = ref_text
        
        for i, chunk in enumerate(text_chunks):
            print(f"   -> Đang xử lý chunk {i+1}/{len(text_chunks)}...")
            
            chunk_wav = self.tts.infer(
                text=chunk,
                ref_audio=current_ref_audio,
                ref_text=current_ref_text,
                temperature=0.7
            )
            
            if chunk_wav is not None and len(chunk_wav) > 0:
                all_wavs.append(chunk_wav)
                
                # BƯỚC QUAN TRỌNG: Cập nhật biến mồi cho vòng lặp tiếp theo
                # Lưu file tạm để dùng cho infer tiếp theo (do infer gốc đòi hỏi file path hoặc buffer)
                temp_mồi = f"temp_mồi_{i}.wav"
                temp_sf.write(temp_mồi, chunk_wav, sr)
                current_ref_audio = temp_mồi
                current_ref_text = chunk
                
        # Xóa các file mồi tạm
        for i in range(len(text_chunks)):
            temp_file = f"temp_mồi_{i}.wav"
            if os.path.exists(temp_file):
                try: os.remove(temp_file)
                except: pass
                
        if not all_wavs:
            raise RuntimeError("Voice cloning failed.")
            
        final_wav = join_audio_chunks(all_wavs, sr=sr, silence_p=0.15)
        sf.write(output_path, final_wav, sr)
        return output_path
