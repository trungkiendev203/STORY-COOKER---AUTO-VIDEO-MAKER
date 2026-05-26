import sys
import os
import time

# Ensure we can import core modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.voice_engine import VoiceEngine

def test_generation():
    engine = VoiceEngine()
    
    # Wait for connection
    retries = 5
    while retries > 0 and not engine.check_connection():
        print("Waiting for TTS server...")
        time.sleep(2)
        retries -= 1
        
    if not engine.check_connection():
        print("Could not connect to TTS server.")
        return

    test_text = """Xin chào, đây là một bài kiểm tra để đánh giá chất lượng giọng đọc AI của hệ thống. 
Mục tiêu là xem xét liệu thay đổi thông số temperature và top_k có làm giảm hiện tượng lặp từ và cải thiện độ ổn định hay không.
Nếu bạn nghe thấy đoạn âm thanh này mượt mà, ngắt nghỉ đúng chỗ và không bị vấp đĩa, thì chứng tỏ thuật toán mới đã hoạt động rất hiệu quả!
VieNeu-TTS là một mô hình rất tốt nếu biết cách tối ưu hóa đầu vào."""

    output_path = os.path.abspath("test_tts_quality_output.wav")
    
    print(f"\nGeneratin TTS Audio to {output_path}...")
    start = time.time()
    
    result = engine.generate_audio(
        text=test_text,
        output_path=output_path,
        voice_name="pnnbao-ump/VieNeu-TTS", # Let the engine fallback to default if not exact
        provider="VieNeu-TTS"
    )
    
    if result and os.path.exists(result):
        # Calculate duration
        try:
            from pydub import AudioSegment
            audio = AudioSegment.from_file(result)
            duration = len(audio) / 1000.0
            print(f"✅ Success! Generated {duration:.1f}s of audio in {time.time() - start:.1f}s.")
        except Exception as e:
            print(f"✅ Success! Saved to {result} (could not verify duration: {e})")
    else:
        print("❌ Generation failed.")

if __name__ == "__main__":
    test_generation()
