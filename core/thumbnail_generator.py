"""
STORY COOKER - Thumbnail Generator
Tạo thumbnail chuyên nghiệp bằng Pillow (không cần API).
Pipeline: Gradient background + color scheme + text overlay → export PNG.
"""
import os
import math
import random
import colorsys
from pathlib import Path
from typing import Optional, Tuple, List
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# Có thể dùng Gemini để tạo prompt nhưng ảnh render local hoàn toàn
try:
    import google.genai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False


# ===========================================================================
# COLOR PRESETS — mỗi preset có gradient và accent
# ===========================================================================
COLOR_PRESETS = {
    "cinematic":   {"bg": [(15, 10, 40), (60, 20, 80)],   "accent": (180, 100, 255), "text": (255, 255, 255)},
    "drama":       {"bg": [(120, 20, 20), (40, 5, 5)],     "accent": (255, 80, 60),   "text": (255, 240, 220)},
    "romance":     {"bg": [(80, 20, 60), (30, 10, 50)],    "accent": (255, 120, 180), "text": (255, 240, 250)},
    "action":      {"bg": [(10, 20, 50), (5, 60, 80)],     "accent": (0, 200, 255),   "text": (255, 255, 255)},
    "comedy":      {"bg": [(220, 100, 10), (180, 50, 5)],  "accent": (255, 220, 0),   "text": (255, 255, 255)},
    "horror":      {"bg": [(5, 5, 5), (30, 5, 5)],         "accent": (200, 0, 0),     "text": (220, 220, 220)},
    "fantasy":     {"bg": [(10, 30, 80), (50, 10, 90)],    "accent": (100, 220, 255), "text": (255, 255, 255)},
    "documentary": {"bg": [(20, 30, 40), (10, 20, 30)],    "accent": (100, 180, 255), "text": (255, 255, 255)},
}

ASPECT_SIZES = {
    "16:9": (1280, 720),
    "9:16": (720, 1280),
    "1:1":  (1080, 1080),
    "4:3":  (1024, 768),
}


