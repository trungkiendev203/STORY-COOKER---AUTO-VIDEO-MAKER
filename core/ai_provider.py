"""
STORY COOKER - AI Provider Abstraction Layer
Hỗ trợ 2 nhà cung cấp: Google Gemini và OpenAI GPT
Tích hợp: Rate Limiter, Circuit Breaker, Backoff + Jitter
"""
import os
import json
import time
import re
import random
import threading
from typing import Optional

from core.circuit_breaker import get_breaker


# ============================================================================
# GLOBAL RATE LIMITER (Token Bucket)
# ============================================================================

class _RateLimiter:
    """Token bucket rate limiter toàn cục — tránh burst vượt RPM."""
    
    def __init__(self, rpm: int = 12, burst: int = 2):
        self.rpm = rpm
        self.interval = 60.0 / rpm   # ~5s giữa mỗi request
        self.burst = burst
        self.tokens = float(burst)
        self.last_refill = time.time()
        self._lock = threading.Lock()
    
    def acquire(self) -> float:
        """
        Lấy 1 token. Trả về số giây cần chờ (0 = không cần chờ).
        """
        with self._lock:
            now = time.time()
            elapsed = now - self.last_refill
            self.tokens = min(self.burst, self.tokens + elapsed * self.rpm / 60.0)
            self.last_refill = now
            
            if self.tokens >= 1.0:
                self.tokens -= 1.0
                return 0.0
            
            wait = (1.0 - self.tokens) * self.interval
            self.tokens = 0.0
            return wait


_gemini_limiter = _RateLimiter(rpm=12, burst=2)


# ============================================================================
# BACKOFF HELPERS
# ============================================================================

def _backoff_with_jitter(attempt: int, base: float = 4.0, cap: float = 10.0) -> float:
    """Exponential backoff với jitter ±30%, capped."""
    wait = min(base * (2 ** attempt), cap)
    return wait * random.uniform(0.7, 1.3)


# ============================================================================
# CONFIG
# ============================================================================

def get_provider_config() -> dict:
    """
    Đọc cấu hình provider hiện tại từ environment.
    
    Returns:
        dict với keys: provider, gemini_key, openai_key, gemini_model, openai_model
    """
    from config import (
        AI_PROVIDER, STT_PROVIDER, GEMINI_API_KEY, OPENAI_API_KEY, DEEPSEEK_API_KEY,
        GEMINI_MODEL, OPENAI_MODEL, DEEPSEEK_MODEL, TRANSLATION_PROVIDER
    )
    return {
        "provider": AI_PROVIDER,
        "stt_provider": STT_PROVIDER,
        "translation_provider": TRANSLATION_PROVIDER,
        "gemini_key": GEMINI_API_KEY,
        "openai_key": OPENAI_API_KEY,
        "deepseek_key": DEEPSEEK_API_KEY,
        "gemini_model": GEMINI_MODEL,
        "openai_model": OPENAI_MODEL,
        "deepseek_model": DEEPSEEK_MODEL,
    }


def get_active_key(provider: str = None) -> str:
    """Lấy API key của provider đang active."""
    cfg = get_provider_config()
    p = provider or cfg["provider"]
    if p == "openai":
        return cfg["openai_key"]
    elif p == "deepseek":
        return cfg["deepseek_key"]
    return cfg["gemini_key"]


# ============================================================================
# TEXT COMPLETION (Script Generation, Translation)
# ============================================================================

