# 📋 Tài Liệu Yêu Cầu Sản Phẩm (PRD)

## STORY COOKER - Công Cụ Tự Động Hóa Video Kể Chuyện

**Phiên bản:** 1.0  
**Ngày:** 2026-02-12  
**Trạng thái:** Giai đoạn Lập kế hoạch  
**Người phụ trách:** Nhóm Sản phẩm

---

## 1. Tóm Tắt Điều Hành

### 1.1 Tầm Nhìn Sản Phẩm

STORY COOKER là ứng dụng desktop Windows **tự động hóa sản xuất video kể chuyện** bằng cách kết hợp câu chuyện do AI tạo ra với video nấu ăn làm nền. Công cụ giúp nhà sáng tạo nội dung sản xuất video hấp dẫn với **chi phí vận hành bằng 0**.

### 1.2 Vấn Đề Cần Giải Quyết

- Tạo video thủ công tốn thời gian (viết kịch bản, thu âm, chỉnh sửa)
- Thuê người đọc và biên tập viên video rất tốn kém
- Re-upload nội dung cũ có nguy cơ vi phạm bản quyền
- Nhà sáng tạo nội dung cần tốc độ sản xuất nhanh để theo kịp thuật toán mạng xã hội

### 1.3 Giải Pháp

Công cụ tất-cả-trong-một trên desktop:

- ✅ Viết lại câu chuyện cũ hoặc tạo nội dung gốc bằng AI
- ✅ Tạo giọng đọc tiếng Việt tự nhiên offline (TTS local)
- ✅ Tự động tải video nền không vi phạm bản quyền
- ✅ Render video hoàn chỉnh sẵn sàng đăng TikTok/YouTube

### 1.4 Chỉ Số Thành Công

- **Tiết kiệm Thời gian**: Giảm thời gian sản xuất từ 2+ giờ xuống < 10 phút
- **Tiết kiệm Chi phí**: $0 vận hành (so với $50-100/video thuê ngoài)
- **Chất lượng**: Giọng đọc chấp nhận được cho tiêu chuẩn mạng xã hội
- **Chấp nhận**: 100+ người dùng hoạt động trong 3 tháng đầu

---

## 2. Đối Tượng Người Dùng

### 2.1 Persona Chính: "Nhà Sáng Tạo Nội Dung Linh"

- **Tuổi:** 25-35
- **Nghề nghiệp:** Làm content part-time, văn phòng full-time
- **Nền tảng:** TikTok, YouTube Shorts, Facebook Reels
- **Điểm đau:**
  - Hạn chế thời gian sau giờ làm để tạo nội dung
  - Không đủ tiền thuê editor/người đọc
  - Gặp khó khăn với vi phạm bản quyền khi re-upload truyện cũ
- **Mục tiêu:**
  - Sản xuất 3-5 video/tuần đều đặn
  - Tăng khán giả đến ngưỡng kiếm tiền
  - Giữ giọng kể chuyện tiếng Việt tự nhiên

### 2.2 Persona Phụ: "Chủ Agency Nhỏ"

- Quản lý 5-10 tài khoản mạng xã hội
- Cần sản xuất nội dung hàng loạt
- Quan tâm ngân sách nhưng không hy sinh chất lượng

---

## 3. Yêu Cầu Tính Năng

### 3.1 Tính Năng Cốt Lõi (MVP - Giai đoạn 1)

#### 🎯 F1: Tạo Kịch Bản AI

**Độ ưu tiên:** P0 (Bắt buộc)

**User Story:**

> "Là nhà sáng tạo nội dung, tôi muốn tạo kịch bản truyện gốc để tránh vấn đề bản quyền và tạo nội dung độc đáo."

**Tiêu Chí Chấp Nhận:**

- [ ] User nhập ý tưởng truyện (chủ đề, thể loại, giọng điệu, kiểu kết thúc, số từ)
- [ ] Hệ thống gọi Gemini API với prompt có cấu trúc
- [ ] Kịch bản được tạo trong < 30 giây
- [ ] User có thể chỉnh sửa kịch bản trước khi tiếp tục
- [ ] Hiển thị số từ (mục tiêu: 500-1000 từ)

