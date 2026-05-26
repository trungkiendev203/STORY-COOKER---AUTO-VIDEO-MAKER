# 🐛 Known Bugs & Issues - STORY COOKER

> File này ghi lại các lỗi đã biết, nguyên nhân, và hướng fix.
> Mỗi khi gặp lỗi mới → **BẮT BUỘC** note vào đây trước khi fix.

---

## [BUG-001] Audio/Subtitle không khớp với khung hình (Lồng Tiếng)

**Mức độ**: 🔴 Critical  
**Module**: `core/dubbing_pipeline.py`, `core/audio_mixer.py`  
**Phát hiện**: 2026-03-03  
**Trạng thái**: ✅ Fixed (2026-03-03)

### Triệu chứng
- Giọng lồng tiếng (TTS) phát chậm hơn hoặc nhanh hơn so với video gốc
- Phụ đề hiển thị không khớp với câu đang nói
- Người dùng phản ánh: *"giọng nói và phụ đề quá chậm không hề khớp với khung hình"*

### Nguyên nhân nghi ngờ
1. **Tốc độ TTS không bằng tốc độ gốc**: Câu tiếng Việt sau dịch thường dài hơn câu gốc → TTS đọc lâu hơn thời slot gốc
2. **Không stretch/compress audio**: `audio_mixer.py` ghép TTS audio trực tiếp vào timeline gốc mà không điều chỉnh tốc độ
3. **Timing từ STT không chính xác**: Gemini/Whisper có thể trả về timestamp lệch ± vài giây, đặc biệt với audio dài
4. **`recalculated_timings` không được dùng**: `DubbingJob` có field `recalculated_timings` nhưng có thể pipeline chưa gọi đúng chỗ

### Fix đã áp dụng
- **Phase 1** `assemble_dubbed_audio`: Lưu lại `original_start` và `original_end` từ STT vào mỗi segment record
- **Phase 2** rewritten: Với mỗi segment, tính `original_slot = original_end - original_start`, apply `ffmpeg atempo` để TTS vừa khít slot gốc
  - `ratio = tts_dur / original_slot` (>1 = TTS dài → tăng tốc, <1 = TTS ngắn → giảm tốc)
  - Clamp: `0.75x ≤ speed ≤ 1.5x` để không biến dạng giọng
  - Bỏ qua nếu sai lệch < 5% hoặc slot < 0.3s
- Subtitle timing output dùng `original_start` của từng segment → phụ đề luôn khớp khung hình

### Files liên quan
- [`core/audio_mixer.py`](file:///c:/Users/kiend/STORY-COOKER/core/audio_mixer.py) — ghép audio
- [`core/dubbing_pipeline.py`](file:///c:/Users/kiend/STORY-COOKER/core/dubbing_pipeline.py) — `step_sync_audio()`, `step_generate_subtitles()`
- [`core/translation_service.py`](file:///c:/Users/kiend/STORY-COOKER/core/translation_service.py) — prompt tối ưu độ dài câu

### Ghi chú thêm
- `translation_service.py` prompt đã có yêu cầu *"~3-4 từ/giây"* nhưng chưa enforce về mặt kỹ thuật
- Cần benchmark: tạo TTS 1 segment → đo duration → so sánh với slot gốc → tính rate

---

## [BUG-002] Gemini STT/Translation Rate Limit → 404 Model Not Found

**Mức độ**: 🟡 Medium  
**Module**: `core/ai_provider.py`, `core/stt_service.py`  
**Phát hiện**: 2026-03-03  
**Trạng thái**: ✅ Fixed (2026-03-03)

### Triệu chứng
```
⚠️ STT rate limit (lần 1/5), chờ 15s...
⚠️ STT rate limit (lần 2/5), chờ 30s...
⚠️ Model gemini-2.0-flash-lite không khả dụng, thử model khác...
```

### Fix đã áp dụng
- Đổi sang `while` loop trong `_call_gemini_text()` → lỗi 404 không tốn retry slot
- Model pool dùng stable alias: `gemini-flash-latest`, `gemini-flash-lite-latest`
- Thêm cross-provider fallback: Gemini rate limit → OpenAI → Whisper local

---

## [BUG-003] 503 UNAVAILABLE không trigger cross-provider fallback

**Mức độ**: 🔴 Critical  
**Module**: `core/stt_service.py`  
**Phát hiện**: 2026-03-03  
**Trạng thái**: ✅ Fixed (2026-03-03)

### Triệu chứng
```
STT thất bại sau 5 lần: 503 UNAVAILABLE: {'error': {'code': 503, 
'message': 'This model is currently experiencing high demand...'}}
```

### Nguyên nhân
Trong `_transcribe_chunk()`, chỉ lỗi **429** mới gọi `_cross_provider_stt_fallback()`.  
Lỗi **503** chỉ retry rồi raise `Exception` → không chuyển sang OpenAI hay Whisper local.

### Fix đã áp dụng
Gộp 429 và 503 vào cùng một nánh xử lý — khi hết retry đều gọi `_cross_provider_stt_fallback()`:
```python
is_quota    = "429" in err_str or "RESOURCE_EXHAUSTED" in err_str
is_overload = "503" in err_str or "UNAVAILABLE" in err_str or "high demand" in err_str.lower()
if is_quota or is_overload:
    if attempt < max_retries - 1:
        ...
    else:
        return self._cross_provider_stt_fallback(audio_path, time_offset)
```

---

## Template ghi bug mới

```markdown
## [BUG-XXX] Tên lỗi ngắn gọn

**Mức độ**: 🔴 Critical / 🟡 Medium / 🟢 Low  
**Module**: file liên quan  
**Phát hiện**: YYYY-MM-DD  
**Trạng thái**: 🔴 Open / 🟡 In Progress / ✅ Fixed

### Triệu chứng
...

### Nguyên nhân nghi ngờ
...

### Hướng fix
...
```