def get_text_completion(
    prompt: str,
    provider: str = None,
    api_key: str = None,
    model: str = None,
    max_retries: int = 2,
    temperature: float = None,
    max_output_tokens: int = None,
) -> str:
    """
    Gọi API text completion cho cả Gemini và OpenAI.
    Tích hợp rate limiter và circuit breaker.
    """
    cfg = get_provider_config()
    p = provider or cfg["provider"]
    
    if p == "openai":
        key = api_key or cfg["openai_key"]
        mdl = model or cfg["openai_model"]
        if not key:
            raise ValueError("Thiếu OPENAI_API_KEY! Vào ⚙️ Cài Đặt API để nhập key.")
        return _call_openai_text(key, prompt, mdl, max_retries, temperature, max_output_tokens)
    elif p == "deepseek":
        key = api_key or cfg["deepseek_key"]
        mdl = model or cfg["deepseek_model"]
        if not key:
            raise ValueError("Thiếu DEEPSEEK_API_KEY! Vào ⚙️ Cài Đặt API để nhập key.")
        return _call_deepseek_text(key, prompt, mdl, max_retries, temperature, max_output_tokens)
    else:
        key = api_key or cfg["gemini_key"]
        mdl = model or cfg["gemini_model"]
        if not key:
            raise ValueError("Thiếu GEMINI_API_KEY! Vào ⚙️ Cài Đặt API để nhập key.")
        return _call_gemini_text(key, prompt, mdl, max_retries, temperature, max_output_tokens)


def _call_gemini_text(api_key, prompt, model, max_retries, temperature, max_output_tokens):
    """Call Gemini API với rate limiter + circuit breaker + backoff jitter."""
    import google.genai as genai
    client = genai.Client(api_key=api_key)
    
    config = {}
    if temperature is not None:
        config['temperature'] = temperature
    if max_output_tokens is not None:
        config['max_output_tokens'] = max_output_tokens
    
    breaker = get_breaker("gemini")
    
    # Circuit breaker check trước khi bắt đầu
    can, cb_wait = breaker.can_proceed()
    if not can:
        print(f"⏸️ Circuit breaker OPEN, tạm nghỉ {cb_wait:.0f}s...")
        time.sleep(cb_wait)
    
    last_error = None
    model_pool = [model, 'gemini-flash-latest', 'gemini-flash-lite-latest']
    seen = set()
    model_pool = [m for m in model_pool if m not in seen and not seen.add(m)]
    model_idx = 0
    attempt = 0
    
    while attempt < max_retries:
        current_model = model_pool[min(model_idx, len(model_pool) - 1)]
        
        # Rate limiter: chờ nếu cần (tránh burst)
        rl_wait = _gemini_limiter.acquire()
        if rl_wait > 0:
            time.sleep(rl_wait)
        
        try:
            kwargs = {"model": current_model, "contents": prompt}
            if config:
                kwargs["config"] = config
            
            response = client.models.generate_content(**kwargs)
            
            if not response or not response.text:
                raise Exception("Gemini không trả về kết quả!")
            
            breaker.record_success()
            return response.text.strip()
            
        except Exception as e:
            last_error = e
            err_str = str(e)
            
            if "404" in err_str or "NOT_FOUND" in err_str:
                print(f"⚠️ Model {current_model} không khả dụng, chuyển sang model khác...")
                model_idx += 1
                if model_idx < len(model_pool):
                    continue
                raise Exception(f"Tất cả Gemini models đều không khả dụng: {err_str}")
            
            is_rate_limit = "429" in err_str or "RESOURCE_EXHAUSTED" in err_str
            is_overload = "503" in err_str or "UNAVAILABLE" in err_str or "high demand" in err_str.lower()
            
            if is_rate_limit or is_overload:
                breaker.record_failure()
                wait_time = _backoff_with_jitter(attempt)
                label = "rate limit" if is_rate_limit else "server quá tải"
                print(f"⚠️ {label} ({current_model}, lần {attempt+1}/{max_retries}), chờ {wait_time:.1f}s...")
                time.sleep(wait_time)
                attempt += 1
                continue
            
            # Lỗi khác → raise ngay
            raise
    
    # Hết retry → raise để caller xử lý cross-provider fallback
    raise Exception(f"Gemini API hết quota sau {max_retries} lần: {last_error}")