**Ghi Chú Kỹ Thuật:**

- API: `google-generativeai` (Gemini 1.5 Flash)
- User tự cung cấp API key (free tier)
- Dự phòng: Chế độ offline dùng template có sẵn

---

#### 🎯 F2: Viết Lại Kịch Bản (Tránh Bản Quyền)

**Độ ưu tiên:** P0 (Bắt buộc)

**User Story:**

> "Là nhà sáng tạo nội dung, tôi muốn viết lại truyện cũ để re-upload mà không bị vi phạm bản quyền."

**Tiêu Chí Chấp Nhận:**

- [ ] User paste text hoặc upload file .txt
- [ ] Tùy chọn: Mức độ paraphrase (nhẹ/sáng tạo), đổi ngôi kể (ngôi 1/ngôi 3)
- [ ] Kịch bản viết lại giữ nguyên cốt truyện gốc
- [ ] Dùng từ đồng nghĩa và cấu trúc câu khác
- [ ] Kết quả có thể chỉnh sửa trước khi lưu

---

#### 🎯 F3: Text-to-Speech Local (Tiếng Việt)

**Độ ưu tiên:** P0 (Bắt buộc)

**User Story:**

> "Là người dùng, tôi muốn giọng đọc tiếng Việt tự nhiên được tạo offline để chi phí vận hành bằng 0."

**Tiêu Chí Chấp Nhận:**

- [ ] Dùng model `VieNeu-TTS-0.3B-q4.gguf` (chạy qua llama-cpp-python)
- [ ] Không cần internet sau khi cài đặt
- [ ] Chất lượng giọng: Rõ ràng, ngữ điệu tự nhiên (chấp nhận được cho mạng xã hội)
- [ ] Tốc độ xử lý: < 2 phút cho kịch bản 800 từ
- [ ] Đầu ra: Định dạng WAV, 44.1kHz

**Ghi Chú Kỹ Thuật:**

- Đi kèm eSpeak NG portable để xử lý phoneme
- Kích thước model: ~200MB (chấp nhận được cho ứng dụng desktop)

---

#### 🎯 F4: Nguồn Video Nền

**Độ ưu tiên:** P0 (Bắt buộc)

**User Story:**

> "Là người dùng, tôi muốn tự động tải video nền để không tốn thời gian tìm kiếm footage."

**Tiêu Chí Chấp Nhận:**

- [ ] Tự động tải từ Bilibili (mặc định) hoặc YouTube
- [ ] Keyword mặc định: "Cooking" (có thể tùy chỉnh)
- [ ] Dùng thư viện `yt-dlp`
- [ ] Tải chất lượng 720p trở lên
- [ ] Bỏ qua watermark/logo (user tự chịu trách nhiệm kiểm tra)

---

#### 🎯 F5: Tạo Thumbnail Tự Động

**Độ ưu tiên:** P1 (Nên có)

**User Story:**

> "Là người dùng, tôi muốn thumbnail bắt mắt được tạo tự động để video có nhiều lượt click hơn."

**Tiêu Chí Chấp Nhận:**

- [ ] User nhập tiêu đề text
- [ ] Hệ thống load template ảnh sạch
- [ ] Đè tiêu đề lên với font chữ đậm (căn giữa)
- [ ] Tự động điều chỉnh kích thước text cho vừa template
- [ ] Đầu ra: JPG/PNG, 1280x720 hoặc 720x1280

**Ghi Chú Kỹ Thuật:**

- Dùng thư viện `Pillow`
- Template lưu trong `assets/templates/`
- Font: Đậm, tương phản cao (VD: Impact, Arial Black)

---

#### 🎯 F6: Render & Ghép Video

**Độ ưu tiên:** P0 (Bắt buộc)

**User Story:**

> "Là người dùng, tôi muốn tất cả thành phần tự động ghép thành video hoàn chỉnh để không cần kỹ năng chỉnh sửa video thủ công."

**Tiêu Chí Chấp Nhận:**

