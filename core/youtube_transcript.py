"""
STORY COOKER - YouTube Transcript Module
Trích xuất transcript/phụ đề từ video YouTube
"""
import re
from typing import Optional, List, Tuple
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable
)


def extract_video_id(url: str) -> Optional[str]:
    """
    Trích xuất video ID từ URL YouTube
    
    Args:
        url: URL YouTube (nhiều định dạng khác nhau)
        
    Returns:
        Video ID hoặc None nếu không hợp lệ
        
    Examples:
        >>> extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        'dQw4w9WgXcQ'
        >>> extract_video_id("https://youtu.be/dQw4w9WgXcQ")
        'dQw4w9WgXcQ'
    """
    # Các pattern phổ biến của YouTube URL
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com\/embed\/([a-zA-Z0-9_-]{11})',
        r'youtube\.com\/v\/([a-zA-Z0-9_-]{11})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return None


def get_transcript(
    video_id: str,
    languages: List[str] = ['vi', 'en']
) -> Tuple[str, str]:
    """
    Lấy transcript từ video YouTube
    
    Args:
        video_id: ID của video YouTube
        languages: Danh sách ngôn ngữ ưu tiên (mặc định: ['vi', 'en'])
        
    Returns:
        Tuple (transcript_text, language_used)
        
    Raises:
        Exception: Nếu không lấy được transcript
    """
    try:
        # Create API instance
        api = YouTubeTranscriptApi()
        
        # Try to fetch transcript with language priority
        fetched_transcript = None
        language_used = None
        
        # Try each language in order
        for lang in languages:
            try:
                fetched_transcript = api.fetch(video_id, languages=[lang])
                language_used = lang
                break
            except:
                continue
        
        # If no preferred language found, try to get default transcript
        if fetched_transcript is None:
            fetched_transcript = api.fetch(video_id)
            language_used = fetched_transcript.language_code
        
        # Convert to raw data (list of dicts)
        transcript_data = fetched_transcript.to_raw_data()
        
        # Format transcript
        formatted_text = format_transcript(transcript_data)
        
        return formatted_text, language_used
        
    except TranscriptsDisabled:
        raise Exception(
            "Video này đã tắt phụ đề. "
            "Không thể lấy transcript."
        )
    except NoTranscriptFound:
        raise Exception(
            "Không tìm thấy phụ đề cho video này. "
            "Video có thể không có phụ đề hoặc phụ đề không khả dụng."
        )
    except VideoUnavailable:
        raise Exception(
            "Video không khả dụng. "
            "Video có thể bị xóa, private, hoặc không tồn tại."
        )
    except Exception as e:
        raise Exception(f"Lỗi khi lấy transcript: {str(e)}")


def format_transcript(transcript_data: List[dict]) -> str:
    """
    Format transcript data thành văn bản liền mạch
    
    Args:
        transcript_data: List of dict với keys: 'text', 'start', 'duration'
        
    Returns:
        Văn bản transcript đã format
    """
    # Ghép tất cả text lại
    texts = [entry['text'] for entry in transcript_data]
    
    # Join với khoảng trắng
    full_text = ' '.join(texts)
    
    # Clean up: Remove multiple spaces, newlines
    full_text = re.sub(r'\s+', ' ', full_text)
    full_text = full_text.strip()
    
    # Replace common patterns
    full_text = full_text.replace('[Music]', '')
    full_text = full_text.replace('[Applause]', '')
    full_text = re.sub(r'\[.*?\]', '', full_text)  # Remove [...]
    
    # Clean up again
    full_text = re.sub(r'\s+', ' ', full_text).strip()
    
    return full_text


# Test function
if __name__ == "__main__":
    print("🧪 Testing YouTube Transcript Module...")
    
    # Test URL parsing
    test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    video_id = extract_video_id(test_url)
    print(f"✅ Video ID: {video_id}")
    
    # Test transcript (comment out to avoid actual API call)
    # try:
    #     transcript, lang = get_transcript(video_id)
    #     print(f"✅ Language: {lang}")
    #     print(f"✅ Transcript preview: {transcript[:100]}...")
    # except Exception as e:
    #     print(f"❌ Error: {e}")
