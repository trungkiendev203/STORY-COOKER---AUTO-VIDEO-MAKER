"""
STORY COOKER - Vietnamese Post-Processor
Biến bản dịch Google Translate máy móc thành lời thoại tự nhiên cho lồng tiếng.
100% offline, không dùng API bên ngoài.

Pipeline: Google Translate (raw) → refine() → output tự nhiên

4 loại rule:
A. Rút gọn văn viết → văn nói
B. Thêm tiểu từ cảm xúc (particles)
C. Đại từ nhân xưng
D. Tối ưu cho voice-over (TTS)
"""
import re
import random


# ============================================================================
# A. RÚT GỌN VĂN VIẾT → VĂN NÓI
# ============================================================================

# (pattern, replacement) — áp dụng theo thứ tự, case-insensitive
_SPOKEN_FORM_RULES = [
    # Liên từ / trạng từ cứng → mềm
    (r'\bTại sao\b', 'Sao'),
    (r'\btại sao\b', 'sao'),
    (r'\bNhư thế nào\b', 'Thế nào'),
    (r'\bnhư thế nào\b', 'thế nào'),
    (r'\bĐiều đó\b', 'Thế'),
    (r'\bđiều đó\b', 'thế'),
    (r'\bĐiều này\b', 'Cái này'),
    (r'\bđiều này\b', 'cái này'),
    (r'\bBởi vì\b', 'Vì'),
    (r'\bbởi vì\b', 'vì'),
    (r'\bTuy nhiên\b', 'Nhưng'),
    (r'\btuy nhiên\b', 'nhưng'),
    (r'\bMặc dù\b', 'Dù'),
    (r'\bmặc dù\b', 'dù'),
    (r'\bChúng ta\b', 'Mình'),
    (r'\bchúng ta\b', 'mình'),
    (r'\bChúng tôi\b', 'Chúng tôi'),  # giữ nguyên — formal context
    (r'\bNgoài ra\b', 'Với lại'),
    (r'\bngoài ra\b', 'với lại'),
    (r'\bTrên thực tế\b', 'Thực ra'),
    (r'\btrên thực tế\b', 'thực ra'),
    (r'\bMột cách\b', 'Một cách'),    # giữ nguyên
    (r'\bVì vậy\b', 'Nên'),
    (r'\bvì vậy\b', 'nên'),
    (r'\bDo đó\b', 'Nên'),
    (r'\bdo đó\b', 'nên'),
    (r'\bTheo như\b', 'Theo'),
    (r'\btheo như\b', 'theo'),
    (r'\bCho nên\b', 'Nên'),
    (r'\bcho nên\b', 'nên'),
    (r'\bĐối với\b', 'Với'),
    (r'\bđối với\b', 'với'),
    (r'\bNhằm mục đích\b', 'Để'),
    (r'\bnhằm mục đích\b', 'để'),
    (r'\bKhông có gì\b', 'Không có gì'),  # giữ nguyên
    (r'\bHiện tại\b', 'Giờ'),
    (r'\bhiện tại\b', 'giờ'),
    (r'\bHiện nay\b', 'Giờ'),
    (r'\bhiện nay\b', 'giờ'),
    (r'\bTrước đây\b', 'Trước'),
    (r'\btrước đây\b', 'trước'),
    (r'\bSau đó\b', 'Rồi'),
    (r'\bsau đó\b', 'rồi'),
    (r'\bCuối cùng\b', 'Cuối cùng'),  # giữ — đã tự nhiên
    (r'\bThật không may\b', 'Tiếc là'),
    (r'\bthật không may\b', 'tiếc là'),
    (r'\bKhông thể nào\b', 'Không thể'),
    (r'\bkhông thể nào\b', 'không thể'),
]

# ============================================================================
# B. BỎ TỪ THỪA / RÚT NGẮN
# ============================================================================

_TRIM_RULES = [
    # Bỏ trạng từ thừa
    (r'\bthực sự là\b', ''),
    (r'\bthật sự là\b', ''),
    (r'\bchắc chắn rằng\b', ''),
    (r'\bchắc chắn là\b', ''),
    (r'\bmột cách rõ ràng\b', 'rõ ràng'),
    (r'\brất là\b', 'rất'),
    (r'\bquá là\b', 'quá'),
    (r'\bthật là\b', 'thật'),
    (r'\bcó thể là\b', 'có thể'),
    (r'\bđược rồi\b', 'rồi'),
    # Rút ngắn cụm từ phổ biến
    (r'\bTôi không biết\b', 'Không biết'),
    (r'\btôi không biết\b', 'không biết'),
    (r'\bTôi không hiểu\b', 'Không hiểu'),
    (r'\btôi không hiểu\b', 'không hiểu'),
    (r'\bBạn có thể\b', 'Có thể'),
    (r'\bbạn có thể\b', 'có thể'),
    (r'\blại một lần nữa\b', 'lại'),
    (r'\bmột lần nữa\b', 'lại'),
    (r'\bở đây\b', 'đây'),
    (r'\bở đó\b', 'đó'),
]