- [ ] Trình tự: [Thumbnail 3s] → [Video nền lặp] → [Audio giọng đọc]
- [ ] Video nền: Tắt tiếng, crop theo tỷ lệ (9:16 hoặc 16:9)
- [ ] Lặp video nền nếu ngắn hơn thời lượng audio
- [ ] Định dạng đầu ra: MP4, codec H.264
- [ ] Video hoàn chỉnh sẵn sàng upload lên nền tảng

**Ghi Chú Kỹ Thuật:**

- Dùng `ffmpeg-python`
- Pipeline lệnh xử lý crop, loop, ghép audio
- Progress bar hiển thị trạng thái render

---

### 3.2 Tính Năng Trải Nghiệm Người Dùng

#### 🎨 UX1: Giao Diện Wizard

**Độ ưu tiên:** P0 (Bắt buộc)

**Mô tả:**

- 4 bước điều hướng sidebar (Kịch bản → Tùy chỉnh → Xử lý → Kết quả)
- Quy trình tuyến tính tránh nhầm lẫn
- Smart defaults được cấu hình sẵn (tỷ lệ 9:16, nguồn Bilibili, tất cả module bật)
- Phản hồi tiến độ real-time với log chi tiết

**Nguyên Tắc Thiết Kế:**

1. **Workflow-Driven**: Tiến trình từng bước rõ ràng
2. **Smart Defaults**: User có thể click "Bắt đầu" mà không cần cấu hình
3. **Progressive Disclosure**: Tùy chọn nâng cao ẩn đến khi cần
4. **Real-time Feedback**: Progress bar, cập nhật trạng thái, hiển thị ETA
5. **Error Prevention**: Nút bị disable, validation input

---

#### 🎨 UX2: Quản Lý Preset

**Độ ưu tiên:** P2 (Tốt nếu có)

**User Story:**

> "Là power user, tôi muốn lưu cài đặt ưa thích để sản xuất video nhất quán nhanh hơn."

**Tính năng:**

- Lưu cài đặt hiện tại thành preset có tên
- Load preset chỉ với 1 click
- Chia sẻ preset dưới dạng file .json

---

### 3.3 Tính Năng Kỹ Thuật

#### ⚙️ T1: Hệ Thống Xác Thực License

**Độ ưu tiên:** P1 (Nên có)

**Mô tả:**

- Xác thực key online qua Firebase/Google Sheets API
- License key lưu local trong `license.key`
- Kiểm tra khi khởi động app
- Degradation mềm: Chế độ offline nếu không kết nối được Firebase

---

#### ⚙️ T2: Kiến Trúc Module Hóa

**Độ ưu tiên:** P0 (Bắt buộc)

**Mô tả:**

- Checkbox để bật/tắt từng module độc lập
- Cho phép user chỉ dùng tính năng cụ thể (VD: chỉ TTS)
- Thuận tiện cho test và debug

---

## 4. Yêu Cầu Phi Chức Năng

### 4.1 Hiệu Suất

- **Thời gian khởi động:** < 5 giây trên PC Windows hiện đại
- **Tạo kịch bản:** < 30 giây (phụ thuộc Gemini API)
- **Xử lý TTS:** < 2 phút cho 1000 từ
- **Render video:** < 5 phút cho video 2 phút (720p)

### 4.2 Tương Thích

- **OS:** Windows 10/11 (64-bit)
- **RAM:** Tối thiểu 8GB (Khuyến nghị 16GB cho model TTS)
- **Dung lượng:** 1GB cho app + models
- **Python:** 3.10+ (đi kèm trong .exe cho người dùng cuối)

### 4.3 Khả Năng Sử Dụng

- **Độ khó học:** User lần đầu hoàn thành video trong < 15 phút
- **Ngôn ngữ:** Giao diện hoàn toàn tiếng Việt
- **Thông báo lỗi:** Hướng dẫn tiếng Việt rõ ràng, khả thi

### 4.4 Độ Tin Cậy

