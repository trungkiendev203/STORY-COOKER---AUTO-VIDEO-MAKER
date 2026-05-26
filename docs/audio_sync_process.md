# Quy Trình Đồng Bộ Audio — STORY-COOKER

> Tài liệu mô tả toàn bộ pipeline đồng bộ hóa audio lồng tiếng, từ khi nhận file TTS cho đến khi xuất video cuối cùng.

---

## Tổng Quan Pipeline

```mermaid
flowchart TD
    A["🔊 TTS Segments\n(1200 file .wav)"] --> B["PHASE 1\nLoad + Đo Duration\n+ Stretch/Compress"]
    B --> C["PHASE 2\nOverlay lên Base\nim lặng"]
    C --> D["PHASE 3\nXuất dubbed_audio.wav"]
    D --> E["PTS Normalize\n(Smart Detection)"]
    E --> F["Replace/Mix Audio\nvào Video"]
    F --> G["🎬 Video cuối cùng"]

    style A fill:#f59e0b,color:#000
    style D fill:#10b981,color:#000
    style G fill:#6366f1,color:#fff
```

---

## Step 4: Tạo Giọng Đọc (TTS Generation)

> File: [dubbing_pipeline.py](file:///c:/Users/kiend/STORY-COOKER/core/dubbing_pipeline.py#L286-L389)

### Input
- `translated_segments`: danh sách câu đã dịch, mỗi câu có `start`, `end`, `text`
- `tts_provider`: EdgeTTS hoặc VieNeu-TTS
- `tts_voice`: tên giọng đọc (vd: `vi-VN-NamMinhNeural`)

### Cơ chế
- **15 luồng song song** (`ThreadPoolExecutor(max_workers=15)`)
- Mỗi luồng tạo 1 `TTSService` riêng, gọi API sinh file `.wav`
- Kết quả giữ nguyên thứ tự segment gốc

### Output
```python
tts_audio_files = [
    {"audio_path": "seg_000.wav", "start": 0.5, "end": 3.2, "text": "Xin chào"},
    {"audio_path": "seg_001.wav", "start": 3.5, "end": 6.1, "text": "Tôi là..."},
    ...
]
```

---

## Step 5: Đồng Bộ Audio (`assemble_dubbed_audio`)

> File: [audio_mixer.py](file:///c:/Users/kiend/STORY-COOKER/core/audio_mixer.py#L112-L253)

### Công nghệ
100% **pydub** trong RAM — không gọi subprocess cho từng segment.

### PHASE 1: Load + Đo Duration + Stretch/Compress

#### 1.1 Load file vào RAM
```python
seg_audio = AudioSegment.from_file(audio_path)
tts_dur = len(seg_audio) / 1000.0  # ms → seconds
```

> [!TIP]
> Trước đây gọi `ffprobe` subprocess cho mỗi file → 1200 subprocess chỉ để đo duration. Giờ dùng pydub đọc trực tiếp, **tức thì**.

#### 1.2 Tính lại vị trí bắt đầu (Recalculate Timing)

Thuật toán sắp xếp tuần tự, đảm bảo không chồng chéo:

```
GAP_SEC = 0.15s  (khoảng nghỉ tự nhiên giữa các câu)
```

| Trường hợp | Xử lý |
|---|---|
| Câu trước kết thúc **trước** `original_start` | Giữ nguyên `original_start` (khớp video gốc) |
| Câu trước **tràn** vào câu hiện tại | Đặt `new_start = prev_end + GAP_SEC` |
| `new_start` vượt quá `total_duration` | Clamp về `total_duration - 0.5` |

#### 1.3 Stretch/Compress trong RAM

Mục đích: co giãn TTS audio cho khớp slot thời gian gốc của STT.

**Tham số giới hạn:**

| Tham số | Giá trị | Ý nghĩa |
|---------|---------|---------|
| `MIN_SPEED` | 0.75 | Chậm tối đa 75% |
| `MAX_SPEED` | 1.5 | Nhanh tối đa 150% |
| `MIN_SLOT` | 0.3s | Slot < 0.3s → bỏ qua stretch |
| Ngưỡng sai lệch | 5% | Chỉ stretch nếu chênh > 5% |
| Ngưỡng ratio | 4% | Chỉ apply nếu `|ratio - 1.0| > 0.04` |

**Kỹ thuật pydub:**
```python
# ratio > 1 → TTS dài hơn slot → tăng tốc
new_frame_rate = int(seg_audio.frame_rate * ratio_clamped)
seg_audio = seg_audio._spawn(seg_audio.raw_data, overrides={
    "frame_rate": new_frame_rate
}).set_frame_rate(24000)
```

> [!NOTE]
> Thay đổi `frame_rate` rồi resample lại 24000Hz. Khác với ffmpeg `atempo` (giữ nguyên pitch), kỹ thuật này thay đổi cả pitch lẫn speed. Tuy nhiên, với ratio trong khoảng 0.75–1.5, sự thay đổi pitch không đáng kể.

---

### PHASE 2: Overlay lên Base Im Lặng

```python
# Tạo track im lặng dài bằng video gốc
base_audio = AudioSegment.silent(duration=total_duration_ms, frame_rate=24000)
base_audio = base_audio.set_channels(1).set_sample_width(2)  # 16-bit mono

# Đè từng segment lên đúng vị trí
for rec, seg_audio in zip(recalculated, loaded_segments):
    pos_ms = int(rec["new_start"] * 1000)
    base_audio = base_audio.overlay(seg_audio, position=pos_ms)
```

> [!IMPORTANT]
> `pydub.overlay()` không làm giảm volume khi chồng nhiều lớp (khác với ffmpeg `amix` sẽ tự bóp nhỏ volume theo số đầu vào). Đây là lý do chính chuyển sang pydub.

---

### PHASE 3: Xuất File WAV

```python
base_audio.export(output_path, format="wav", parameters=["-ar", "24000", "-ac", "1"])
```

Output: `dubbed_audio.wav` — file WAV mono 24kHz, 16-bit.

---

## Step 7: Xuất Video Cuối Cùng

> File: [audio_mixer.py](file:///c:/Users/kiend/STORY-COOKER/core/audio_mixer.py#L255-L404)

### Bước 1: Normalize Video PTS (Smart Detection)

> File: [normalize_video_pts](file:///c:/Users/kiend/STORY-COOKER/core/audio_mixer.py#L255-L322)

**Vấn đề:** Video từ Bilibili/YouTube thường có **edit-list** (elst box) khiến video stream bắt đầu từ PTS khác 0 (ví dụ: 0.067s). Nếu không fix, audio mới (bắt đầu t=0) sẽ bị lệch so với frame.

**Giải pháp Smart:**

```mermaid
flowchart TD
    A["ffprobe: đọc start_time\ncủa video stream"] --> B{PTS offset > 50ms?}
    B -->|Có| C["Re-encode libx264\nultrafast + setpts=PTS-STARTPTS"]
    B -->|Không| D["Stream copy\n(gần tức thì)"]
    C --> E["Video chuẩn PTS = 0"]
    D --> E
```

### Bước 2: Replace/Mix Audio vào Video

Có 2 chế độ:

#### Chế độ 1: Thay thế hoàn toàn (`keep_original_audio=False`)
```
ffmpeg -i norm_video.mp4 -i dubbed_audio.wav \
  -map 0:v -map 1:a \
  -af "aresample=async=1" \
  -c:v copy -c:a aac -b:a 192k \
  output.mp4
```

#### Chế độ 2: Mix với nhạc nền gốc (`keep_original_audio=True`)
```
ffmpeg -i norm_video.mp4 -i dubbed_audio.wav \
  -filter_complex "[0:a]volume=0.1[bg];[1:a]aresample=async=1,volume=2.5[fg];[bg][fg]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[out]" \
  -map 0:v -map [out] \
  -c:v copy -c:a aac -b:a 192k \
  output.mp4
```

| Tham số | Giá trị | Ý nghĩa |
|---------|---------|---------|
| `original_volume` | 0.1 | Nhạc nền gốc giảm còn 10% |
| `dubbed_volume` | 2.5 | Giọng lồng tiếng tăng 250% |
| `aresample=async=1` | — | Sync audio timestamp với video |
| `-c:v copy` | — | Không re-encode video (nhanh) |
| `-c:a aac -b:a 192k` | — | Encode audio AAC 192kbps |

---

## Tổng Kết Hiệu Suất

| Metric | Phiên bản cũ | Phiên bản hiện tại |
|--------|-------------|-------------------|
| Subprocess cho 1200 seg | ~2400+ (ffprobe + ffmpeg) | ~0 (100% pydub RAM) |
| Đo duration | ffprobe × 1200 | `len(audio)/1000` |
| Stretch audio | ffmpeg atempo × 1200 | frame_rate manipulation |
| Mix audio | ffmpeg amix (crash 1000+ seg) | pydub overlay (ổn định) |
| Normalize PTS | Luôn re-encode | Smart: chỉ re-encode khi cần |
| **Tốc độ ước tính** | **30-60 phút** | **3-10 phút** |

---

## Cấu Trúc Dữ Liệu

### recalculated (internal)
```python
{
    "new_start": 3.500,        # Vị trí bắt đầu tính lại (seconds)
    "new_end": 5.200,          # Vị trí kết thúc tính lại
    "tts_dur": 1.700,          # Thời lượng thực sau stretch
    "audio_path": "seg_001.wav",
    "text": "Câu thoại tiếng Việt",
    "index": 1,
    "original_start": 3.200,   # Timestamp STT gốc
    "original_end": 5.000,     # Timestamp STT gốc
}
```

### recalculated_timings (output → subtitle)
```python
{
    "start": 3.500,   # = new_start
    "end": 5.200,     # = new_start + tts_dur
    "text": "Câu thoại tiếng Việt"
}
```

---

## Sơ Đồ File I/O

```
input_video.mp4
    │
    ├── extracted_audio.wav (ffmpeg extract)
    │
    ├── tts_segments/
    │   ├── seg_000.wav
    │   ├── seg_001.wav
    │   └── ... (1200 files)
    │
    ├── dubbed_audio.wav (pydub assembly)
    │
    ├── _norm_video.mp4 (PTS normalized, tạm)
    │
    ├── video_dubbed_temp.mp4 (audio replaced)
    │
    └── video_dubbed_final.mp4 (subtitles burned)
```