# ============================================================================
# C. TIỂU TỪ CẢM XÚC (Sentence-ending particles)
# ============================================================================

# Particles theo loại câu — chỉ thêm nếu câu chưa có particle
_QUESTION_PARTICLES = ['à', 'hả', 'sao', 'chứ', 'nhỉ']
_EXCLAIM_PARTICLES = ['quá', 'ghê', 'luôn', 'thật']
_SOFT_PARTICLES = ['đấy', 'nhé', 'nha', 'đó']


def _detect_sentence_type(text: str) -> str:
    """Nhận diện loại câu: question / exclamation / statement."""
    text = text.strip()
    if text.endswith('?'):
        return 'question'
    if text.endswith('!'):
        return 'exclamation'
    # Heuristic: câu bắt đầu bằng từ hỏi
    lower = text.lower()
    if any(lower.startswith(w) for w in ['sao ', 'tại sao', 'thế nào', 'ai ', 'gì ', 'đâu ', 'bao giờ', 'khi nào', 'có phải']):
        return 'question'
    return 'statement'


def _has_ending_particle(text: str) -> bool:
    """Kiểm tra câu đã có tiểu từ cuối chưa."""
    text = text.rstrip('?!.').strip()
    all_particles = _QUESTION_PARTICLES + _EXCLAIM_PARTICLES + _SOFT_PARTICLES + [
        'rồi', 'mà', 'thôi', 'ạ', 'vậy', 'nào', 'không', 'hết', 'xong'
    ]
    words = text.split()
    if words:
        last_word = words[-1].lower()
        return last_word in all_particles
    return False


def _add_particle(text: str) -> str:
    """Thêm tiểu từ cảm xúc phù hợp vào cuối câu (nếu chưa có)."""
    if _has_ending_particle(text):
        return text
    
    sent_type = _detect_sentence_type(text)
    
    # Chỉ thêm particle cho ~40% câu để không bị lạm dụng
    if random.random() > 0.4:
        return text
    
    stripped = text.rstrip('?!.')
    
    if sent_type == 'question':
        particle = random.choice(_QUESTION_PARTICLES)
        return f"{stripped} {particle}?"
    elif sent_type == 'exclamation':
        particle = random.choice(_EXCLAIM_PARTICLES)
        return f"{stripped} {particle}!"
    else:
        particle = random.choice(_SOFT_PARTICLES)
        return f"{stripped} {particle}."
    

# ============================================================================
# D. TỐI ƯU CHO VOICE-OVER
# ============================================================================

def _optimize_for_tts(text: str) -> str:
    """Tối ưu câu cho Text-to-Speech."""
    # 1. Thay "." cuối câu có cảm xúc mạnh → "!"
    exclaim_starters = ['ôi', 'trời', 'chết', 'tuyệt', 'kinh', 'woa', 'wow', 'ôi trời']
    lower = text.lower().strip()
    if any(lower.startswith(w) for w in exclaim_starters) and text.endswith('.'):
        text = text[:-1] + '!'
    
    # 2. Thêm dấu phẩy ngắt hơi cho câu dài (>12 từ) mà chưa có dấu phẩy
    words = text.split()
    if len(words) > 12 and ',' not in text:
        mid = len(words) // 2
        # Tìm vị trí ngắt hợp lý gần giữa (tại liên từ)
        break_words = {'và', 'nhưng', 'mà', 'nên', 'vì', 'rồi', 'thì', 'hay', 'hoặc'}
        best_pos = mid
        for i in range(max(mid - 3, 2), min(mid + 3, len(words))):
            if words[i].lower() in break_words:
                best_pos = i
                break
        text = ' '.join(words[:best_pos]) + ', ' + ' '.join(words[best_pos:])
    
    # 3. Loại bỏ khoảng trắng thừa
    text = re.sub(r'\s{2,}', ' ', text).strip()
    
    # 4. Đảm bảo câu kết thúc bằng dấu câu
    if text and text[-1] not in '.!?':
        text += '.'
    
    return text


# ============================================================================
# MAIN API
# ============================================================================

def refine(text: str) -> str:
    """
    Biến bản dịch Google Translate thành lời thoại tự nhiên cho lồng tiếng.
    
    Args:
        text: Bản dịch tiếng Việt từ Google Translate
        
    Returns:
        Bản đã tinh chỉnh, tự nhiên hơn cho voice-over
    """
    if not text or not text.strip():
        return text
    
    result = text
    
    # Bước 1: Rút gọn văn viết → văn nói
    for pattern, replacement in _SPOKEN_FORM_RULES:
        result = re.sub(pattern, replacement, result)
    
    # Bước 2: Bỏ từ thừa / rút ngắn
    for pattern, replacement in _TRIM_RULES:
        result = re.sub(pattern, replacement, result)
    
    # Bước 3: Thêm tiểu từ cảm xúc
    result = _add_particle(result)
    
    # Bước 4: Tối ưu cho TTS
    result = _optimize_for_tts(result)
    
    return result


def refine_batch(texts: list) -> list:
    """Refine nhiều câu cùng lúc."""
    return [refine(t) for t in texts]
