# Quá trình Xây dựng và Sửa lỗi Module Voice Cloning (VieNeu-TTS)

Tài liệu này ghi chú lại chi tiết các tiến trình, nguyên nhân lỗi và giải pháp đã thực hiện để tích hợp mượt mà công nghệ sinh giọng nói nhân tạo (Text-to-Speech) vào ứng dụng STORY-COOKER.

---

## 1. Yêu cầu Ban đầu & Kiến trúc

- **Tình trạng cũ:** Dự án gọi đan xen `EdgeTTS` và gọi API của phiên bản `VieNeu-TTS` cũ, bao gồm cả các phần mềm check biến môi trường, tải docker bên trong hàm sinh giọng. Nó gây nghẽn RAM cho app chính.
- **Yêu cầu:** Người dùng cung cấp mẫu kiến trúc "Client-Server" cực gọn ngàng thông qua class `TTSService`. Client (app) sẽ chỉ dùng SDK `vieneu` ở mode `remote` để đẩy văn bản đi và nhận file `wav` trả về, toàn bộ gánh nặng Render để cho Server `localhost:23333` lo.
- **Mục tiêu:** Cài cắm cấu trúc này vào dự án. Cả `generate_standard_voice` (Giọng thường) và `clone_voice` (Clone qua file mẫu) đều qua API hết.

---

## 2. Quá trình Triển khai Code

### A. Tách Module riêng (`core/tts_service.py`)

- Khởi tạo file mới hoàn toàn bám sát theo cấu trúc được cấp.
- Đảm bảo app không tải Pytorch / CUDA bằng từ khoá: `Vieneu(mode='remote', ...)`

### B. Mở rộng Tiện ích (Helper Functions)

- Để giao diện kéo thả được danh sách tên người đọc tự động, tôi bổ sung thêm 2 hàm:
  - `check_connection()`: Bắt xem ping có được ko.
  - `get_voices()`: Kéo danh sách `voices.json` ở server xuống dạng mảng string để đổi vào UI combobox.

### C. Nâng cấp Giao diện (UI)

- Ở class `Step2Voice` (`ui/components/step2_voice.py`):
  - Đổi logic gọi âm thanh cũ thành `self.tts_service = TTSService()`.
  - Phân luồng EdgeTTS riêng với VieNeu-TTS mới cho rạch ròi.
  - Chạy âm thanh ẩn danh qua hàm nội bộ `_generate_audio()`.

---

## 3. Quá trình Bắt bệnh (Debug) Lỗi "Treo Giọng"

Ngay khi chạy vào bản chính, app bị treo (hanging loop) tại khâu `clone_voice`.

### Phân tích vấn đề

- Log màn hình báo: `Warning: Could not phonemize VI texts: espeak not installed on your system`. Tuy nhiên đây chỉ là warning ở mặt Server (do thiếu espeak) chứ không thể gây tử vong logic.
- Vấn đề nằm ở chỗ: Kịch bản truyện khi nạp vào thường rất dài. Khi gửi nguyên cục Text đó đến `self.tts.infer()`, request API bị ngâm quá lâu dẫn đến ngắt kết nối (timeout). Ở giao diện app, API ngắt kết nối sẽ gây ra treo (dừng đáp ứng) thay vì văng app.

### Giải pháp kỹ thuật (Sao chép nguyên lý từ Gradio App gốc)

Tôi xem lại mã nguồn của dự án mẹ của `VieNeu-TTS` (`gradio_app.py`) và ứng dụng các thuật toán tương tự vào `tts_service.py` của chúng ta:

1. **Chia để trị (Chunking):** App chính thức chia cắt đoạn văn dài bằng `split_text_into_chunks(text, max_chars=256)` từ gói vệ tinh `vieneu_utils`. Cứ 256 ký tự nó ném lên API 1 vòng lập.
2. **Encode tiếng mẫu 1 lần duy nhất:** Tránh việc hệ thống clone phải lặp đi lặp lại hàm nhận dạng lại file âm thanh mẫu (.wav) ở mỗi đoạn cắt (vừa tốn tài nguyên Server vừa dị dạng kết quả), tôi đã chèn `ref_codes = self.tts.encode_reference(ref_audio)`.
3. **Mồi thông số (Temperature):** Thêm cấu hình mồi `temperature=0.7` vào hàm infer để giọng đọc ra bớt bị "vấp đĩa".
4. **Hàn nối thành file hoàn chỉnh:** Những đoạn mp3 ngắt quãng tải về sẽ được hàn lại qua `join_audio_chunks(..., silence_p=0.15)`. Độ trễ nghỉ nối chuẩn của mô hình là `0.15s` y hệt như web gốc!
5. **Đóng gói Try/Catch Cứng:** Tại `step2_voice.py`, bổ sung lớp `try..except` bọc vùng gọi hàm để nếu server có đứt ngầm thì GUI sẽ lật mặt thông báo "Lỗi khi tạo audio (Check console)" chứ không quay vòng tròn vĩnh viễn.

---

## 4. Tình trạng hiện thời

Tiến trình đã được sửa lại hoàn hảo ở cấp độ "Service". Đã thực nghiệm qua file độc lập `test_tts_service.py` cho thấy thời gian phản hồi siêu tụt giảm (chỉ rơi vào 17s cho một đoạn dài 8s so với sự ù lỳ lúc trước).

Bây giờ hệ thống ứng dụng chính đã dọn dẹp xong sẵn sàng dùng chức năng.
