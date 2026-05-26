# 📋 STORY COOKER - Setup Guide

## 🚀 Quick Start

### 1. Prerequisites

- **Python 3.10+** (recommended: 3.11 or 3.12)
- **Windows 10/11** (64-bit)
- **8GB RAM minimum** (16GB recommended for TTS model)

### 2. Installation

```bash
# Clone the repository
cd C:\Users\kiend\STORY-COOKER

# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

```bash
# Copy environment template
copy .env.example .env

# Edit .env and add your Gemini API key
notepad .env
```

**Get Gemini API Key**: https://makersuite.google.com/app/apikey (Free tier available)

### 4. Download Required Assets

#### TTS Model (Required for voice generation)

- **Model**: VieNeu-TTS-0.3B-q4.gguf
- **Size**: ~200MB
- **Location**: Place in `assets/models/`
- **Download**: [Link to be provided]

#### FFmpeg (Required for video processing)

- **Download**: https://ffmpeg.org/download.html
- **Option 1**: Add to system PATH
- **Option 2**: Place `ffmpeg.exe` in project root

#### eSpeak NG (Required for TTS)

- **Download**: https://github.com/espeak-ng/espeak-ng/releases
- **Location**: Extract portable version to `assets/espeak/`

### 5. Run the Application

```bash
# Make sure virtual environment is activated
.\venv\Scripts\activate

# Run main application
python main.py
```

## 📁 Project Structure

```
STORY-COOKER/
├── assets/              # Models, fonts, templates
│   ├── models/          # TTS model (VieNeu-TTS-0.3B-q4.gguf)
│   ├── fonts/           # Font files for thumbnails
│   ├── templates/       # Thumbnail templates
│   └── espeak/          # eSpeak NG portable
├── core/                # Business logic modules
│   ├── script_engine.py # AI script generation (F1, F2)
│   ├── tts_local.py     # Text-to-speech (F3)
│   ├── downloader.py    # Video downloader (F4)
│   ├── image_maker.py   # Thumbnail generator (F5)
│   └── video_render.py  # Video rendering (F6)
├── database/            # License verification
├── ui/                  # GUI components
│   ├── main_window.py   # Main wizard interface
│   └── components/      # Reusable UI components
├── output/              # Generated videos
├── temp/                # Temporary files
├── tests/               # Unit tests
├── config.py            # Configuration
├── main.py              # Entry point
├── utils.py             # Shared utilities
└── requirements.txt     # Dependencies
```

## 🛠️ Development

### Install Dev Dependencies

```bash
pip install pytest pytest-cov
```

### Run Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=core --cov=ui
```

### Code Style

Follow PEP 8 guidelines. Use type hints where possible.

## 📚 Documentation

- **PRD.md** / **PRD_VI.md**: Product requirements
- **TAILIEUYEUCAU.md**: Technical specifications (Vietnamese)
- **STATUS.md**: Project status tracker
- **CHANGELOG.md**: Version history

## ⚠️ Troubleshooting

### FFmpeg not found

```bash
# Add FFmpeg to PATH or specify path in config.py
FFMPEG_PATH = "C:/path/to/ffmpeg.exe"
```

### TTS model not loading

- Check file exists: `assets/models/VieNeu-TTS-0.3B-q4.gguf`
- Check file size (~200MB)
- Ensure sufficient RAM (16GB recommended)

### Gemini API errors

- Verify API key in `.env`
- Check rate limits (free tier: 15 requests/min)
- Ensure internet connection for API calls

## 📞 Support

For issues, check `docs/STATUS.md` for known issues or create an issue in the issue tracker.

---

**Version**: 1.0.0  
**Last Updated**: 2026-02-12
