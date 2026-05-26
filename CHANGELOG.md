# 📝 Changelog - STORY COOKER

All notable changes to this project will be documented here.

---

## [Unreleased]

### Added

- Initial project setup
- Documentation structure (`TAILIEUYEUCAU.md`)
- Project status tracking (`STATUS.md`)
- Changelog tracking (`CHANGELOG.md`)
- Agent rules configuration (`.agent/rules/NEWBIE.md`)

---

## [2026-02-12]

### Added

- Project requirements documentation
- Technical architecture design
- Module specifications for Script Engine, TTS, Video Processing
- **UI Design v2.0**: Wizard-style interface optimized for UX
  - 5 UX principles: Workflow-driven, Smart defaults, Progressive disclosure, Real-time feedback, Error prevention
  - 4-step sidebar navigation (Kịch bản → Tùy chỉnh → Xử lý → Kết quả)
  - Real-time progress tracking with detailed task logs
  - Smart defaults (9:16 aspect ratio, Bilibili source, all checkboxes pre-selected)
  - Design tokens for CustomTkinter (colors, fonts, spacing)
- **Product Requirements Document (PRD.md)**
  - Executive summary with product vision and success metrics
  - Detailed user personas (Content Creator, Agency Owner)
  - 6 core features with acceptance criteria (F1-F6)
  - UX/Technical features (UX1-UX2, T1-T2)
  - Risk analysis and mitigation strategies
  - 12-week implementation timeline
- **PRD_VI.md**: Vietnamese translation of complete PRD with professional terminology
- **Agent rules update**: Added PRD.md as authoritative reference with smart reading guidelines
- **UI Design System v3.0** (UI UX Pro Max principles):
  - Soft UI Evolution style for content creation tools
  - Professional color palette: #5B8DEF primary, #2D3748 sidebar, neutral grays
  - Segoe UI typography system with 6 font sizes
  - 8px spacing grid system with defined padding/radius
  - Complete CustomTkinter component library with code examples
  - Anti-patterns checklist (no neon colors, no emojis as icons, soft shadows only)
  - Pre-delivery checklist (accessibility, responsiveness, performance, UX)
- **Phase 1: Foundation Setup**
  - Complete project structure (assets/, core/, ui/, database/, tests/, output/, temp/)
  - requirements.txt with all dependencies (CustomTkinter, Gemini API, llama-cpp-python, FFmpeg, yt-dlp, Pillow)
  - config.py with design system, paths, defaults, API configuration
  - main.py entry point with CustomTkinter initialization
  - utils.py with logging, file operations, text processing utilities
  - **init**.py for all packages (core, ui, database)
  - .env.example template for environment variables
  - README.md with setup instructions and troubleshooting
  - .gitignore for Python and project-specific patterns

---

_Format: [YYYY-MM-DD] - Keep entries brief and actionable_
