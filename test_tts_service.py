import os
import sys
from core.tts_service import TTSService

def test_clone():
    try:
        service = TTSService()
        
        # Test basic connection
        if not service.check_connection():
            print("❌ Cannot connect to server.")
            sys.exit(1)
            
        print("✅ Server online. Proceeding with clone...")
        
        test_text = "Đang tiến hành clone giọng bằng API (chunking)... Warning: Could not phonemize VI texts: espeak not installed on your system"
        # We need a dummy wav file to act as reference. We'll use the one from test_tts if it exists or create one.
        ref_audio = "test_audio_ref.wav"
        
        # Create a dummy valid wav file if it doesn't exist
        if not os.path.exists(ref_audio):
            import wave
            import struct
            with wave.open(ref_audio, 'w') as f:
                f.setnchannels(1)
                f.setsampwidth(2)
                f.setframerate(24000)
                for _ in range(24000): # 1 second of silence
                    f.writeframes(struct.pack('h', 0))
                    
        print(f"Reference audio exists: {os.path.exists(ref_audio)}")
        
        result = service.clone_voice(
            text=test_text,
            ref_audio_path=ref_audio,
            ref_text="Đây là câu phụ đề của file mẫu.",
            output_path="test_tts_service_output.wav"
        )
        print(f"✅ Clone successful! Saved to {result}")
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"❌ Test failed with error: {e}")

if __name__ == "__main__":
    test_clone()
