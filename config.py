"""
STORY COOKER - Configuration Module
Centralized configuration for paths, defaults, and settings
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ============================================================================
# PROJECT PATHS
# ============================================================================

# Base directory
BASE_DIR = Path(__file__).parent.absolute()

# Asset directories
ASSETS_DIR = BASE_DIR / "assets"
MODELS_DIR = ASSETS_DIR / "models"
FONTS_DIR = ASSETS_DIR / "fonts"
TEMPLATES_DIR = ASSETS_DIR / "templates"
ESPEAK_DIR = ASSETS_DIR / "espeak"

# Output directories
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = BASE_DIR / "temp"
THUMBNAILS_DIR = OUTPUT_DIR / "thumbnails"
DUBBING_DIR = OUTPUT_DIR / "dubbing"

# Ensure directories exist
for directory in [OUTPUT_DIR, TEMP_DIR, ASSETS_DIR, MODELS_DIR, FONTS_DIR, TEMPLATES_DIR, THUMBNAILS_DIR, DUBBING_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# ============================================================================
# UI DESIGN SYSTEM (UI UX Pro Max - Soft UI Evolution)
# ============================================================================

# UI DESIGN SYSTEM (Studio Pro Theme)
# ============================================================================

# Color System
COLORS = {
    # Primary Palette
    "primary": "#3B82F6",        # Brilliant Blue - Buttons, active states
    "primary_hover": "#2563EB",  # Darker Blue on hover
    "secondary": "#8B5CF6",      # Vivid Purple - Accents, AI effects
    "success": "#10B981",        # Emerald - Success states
    "warning": "#F59E0B",        # Amber - Warnings
    "error": "#EF4444",          # Rose - Errors
    
    # Neutral Palette (Premium Dark Mode)
    "background": "#0F172A",     # Slate 900 - Main deep background
    "surface": "#1E293B",        # Slate 800 - Cards, elevated panels
    "surface_light": "#334155",  # Slate 700 - Hover states for panels
    "border": "#334155",         # Slate 700 - Subtle dividers
    "text_primary": "#F8FAFC",   # Slate 50 - High contrast text
    "text_secondary": "#94A3B8", # Slate 400 - Secondary text, labels
    "text_disabled": "#475569",  # Slate 600 - Disabled states
    
    # Sidebar Navigation
    "sidebar_bg": "#0B1120",     # Extra deep slate
    "sidebar_active": "#1E293B", # Active step
    "sidebar_text": "#F1F5F9",   # Slate 100
    "sidebar_icon": "#64748B",   # Slate 500
}

# Typography System
FONTS = {
    "primary": "Helvetica Neue",
    "fallback": ["Segoe UI", "Arial", "sans-serif"],
}

FONT_SIZES = {
    "heading_1": 24,
    "heading_2": 18,
    "body": 14,
    "body_small": 12,
    "caption": 11,
    "button": 14,
}

# Spacing System (8px grid)
SPACING = {
    "xs": 4,
    "sm": 8,
    "md": 16,
    "lg": 24,
    "xl": 32,
    "2xl": 48,
}

# Component Dimensions
PADDING = {
    "button": (14, 28), 
    "input": (12, 16),
    "card": 24,
    "modal": 32,
}

RADIUS = {
    "sm": 6,   # Small badges
    "md": 12,  # Inputs, small buttons
    "lg": 16,  # Cards, large buttons
    "full": 9999,
}

# Window Configuration
WINDOW = {
    "width": 1200,
    "height": 720,
    "min_width": 900,
    "min_height": 600,
    "title": "STORY COOKER - Phụ Bếp Kịch Bản v1.0",
}

# ============================================================================
# APPLICATION DEFAULTS
# ============================================================================

# Video Settings
DEFAULT_ASPECT_RATIO = "9:16"  # TikTok/Reels
ASPECT_RATIOS = {
    "9:16": (1080, 1920),  # Vertical
    "16:9": (1920, 1080),  # Horizontal
}

# Video Sources
DEFAULT_VIDEO_SOURCE = "bilibili"
VIDEO_SOURCES = ["bilibili", "youtube"]
DEFAULT_KEYWORD = "nấu ăn"

# Script Generation
PARAPHRASE_LEVELS = {
    "subtle": "Giữ nguyên ý",
    "creative": "Sáng tạo",
}

POV_OPTIONS = {
    "keep": "Giữ nguyên",
    "first_person": "Ngôi thứ nhất",
    "third_person": "Ngôi thứ ba",
}

GENRES = ["Tình cảm", "Gia đấu", "Tổng tài", "Đời thường", "Kinh dị"]
EMOTIONS = ["Kịch tính", "Hài hước", "Bi thương", "Nhẹ nhàng"]
ENDINGS = ["Kết thúc Có hậu", "Kết thúc Buồn", "Kết thúc Bất ngờ", "Kết thúc Mở"]

WORD_COUNT_RANGE = (500, 2000)
DEFAULT_WORD_COUNT = 800

# ============================================================================
# API CONFIGURATION
# ============================================================================

# AI Provider mặc định: "gemini" hoặc "openai"
AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini")

# STT Provider mặc định: ưu tiên local để tiết kiệm API và tránh rate limit
STT_PROVIDER = os.getenv("STT_PROVIDER", "local")

# Translation Provider: "google" (miễn phí + post-process) hoặc "gemini"/"openai" (API)
TRANSLATION_PROVIDER = os.getenv("TRANSLATION_PROVIDER", "google")

# Gemini API (loaded from .env)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-3.1-flash-lite-preview"

# OpenAI API (loaded from .env)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = "gpt-4o-mini"

# DeepSeek API (loaded from .env)
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = "deepseek-chat"

# ============================================================================
# TTS CONFIGURATION
# ============================================================================

TTS_MODEL_PATH = MODELS_DIR / "VieNeu-TTS-0.3B-q4.gguf"
ESPEAK_PATH = ESPEAK_DIR / "espeak-ng.exe"  # Windows
AUDIO_SAMPLE_RATE = 44100
AUDIO_FORMAT = "wav"

# VieNeu-TTS API
TTS_API_URL = os.getenv("TTS_API_URL", "http://localhost:23333/v1")
TTS_MODEL_ID = os.getenv("TTS_MODEL_ID", "pnnbao-ump/VieNeu-TTS")

# ============================================================================
# FFMPEG CONFIGURATION
# ============================================================================

FFMPEG_PATH = "ffmpeg"  # Assumes ffmpeg in PATH, or specify full path
THUMBNAIL_DURATION = 3  # seconds

# ============================================================================
# DUBBING CONFIGURATION
# ============================================================================

DUBBING_CHUNK_DURATION = 600   # 10 minutes per audio chunk for STT
DUBBING_MAX_UPLOAD_MB = 19     # Safe limit under Gemini 20MB
DUBBING_GEMINI_MODEL = "gemini-2.0-flash"  # Model for STT & Translation

# ============================================================================
# THUMBNAIL / IMAGEN CONFIGURATION
# ============================================================================

IMAGEN_MODEL = "imagen-3.0-generate-002"
THUMBNAIL_ASPECT_RATIOS = {
    "16:9": "YouTube / Landscape",
    "9:16": "TikTok / Vertical",
    "1:1": "Instagram / Square",
    "4:3": "Presentation",
}

# ============================================================================
# MODULE FLAGS (T2 - Modular Architecture)
# ============================================================================

ENABLED_MODULES = {
    "script_generation": True,
    "tts": True,
    "thumbnail": True,
    "video_download": True,
    "video_render": True,
    "dubbing": True,
}

# ============================================================================
# DEVELOPMENT FLAGS
# ============================================================================

DEBUG_MODE = os.getenv("DEBUG", "False").lower() == "true"
LOG_LEVEL = "DEBUG" if DEBUG_MODE else "INFO"
