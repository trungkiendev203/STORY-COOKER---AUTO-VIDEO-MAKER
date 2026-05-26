"""
STORY COOKER - Translation Service
Dịch thuật và tối ưu câu chữ cho lồng tiếng.
Mặc định: Google Translate (miễn phí) + Vietnamese Post-Processor (tự nhiên hoá)
Tuỳ chọn: Gemini / OpenAI API
"""
import os
import json
import time
import re
from dataclasses import dataclass, asdict
from typing import List, Optional, Callable

from core.ai_provider import get_text_completion, get_provider_config
from core.circuit_breaker import get_breaker
from core.vn_post_processor import refine as vn_refine


@dataclass
class TranslatedSegment:
    """Một đoạn đã dịch và tối ưu"""
    start: float
    end: float
    original: str
    translated: str
    optimized: str        # Bản tối ưu cho TTS
    language: str = ""


class TranslationService:
    """
    Dịch thuật và tối ưu nội dung cho lồng tiếng.
    
    Pipeline:
    1. Dịch sang tiếng Việt (giữ context, thuật ngữ, cảm xúc)
    2. Tối ưu cho voice-over (độ dài câu ≈ gốc, dễ đọc)
    """
    
    # Gom 12 segments/batch → 103 segments ≈ 9 API requests (trong 15 RPM)
    BATCH_SIZE = 12

    # Delay giữa các batch — vừa đủ tránh burst (60s/15RPM ≈ 4s)
    BATCH_DELAY_SEC = 4.0
    
    def __init__(self, api_key: Optional[str] = None, provider: Optional[str] = None):
        cfg = get_provider_config()
        # Ưu tiên translation_provider riêng, mặc định "google" (miễn phí)
        self.provider = provider or cfg.get("translation_provider", "google")
        
        # Chỉ yêu cầu API key cho Gemini/OpenAI/DeepSeek, không cần cho Google Translate
        if self.provider in ("gemini", "openai", "deepseek"):
            if api_key:
                self.api_key = api_key
            else:
                if self.provider == "openai":
                    self.api_key = cfg["openai_key"]
                elif self.provider == "deepseek":
                    self.api_key = cfg["deepseek_key"]
                else:
                    self.api_key = cfg["gemini_key"]
            
            if not self.api_key:
                if self.provider == "openai":
                    provider_name = "OpenAI"
                elif self.provider == "deepseek":
                    provider_name = "DeepSeek"
                else:
                    provider_name = "Gemini"
                raise ValueError(f"Thiếu API key cho {provider_name}!")
        else:
            self.api_key = None
    
    def translate_segments(self, segments: list,
                           progress_callback: Callable = None) -> List[TranslatedSegment]:
        """
        Dịch và tối ưu toàn bộ danh sách segments.
        
        Nếu provider=google: dùng Google Translate + Vietnamese Post-Processor
        Nếu provider=gemini/openai: dùng AI API với circuit breaker
        """
        if not segments:
            return []
        
        # Google Translate path — mặc định, miễn phí
        if self.provider == "google":
            return self._translate_google_with_postprocess(segments, progress_callback)
        
        # AI API path (Gemini/OpenAI/DeepSeek) — có circuit breaker
        # Config tối ưu cho API: Batch lớn hơn (40) + Chạy song song (3 luồng) để lướt qua nhanh
        API_BATCH_SIZE = 40
        MAX_API_WORKERS = 3
        
        all_translated = [None] * len(segments)
        
        batches = []
        for i in range(0, len(segments), API_BATCH_SIZE):
            batches.append((i, segments[i:min(i + API_BATCH_SIZE, len(segments))]))
        
        total_batches = len(batches)
        breaker = get_breaker(self.provider)
        
        from concurrent.futures import ThreadPoolExecutor, as_completed
        import threading
        
        done_batches = 0
        lock = threading.Lock()
        
        def _process_api_batch(batch_info):
            start_i, batch_segs = batch_info
            
            can, _ = breaker.can_proceed()
            if not can:
                print(f"⏸️ Circuit breaker OPEN — dùng Google Translate thay thế")
                return start_i, self._translate_google_fallback(batch_segs)
            
            return start_i, self._translate_batch(batch_segs)

        with ThreadPoolExecutor(max_workers=MAX_API_WORKERS) as executor:
            future_to_idx = {
                executor.submit(_process_api_batch, batch_info): batch_info[0]
                for batch_info in batches
            }
            
            for future in as_completed(future_to_idx):
                start_i = future_to_idx[future]
                try:
                    _, translated_batch = future.result()
                    # Mappy lại vào đúng vị trí để giữ nguyên thứ tự
                    for offset, t_seg in enumerate(translated_batch):
                        if start_i + offset < len(all_translated):
                            all_translated[start_i + offset] = t_seg
                except Exception as e:
                    print(f"⚠️ Lỗi thread API dịch: {e}")
                    # Fallback Google nếu thread văng
                    # Tính toán lại batch segment tương ứng
                    batch_segs = next(b[1] for b in batches if b[0] == start_i)
                    fallback_res = self._translate_google_fallback(batch_segs)
                    for offset, t_seg in enumerate(fallback_res):
                        if start_i + offset < len(all_translated):
                            all_translated[start_i + offset] = t_seg

                with lock:
                    done_batches += 1
                    if progress_callback:
                        from config import GEMINI_MODEL
                        if self.provider == "gemini":
                            provider_name = GEMINI_MODEL
                        elif self.provider == "deepseek":
                            provider_name = "DeepSeek"
                        else:
                            provider_name = "OpenAI GPT"
                        progress_callback(f"Đang dịch thuật ({provider_name})... (Batch {done_batches}/{total_batches})")

        # Lọc ra (trường hợp có lỗi làm None lọt vào
        final_results = [seg for seg in all_translated if seg is not None]
        return final_results
    
    def _translate_google_with_postprocess(self, segments: list,
                                             progress_callback: Callable = None) -> List[TranslatedSegment]:
        """
        Dịch bằng Google Translate + Vietnamese Post-Processor.
        Pipeline: Google Translate (raw) → vn_refine() → output tự nhiên
        Tối ưu: batch 50 câu + 5 luồng song song = siêu nhanh
        """
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        total = len(segments)
        if progress_callback:
            progress_callback(f"Đang dịch thuật (Google Translate)... (0/{total})")
        
        try:
            from deep_translator import GoogleTranslator
        except ImportError:
            print("⚠️ deep-translator không được cài. Chạy: pip install deep-translator")
            return [
                TranslatedSegment(
                    start=s.start, end=s.end,
                    original=s.text,
                    translated=s.text,
                    optimized=s.text,
                    language=getattr(s, 'language', '')
                ) for s in segments
            ]

        BATCH_SIZE = 50
        SEPARATOR = "\n|||SEP|||\n"
        MAX_WORKERS = 5  # 5 luồng song song
        
        # Chia segments thành các batch
        batches = []
        for i in range(0, total, BATCH_SIZE):
            batches.append(segments[i:min(i + BATCH_SIZE, total)])
        
        def _translate_one_batch(batch_segs):
            """Dịch 1 batch (chạy trong thread riêng)"""
            translator = GoogleTranslator(source='auto', target='vi')
            batch_texts = [seg.text for seg in batch_segs]
            combined_text = SEPARATOR.join(batch_texts)
            
            try:
                combined_translated = translator.translate(combined_text)
                if not combined_translated:
                    return batch_texts
                
                translated_parts = combined_translated.split("|||SEP|||")
                translated_parts = [p.strip() for p in translated_parts]
                
                if len(translated_parts) != len(batch_segs):
                    # Fallback: dịch từng câu
                    translated_parts = []
                    for seg in batch_segs:
                        try:
                            t = translator.translate(seg.text)
                            translated_parts.append(t if t else seg.text)
                        except:
                            translated_parts.append(seg.text)
                
                return translated_parts
            except Exception as e:
                print(f"⚠️ Google Translate batch lỗi: {e}")
                return batch_texts
        
        # === CHẠY SONG SONG 5 LUỒNG ===
        batch_results = [None] * len(batches)
        done_count = 0
        
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            future_to_idx = {
                executor.submit(_translate_one_batch, batch): idx
                for idx, batch in enumerate(batches)
            }
            
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                try:
                    batch_results[idx] = future.result()
                except Exception as e:
                    print(f"⚠️ Thread lỗi batch {idx}: {e}")
                    batch_results[idx] = [seg.text for seg in batches[idx]]
                
                done_count += len(batches[idx])
                if progress_callback:
                    progress_callback(f"⚡ Đang dịch song song... ({done_count}/{total})")
        
        # Ghép kết quả theo đúng thứ tự
        result = []
        for idx, batch_segs in enumerate(batches):
            translated_parts = batch_results[idx]
            for i, seg in enumerate(batch_segs):
                raw = translated_parts[i] if i < len(translated_parts) else seg.text
                optimized = vn_refine(raw)
                result.append(TranslatedSegment(
                    start=seg.start,
                    end=seg.end,
                    original=seg.text,
                    translated=raw,
                    optimized=optimized,
                    language=getattr(seg, 'language', '')
                ))

        if progress_callback:
            progress_callback(f"✅ Dịch xong {total} segments")
        return result

    def _translate_google_fallback(self, segments: list) -> List[TranslatedSegment]:
        """
        Google Translate fallback (dùng khi AI API bị rate limit).
        Cũng áp dụng Vietnamese Post-Processor.
        """
        return self._translate_google_with_postprocess(segments)

    def _translate_batch(self, segments: list) -> List[TranslatedSegment]:
        """Dịch một batch segments bằng AI API (Gemini/OpenAI/DeepSeek)"""
        
        seg_data = []
        for seg in segments:
            seg_data.append({
                "id": len(seg_data),
                "start": seg.start,
                "end": seg.end,
                "text": seg.text,
                "language": getattr(seg, 'language', 'unknown'),
                "duration_sec": round(seg.end - seg.start, 2)
            })
        
        segments_json = json.dumps(seg_data, ensure_ascii=False, indent=2)
        
        prompt = f"""Bạn là chuyên gia dịch thuật và biên tập lồng tiếng chuyên nghiệp.

NHIỆM VỤ: Dịch các câu thoại sau sang tiếng Việt VÀ tối ưu cho việc đọc thành tiếng (voice-over).

INPUT SEGMENTS:
{segments_json}

YÊU CẦU DỊCH THUẬT:
1. Dịch TỰ NHIÊN sang tiếng Việt, không dịch máy
2. Giữ đúng ngữ cảnh, sắc thái cảm xúc, thuật ngữ chuyên ngành
3. Thuật ngữ kỹ thuật/tên riêng giữ nguyên hoặc phiên âm hợp lý
4. Đảm bảo mạch văn liên tục giữa các câu

YÊU CẦU TỐI ƯU CHO VOICE-OVER:
1. Câu phải DỄ ĐỌC THÀNH TIẾNG (văn nói, không văn viết)
2. Độ dài câu tiếng Việt phải TƯƠNG ĐƯƠNG thời lượng gốc (duration_sec)
   - Quy tắc: ~3-4 từ tiếng Việt mỗi giây
   - Nếu gốc 3 giây → câu Việt khoảng 9-12 từ
3. Tránh câu quá dài (khó đọc một hơi) hoặc quá ngắn (lãng phí thời gian)
4. Thêm dấu phẩy ở chỗ cần ngắt nhịp tự nhiên
5. Tránh từ ngữ khó phát âm hoặc gây hiểu nhầm khi nghe

Trả về CHÍNH XÁC format JSON (không thêm markdown):
[
  {{
    "id": 0,
    "translated": "Bản dịch tiếng Việt",
    "optimized": "Bản tối ưu cho đọc thành tiếng"
  }}
]

QUAN TRỌNG:
- Trả về ĐỦ số lượng items bằng input ({len(seg_data)} items)
- ID phải khớp với input
- "optimized" là phiên bản cuối cùng sẽ được đọc thành tiếng"""

        try:
            response_text = get_text_completion(
                prompt=prompt,
                provider=self.provider,
                api_key=self.api_key,
                max_retries=2,
            )
            return self._parse_translation_response(response_text, segments)
            
        except Exception as e:
            err_str = str(e)
            is_rate_limit = "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "rate" in err_str.lower()
            
            # Cross-provider fallback: thử provider còn lại trước khi dùng Google Translate
            cfg = get_provider_config()
            other_provider = "openai" if self.provider != "openai" else "gemini"
            # In case of deepseek, fallback to Gemini
            if self.provider == "deepseek":
                other_provider = "gemini"
            
            other_key = cfg["openai_key"] if other_provider == "openai" else cfg["gemini_key"]
            if other_provider == "deepseek":
                 other_key = cfg["deepseek_key"]
                 
            if other_key:
                if other_provider == "openai":
                     provider_label = "OpenAI GPT"
                elif other_provider == "deepseek":
                     provider_label = "DeepSeek"
                else:
                     provider_label = "Gemini"
                print(f"⚠️ {self.provider} lỗi. Chuyển sang {provider_label}...")
                try:
                    response_text = get_text_completion(
                        prompt=prompt,
                        provider=other_provider,
                        api_key=other_key,
                        max_retries=2,
                    )
                    result = self._parse_translation_response(response_text, segments)
                    print(f"✅ {provider_label} fallback thành công!")
                    return result
                except Exception as e2:
                    print(f"⚠️ {provider_label} cũng lỗi: {e2}")
            
            # Cuối cùng → Google Translate
            print("⚠️ Cả 2 AI đều lỗi. Chuyển sang Google Translate miễn phí...")
            return self._translate_google_fallback(segments)
    
    def _parse_translation_response(self, response_text: str,
                                     original_segments: list) -> List[TranslatedSegment]:
        """Parse JSON response → TranslatedSegment list"""
        text = response_text.strip()
        text = re.sub(r'^```(?:json)?\s*', '', text)
        text = re.sub(r'\s*```$', '', text)
        text = text.strip()
        
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r'\[.*\]', text, re.DOTALL)
            if match:
                data = json.loads(match.group())
            else:
                raise ValueError(f"Không parse được translation JSON: {text[:300]}")
        
        result_map = {}
        for item in data:
            idx = item.get("id", -1)
            result_map[idx] = item
        
        translated_segments = []
        for i, seg in enumerate(original_segments):
            item = result_map.get(i, {})
            ts = TranslatedSegment(
                start=seg.start,
                end=seg.end,
                original=seg.text,
                translated=item.get("translated", seg.text),
                optimized=item.get("optimized", item.get("translated", seg.text)),
                language=getattr(seg, 'language', '')
            )
            translated_segments.append(ts)
        
        return translated_segments
    
    def update_segment(self, segment: TranslatedSegment, 
                       new_translated: str = None,
                       new_optimized: str = None) -> TranslatedSegment:
        """Cho phép user chỉnh sửa từng segment"""
        if new_translated is not None:
            segment.translated = new_translated
        if new_optimized is not None:
            segment.optimized = new_optimized
        return segment
    
    def segments_to_dict(self, segments: List[TranslatedSegment]) -> List[dict]:
        """Serialize segments"""
        return [asdict(s) for s in segments]
    
    def segments_from_dict(self, data: List[dict]) -> List[TranslatedSegment]:
        """Deserialize segments"""
        return [TranslatedSegment(**d) for d in data]


if __name__ == "__main__":
    print("🧪 Testing Translation Service...")
    try:
        ts = TranslationService()
        print(f"✅ Khởi tạo thành công! Provider: {ts.provider}")
    except Exception as e:
        print(f"❌ Lỗi: {e}")
