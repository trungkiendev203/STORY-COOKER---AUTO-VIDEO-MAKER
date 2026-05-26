# STORY-COOKER: AI Video Studio Orchestration (Spec Hoàn Thiện)

Tài liệu này tổng hợp toàn bộ các thay đổi, kiến trúc và tính năng đã được triển khai cho phần **Studio Video AI** (Bước 3) từ giai đoạn ý tưởng đến bản phát hành sản xuất.

---

## 1. Kiến Trúc Tổng Thể (Layered Architecture)

Hệ thống được thiết kế theo 5 lớp độc lập để đảm bảo tính mở rộng và ổn định:

1.  **Orchestration Layer**: Điều phối luồng công việc (`Orchestrator`, `ProjectManager`).
2.  **Script & Prompt Layer**: Biến ý tưởng thành kịch bản phân cảnh và Prompt chuẩn Flow (`ScriptEngine`, `PromptCompiler`).
3.  **Memory Layer**: Quản lý tính nhất quán về nhân vật và bối cảnh (`MemoryLayer`, `SnapshotManager`).
4.  **Render Layer**: Quản lý hàng đợi và giao tiếp API (`RenderQueue`, `VeoClient`).
5.  **Media Layer**: Xử lý hậu kỳ và ghép video (`VideoStitcher` dùng FFMPEG).

---

## 2. Các Tính Năng Cốt Lõi Đã Triển Khai

### A. Hệ Thống Preset Sản Xuất (`presets.json`)

- Cung cấp các mẫu có sẵn như: _Cyberpunk Neon, Phim Kiếm Hiệp, Hoạt Hình 3D, Film Noir..._
- Mỗi Preset đi kèm với các thông số DNA (Character/Style) và cấu hình kỹ thuật (Tỷ lệ khung hình, thời lượng).

### B. Cơ Chế Memory Snapshot (Tính Nhất Quán)

- **Immutable Snapshots**: Khi tạo một tập phim (Episode), hệ thống sẽ "chụp ảnh" toàn bộ DNA của Project vào bảng `memory_snapshots`.
- **Visual Consistency**: Dù bạn có thay đổi DNA của dự án sau này, các tập phim cũ vẫn sẽ giữ nguyên phong cách hình ảnh cũ khi render lại, đảm bảo tính liên tục của series.

### C. Khóa Dự Án (Project Locking)

- Ngay khi tập phim đầu tiên được khởi tạo, hệ thống sẽ **khóa** phần chỉnh sửa DNA và Preset.
- Mục tiêu: Ngăn chặn việc thay đổi thông số giữa chừng làm hỏng tính đồng nhất của cả bộ phim.

### D. Render Thông Minh & Versioning

- **Deterministic Seeding**: Seed được tạo bằng cách `hash(action_text + snapshot_id)`. Điều này giúp render lại một cảnh quay sẽ cho ra kết quả sát với bản cũ nếu không thay đổi kịch bản.
- **Scene Versioning**: Mỗi lần render lại sẽ tạo ra một file mới (ví dụ: `scene_1_v2.mp4`) và lưu lịch sử vào Database.
- **Crash Recovery**: `RenderQueue` tự động phát hiện và khôi phục các tác vụ render bị gián đoạn nếu ứng dụng bị tắt đột ngột.

### E. Tích Hợp Ghép Video (Video Stitching)

- Chức năng vốn ở Bước 4 đã được đưa trực tiếp vào cuối Bước 3.
- Sử dụng **FFMPEG concat demuxer** để ghép các cảnh quay cực nhanh (no re-encoding).
- Giao diện thông minh: Chỉ hiện bảng điều khiển "Ghép Video" khi tất cả các phân cảnh đã ở trạng thái "Hoàn thành".

---

## 3. Cấu Trúc File & Thư Mục

```text
STORY-COOKER/
├── orchestrator/
│   ├── orchestrator.py      # Bộ điều khiển trung tâm
│   └── project_manager.py   # Quản lý logic Project/Episode
├── memory/
│   ├── memory_layer.py      # Đọc/ghi DNA
│   └── snapshot_manager.py  # Tạo bản đóng băng dữ liệu
├── script/
│   ├── script_engine.py     # Sinh kịch bản 6-8 cảnh
│   └── prompt_compiler.py   # Biên dịch Prompt từ DNA
├── render/
│   ├── veo_client.py        # Wrapper API Veo
│   └── render_queue.py      # Quản lý hàng đợi render
├── media/
│   └── video_stitcher.py    # Ghép video bằng FFMPEG
├── ui/components/
│   └── step3_veo_studio.py  # Giao diện Studio tích hợp
└── storage/
    ├── sqlite_store.py      # Database mã nguồn (SQLite)
    └── presets.json         # Danh sách templates
```

---

## 4. Chi Tiết Cơ Sở Dữ Liệu (SQLite)

Hệ thống sử dụng các bảng chính:

- `projects`: Lưu thông tin dự án, cấu hình Preset và tình trạng Khóa.
- `episodes`: Lưu danh sách các tập phim và reference tới Snapshot.
- `scenes`: Lưu kịch bản, Prompt, trạng thái Render và đường dẫn file kết quả.
- `memory_snapshots`: Lưu DNA đã đóng băng của từng Episode.

---

## 5. Việt Hóa Toàn Diện

Tất cả các thành phần giao diện người dùng (Labels, Buttons, Status Messages, Presets) đều đã được chuyển sang **Tiếng Việt**, phù hợp với tên gọi "Phụ Bếp Kịch Bản".

---

_Tài liệu được tạo tự động bởi Antigravity AI - 2026-02-18._
