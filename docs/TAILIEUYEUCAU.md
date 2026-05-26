Chào bạn, đây là bản **FINAL BLUEPRINT (Bản thiết kế kỹ thuật cuối cùng)**.

Bản này đã được cập nhật dựa trên quyết định của bạn: **Chạy Local (Tiết kiệm chi phí)**, **Không nhạc nền**, và chi tiết hóa module **Kịch bản (Scripting)**.

---

# 📘 PROJECT: STORY COOKER

**Mục tiêu:** Phần mềm Desktop (Windows) tự động hóa quy trình sản xuất video kể chuyện (Storytelling) trên nền video nấu ăn (Cooking) với chi phí vận hành bằng 0.

## PHẦN 1: Ý TƯỞNG CHI TIẾT MODULE KỊCH BẢN (SCRIPT ENGINE)

Đây là phần "bộ não" của Tool, sử dụng Gemini API để xử lý văn bản.

### Tab 1: "Làm mới Kịch bản" (Rewrite Mode)

Dành cho việc Re-up hoặc lấy nội dung từ truyện cũ.

- **Input:**
- Hộp văn bản (Paste text vào).
- Hoặc Nút "Upload .txt".

- **Tùy chọn xử lý (Dropdown):**
- _Mức độ thay đổi:_ Giữ nguyên ý (Paraphrase) / Sáng tạo thêm (Expand).
- _Ngôi kể:_ Giữ nguyên / Đổi sang ngôi thứ nhất (Tôi) / Đổi sang ngôi thứ ba (Cô ấy/Anh ấy).

- **Prompt cho Gemini:**
  > "Hãy viết lại đoạn văn dưới đây với mục đích tránh bản quyền nhưng giữ nguyên cốt truyện chính. Thay đổi các từ ngữ thông thường bằng từ đồng nghĩa thú vị hơn. [Nếu chọn đổi ngôi] Hãy chuyển toàn bộ câu chuyện sang ngôi thứ [X]."

### Tab 2: "Sáng tạo Kịch bản" (Create Mode)

Dành cho việc tạo nội dung mới hoàn toàn (Original Content). Đây là các trường dữ liệu bạn cần làm trên giao diện:

1. **Chủ đề chính (Core Idea):** (Ví dụ: "Cô gái nghèo bị mẹ chồng khinh thường và cái kết").
2. **Thể loại (Genre) - Dropdown:**

- Tình cảm / Lãng mạn.
- Gia đấu / Mẹ chồng nàng dâu.
- Tổng tài / Lọ lem.
- Đời sống / Tâm sự.
- Kinh dị / Tâm linh.

3. **Cảm xúc chủ đạo (Tone) - Dropdown:**

- Bi kịch (Buồn, khóc).
- Hài hước (Vui vẻ).
- Kịch tính (Drama, cãi nhau).
- Nhẹ nhàng (Chữa lành).

4. **Kiểu kết thúc (Ending) - Dropdown:**

- Happy Ending (Kết thúc có hậu).
- Sad Ending (Kết thúc buồn).
- Plot Twist (Kết thúc bất ngờ).
- Open Ending (Kết mở để câu view).

5. **Độ dài mong muốn:** (Thanh trượt hoặc nhập số từ) - Ví dụ: 500 từ, 1000 từ.

- **Prompt cho Gemini:**
  > "Hãy viết một kịch bản truyện ngắn khoảng [Độ dài] từ. Chủ đề: [Chủ đề]. Thể loại: [Thể loại]. Giọng văn: [Cảm xúc]. Kết thúc: [Kiểu kết thúc]. Yêu cầu: Viết cuốn hút, tập trung vào đối thoại để người nghe dễ theo dõi."

---

## PHẦN 2: KIẾN TRÚC KỸ THUẬT (TECHNICAL ARCHITECTURE)

### 1. Tech Stack (Công nghệ)

