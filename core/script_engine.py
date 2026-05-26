"""
STORY COOKER - Script Engine Module
Xử lý tạo và viết lại kịch bản sử dụng AI (Gemini hoặc OpenAI)
"""
import os
from typing import Optional

from core.ai_provider import get_text_completion, get_provider_config


class ScriptEngine:
    """
    Engine xử lý kịch bản với AI API (Gemini hoặc OpenAI)
    
    Chức năng:
    - Viết lại kịch bản cũ (tránh bản quyền)
    - Tạo kịch bản mới từ ý tưởng
    """
    
    def __init__(self, api_key: Optional[str] = None, provider: Optional[str] = None):
        """
        Khởi tạo ScriptEngine
        
        Args:
            api_key: API key (nếu None, lấy từ environment theo provider)
            provider: "gemini" hoặc "openai" (None = lấy từ config)
        """
        cfg = get_provider_config()
        self.provider = provider or cfg["provider"]
        
        if api_key:
            self.api_key = api_key
        else:
            self.api_key = cfg["openai_key"] if self.provider == "openai" else cfg["gemini_key"]
        
        if not self.api_key:
            provider_name = "OpenAI" if self.provider == "openai" else "Gemini"
            raise ValueError(
                f"Không tìm thấy API key cho {provider_name}! "
                f"Vui lòng nhập key trong ⚙️ Cài Đặt API."
            )
    
    def _call_api(self, prompt: str, max_retries: int = 3) -> str:
        """
        Call AI API với retry logic. Nếu provider chính bị rate limit,
        tự động chuyển sang provider còn lại (cross-provider fallback).
        """
        try:
            return get_text_completion(
                prompt=prompt,
                provider=self.provider,
                api_key=self.api_key,
                max_retries=max_retries,
            )
        except Exception as e:
            err_str = str(e)
            is_rate_limit = "429" in err_str or "RESOURCE_EXHAUSTED" in err_str or "rate" in err_str.lower()
            
            # Cross-provider fallback khi bị rate limit hoặc quota hết
            cfg = get_provider_config()
            other_provider = "openai" if self.provider != "openai" else "gemini"
            other_key = cfg["openai_key"] if other_provider == "openai" else cfg["gemini_key"]
            
            if other_key:
                provider_label = "OpenAI GPT" if other_provider == "openai" else "Gemini"
                print(f"⚠️ {self.provider} lỗi. Chuyển sang {provider_label}...")
                try:
                    result = get_text_completion(
                        prompt=prompt,
                        provider=other_provider,
                        api_key=other_key,
                        max_retries=2,
                    )
                    print(f"✅ {provider_label} fallback thành công!")
                    return result
                except Exception as e2:
                    print(f"⚠️ {provider_label} cũng lỗi: {e2}")
            
            raise
    
    
    def rewrite_script(
        self, 
        original_text: str, 
        level: str = "Sáng tạo",
        pov: str = "Giữ nguyên"
    ) -> str:
        """
        Viết lại kịch bản để tránh bản quyền
        
        Args:
            original_text: Văn bản gốc cần viết lại
            level: Mức độ thay đổi ("Giữ nguyên ý" hoặc "Sáng tạo")
            pov: Ngôi kể ("Giữ nguyên", "Ngôi thứ nhất", "Ngôi thứ ba")
        
        Returns:
            Kịch bản đã được viết lại
        """
        if not original_text or not original_text.strip():
            raise ValueError("Văn bản gốc không được để trống!")
        
        level_instruction = {
            "Giữ nguyên ý": "Giữ nguyên cốt truyện, chỉ thay đổi cách diễn đạt và từ ngữ.",
            "Sáng tạo": "Giữ khung truyện chính nhưng thêm chi tiết sáng tạo, làm phong phú hơn."
        }.get(level, "Giữ nguyên cốt truyện, chỉ thay đổi cách diễn đạt.")
        
        pov_instruction = {
            "Giữ nguyên": "",
            "Ngôi thứ nhất": "Chuyển toàn bộ sang ngôi thứ nhất (tôi, mình...).",
            "Ngôi thứ ba": "Chuyển toàn bộ sang ngôi thứ ba (anh ấy, cô ấy, họ...)."
        }.get(pov, "")
        
        original_word_count = len(original_text.split())
        min_words = int(original_word_count * 0.9)
        
        prompt = f"""Bạn là một biên tập viên nội dung chuyên nghiệp.

NHIỆM VỤ: Viết lại đoạn văn bản sau để tránh vi phạm bản quyền.

YÊU CẦU BẮT BUỘC:
- {level_instruction}
- {pov_instruction}
- Sử dụng từ đồng nghĩa và cấu trúc câu khác biệt
- **QUAN TRỌNG: BẮT BUỘC giữ ít nhất {min_words} từ (gốc: {original_word_count} từ)**
- **TUYỆT ĐỐI KHÔNG tóm tắt, rút gọn, hoặc bỏ qua nội dung**
- **Viết lại TOÀN BỘ chi tiết, cảnh, hội thoại từ đầu đến cuối**
- Viết tự nhiên, phù hợp để đọc thành giọng nói
- **TÊN NHÂN VẬT: Bắt buộc dùng tên Trung Quốc (Triệu Lộ Tư, Vương Nhất Bác...)**
- KHÔNG thêm ghi chú hoặc meta-text

LƯU Ý: Đây là kịch bản dài, viết lại CHI TIẾT từng phần, KHÔNG bỏ sót!

VĂN BẢN GỐC:
{original_text}

BẢN VIẾT LẠI (ít nhất {min_words} từ):"""

        try:
            return self._call_api(prompt)
        except Exception as e:
            raise Exception(f"Lỗi khi gọi AI API: {str(e)}")
    
    def create_script(
        self,
        topic: str,
        genre: str = "Đời thường",
        emotion: str = "Nhẹ nhàng",
        ending: str = "Happy Ending",
        pov: str = "Giữ nguyên",
        word_count: int = 800
    ) -> str:
        """
        Tạo kịch bản mới từ ý tưởng
        """
        if not topic or not topic.strip():
            raise ValueError("Chủ đề không được để trống!")
        
        if word_count < 500 or word_count > 2000:
            raise ValueError("Độ dài phải từ 500-2000 từ!")
        
        pov_instruction = {
            "Giữ nguyên": "",
            "Ngôi thứ nhất": "Viết kịch bản ở ngôi thứ nhất (tôi, mình...).",
            "Ngôi thứ ba": "Viết kịch bản ở ngôi thứ ba (anh ấy, cô ấy, họ...)."
        }.get(pov, "")
        
        prompt = f"""Bạn là một nhà văn viết truyện ngắn nổi tiếng chuyên về thể loại {genre}.

NHIỆM VỤ: Viết một kịch bản truyện audio để đọc trên video short-form (TikTok/YouTube Shorts).

THÔNG TIN:
- Chủ đề: {topic}
- Thể loại: {genre}
- Cảm xúc chủ đạo: {emotion}
- Kiểu kết thúc: {ending}
- Độ dài mục tiêu: Khoảng {word_count} từ

YÊU CẦU QUAN TRỌNG:
1. Viết tự nhiên, dùng văn nói, dễ nghe
2. Nhiều đối thoại (tăng tính sinh động)
3. Câu văn ngắn gọn, súc tích (dễ đọc thành giọng)
4. Tập trung vào cảm xúc và tình tiết, ít mô tả cảnh vật
5. **TÊN NHÂN VẬT: Bắt buộc dùng tên Trung Quốc (ví dụ: Triệu Lộ Tư, Vương Nhất Bác, Tiêu Chiến, Dương Mịch...)**
6. {pov_instruction}
7. KHÔNG dùng ký hiệu hành động trong ngoặc [cười], [khóc]...
8. KHÔNG thêm tiêu đề hoặc phần giới thiệu
9. Bắt đầu ngay vào câu chuyện
10. Kết thúc theo kiểu: {ending}

KỊCH BẢN:"""

        try:
            return self._call_api(prompt)
        except Exception as e:
            raise Exception(f"Lỗi khi gọi AI API: {str(e)}")
    
    def validate_api_key(self) -> bool:
        """Kiểm tra API key có hợp lệ không"""
        try:
            self._call_api("Hello", max_retries=1)
            return True
        except Exception:
            return False


# Test function
if __name__ == "__main__":
    print("🧪 Testing Script Engine...")
    
    try:
        engine = ScriptEngine()
        print(f"✅ Khởi tạo thành công! Provider: {engine.provider}")
        
        if engine.validate_api_key():
            print("✅ API key hợp lệ!")
        else:
            print("❌ API key không hợp lệ!")
            
    except Exception as e:
        print(f"❌ Lỗi: {e}")