def _call_openai_text(api_key, prompt, model, max_retries, temperature, max_output_tokens):
    """Call OpenAI API cho text generation."""
    from openai import OpenAI
    client = OpenAI(api_key=api_key)
    
    last_error = None
    # Model fallback pool
    models = [model, 'gpt-4o-mini', 'gpt-3.5-turbo']
    seen = set()
    models = [m for m in models if m not in seen and not seen.add(m)]
    
    for attempt in range(max_retries):
        current_model = models[min(attempt, len(models) - 1)]
        try:
            kwargs = {
                "model": current_model,
                "messages": [{"role": "user", "content": prompt}],
            }
            if temperature is not None:
                kwargs["temperature"] = temperature
            if max_output_tokens is not None:
                kwargs["max_tokens"] = max_output_tokens
            
            response = client.chat.completions.create(**kwargs)
            
            text = response.choices[0].message.content
            if not text:
                raise Exception("OpenAI không trả về kết quả!")
            
            return text.strip()
            
        except Exception as e:
            last_error = e
            err_str = str(e)
            
            if "429" in err_str or "rate" in err_str.lower():
                if attempt < max_retries - 1:
                    wait_time = min(20 * (2 ** attempt), 120)
                    print(f"⚠️ Rate limit ({current_model}, lần {attempt+1}/{max_retries}), chờ {wait_time}s...")
                    time.sleep(wait_time)
                    continue
            
            if "503" in err_str or "502" in err_str:
                if attempt < max_retries - 1:
                    wait_time = min(5 * (2 ** attempt), 60)
                    time.sleep(wait_time)
                    continue
            
            if attempt == max_retries - 1:
                raise
    
    
    raise Exception(f"OpenAI API thất bại sau {max_retries} lần: {last_error}")


def _call_deepseek_text(api_key, prompt, model, max_retries, temperature, max_output_tokens):
    """Call DeepSeek API cho text generation using OpenAI compatible client."""
    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    
    last_error = None
    
    for attempt in range(max_retries):
        try:
            kwargs = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
            }
            if temperature is not None:
                kwargs["temperature"] = temperature
            if max_output_tokens is not None:
                kwargs["max_tokens"] = max_output_tokens
            
            response = client.chat.completions.create(**kwargs)
            
            text = response.choices[0].message.content
            if not text:
                raise Exception("DeepSeek không trả về kết quả!")
            
            return text.strip()
            
        except Exception as e:
            last_error = e
            err_str = str(e)
            
            if "429" in err_str or "rate" in err_str.lower():
                if attempt < max_retries - 1:
                    wait_time = min(20 * (2 ** attempt), 120)
                    print(f"⚠️ Rate limit ({model}, lần {attempt+1}/{max_retries}), chờ {wait_time}s...")
                    time.sleep(wait_time)
                    continue
            
            if "503" in err_str or "502" in err_str:
                if attempt < max_retries - 1:
                    wait_time = min(5 * (2 ** attempt), 60)
                    time.sleep(wait_time)
                    continue
            
            if attempt == max_retries - 1:
                raise
    
    raise Exception(f"DeepSeek API thất bại sau {max_retries} lần: {last_error}")


# ============================================================================
# STT (Speech-to-Text)  
# ============================================================================

def transcribe_audio_openai(api_key: str, audio_path: str, time_offset: float = 0.0) -> list:
    """
    STT bằng OpenAI Whisper API.
    
    Returns:
        List of dict {"start", "end", "text", "language"}
    """
    from openai import OpenAI
    client = OpenAI(api_key=api_key)
    
    with open(audio_path, "rb") as f:
        response = client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="verbose_json",
            timestamp_granularities=["segment"],
        )
    
    segments = []
    lang = getattr(response, 'language', 'unknown')
    
    for seg in getattr(response, 'segments', []):
        start = float(seg.get('start', 0)) + time_offset
        end = float(seg.get('end', 0)) + time_offset
        text = seg.get('text', '').strip()
        if text:
            segments.append({
                "start": round(start, 2),
                "end": round(end, 2),
                "text": text,
                "language": lang,
            })
    
    return segments