- **Ngôn ngữ:** Python 3.10+.
- **Giao diện (GUI):** `CustomTkinter` (Hỗ trợ TabView dễ dàng chia 2 tab kịch bản).
- **AI Văn bản:** `google-generativeai` (Gemini API - Free Tier của người dùng).
- **AI Giọng nói (Local):** `llama-cpp-python` chạy model `VieNeu-TTS-0.3B-q4.gguf`.
- **Xử lý Video:** `ffmpeg-python` (Cắt ghép, Crop, Mute).
- **Tải Video:** `yt-dlp` (Hỗ trợ Youtube & Bilibili).
- **Xử lý Ảnh:** `Pillow` (Chèn chữ vào Template).
- **Database:** `SQLite` (Lưu lịch sử, cấu hình) + `Firebase` (Check Key Online).

### 2. Thiết kế Giao diện Người dùng (UI Design) - Design System

#### 🎯 Design System Overview

**Style:** Soft UI Evolution  
**Best For:** Content creation tools, productivity apps, modern desktop applications  
**Keywords:** Soft shadows, subtle depth, clean, professional feel, accessible

---

#### 🎨 Color System

**Primary Palette:**

```
Primary (Brand):    #5B8DEF  (Soft Blue) - Buttons, active states
Secondary:          #7C3AED  (Purple) - Accents, progress bars
Success:            #10B981  (Green) - Completed tasks, success messages
Warning:            #F59E0B  (Orange) - Warnings, important notices
Error:              #EF4444  (Red) - Errors, validation failures
```

**Neutral Palette:**

```
Background:         #F9FAFB  (Light Gray) - Main background
Surface:            #FFFFFF  (White) - Cards, panels, modals
Border:             #E5E7EB  (Gray 200) - Dividers, borders
Text Primary:       #1F2937  (Gray 800) - Headings, primary text
Text Secondary:     #6B7280  (Gray 500) - Descriptions, labels
Text Disabled:      #9CA3AF  (Gray 400) - Disabled states
```

**Sidebar Navigation:**

```
Sidebar BG:         #2D3748  (Dark Gray) - Sidebar background
Sidebar Active:     #4A5568  (Medium Gray) - Active step
Sidebar Text:       #E2E8F0  (Light Gray) - Step labels
Sidebar Icon:       #A0AEC0  (Gray Blue) - Icons
```

---

#### ✍️ Typography System

**Font Stack:**

```python
# CustomTkinter font configuration
PRIMARY_FONT = "Segoe UI"  # Windows default, clean and readable
FALLBACK_FONTS = ["Arial", "Helvetica", "sans-serif"]

# Font Sizes (scaled for desktop)
FONT_SIZES = {
    "heading_1": 24,      # Section titles
    "heading_2": 18,      # Step titles
    "body": 14,           # Regular text
    "body_small": 12,     # Labels, hints
    "caption": 11,        # Metadata, timestamps
    "button": 14,         # Button text (medium weight)
}

# Font Weights
FONT_WEIGHTS = {
    "normal": "normal",
    "medium": "bold",     # CustomTkinter uses "bold" for medium
    "bold": "bold",
}
```

**Usage:**

- **Headings**: Segoe UI Bold, sizes 18-24
- **Body text**: Segoe UI Regular, size 14
- **Buttons**: Segoe UI Medium (Bold), size 14
- **Labels**: Segoe UI Regular, size 12

---

#### 📏 Spacing \u0026 Layout System

**Grid System:** 8px base unit

```python
SPACING = {
    "xs": 4,      # 0.5 units - Tight spacing
    "sm": 8,      # 1 unit - Small gaps
    "md": 16,     # 2 units - Default spacing
    "lg": 24,     # 3 units - Section spacing
    "xl": 32,     # 4 units - Large gaps
    "2xl": 48,    # 6 units - Between major sections
}

# Component Padding
PADDING = {
    "button": (12, 24),        # (vertical, horizontal)
    "input": (10, 12),
    "card": 20,
    "modal": 24,
}

# Border Radius
RADIUS = {
    "sm": 4,      # Input fields
    "md": 8,      # Buttons, cards (modern feel - UI UX Pro Max standard)
    "lg": 12,     # Modals
    "full": 9999  # Pills, tags
}
```

