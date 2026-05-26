# Hướng Dẫn Đóng Gói Ứng Dụng STORY-COOKER Nhẹ & Chuyên Nghiệp

> Bạn muốn chia sẻ app STORY-COOKER cho người khác dùng, nhưng hiện tại thư mục code (`.venv`, các thư viện AI) quá nặng (có thể lên tới vài GB). Dưới đây là chiến lược đóng gói phần mềm chuẩn Production để gửi cho khách hàng/người dùng khác.

---

## 🔍 Tại sao app hiện tại lại quá nặng?

1. **Thư mục `.venv`**: Chứa hơn 90% dung lượng rác (cache cài đặt, debug symbols). Các thư viện như `PySide6` (Giao diện), thư viện AI (nếu bạn từng dùng `torch` cho Whisper local), `pydub` chiếm rất nhiều GB.
2. **Khách hàng phải cài đặt lòng vòng**: Khách không biết cài Python, không biết cài `ffmpeg`, không biết mở Terminal gõ lệnh `venv`.

---

## 🛠️ Giải Pháp 1: Đóng gói bằng PyInstaller (Tối ưu nhất cho Offline)

PyInstaller sẽ biến code Python của bạn thành 1 thư mục `.exe` chạy ngay lập tức mà **người dung không cần cài Python**. Tuy nhiên, nếu bạn cứ thế gõ lệnh `pyinstaller main.py` ở thư mục hiện tại, file xuất ra sẽ siêu nặng. 

**Tuyệt chiêu để dung lượng xuất ra "siêu nhẹ" (khoảng 100MB - 300MB thay vì vài GB):**

### Bước 1: Tạo môi trường ảo (Virtual Environment) hoàn toàn MỚI VÀ SẠCH
> **Bắt buộc:** Chỉ cài đúng những gì app cần (`requirements.txt`), không cài linh tinh.

1. Xóa (hoặc đổi tên) thu mục `.venv` cũ.
2. Tạo thư mục `.venv` mới: `python -m venv .venv`
3. Kích hoạt: `.venv\Scripts\activate`
4. Cài thư viện: `pip install PySide6 edge-tts pydub google-generativeai tqdm python-dotenv` (Chỉ những thứ thực sự import trong code).
**Mẹo:** KHÔNG cài `torch` hoặc `whisper` local nếu bạn đã chuyển 100% sang Gemini STT. Nếu phải dùng Whisper local, file xuất ra chắc chắn > 2GB.

### Bước 2: Tự tích hợp FFMPEG
Người dùng sẽ KHÔNG tự cài đặt FFMPEG.
1. Tải phiên bản **ffmpeg.exe** và **ffprobe.exe** cho Windows (dạng file chạy trực tiếp, không cần install).
2. Tạo thư mục `bin` trong STORY-COOKER gốc, ném 2 file `.exe` đó vào.
3. Trong code (ví dụ `audio_mixer.py`), thay vì gọi chữ `"ffmpeg"`, hãy gọi `os.path.join(base_path, "bin", "ffmpeg.exe")`.

### Bước 3: Lệnh PyInstaller tối ưu

Cài đặt: `pip install pyinstaller`

Chạy lệnh đóng gói:
```bash
pyinstaller --noconfirm --onedir --windowed --add-data "bin;bin" --add-data "ui/assets;ui/assets" --icon "ui/assets/icon.ico" "main.py"
```

*Giải thích thông số quan trọng:*
*   `--onedir`: Xuất ra **1 thư mục** chứa file `.exe` và rất nhiều file `.dll` đi kèm. (Khuyên dùng: Khởi động app siêu nhanh, update app dễ dàng chỉ cần chép đè thư mục).
*   *Đừng dùng `--onefile`:* Nó nén tất cả thành 1 file .exe duy nhất, nhưng khi nhấp đúp chạy, nó phải giải nén (extract) ngược ra ổ temp của Windows mất 15-30 giây người dùng tưởng máy treo.
*   `--windowed`: Ẩn màn hình đen Terminal đi, chỉ hiện giao diện PySide6 đẹp đẽ.

---

## 🎁 Giải Pháp 2: Tạo Trình Cài Đặt (Setup.exe) chuyên nghiệp

Thư mục xuất ra của PyInstaller (`dist/main`) khá lộn xộn, người dùng không biết bấm vào đâu. Bạn nên gói nó lại thành 1 file `Setup_StoryCooker_v1.exe` y như phần mềm bình thường (bấm Next > Next > Finish, có shortcut ngoài Desktop).

**Công cụ khuyên dùng: Inno Setup (Miễn phí)**
1. Tải Inno Setup về cài lên máy bạn.
2. Chỉ đường dẫn vào thư mục `dist/main` của PyInstaller.
3. Cho nó đóng gói lại thành file `Setup.exe`.
4. Inno Setup hỗ trợ nén cực mạnh (chuẩn nén LZMA2), thư mục 400MB có thể nén xuống file Setup chỉ còn 100MB! Cực kỳ dễ ném qua Zalo, Telegram cho người khác tải.

---

## 🐳 Vấn Đề Nan Giải: Xử lý cục Model VieNeu-TTS (Docker)

Bạn đang dùng Docker chạy server VieNeu-TTS Local. Cái image Docker này cực nặng (thường 4GB - 8GB do chứa tệp model AI). **Bạn tuyệt đối không thể nén cả file ngàn GB này vào trong file `.exe` cho khách tải.**