class ThumbnailGenerator:
    """
    Local Pillow-based thumbnail generator.
    Tạo thumbnail đẹp với gradient + decorative elements + text overlay.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")

    def generate_thumbnail(
        self,
        prompt: str,
        save_path: str,
        title: str = "",
        subtitle: str = "",
        aspect_ratio: str = "16:9",
        model: str = "",           # ignored — kept for API compat
        color_preset: str = "cinematic",
    ) -> str:
        """
        Main pipeline: build local thumbnail and save.
        Returns path to final PNG.
        """
        # Ensure .png extension
        p = Path(save_path)
        if p.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            save_path = str(p.with_suffix(".png"))

        os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)

        # Resolve size
        w, h = ASPECT_SIZES.get(aspect_ratio, (1280, 720))

        # Pick color preset — try to auto-detect from prompt keywords
        preset = self._detect_preset(prompt, color_preset)
        colors = COLOR_PRESETS[preset]

        # Build image
        img = self._build_canvas(w, h, colors)
        img = self._add_decorative_elements(img, colors, prompt)
        img = self._add_text_overlay(img, title, subtitle, colors)

        img.save(save_path, quality=95)
        print(f"✅ [Thumbnail] Saved ({w}x{h}, preset={preset}): {save_path}")
        return save_path

    # Kept for backward compatibility with old code paths
    def generate_image(self, prompt, save_path, aspect_ratio="16:9", model=""):
        return self.generate_thumbnail(prompt, save_path, aspect_ratio=aspect_ratio)

    def add_text_overlay(self, image_path, title="", subtitle="", output_path=None, **kwargs):
        """Backward-compat: add text on top of an existing image."""
        if not output_path:
            base, ext = os.path.splitext(image_path)
            output_path = f"{base}_final{ext}"
        img = Image.open(image_path).convert("RGBA")
        colors = COLOR_PRESETS["cinematic"]
        img = self._add_text_overlay(img.convert("RGB"), title, subtitle, colors)
        img.save(output_path, quality=95)
        return output_path

    # -----------------------------------------------------------------------
    # INTERNALS
    # -----------------------------------------------------------------------

    def _detect_preset(self, prompt: str, default: str) -> str:
        pl = prompt.lower()
        mapping = {
            "horror":      ["horror", "scary", "dark", "kinh dị", "ma"],
            "romance":     ["romance", "love", "tình cảm", "lãng mạn", "yêu"],
            "drama":       ["drama", "kịch tính", "emotional", "tragic", "bi"],
            "action":      ["action", "hành động", "fight", "war", "chiến"],
            "comedy":      ["comedy", "funny", "hài", "vui"],
            "fantasy":     ["fantasy", "magic", "kiếm hiệp", "thần", "dragon"],
            "documentary": ["documentary", "tài liệu", "real", "story"],
        }
        for preset, keywords in mapping.items():
            if any(k in pl for k in keywords):
                return preset
        return default if default in COLOR_PRESETS else "cinematic"

    def _build_canvas(self, w: int, h: int, colors: dict) -> Image.Image:
        """Create gradient background."""
        img = Image.new("RGB", (w, h))
        draw = ImageDraw.Draw(img)

        c1 = colors["bg"][0]
        c2 = colors["bg"][1]

        # Primary diagonal gradient
        for y in range(h):
            t = y / h
            r = int(c1[0] * (1 - t) + c2[0] * t)
            g = int(c1[1] * (1 - t) + c2[1] * t)
            b = int(c1[2] * (1 - t) + c2[2] * t)
            draw.line([(0, y), (w, y)], fill=(r, g, b))

        # Add subtle radial vignette
        vignette = Image.new("RGB", (w, h), (0, 0, 0))
        vdraw = ImageDraw.Draw(vignette)
        cx, cy = w // 2, h // 2
        max_r = math.sqrt(cx**2 + cy**2)
        steps = 60
        for i in range(steps, 0, -1):
            t = i / steps
            alpha = int(t * 180)
            rr = int(max_r * (i / steps))
            vdraw.ellipse(
                [cx - rr, cy - rr, cx + rr, cy + rr],
                fill=(0, 0, 0)
            )
        vignette = vignette.filter(ImageFilter.GaussianBlur(radius=max_r // 2))
        # Blend vignette
        img = Image.blend(img, vignette, 0.35)
        return img

    def _add_decorative_elements(self, img: Image.Image, colors: dict, prompt: str) -> Image.Image:
        """Add geometric decorative elements for visual richness."""
        draw = ImageDraw.Draw(img, "RGBA")
        w, h = img.size
        acc = colors["accent"]

        # Accent line at bottom
        line_y = int(h * 0.82)
        draw.rectangle([0, line_y, w, line_y + 3], fill=(*acc, 200))

        # Decorative circles (bokeh effect)
        rng = random.Random(hash(prompt) % (2**32))
        for _ in range(8):
            cx = rng.randint(0, w)
            cy = rng.randint(0, int(h * 0.75))
            r = rng.randint(20, 100)
            alpha = rng.randint(10, 40)
            draw.ellipse(
                [cx - r, cy - r, cx + r, cy + r],
                fill=(*acc, alpha)
            )

        # Corner accent badge (top-left)
        badge_size = max(w // 8, 60)
        draw.polygon(
            [(0, 0), (badge_size, 0), (0, badge_size)],
            fill=(*acc, 60)
        )

        # Subtle grid lines
        for x in range(0, w, w // 8):
            draw.line([(x, 0), (x, h)], fill=(*acc, 8), width=1)

        return img

    def _add_text_overlay(
        self,
        img: Image.Image,
        title: str,
        subtitle: str,
        colors: dict,
    ) -> Image.Image:
        """Add title/subtitle with gradient backdrop."""
        w, h = img.size
        draw = ImageDraw.Draw(img, "RGBA")

        # Bottom gradient strip for text readability
        strip_h = int(h * 0.38)
        strip_y = h - strip_h
        for i in range(strip_h):
            alpha = int(210 * (i / strip_h) ** 1.5)
            draw.line([(0, strip_y + i), (w, strip_y + i)], fill=(0, 0, 0, alpha))

        # Load fonts
        title_size = max(int(h * 0.072), 28)
        sub_size   = max(int(h * 0.038), 16)
        pad_x = int(w * 0.06)
        pad_b = int(h * 0.055)

        title_font = self._load_font_bold(title_size)
        sub_font   = self._load_font(sub_size)

        text_col   = colors["text"]
        acc        = colors["accent"]

        if title:
            ty = h - pad_b - title_size
            if subtitle:
                ty -= sub_size + int(h * 0.018)

            # Accent highlight bar left of title
            bar_w = 6
            bar_h = title_size + 6
            draw.rectangle(
                [pad_x - 16, ty - 3, pad_x - 16 + bar_w, ty - 3 + bar_h],
                fill=(*acc, 220)
            )

            # Shadow
            for dx, dy in [(-2, 2), (2, 2), (0, 3), (-2, -1)]:
                draw.text((pad_x + dx, ty + dy), title, font=title_font, fill=(0, 0, 0, 160))
            # Main text
            draw.text((pad_x, ty), title, font=title_font, fill=(*text_col, 255))

        if subtitle:
            sy = h - pad_b - sub_size
            # Shadow
            draw.text((pad_x + 1, sy + 1), subtitle, font=sub_font, fill=(0, 0, 0, 140))
            # Sub text (slightly dimmer)
            sub_col = tuple(max(0, c - 40) for c in text_col)
            draw.text((pad_x, sy), subtitle, font=sub_font, fill=(*sub_col, 210))

        return img

    @staticmethod
    def _load_font(size: int) -> ImageFont.FreeTypeFont:
        candidates = [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/calibri.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
        for p in candidates:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except (OSError, IOError):
                    continue
        return ImageFont.load_default()

    @staticmethod
    def _load_font_bold(size: int) -> ImageFont.FreeTypeFont:
        candidates = [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/calibrib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        for p in candidates:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except (OSError, IOError):
                    continue
        return ThumbnailGenerator._load_font(size)