**Window Dimensions:**

```
Main Window: 1200px width × 720px height (16:9 ratio scaled)
Min Width: 900px
Min Height: 600px
```

---

#### 🏗️ Component Library (CustomTkinter)

**1. Buttons**

```python
# Primary Button
CTkButton(
    text="Tạo Kịch Bản",
    fg_color="#5B8DEF",           # Primary color
    hover_color="#4A7BD8",        # Darker on hover
    text_color="#FFFFFF",
    font=("Segoe UI", 14, "bold"),
    corner_radius=8,
    height=40,
    cursor="hand2"                # Pointer cursor
)

# Secondary Button
CTkButton(
    text="Hủy",
    fg_color="transparent",
    hover_color="#E5E7EB",        # Subtle hover
    text_color="#6B7280",
    border_color="#E5E7EB",
    border_width=1,
    corner_radius=8,
    height=40
)
```

**2. Input Fields**

```python
# Text Input
CTkEntry(
    placeholder_text="Nhập chủ đề...",
    fg_color="#FFFFFF",
    border_color="#E5E7EB",
    text_color="#1F2937",
    placeholder_text_color="#9CA3AF",
    font=("Segoe UI", 14),
    corner_radius=4,               # Smaller radius for inputs
    height=40
)

# Textarea
CTkTextbox(
    fg_color="#FFFFFF",
    border_color="#E5E7EB",
    text_color="#1F2937",
    font=("Segoe UI", 14),
    corner_radius=4,
    wrap="word"
)
```

**3. Dropdowns**

```python
CTkComboBox(
    values=["Tình cảm", "Gia đấu", "Tổng tài"],
    fg_color="#FFFFFF",
    border_color="#E5E7EB",
    button_color="#5B8DEF",
    button_hover_color="#4A7BD8",
    dropdown_fg_color="#FFFFFF",
    font=("Segoe UI", 14),
    corner_radius=4,
    height=40
)
```

**4. Progress Bar**

```python
CTkProgressBar(
    progress_color="#7C3AED",      # Secondary color
    fg_color="#E5E7EB",            # Background
    corner_radius=8,
    height=8
)
```

**5. Sidebar Navigation**

```python
# Sidebar Step Button (Active)
CTkButton(
    text="① Kịch Bản",
    fg_color="#4A5568",            # Active state
    hover_color="#4A5568",
    text_color="#E2E8F0",
    font=("Segoe UI", 14, "bold"),
    corner_radius=8,
    height=48,
    anchor="w"                     # Left-aligned
)

# Sidebar Step Button (Inactive)
CTkButton(
    text="② Tùy Chỉnh",
    fg_color="transparent",
    hover_color="#3A4556",
    text_color="#A0AEC0",
    font=("Segoe UI", 14),
    corner_radius=8,
    height=48,
    anchor="w"
)
```

---

#### 🎭 Micro-interactions \u0026 Animations

**1. Smooth Transitions:**

```python
# All interactive elements: 150-300ms transitions
# Focus: No jarring animations, respect prefers-reduced-motion
```

**2. Button Hover States:**

- Scale: No scaling (keep stable for desktop)
- Color: Darken by 10-15% on hover
- Cursor: Change to pointer (`cursor="hand2"`)

**3. Progress Feedback:**

- Progress bar: Smooth animation, no jumps
- Status text: Real-time updates every 0.5s max
- Spinner: Subtle rotation (1s per revolution)

**4. Focus States:**

```python
# Keyboard navigation
focus_color = "#5B8DEF"  # Primary blue outline
```

---

#### ⚠️ Anti-Patterns to Avoid

Based on UI UX Pro Max guidelines for content creation tools:

