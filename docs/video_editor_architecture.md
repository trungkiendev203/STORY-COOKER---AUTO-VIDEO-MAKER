# STORY COOKER: Video Editor Module (CapCut Style)

Tài liệu thiết kế kiến trúc và mô tả tính năng của Module **Timeline Video Editor** được tích hợp trực tiếp vào giao diện CustomTkinter của ứng dụng STORY-COOKER.

---

## 1. Tổng quan kiến trúc (Architecture)

Quy trình Edit và xử lý Video được thiết kế theo mô hình **Single Source of Truth + Dual Processing Pipeline**, nhằm đảm bảo:

- Preview luôn đồng bộ với Timeline
- Xóa Clip không còn phát lại
- Render giống 100% Preview
- Không xung đột giữa GUI Thread và Playback Thread

Hệ thống chia thành 3 tầng rõ ràng:

---

### A. State Core Layer (Logic Engine)

**File:** `core/video_editor_core.py`

Đây là lớp điều phối trung tâm, giữ toàn bộ trạng thái Timeline.
UI và Backend tuyệt đối không tự lưu state riêng.

#### Cấu trúc dữ liệu chuẩn

### Timeline

- `tracks: List[Track]`
- `duration: float`
- `playhead_position: float`
- `fps: int`
- `is_playing: bool`
- `zoom_scale: float`
- `ripple_mode: bool`

### Track

- `id`
- `type: video | audio`
- `is_locked`
- `is_hidden`
- `clips: List[Clip]`

### Clip

- `id`
- `file_path`
- `timeline_start`
- `timeline_end`
- `source_start`
- `source_end`
- `track_index`
- `is_muted`
- `is_deleted`
- `playback_speed`
- `opacity`
- `effects: []`

Tất cả thao tác chỉnh sửa đều phải đi qua Core Layer.

---

### B. Frontend: Tkinter Timeline Canvas

**File:** `ui/components/tool_video_editor.py`

Chịu trách nhiệm:

- Vẽ Clip dưới dạng hình chữ nhật
- Quy đổi thời gian ↔ pixel qua `pixel_per_second (pps)`
- Nhận thao tác chuột:
  - Drag
  - Trim
  - Split
  - Delete
  - Multi-select

Frontend không được tự chỉnh state, chỉ gửi Action về Core.

---

### C. Backend: Playback & Render Engine

#### 1. Live Player (OpenCV Engine)

- Chạy Thread riêng 30fps
- Không đọc trực tiếp file gốc
- Phải thông qua Timeline Core để xác định clip hiện hành

Logic playback:

1. Lấy `playhead_position`
2. Tìm clip chứa vị trí đó
3. Tính:

   ```
   local_time = playhead - timeline_start
   source_time = source_start + local_time
   ```

4. Seek `cv2.VideoCapture` đến `source_time`
5. Render frame

Nếu không có clip:
→ Clear preview buffer
→ Hiển thị “Black / No Media”

---

#### 2. Render Engine (FFmpegCompiler)

Khi Export:

1. Freeze Timeline State
2. Build Filter Graph
3. Compile thành `ffmpeg -filter_complex`
4. Chạy background process
5. Theo dõi progress
6. Unlock UI khi hoàn tất

Render không được dùng state UI, chỉ dùng snapshot từ Core.

---

# 2. Các tính năng cốt lõi (Core Features)

---

## 2.1 Media Bin

- Import `.mp4, .mkv, .avi, .mp3, .wav`
- Dùng `ffprobe` lấy:
  - duration
  - has_video
  - has_audio
  - fps

- Cache metadata
- Icon phân loại 🎬 / 🎵

---

## 2.2 Timeline Multi-Track

- V-Tracks và A-Tracks tách biệt
- Không cho phép overlap trong cùng 1 Track (mặc định)
- Nếu overlap:
  - Auto đẩy sang track mới
    hoặc
  - Chặn thao tác (tùy config)