- **Khôi phục sự cố:** Lưu tiến độ ở mỗi bước
- **Chế độ Offline:** Hoạt động không cần internet (trừ tạo kịch bản)
- **Xử lý lỗi:** Lỗi mềm với logs

---

## 5. Quy Trình Người Dùng

### 5.1 Quy Trình Chính: Tạo Video Mới

```
1. Khởi động app → Kiểm tra license
2. BƯỚC 1: Tạo Kịch Bản
   a. Chọn chế độ: Viết lại HOẶC Tạo mới
   b. Điền thông tin (chủ đề/paste text)
   c. Click "Tạo Kịch Bản"
   d. Chỉnh sửa kịch bản nếu cần
   e. Click "Lưu & Tiếp tục"
3. BƯỚC 2: Tùy Chỉnh
   a. Chọn tỷ lệ khung hình (9:16/16:9)
   b. Đặt keyword nguồn video
   c. Nhập tiêu đề thumbnail
   d. Click "Tiếp tục"
4. BƯỚC 3: Xử Lý
   a. Xem lại module đã bật (checkbox)
   b. Click "Bắt Đầu Sản Xuất"
   c. Theo dõi tiến độ (log real-time)
5. BƯỚC 4: Kết Quả
   a. Xem trước thumbnail video
   b. Click "Mở Thư Mục" hoặc "Xem Video"
   c. Click "Tạo Video Mới" để bắt đầu lại
```

### 5.2 Quy Trình Nhanh: Chỉ Viết Lại (Power User)

```
1. Paste kịch bản cũ → Viết lại
2. Copy kết quả → Xong
(User chỉ cần viết lại kịch bản, bỏ qua tạo video)
```

---

## 6. Kiến Trúc Kỹ Thuật

### 6.1 Tech Stack

| Thành phần      | Công nghệ                                            |
| --------------- | ---------------------------------------------------- |
| **Ngôn ngữ**    | Python 3.10+                                         |
| **GUI**         | CustomTkinter                                        |
| **AI Text**     | google-generativeai (Gemini API)                     |
| **AI Voice**    | llama-cpp-python + VieNeu-TTS-0.3B-q4.gguf           |
| **Xử lý Video** | ffmpeg-python                                        |
| **Tải Video**   | yt-dlp                                               |
| **Xử lý Ảnh**   | Pillow                                               |
| **Database**    | SQLite (lịch sử local) + Firebase (kiểm tra license) |

### 6.2 Cấu Trúc Dự Án

```
AutoVideoTool/
├── assets/           # Models, fonts, templates
├── core/             # Các module logic nghiệp vụ
├── database/         # Xác thực license
├── ui/               # Components GUI
├── output/           # Video hoàn thành
├── temp/             # File tạm
└── main.py           # Entry point
```

### 6.3 Phụ Thuộc Bên Ngoài

- **Gemini API Key** (Do user cung cấp, free tier: 15 requests/phút)
- **FFmpeg** (Đi kèm khi deploy)
- **eSpeak NG** (Phiên bản portable đi kèm)

---

## 7. Tiêu Chí Thành Công & KPIs

### 7.1 Tiêu Chí Ra Mắt Sản Phẩm (MVP)

- [ ] Tất cả tính năng P0 được triển khai và test
- [ ] Thời gian sản xuất video trung bình < 10 phút
- [ ] Chất lượng giọng TTS được đánh giá ≥ 3.5/5 bởi test users
- [ ] Không crash trong 100 lần sản xuất liên tiếp (stress test)
- [ ] Tài liệu hướng dẫn người dùng hoàn chỉnh

### 7.2 KPIs Sau Ra Mắt (3 Tháng)

- **Chấp nhận:** 100+ người dùng hoạt động
- **Giữ chân:** 60% người dùng hoạt động hàng tuần
- **Khối lượng Sản xuất:** 500+ video được tạo bằng công cụ
- **Tickets Hỗ trợ:** < 10% user cần trợ giúp (cho thấy UX tốt)
- **NPS Score:** ≥ 40 (user giới thiệu cho người khác)

---

## 8. Rủi Ro & Biện Pháp Giảm Thiểu

