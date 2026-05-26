import os
import subprocess
import requests
import asyncio
import time
import json
from pathlib import Path
from vieneu import Vieneu

# VieNeu-TTS API endpoint defaults
TTS_API_URL = os.getenv("TTS_API_URL", "http://127.0.0.1:23333/v1")

# Docker config
DOCKER_IMAGE = os.getenv("TTS_DOCKER_IMAGE", "pnnbao/vieneu-tts:serve")
DOCKER_CONTAINER_NAME = "vieneu-tts-server"
DOCKER_PORT = 23333
DOCKER_STARTUP_TIMEOUT = 120  # seconds to wait for Docker to be ready

# EdgeTTS voice mapping
EDGE_VOICE_MAP = {
    "Hoài My (Nữ Nam)": "vi-VN-HoaiMyNeural",
    "Nam Minh (Nam Bắc)": "vi-VN-NamMinhNeural",
}

# Channel/Model ID for VieNeu-TTS
MODEL_ID = os.getenv("TTS_MODEL_ID", "pnnbao-ump/VieNeu-TTS")


class VoiceEngine:
    """
    Unified voice engine supporting:
    - VieNeu-TTS (local server via SDK Remote Mode)
    - Microsoft EdgeTTS (cloud, no server needed)
    """
    
    def __init__(self, discover_on_init=True):
        self.api_url = TTS_API_URL
        self.tts = None
        self._docker_started = False
        
        # 1. Try to find an existing server on common ports
        if discover_on_init:
            self._discover_and_init()

    def _discover_and_init(self) -> bool:
        """Scan common ports to see if a VieNeu-TTS server is already running and init SDK."""
        ports = [23333, 23334, 23335]
        print("🔍 Searching for active VieNeu-TTS server...")
        
        for p in ports:
            # Use base URL for health check
            test_base = f"http://127.0.0.1:{p}/v1"
            try:
                # LMDeploy server lists models at /v1/models (standard OpenAI/LMDeploy endpoint)
                resp = requests.get(f"{test_base}/models", timeout=2)
                if resp.status_code == 200:
                    self.api_url = test_base
                    print(f"✅ Found active VieNeu-TTS server at {test_base}")
                    try:
                        self.tts = Vieneu(mode='remote', api_base=test_base, model_name=MODEL_ID)
                        print("📡 SDK Remote Mode initialized successfully.")
                        return True
                    except Exception as e:
                        print(f"⚠️ Error initializing SDK: {e}")
            except Exception:
                continue
        
        print("⚠️ No active server found. Will attempt auto-start if Docker is available.")
        return False

    def check_connection(self) -> bool:
        """Check if TTS server is reachable. Auto-starts Docker if not."""
        if self.tts:
            try:
                # Test connection by listing voices (this actually calls the remote server)
                voices = self.tts.list_preset_voices()
                if voices:
                    print(f"✅ TTS Server online. Found {len(voices)} voices.")
                    return True
            except Exception:
                pass
        
        # If not initialized or connection failed, try discovery again (in case it started elsewhere)
        if self._discover_and_init():
            return True
            
        # Last resort: Auto-start Docker
        self._auto_start_docker()
        return self.tts is not None

    def _is_docker_available(self) -> bool:
        """Check if Docker is installed and running."""
        try:
            result = subprocess.run(
                ["docker", "info"],
                capture_output=True, text=True, timeout=10
            )
            return result.returncode == 0
        except Exception:
            return False

    def _is_container_running(self) -> bool:
        """Check if the VieNeu-TTS container is already running."""
        try:
            result = subprocess.run(
                ["docker", "ps", "--filter", f"name={DOCKER_CONTAINER_NAME}", "--format", "{{.Status}}"],
                capture_output=True, text=True, timeout=10
            )
            return bool(result.stdout.strip())
        except Exception:
            return False

    def _find_free_port(self, start_port: int, max_attempts: int = 10) -> int:
        """Find an available port starting from start_port."""
        import socket
        for port in range(start_port, start_port + max_attempts):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(("0.0.0.0", port))
                    return port
                except OSError:
                    continue
        return start_port

    def _cleanup_docker(self, port: int):
        """Force cleanup any existing containers and networks to avoid port conflicts."""
        subprocess.run(["docker", "rm", "-f", DOCKER_CONTAINER_NAME], capture_output=True, timeout=10)
        try:
            result = subprocess.run(
                ["docker", "ps", "-a", "--filter", f"publish={port}", "--format", "{{.ID}}"],
                capture_output=True, text=True, timeout=10
            )
            for cid in result.stdout.strip().split():
                if cid: subprocess.run(["docker", "rm", "-f", cid], capture_output=True, timeout=10)
        except Exception: pass
        subprocess.run(["docker", "network", "prune", "-f"], capture_output=True, timeout=10)
        time.sleep(2)

    def _auto_start_docker(self):
        """Automatically start VieNeu-TTS Docker container."""
        if self._docker_started or not self._is_docker_available():
            return
            
        print(f"🐳 Đang tự động khởi động Docker VieNeu-TTS...")
        target_port = self._find_free_port(DOCKER_PORT)
        
        max_attempts = 2
        for attempt in range(1, max_attempts + 1):
            try:
                self._cleanup_docker(target_port)
                
                # Create local cache directory mapped to container
                cache_dir = os.path.abspath("tts_cache")
                os.makedirs(cache_dir, exist_ok=True)
                
                # Standard command with tunnel as per start_tts.bat and user request
                cmd = [
                    "docker", "run", "-d",
                    "--name", DOCKER_CONTAINER_NAME,
                    "--gpus", "all",
                    "-p", f"{target_port}:{DOCKER_PORT}",
                    "-v", f"{cache_dir}:/root/.cache/huggingface",
                    DOCKER_IMAGE,
                    "--tunnel"
                ]
                
                print(f"   🚀 Chạy Docker trên port {target_port}...")
                print(f"   💾 Lưu cache model tại: {cache_dir}")
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0:
                    self.api_url = f"http://127.0.0.1:{target_port}/v1"
                    self._docker_started = True
                    self._wait_for_server()
                    return
                
                error_msg = result.stderr.strip()
                if "networking" in error_msg.lower() or "connectivity" in error_msg.lower():
                    target_port = self._find_free_port(target_port + 1)
                    continue
                
                print(f"❌ Lỗi khởi động: {error_msg[:200]}")
                break
            except Exception as e:
                print(f"❌ Lỗi: {e}")
                break

    def _wait_for_server(self):
        """Wait for TTS server to be ready after Docker start."""
        print(f"   ⏳ Đang chờ TTS Server khởi động (tối đa {DOCKER_STARTUP_TIMEOUT}s)...")
        start_time = time.time()
        while time.time() - start_time < DOCKER_STARTUP_TIMEOUT:
            try:
                resp = requests.get(f"{self.api_url}/models", timeout=5)
                if resp.status_code == 200:
                    self.tts = Vieneu(mode='remote', api_base=self.api_url, model_name=MODEL_ID)
                    print(f"   ✅ TTS Server sẵn sàng! ({int(time.time() - start_time)}s)")
                    return
            except Exception: pass
            time.sleep(5)
        print("   ⚠️ Quá thời gian chờ server.")

    def get_voices(self) -> list:
        """Get list of available voice names."""
        if not self.tts: return []
        try:
            voices = self.tts.list_preset_voices()
            return [desc for desc, name in voices]
        except Exception: return []

    def generate_audio(self, text: str, output_path: str, voice_name: str = None, 
                       ref_audio_path: str = None, ref_text: str = None, provider: str = "VieNeu-TTS") -> str:
        """Generate audio file."""
        try:
            if provider == "EdgeTTS":
                return self._generate_edge_tts(text, voice_name, output_path)
            
            if not self.tts:
                if not self.check_connection(): return None
            
            # Find the internal voice ID for the display name
            preset_voices = self.tts.list_preset_voices()
            voice_id = None
            for desc, vid in preset_voices:
                if desc == voice_name:
                    voice_id = vid
                    break
            
            # Process using official SDK utility methods
            from vieneu_utils.core_utils import split_text_into_chunks, join_audio_chunks
            import numpy as np
            import soundfile as sf
            
            text_chunks = split_text_into_chunks(text, max_chars=256)
            all_wavs = []
            sr = 24000
            
            # Pre-encode reference audio or fetch preset to prevent re-encoding per chunk
            ref_codes = None
            ref_text_raw = None
            v_data = None
            
            if ref_audio_path and ref_text:
                print(f"🎤 Encoding reference audio: {os.path.basename(ref_audio_path)}")
                ref_codes = self.tts.encode_reference(ref_audio_path)
                ref_text_raw = ref_text
            else:
                print(f"🎤 Using preset voice: {voice_name}")
                v_data = self.tts.get_preset_voice(voice_id)
                ref_codes = v_data.get('codes')
                ref_text_raw = v_data.get('text')

            print(f"🎤 Generating {len(text_chunks)} chunks...")
            
            for i, chunk in enumerate(text_chunks):
                try:
                    # Pass ref_codes directly to bypass re-encoding and prevent mismatch
                    chunk_wav = self.tts.infer(
                        text=chunk,
                        ref_codes=ref_codes,
                        ref_text=ref_text_raw
                    )
                    
                    if chunk_wav is not None and len(chunk_wav) > 0:
                        all_wavs.append(chunk_wav)
                except Exception as e:
                    print(f"   ⚠️ Error generating chunk {i+1}: {e}")
                    
            if not all_wavs:
                print("❌ Voice generation failed: No valid audio chunks generated.")
                return None

            # Join with the exact silence ratio used in gradio_app.py (0.15s)
            final_wav = join_audio_chunks(all_wavs, sr=sr, silence_p=0.15)

            try:
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                sf.write(output_path, final_wav, sr)
                print(f"✅ Audio saved: {output_path}")
            except Exception as e:
                print(f"   ⚠️ Error saving audio: {e}")
                return None
                
            return output_path
            
        except Exception as e:
            print(f"❌ Voice generation error: {e}")
            return None

    def _generate_edge_tts(self, text: str, voice_name: str, output_path: str) -> str:
        """Generate audio using Microsoft EdgeTTS (cloud)."""
        import edge_tts
        voice_id = EDGE_VOICE_MAP.get(voice_name, "vi-VN-HoaiMyNeural")
        print(f"☁️ Generating with EdgeTTS ({voice_id})...")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        async def _run():
            communicate = edge_tts.Communicate(text, voice_id)
            await communicate.save(output_path)
        
        max_retries = 3
        backoff_factor = 5  # 5s, 10s, 15s...
        
        for attempt in range(max_retries):
            try:
                # Bỏ thời gian chờ nhân tạo để tăng tốc độ gen song song tối đa
                asyncio.run(_run())
                if os.path.exists(output_path):
                    return output_path
            except Exception as e:
                print(f"   ⚠️ EdgeTTS lỗi (lần {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    sleep_time = backoff_factor * (attempt + 1)
                    print(f"   ⏳ Chờ {sleep_time}s rồi thử lại...")
                    time.sleep(sleep_time)
                else:
                    print(f"❌ EdgeTTS thất bại hoàn toàn sau {max_retries} lần thử.")
                    return None
            
        return None