Đây là 3 cách giải quyết thực tế nhất cho vấn đề này:

### Cách 1: Chuyển VieNeu lên Cloud (Khuyên dùng nhất)
*   Thực tế: Người tính tiền (khách hàng) thích dùng tiện lợi, họ **RẤT LƯỜI** tải file 5GB và không biết Docker là gì.
*   Giải pháp: Bạn thuê một con VPS (ảo hóa máy chủ) siêu rẻ, kéo image VieNeu Docker lên đó chạy 24/7.
*   Trong code app của bạn, thay vì gọi `http://localhost:5002` (máy của khách), bạn trỏ URL về `http://ip-vps-cua-ban:5002`.
*   Kết quả: App gửi cho khách vẫn nhẹ 150MB, khách bấm "Tạo Giọng VieNeu" là máy chủ của bạn làm -> Trải nghiệm cực mượt, khách ấn tượng.

### Cách 2: Bắt người dùng tự tải (Dành cho bản Free/Pro-user)
*   App bạn gửi đi vẫn chỉ 150MB (chỉ có EdgeTTS là chạy ngay).
*   Trong Giao diện phần mềm (UI), khi khách khoét chọn "Giọng VieNeu", bạn hiện một Popup nội dung:
    > "Giọng đọc Cao Cấp cần tải thêm Dữ liệu (5GB) và cài đặt Docker Desktop. Bấm vào [ĐÂY] để xem hướng dẫn cài đặt."
*   Bạn viết 1 file file `HuongDan_VieNeu.pdf` hướng dẫn khách lên trang chủ tải Docker, rồi mở CMD gõ `docker run...`. 
*   Nếu khách không làm được -> Họ chỉ dùng EdgeTTS (vẫn tốt).

### Cách 3: Viết script tự động cài Docker mồi (Rất khó)
*   Trong file Setup Inno, bạn đính kèm lệnh tự động kiểm tra xem máy khách có Docker không. 
*   Khi app bật lên, nếu khách chọn VieNeu, app tự động ngầm chạy lệnh `os.system("docker pull... && docker run...")` để kéo 5GB về.
*   *Nhược điểm:* Khách phải có mạng cực khỏe, và máy họ phải bật sẵn tính năng WSL2 ở Windows (ảo hóa), nếu không Docker Desktop sẽ sập. Rất nhiều rủi ro.

---

## ☁️ Giải Pháp 3: Client - Server (SaaS Model) - Nếu làm thương mại

Nếu bạn định bán sản phẩm hoặc thu phí người dùng, và muốn app tải về chỉ **10MB (siêu nhẹ)**, bạn phải tách hệ thống:

*   **Front-end (Client):** Viết bằng PySide6 (Python) tĩnh, hoặc Electron/React. Giao diện này CHỈ nhận video và file chữ từ người dùng, rồi bấm "Bắt Đầu".
*   **Back-end (Server):** Bạn thuê một máy chủ (VPS) mạnh (ví dụ 10$/tháng). Quăng toàn bộ cục xử lý FFMPEG, code AI Gemini, EdgeTTS, VieNeu Docker lên đó.
*   **Luồng:** 
    1. Giao diện (App tải về - rất nhẹ) đẩy video gốc và cấu hình lên VPS.
    2. VPS xử lý tách âm, tải phụ đề, sinh giọng nói lồng tiếng, ghép video FFMPEG tốc độ cao.
    3. VPS trả ngược `video_hoan_thanh.mp4` về cho App tải xuống.

**Ưu điểm:** 
* Khách hàng tải app siêu nhẹ, tốn RAM/CPU cực thấp.
* Code không bao giờ bị ăn cắp, không sợ người khác chép file "Setup.exe" bán rẻ lại.
* Dễ thu tiền theo phút xuất video sinh lời.

---

## ⚠️ Lưu ý chặn lỗi cho Khách hàng:

1. **Biến môi trường (`.env`)**: App bạn hiện đang đọc `.env` chứa `GEMINI_API_KEY`.
    * **Lỗi**: Máy khách hàng sẽ không có file `.env`, app mở lên sẽ báo lỗi và sập.
    * **Cách sửa**: 
        * Cấu hình tạo thư mục `appData` trong User Profile của máy (ví dụ `C:\Users\TenKhach\AppData\Roaming\StoryCooker\config.json`) và thiết kế UI (phần Cài đặt) cho phép người dùng Nhập API Key Gemini vào, lưu lại JSON.
        * KHÔNG gắn cứng (hard-code) API key của bạn vào mã nguồn gửi cho người ta, họ quét sạch tiền thẻ tín dụng của bạn!

2. **Fix đường dẫn tương đối khi đóng gói**:
Sau khi đóng gói PyInstaller, các hàm lấy đường dẫn `os` như `os.path.dirname(__file__)` dễ bị sai lệch. Hãy luôn dùng hàm này để lấy chuẩn đường dẫn cho icon/ảnh/thư mục:
```python
import sys
import os
def resource_path(relative_path):
    """ Lấy đường dẫn chuẩn tuyệt đối, hoạt động cho dev và cả PyInstaller """
    try:
        # PyInstaller tạo temp folder và lưu đường dẫn vào sys._MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)
```
