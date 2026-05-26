"""
STORY COOKER - Circuit Breaker
Tự động tạm ngừng gọi API khi phát hiện rate limit liên tục.

3 trạng thái:
- CLOSED: Bình thường, request được gửi đi
- OPEN: Tạm ngừng, chờ cooldown
- HALF_OPEN: Thử 1 request xem đã ổn chưa
"""
import time
import threading


class CircuitBreaker:
    CLOSED = 0
    OPEN = 1
    HALF_OPEN = 2
    
    STATE_NAMES = {0: "CLOSED", 1: "OPEN", 2: "HALF_OPEN"}
    
    def __init__(self, failure_threshold: int = 3, 
                 window_sec: float = 60.0, 
                 cooldown_sec: float = 30.0):
        """
        Args:
            failure_threshold: Số lần fail liên tục trong window → trip OPEN
            window_sec: Cửa sổ thời gian đếm failures
            cooldown_sec: Thời gian nghỉ khi OPEN trước khi thử lại
        """
        self.failure_threshold = failure_threshold
        self.window_sec = window_sec
        self.cooldown_sec = cooldown_sec
        self.state = self.CLOSED
        self.failures = []  # timestamps
        self.opened_at = 0.0
        self._lock = threading.Lock()
    
    def record_failure(self):
        """Ghi nhận 1 lần thất bại (429/503)."""
        with self._lock:
            now = time.time()
            # Chỉ giữ failures trong window
            self.failures = [t for t in self.failures if now - t < self.window_sec]
            self.failures.append(now)
            
            if self.state == self.HALF_OPEN:
                # Thử lại mà vẫn fail → OPEN lại
                self.state = self.OPEN
                self.opened_at = now
                print(f"⚡ Circuit breaker: HALF_OPEN → OPEN (cooldown {self.cooldown_sec:.0f}s)")
            elif len(self.failures) >= self.failure_threshold:
                self.state = self.OPEN
                self.opened_at = now
                print(f"⚡ Circuit breaker: CLOSED → OPEN ({len(self.failures)} failures trong {self.window_sec:.0f}s, cooldown {self.cooldown_sec:.0f}s)")
    
    def record_success(self):
        """Ghi nhận 1 lần thành công → reset."""
        with self._lock:
            if self.state != self.CLOSED:
                print(f"✅ Circuit breaker: {self.STATE_NAMES[self.state]} → CLOSED")
            self.state = self.CLOSED
            self.failures.clear()
    
    def can_proceed(self) -> tuple:
        """
        Kiểm tra có được gọi API không.
        
        Returns:
            (can_call: bool, wait_seconds: float)
        """
        with self._lock:
            if self.state == self.CLOSED:
                return True, 0.0
            
            if self.state == self.OPEN:
                elapsed = time.time() - self.opened_at
                if elapsed >= self.cooldown_sec:
                    self.state = self.HALF_OPEN
                    print(f"🔄 Circuit breaker: OPEN → HALF_OPEN (thử lại 1 request)")
                    return True, 0.0
                remaining = self.cooldown_sec - elapsed
                return False, remaining
            
            # HALF_OPEN: cho 1 request thử
            return True, 0.0
    
    @property
    def is_open(self) -> bool:
        return self.state == self.OPEN


# Singleton instances cho từng provider
_gemini_breaker = CircuitBreaker(failure_threshold=3, window_sec=60, cooldown_sec=30)
_openai_breaker = CircuitBreaker(failure_threshold=3, window_sec=60, cooldown_sec=30)


def get_breaker(provider: str = "gemini") -> CircuitBreaker:
    """Lấy circuit breaker instance theo provider."""
    if provider == "openai":
        return _openai_breaker
    return _gemini_breaker