| Rủi ro                             | Khả năng   | Tác động   | Biện pháp                                                                |
| ---------------------------------- | ---------- | ---------- | ------------------------------------------------------------------------ |
| Giới hạn rate của Gemini API       | Trung bình | Cao        | Cho user tự mang key, triển khai retry logic                             |
| Chất lượng model TTS không đủ      | Thấp       | Cao        | Cung cấp lựa chọn model (tương lai: nhiều giọng)                         |
| Vấn đề bản quyền từ video nền      | Trung bình | Trung bình | Disclaimer + điều khoản trách nhiệm user, đề xuất Bilibili (dễ tính hơn) |
| Vấn đề cài đặt FFmpeg              | Thấp       | Trung bình | Đi kèm FFmpeg trong .exe, tự động tải lần chạy đầu                       |
| Kích thước file lớn (.exe > 500MB) | Cao        | Thấp       | Chấp nhận trade-off cho khả năng offline, tối ưu nén model               |

---

## 9. Ngoài Phạm Vi (Phiên Bản Tương Lai)

### Ứng Viên Version 2.0

- ✨ Nhiều voice model (nam/nữ/trẻ em)
- ✨ Tự động upload lên TikTok/YouTube qua API
- ✨ Thư viện nhạc nền (royalty-free)
- ✨ Tạo phụ đề tự động
- ✨ Xử lý hàng loạt (queue nhiều video)
- ✨ Phiên bản Web (cloud-based)

### Không Bao Gồm Rõ Ràng

- ❌ Hỗ trợ macOS/Linux (chỉ Windows cho MVP)
- ❌ Mobile app
- ❌ Tính năng cộng tác real-time
- ❌ Video editor tích hợp (ngoài ghép cơ bản)

---

## 10. Timeline & Milestones

| Milestone                         | Ngày Mục Tiêu | Phần Giao                                    |
| --------------------------------- | ------------- | -------------------------------------------- |
| **M1: Hoàn Thành Kiến Trúc**      | Tuần 2        | Hoàn thiện tech stack, setup cấu trúc dự án  |
| **M2: Hoàn Thành Module Cốt Lõi** | Tuần 4        | Script engine, TTS, render video hoạt động   |
| **M3: Hoàn Thành UI**             | Tuần 6        | Giao diện wizard, tất cả màn hình triển khai |
| **M4: Phát Hành Alpha**           | Tuần 8        | Test nội bộ với 5-10 users                   |
| **M5: Phát Hành Beta**            | Tuần 10       | Beta công khai, thu thập feedback            |
| **M6: Ra Mắt MVP**                | Tuần 12       | Sẵn sàng production v1.0                     |

---

## 11. Phụ Lục

### 11.1 Thuật Ngữ

- **Kịch Bản (Script):** Văn bản nội dung truyện
- **Làm mới (Rewrite):** Paraphrase nội dung có sẵn
- **Sáng tạo (Create):** Tạo nội dung gốc
- **TTS:** Text-to-Speech
- **Wizard:** Mẫu UI từng bước

### 11.2 Tài Liệu Tham Khảo

- [TAILIEUYEUCAU.md](file:///C:/Users/kiend/STORY-COOKER/docs/TAILIEUYEUCAU.md) - Yêu Cầu Kỹ Thuật (Tiếng Việt)
- [STATUS.md](file:///C:/Users/kiend/STORY-COOKER/docs/STATUS.md) - Theo Dõi Trạng Thái Dự Án
- [CHANGELOG.md](file:///C:/Users/kiend/STORY-COOKER/CHANGELOG.md) - Lịch Sử Thay Đổi

### 11.3 Ký Duyệt

| Vai trò       | Tên   | Chữ ký       | Ngày   |
| ------------- | ----- | ------------ | ------ |
| Product Owner | [TBD] | **\_\_\_\_** | **\_** |
| Tech Lead     | [TBD] | **\_\_\_\_** | **\_** |
| UX Designer   | [TBD] | **\_\_\_\_** | **\_** |

---

**Kết Thúc Tài Liệu**