---

## 2.3 Trim (Thiếu trước đây – Bổ sung đầy đủ)

### Trim Left

- Kéo mép trái clip
- Cập nhật:
  - timeline_start
  - source_start

- Không được vượt quá source_end

### Trim Right

- Kéo mép phải
- Cập nhật:
  - timeline_end
  - source_end

- Không được tạo duration âm

Duration luôn = timeline_end - timeline_start

---

## 2.4 Split / Cut (Chuẩn hóa)

Khi nhấn Cut tại Playhead:

1. Xác định clip chứa playhead
2. Tạo 2 clip mới:

Clip A:

- timeline_end = playhead
- source_end = source_start + (playhead - timeline_start)

Clip B:

- timeline_start = playhead
- source_start = source_end của A

3. Copy metadata và effect
4. Replace clip cũ bằng A + B
5. Recalculate timeline duration
6. Redraw UI
7. Rebind playback

---

## 2.5 Delete (Sửa lỗi còn phát lại)

Khi Delete:

1. Remove clip khỏi track
2. Nếu playhead nằm trong clip:
   - Stop playback

3. Clear buffer nếu timeline trống
4. Recalculate duration
5. Rebuild preview graph
6. Rebuild render graph

Không được chỉ set hidden UI.

---

## 2.6 Ripple Mode

Nếu `ripple_mode = True`:

- Khi delete clip
- Tất cả clip phía sau tự động dồn lên

Nếu False:

- Để lại khoảng trống

---

## 2.7 Undo / Redo

Mỗi Action push vào stack:

Action:

- type
- before_state
- after_state

Stacks:

- undo_stack
- redo_stack

---

## 2.8 Multi-Select

Cho phép:

- Shift click
- Box selection

Hành động áp dụng:

- Move group
- Delete group

---

## 2.9 Playback Control

- Play / Pause
- Scrubbing
- Frame step (← →)
- Zoom timeline (scale pps)
- Snapping to playhead

---

# 3. Preview – Render Consistency Guarantee

Preview phải tuân theo cùng quy tắc như FFmpeg:

- Trim đúng source_start/source_end
- Tính đúng delay audio
- Tính đúng layer
- Tôn trọng mute
- Không render clip đã delete

Nguyên tắc:

Preview = Simplified Render Graph

---

# 4. Xử lý Render bằng FFmpeg Filter Complex

Pipeline chuẩn:

### 1. Trim Stage

```
trim=start:end
setpts=PTS-STARTPTS
```

Audio:

```
atrim
asetpts
```

Nếu muted:

```
anullsrc
```

---

### 2. Concat Stage

Video:

```
concat=n=...
```

Audio:

```
amix
```

---

### 3. Delay Stage

Audio placed at timeline_start:

```
adelay=timeline_start_ms
```

---

### 4. Transition (Bổ sung)

Hỗ trợ:

- `xfade`
- `afade`
- fade in/out
- crossfade

---

### 5. Encode Stage

```
-c:v libx264
-c:a aac
```

---

# 5. Edge Case Handling

Hệ thống phải xử lý:

- Delete khi đang Play
- Split tại đầu hoặc cuối clip
- Trim vượt duration
- Track bị lock
- Timeline rỗng
- FPS khác nhau giữa clip
- Audio sample rate khác nhau

---

# 6. Performance Constraints

- Preview chạy max 30fps
- Không block UI thread
- Debounce drag event
- Không seek file liên tục nếu không cần

---

# 7. Mức độ hoàn thiện hiện tại

Hiện trạng hệ thống đạt khoảng:

- Media import ✓
- Drag basic ✓
- Split cơ bản ✓
- Mute ✓
- Concat render ✓

Thiếu / chưa hoàn chỉnh:

- Trim chuẩn
- Delete sync playback
- Ripple
- Undo/Redo
- Transition
- Multi-layer composite
- Overlap rule rõ ràng
- State atomic