❌ **DON'T:**

- Bright neon colors (#00FF00, #FF00FF)
- Harsh drop shadows (use soft shadows only)
- AI purple/pink gradients (overdone in SaaS)
- Emojis as primary icons (use Lucide/Heroicons SVG)
- Dark mode for MVP (Windows users expect light)
- Animations > 300ms (feels slow)
- Cluttered layouts (respect whitespace)

✅ **DO:**

- Soft shadows with subtle blur
- Smooth 150-300ms transitions
- cursor-pointer on ALL clickable elements
- Light mode with 4.5:1 text contrast minimum
- Visible focus states for keyboard nav
- Responsive to window resize (min 900×600)
- Clean, spacious layouts with breathing room

---

#### ✅ Pre-Delivery Checklist

**Accessibility:**

- [ ] Text contrast ≥ 4.5:1 (WCAG AA)
- [ ] Focus states visible for keyboard navigation
- [ ] No emojis as functional icons (use SVG)
- [ ] All interactive elements have cursor-pointer
- [ ] Labels for all form inputs

**Responsiveness:**

- [ ] Window resizable (min 900×600, max 1920×1080)
- [ ] Text wrapping for long content
- [ ] Scrollbars where needed
- [ ] Progress bars never overflow

**Performance:**

- [ ] Smooth transitions (150-300ms, no lag)
- [ ] No blocking UI during processing
- [ ] Progress feedback for tasks > 1s
- [ ] Async operations don't freeze window

**UX:**

- [ ] Smart defaults pre-selected
- [ ] Validation messages clear and actionable
- [ ] Confirm dialogs for destructive actions
- [ ] Success/error states visually distinct

---

#### 📐 Layout Wireframe (Updated)

```
┌────────────────────────────────────────────────────────────────┐
│  STORY COOKER v1.0                           ⚙️ Cài đặt  ❌    │  # Titlebar
├──────────┬─────────────────────────────────────────────────────┤
│          │                                                     │
│ SIDEBAR  │  CONTENT AREA                                       │
│ (#2D3748)│  (#F9FAFB background)                               │
│          │                                                     │
│ ┌──────┐ │  ┌───────────────────────────────────────────────┐ │
│ │ ① KB │ │  │ [BƯỚC 1: TẠO KỊCH BẢN]                        │ │
│ │Active│ │  │                                                │ │
│ └──────┘ │  │  Radio: ● Làm mới   ○ Sáng tạo mới            │ │
│ (#4A5568)│  │                                                │ │
│          │  │  [Textarea - 400px height]                     │ │
│ ┌──────┐ │  │                                                │ │
│ │ ② TC │ │  │  [Tải file .txt]                              │ │
│ │      │ │  │                                                │ │
│ └──────┘ │  │  Mức độ: [Dropdown ▼]  Ngôi kể: [Dropdown ▼] │ │
│          │  │                                                │ │
│ ┌──────┐ │  │  [Tạo Kịch Bản] (Primary Button)              │ │
│ │ ③ XL │ │  │                                                │ │
│ └──────┘ │  │  💡 Tip: Kịch bản tốt nhất từ 500-1000 từ     │ │
│          │  └───────────────────────────────────────────────┘ │
│ ┌──────┐ │                                                     │
│ │ ④ KQ │ │  Progress: [████████░░░░░] 60%                    │
│ └──────┘ │  Status: Đang tạo giọng đọc... (32s)              │
│          │                                                     │
└──────────┴─────────────────────────────────────────────────────┘
```

**Key Visual Improvements (UI UX Pro Max):**

- Soft shadows on cards (blur: 8px, opacity: 0.08)
- Rounded corners 8px for modern feel
- Generous spacing (16-24px between sections)
- Clear visual hierarchy with font sizes + weights
- Sidebar with contrasting dark color (#2D3748)
- Status bar at bottom for progress tracking
  Chức năng tự động:
  ☑ Tạo giọng đọc AI [⚙️ Cài đặt giọng]
  ☑ Tạo Thumbnail tự động
  ☑ Tải video nền
  ☑ Ghép video hoàn chỉnh

⏱️ Thời gian ước tính: ~5 phút

[ ▶️ BẮT ĐẦU SẢN XUẤT ]

─────────────────────────────────────────────
📊 Tiến độ:
[████████████████░░░░] 80%
⚙️ Đang render video... (40/50s)

✅ Tạo giọng đọc - Hoàn thành (32s)
✅ Tạo thumbnail - Hoàn thành
✅ Tải video nền - Hoàn thành
🔄 Render video - Đang xử lý...

```

- **Auto-checked**: Tất cả checkbox đã tick sẵn
- **Real-time progress**: Progress bar + log chi tiết
- **Pause/Cancel**: [⏸️ Tạm dừng] [❌ Hủy]

---

**BƯỚC 4: KẾT QUẢ** (Sidebar Step 4)

```

╔════════════════════════════════════════════╗
║ 🎉 HOÀN THÀNH! ║
╚════════════════════════════════════════════╝

Video của bạn:
┌──────────────────────────┐
│ [Thumbnail Preview] │ 📹 Video_Final.mp4
│ ▶️ PLAY │ 📊 1.2 MB | 1:45
└──────────────────────────┘ 🗓️ 12/02/2026 01:30

[ 📂 Mở Thư Mục ] [ ▶️ Xem Video ]

[ 🔄 Tạo Video Mới ] [ 📤 Chia Sẻ ]

````

#### 🎨 Design Tokens (CustomTkinter)

- **Font**: Segoe UI / Inter (clean, readable)
- **Colors:**
  - Primary: #2563EB (Blue)
  - Success: #10B981 (Green)
  - Warning: #F59E0B (Orange)
  - Background: #F9FAFB (Light gray)
- **Spacing**: 16px grid system
- **Corner radius**: 8px (modern feel)

### 3. Cấu trúc Thư mục Dự án (Updated)

```text
AutoVideoTool/
│
├── assets/
│   ├── models/
│   │   └── VieNeu-TTS-0.3B-q4.gguf  # Model giọng đọc
│   ├── fonts/
│   │   └── font_tieu_de.ttf         # Font chữ đậm
│   ├── templates/
│   │   └── thumb_bg_clean.png       # Ảnh nền đã xóa chữ
│   └── espeak/                      # Bản Portable eSpeak NG
│
├── core/
│   ├── __init__.py
│   ├── script_engine.py     # (MỚI) Xử lý Rewrite & Create Script
│   ├── tts_local.py         # Xử lý Text-to-Speech Offline
│   ├── downloader.py        # Tải video Bilibili/Youtube
│   ├── image_maker.py       # Tạo Thumbnail
│   └── video_render.py      # Ghép video FFmpeg
│
├── database/
│   └── license_check.py     # Check key với Firebase/Google Sheet
│
├── ui/                      # Tách file giao diện ra cho gọn
│   ├── main_window.py       # Cửa sổ chính
│   ├── tab_rewrite.py       # Tab làm mới kịch bản
│   └── tab_create.py        # Tab tạo kịch bản
│
├── output/                  # Chứa video thành phẩm
├── temp/                    # Chứa file tạm (audio, video thô)
├── main.py                  # File chạy chính
└── requirements.txt

````

---

## PHẦN 3: LUỒNG DỮ LIỆU & LOGIC XỬ LÝ (DETAILED FLOW)

### Bước 1: Khởi động & Kiểm tra (Startup)

1. Người dùng mở file `.exe`.
2. Hệ thống kiểm tra file `license.key` trên máy.
3. Gửi Request lên Firebase/API của bạn.

- Nếu Key hợp lệ -> Vào giao diện chính.
- Nếu Key hết hạn/sai -> Hiện popup bắt nhập Key.

### Bước 2: Xử lý Kịch bản (Scripting Phase)

Người dùng chọn 1 trong 2 Tab:

- **Trường hợp A (Rewrite):** Nhập Text cũ -> Gọi Gemini API (Prompt Rewrite) -> Trả về Text mới.
- **Trường hợp B (Create):** Nhập Ý tưởng + Chọn Option -> Gọi Gemini API (Prompt Creative) -> Trả về Text mới.
- _Kết quả:_ Lưu nội dung vào biến `final_script_text`.

### Bước 3: Tạo Âm thanh & Hình ảnh (Generation Phase)

1. **Audio:** Gửi `final_script_text` vào module `tts_local.py`.

- Load model GGUF.
- Chạy `inference` để sinh ra file `temp/voice.wav`.

2. **Thumbnail:** Lấy tiêu đề người dùng nhập.

- Load `thumb_bg_clean.png`.
- Dùng `Pillow` vẽ text vào giữa ảnh.
- Xuất ra `temp/thumb.jpg`.

### Bước 4: Tải Video Nền (Sourcing Phase)

1. Người dùng nhập từ khóa (hoặc mặc định "Cooking").
2. `yt-dlp` tìm trên Bilibili/Youtube.
3. Tải video về `temp/bg_video.mp4`.

- _Lưu ý:_ Tải bất chấp (kể cả có logo/sub).

### Bước 5: Render Video (Rendering Phase)

Tool gọi lệnh FFmpeg ngầm bên dưới:

1. **Input 1:** `temp/thumb.jpg` -> Tạo video dài 3 giây.
2. **Input 2:** `temp/bg_video.mp4` ->

- Xóa tiếng (`-an`).
- Crop khung hình (16:9 hoặc 9:16 tùy chọn).
- Loop (Lặp lại) cho bằng độ dài Audio - 3s.

3. **Input 3:** `temp/voice.wav`.
4. **Merge:** Nối [Video Thumb] + [Video Nền Loop] + [Audio Voice].
5. **Output:** Xuất file `output/Video_HoanChinh.mp4`.

---

## PHẦN 4: GỢI Ý CODE CHO MODULE KỊCH BẢN (SCRIPT ENGINE)

Bạn hãy tạo file `core/script_engine.py` với nội dung cơ bản như sau để test logic:

```python
import google.generativeai as genai

class ScriptEngine:
    def __init__(self, api_key):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')

    def rewrite_script(self, original_text, tone="Sáng tạo"):
        prompt = f"""
        Bạn là một biên tập viên video chuyên nghiệp.
        Nhiệm vụ: Viết lại đoạn văn bản sau để tránh bản quyền, giữ nguyên cốt truyện nhưng thay đổi cách diễn đạt.
        Phong cách: {tone}.
        Văn bản gốc:
        '{original_text}'
        """
        response = self.model.generate_content(prompt)
        return response.text

    def create_script(self, topic, genre, emotion, ending, length="500 từ"):
        prompt = f"""
        Bạn là một nhà văn viết truyện ngắn nổi tiếng.
        Hãy viết một kịch bản truyện audio để đọc trên video.
        - Chủ đề: {topic}
        - Thể loại: {genre}
        - Cảm xúc chủ đạo: {emotion}
        - Kết thúc: {ending}
        - Độ dài: Khoảng {length}

        Yêu cầu quan trọng:
        1. Viết tự nhiên, dùng văn nói, nhiều đối thoại.
        2. Không dùng các từ ngữ mô tả hành động trong ngoặc đơn (ví dụ: [cười], [khóc]), chỉ viết lời dẫn và lời thoại.
        """
        response = self.model.generate_content(prompt)
        return response.text

```

Chào bạn, đây là bản **Blueprint Chi Tiết (Technical Specification)** để xây dựng phần mềm tự động hóa video AI (tương tự VEO3 Ultra) dựa trên Python.

Dự án này là một hệ thống **Desktop Automation Application**. Chúng ta sẽ không dùng Canvas mà đi thẳng vào kiến trúc kỹ thuật.

---

# BLUEPRINT DỰ ÁN: AI VIDEO AUTOMATION STUDIO

## 1. CÔNG NGHỆ CỐT LÕI (TECH STACK)

- **Ngôn ngữ chính:** Python 3.10+ (Mạnh nhất về xử lý dữ liệu và điều khiển trình duyệt).
- **Giao diện (GUI):** **PyQt6** hoặc **CustomTkinter** (Để tạo giao diện desktop giống trong ảnh bạn gửi).
- **Trình duyệt tự động:** **Selenium** hoặc **Playwright**. (Khuyên dùng Selenium vì dễ quản lý Profile Chrome thực tế hơn).
- **AI Logic:** **Google Generative AI SDK** (Gọi Gemini để viết kịch bản).
- **Xử lý Video:** **FFmpeg** (Thông qua thư viện `ffmpeg-python` để cắt ghép, nối video).
- **Cơ sở dữ liệu:** **JSON Files** (Lưu cấu hình từng project) + **SQLite** (Lưu lịch sử, tài khoản).

---

## 2. CẤU TRÚC THƯ MỤC DỰ ÁN (PROJECT STRUCTURE)

Bạn nên tổ chức code theo mô hình MVC (Model - View - Controller) để dễ nâng cấp:

```text
Project_Root/
│
├── main.py                  # File chạy chính (Khởi động GUI)
├── config.json              # Lưu cài đặt chung (API Key, đường dẫn Chrome...)
├── assets/                  # Icon, hình ảnh giao diện
│
├── core/                    # XỬ LÝ LOGIC (BACKEND)
│   ├── __init__.py
│   ├── browser_manager.py   # Quản lý Selenium, mở/đóng Chrome, Profile
│   ├── gemini_worker.py     # Kết nối Gemini, gửi prompt, nhận kịch bản
│   ├── video_generator.py   # Điều khiển Veo (Web automation)
│   ├── file_downloader.py   # Tự động tải video về máy
│   └── ffmpeg_editor.py     # Nối video (Merge)
│
├── gui/                     # GIAO DIỆN (FRONTEND)
│   ├── __init__.py
│   ├── main_window.py       # Cửa sổ chính
│   ├── components.py        # Các nút bấm, bảng hiển thị
│   └── styles.qss           # File CSS làm đẹp giao diện
│
└── output_data/             # NƠI CHỨA DỮ LIỆU NGƯỜI DÙNG
    ├── Project_A/
    │   ├── project.json     # File lưu trạng thái project A
    │   ├── raw_videos/      # Video thô tải về (scene_1.mp4...)
    │   └── final_output.mp4 # Video hoàn chỉnh
    └── Project_B/

```

---

## 3. CHI TIẾT TỪNG MODULE (CORE MODULES)

### Module 1: Browser Manager (Quản lý trình duyệt)

Đây là phần quan trọng nhất để **giữ đăng nhập** (tránh bị Google hỏi mật khẩu/captcha liên tục).

- **Kỹ thuật:** Sử dụng tham số `--user-data-dir` của Chrome.
- **Logic:** Thay vì mở một trình duyệt mới tinh, tool sẽ trỏ vào đúng thư mục Profile Chrome mà người dùng đang dùng hàng ngày.
- **Code gợi ý:**

```python
options = webdriver.ChromeOptions()
options.add_argument("user-data-dir=C:\\Users\\User\\AppData\\Local\\Google\\Chrome\\User Data")
options.add_argument("profile-directory=Profile 1") # Chọn profile chứa tài khoản Veo
driver = webdriver.Chrome(options=options)

```

### Module 2: Gemini Script Writer (Kịch bản AI)

Module này nhận "Ý tưởng thô" và trả về JSON cấu trúc.

- **Input:** "Con khỉ lái xe moto".
- **System Prompt (Quan trọng):**

  > "Bạn là một chuyên gia làm phim. Hãy chuyển ý tưởng sau thành 1 kịch bản gồm 6 cảnh. Trả về định dạng JSON thuần túy. Mỗi cảnh gồm: `id`, `visual_prompt_english` (mô tả chi tiết hình ảnh, góc quay, ánh sáng để AI vẽ), `duration` (số giây)."

- **Output mong đợi:**

```json
[
  {
    "id": 1,
    "prompt": "Cinematic shot, hyper-realistic, a monkey wearing leather jacket riding a motorcycle...",
    "duration": 5
  },
  {
    "id": 2,
    "prompt": "Close up shot, monkey face with sunglasses, wind blowing fur...",
    "duration": 5
  }
]
```

### Module 3: Video Automation Worker (Công nhân ảo)

Đây là phần thay thế con người bấm chuột trên web Veo.

- **Bước 1:** Truy cập URL của công cụ tạo video (ví dụ: `videofx.google.com` hoặc trang nội bộ).
- **Bước 2:** Tìm ô Input bằng `driver.find_element(By.CSS_SELECTOR, 'textarea')`.
- **Bước 3:** Gửi prompt từ JSON vào ô Input.
- **Bước 4 (Đồng bộ nhân vật - Character Consistency):**
- Nếu là Cảnh 1: Tạo bình thường.
- Nếu là Cảnh 2 trở đi: Tìm nút "Upload Reference Image" -> Upload frame cuối của Cảnh 1 lên -> Gửi Prompt.

- **Bước 5:** Bấm nút "Generate".
- **Bước 6:** Vòng lặp chờ (Wait Loop) để kiểm tra khi nào nút "Download" xuất hiện thì bấm tải.

### Module 4: Merge Video (Hậu kỳ)

Sau khi tải đủ 6 video (scene_1.mp4 đến scene_6.mp4).

- Tạo file `list.txt` chứa đường dẫn các video.
- Gọi lệnh FFmpeg: `subprocess.run(['ffmpeg', '-f', 'concat', '-i', 'list.txt', '-c', 'copy', 'output.mp4'])`

---

## 4. QUY TRÌNH DỮ LIỆU (DATA FLOW)

1. **User Interface:** Người dùng nhập "Ý tưởng" + Chọn "Số lượng cảnh" -> Bấm Start.
2. **App:** Tạo thư mục `output_data/Project_New`.
3. **Gemini:** Sinh ra file `script.json` lưu vào thư mục đó.
4. **Loop (Vòng lặp):**

- Đọc `script.json`.
- Lấy `Scene 1`.
- Mở Chrome -> Gửi Prompt Scene 1 -> Chờ render -> Tải về `scene_1.mp4`.
- Lấy `Scene 2` + Upload ảnh `scene_1.mp4` (làm mẫu) -> Gửi Prompt Scene 2 -> ...

5. **Finish:** Khi vòng lặp kết thúc -> Gọi module FFmpeg nối file -> Hiển thị thông báo "Hoàn thành".

---

## 5. CÁC TÍNH NĂNG NÂNG CAO (ADVANCED)

Để phần mềm "xịn" như V3 Ultra, bạn cần xử lý các vấn đề sau:

1. **Multi-Threading (Đa luồng):**

- Nếu chạy 1 luồng sẽ rất chậm. Bạn cần dùng `QThread` (trong PyQt) để mở 3-4 tab Chrome cùng lúc (hoặc 3-4 trình duyệt) để render song song.

2. **Error Handling (Xử lý lỗi):**

- Nếu mạng lag hoặc Google báo lỗi "Server Busy", tool phải biết tự bấm nút "Retry" (Thử lại) thay vì dừng hẳn.

3. **Cookie Management:**

- Tự động trích xuất Cookie từ trình duyệt để nạp vào request nếu bạn dùng phương thức gửi API ẩn (Hidden API) thay vì bấm chuột (Selenium).
