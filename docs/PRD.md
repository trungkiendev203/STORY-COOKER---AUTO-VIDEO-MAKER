# 📋 Product Requirements Document (PRD)

## STORY COOKER - Automated Video Storytelling Tool

**Version:** 1.0  
**Date:** 2026-02-12  
**Status:** Planning Phase  
**Owner:** Product Team

---

## 1. Executive Summary

### 1.1 Product Vision

STORY COOKER is a Windows desktop application that **automates storytelling video production** by combining AI-generated narratives with cooking background videos. The tool enables content creators to produce engaging short-form videos with **zero operational cost**.

### 1.2 Problem Statement

- Manual video creation is time-consuming (scripting, voiceover, editing)
- Hiring voiceover artists and video editors is expensive
- Re-uploading existing content risks copyright issues
- Content creators need fast turnaround for social media algorithms

### 1.3 Solution

An all-in-one desktop tool that:

- ✅ Rewrites existing stories or creates original content using AI
- ✅ Generates natural Vietnamese voiceovers locally (offline TTS)
- ✅ Automatically downloads royalty-friendly background videos
- ✅ Renders complete videos ready for TikTok/YouTube upload

### 1.4 Success Metrics

- **Time Saved**: Reduce video production from 2+ hours to < 10 minutes
- **Cost Saved**: $0 operating cost (vs $50-100 per video outsourcing)
- **Quality**: Voiceover quality acceptable for social media standards
- **Adoption**: 100+ active users within 3 months of launch

---

## 2. Target Users

### 2.1 Primary Persona: "Content Creator Linh"

- **Age:** 25-35
- **Occupation:** Part-time content creator, full-time office worker
- **Platform:** TikTok, YouTube Shorts, Facebook Reels
- **Pain Points:**
  - Limited time after work to create content
  - Cannot afford hiring editors/voiceover artists
  - Struggles with copyright strikes from re-uploading old stories
- **Goals:**
  - Produce 3-5 videos per week consistently
  - Grow audience to monetization threshold
  - Maintain authentic Vietnamese storytelling voice

### 2.2 Secondary Persona: "Small Agency Owner"

- Manages 5-10 social media accounts
- Needs bulk content production
- Budget-conscious but quality-focused

---

## 3. Feature Requirements

### 3.1 Core Features (MVP - Phase 1)

#### 🎯 F1: AI Script Generation

**Priority:** P0 (Must-Have)

**User Story:**

> "As a content creator, I want to generate original story scripts so that I avoid copyright issues and create unique content."

**Acceptance Criteria:**

- [ ] User can input story idea (topic, genre, tone, ending type, word count)
- [ ] System calls Gemini API with structured prompt
- [ ] Script generated in < 30 seconds
- [ ] User can edit generated script before proceeding
- [ ] Word count displayed (target: 500-1000 words)

**Technical Notes:**

- API: `google-generativeai` (Gemini 1.5 Flash)
- User provides their own API key (free tier)
- Fallback: Offline mode using pre-saved templates

---

#### 🎯 F2: Script Rewriting (避免版权)

**Priority:** P0 (Must-Have)

**User Story:**

> "As a content creator, I want to rewrite existing stories so that I can re-upload content without copyright strikes."

**Acceptance Criteria:**

- [ ] User can paste text or upload .txt file
- [ ] Options: Paraphrase level (subtle/creative), POV change (1st/3rd person)
- [ ] Rewritten script maintains original plot
- [ ] Uses synonyms and different sentence structures
- [ ] Output editable before saving

---

#### 🎯 F3: Local Text-to-Speech (Vietnamese)

**Priority:** P0 (Must-Have)

**User Story:**

> "As a user, I want natural Vietnamese voiceovers generated offline so that I have zero operating costs."

**Acceptance Criteria:**

- [ ] Uses `VieNeu-TTS-0.3B-q4.gguf` model (runs via llama-cpp-python)
- [ ] No internet required after initial setup
- [ ] Voice quality: Clear, natural intonation (acceptable for social media)
- [ ] Processing speed: < 2 minutes for 800-word script
- [ ] Output: WAV format, 44.1kHz

**Technical Notes:**

- Bundled with eSpeak NG portable for phoneme processing
- Model size: ~200MB (acceptable for desktop installation)

---

#### 🎯 F4: Background Video Sourcing

**Priority:** P0 (Must-Have)

**User Story:**

> "As a user, I want automatic background video downloads so that I don't waste time searching for footage."

**Acceptance Criteria:**

- [ ] Auto-downloads from Bilibili (default) or YouTube
- [ ] Default keyword: "Cooking" (configurable)
- [ ] Uses `yt-dlp` library
- [ ] Downloads 720p or higher quality
- [ ] Ignores watermarks/logos (user responsibility to vet)

---

#### 🎯 F5: Automated Thumbnail Generation

**Priority:** P1 (Should-Have)

**User Story:**

> "As a user, I want eye-catching thumbnails auto-generated so that my videos get more clicks."

**Acceptance Criteria:**

- [ ] User inputs title text
- [ ] System loads clean template image
- [ ] Overlays title with bold font (center-aligned)
- [ ] Adjusts text size to fit template
- [ ] Output: JPG/PNG, 1280x720 or 720x1280

**Technical Notes:**

- Uses `Pillow` library
- Templates stored in `assets/templates/`
- Font: Bold, high-contrast (e.g., Impact, Arial Black)

---

#### 🎯 F6: Video Rendering & Assembly

**Priority:** P0 (Must-Have)

**User Story:**

> "As a user, I want all components automatically merged into a final video so that I don't need manual video editing skills."

**Acceptance Criteria:**

- [ ] Sequence: [Thumbnail 3s] → [Background video loop] → [Audio voiceover]
- [ ] Background video: Muted, cropped to aspect ratio (9:16 or 16:9)
- [ ] Loops background if shorter than audio duration
- [ ] Output format: MP4, H.264 codec
- [ ] Final video ready for direct upload to social platforms

**Technical Notes:**

- Uses `ffmpeg-python`
- Command pipeline handles crop, loop, audio merge
- Progress bar shows rendering status

---

### 3.2 User Experience Features

#### 🎨 UX1: Wizard-Style Interface

**Priority:** P0 (Must-Have)

**Description:**

- 4-step sidebar navigation (Script → Customize → Process → Result)
- Linear workflow prevents user confusion
- Smart defaults pre-configured (9:16 aspect, Bilibili source, all modules enabled)
- Real-time progress feedback with detailed logs

**Design Principles:**

1. **Workflow-Driven**: Clear step-by-step progression
2. **Smart Defaults**: Users can click "Start" without configuration
3. **Progressive Disclosure**: Advanced options hidden until needed
4. **Real-time Feedback**: Progress bars, status updates, ETA display
5. **Error Prevention**: Disabled buttons, input validation

---

#### 🎨 UX2: Preset Management

**Priority:** P2 (Nice-to-Have)

**User Story:**

> "As a power user, I want to save my preferred settings so that I can produce consistent videos faster."

**Features:**

- Save current settings as named preset
- Load preset with one click
- Share presets as .json file

---

### 3.3 Technical Features

#### ⚙️ T1: License Verification System

**Priority:** P1 (Should-Have)

**Description:**

- Online key validation via Firebase/Google Sheets API
- License key stored locally in `license.key`
- Checks on app startup
- Graceful degradation: Offline mode if Firebase unreachable

---

#### ⚙️ T2: Modular Architecture

**Priority:** P0 (Must-Have)

**Description:**

- Checkboxes to enable/disable modules independently
- Allows users to use only specific features (e.g., TTS only)
- Facilitates testing and debugging

---

## 4. Non-Functional Requirements

### 4.1 Performance

- **Startup Time:** < 5 seconds on modern Windows PC
- **Script Generation:** < 30 seconds (depends on Gemini API)
- **TTS Processing:** < 2 minutes for 1000 words
- **Video Rendering:** < 5 minutes for 2-minute video (720p)

### 4.2 Compatibility

- **OS:** Windows 10/11 (64-bit)
- **RAM:** Minimum 8GB (Recommended 16GB for TTS model)
- **Storage:** 1GB for app + models
- **Python:** 3.10+ (bundled in .exe for end users)

### 4.3 Usability

- **Learning Curve:** First-time user completes video in < 15 minutes
- **Language:** Full Vietnamese UI
- **Error Messages:** Clear, actionable Vietnamese instructions

### 4.4 Reliability

- **Crash Recovery:** Save progress at each step
- **Offline Mode:** Works without internet (except script generation)
- **Error Handling:** Graceful failures with logs

---

## 5. User Workflows

### 5.1 Main Workflow: Create New Video

```
1. Launch app → License check
2. STEP 1: Create Script
   a. Choose mode: Rewrite OR Create New
   b. Fill inputs (topic/paste text)
   c. Click "Generate Script"
   d. Edit script if needed
   e. Click "Save & Continue"
3. STEP 2: Customize
   a. Select aspect ratio (9:16/16:9)
   b. Set video source keyword
   c. Input thumbnail title
   d. Click "Continue"
4. STEP 3: Process
   a. Review enabled modules (checkboxes)
   b. Click "Start Production"
   c. Monitor progress (real-time log)
5. STEP 4: Result
   a. Preview video thumbnail
   b. Click "Open Folder" or "Play Video"
   c. Click "Create New Video" to restart
```

### 5.2 Quick Workflow: Rewrite Only (Power User)

```
1. Paste old script → Rewrite
2. Copy output → Done
(Users who only need script rewriting, skip video generation)
```

---

## 6. Technical Architecture

### 6.1 Tech Stack

| Component            | Technology                                        |
| -------------------- | ------------------------------------------------- |
| **Language**         | Python 3.10+                                      |
| **GUI**              | CustomTkinter                                     |
| **AI Text**          | google-generativeai (Gemini API)                  |
| **AI Voice**         | llama-cpp-python + VieNeu-TTS-0.3B-q4.gguf        |
| **Video Processing** | ffmpeg-python                                     |
| **Video Download**   | yt-dlp                                            |
| **Image Processing** | Pillow                                            |
| **Database**         | SQLite (local history) + Firebase (license check) |

### 6.2 Project Structure

```
AutoVideoTool/
├── assets/           # Models, fonts, templates
├── core/             # Business logic modules
├── database/         # License verification
├── ui/               # GUI components
├── output/           # Final videos
├── temp/             # Temporary files
└── main.py           # Entry point
```

### 6.3 External Dependencies

- **Gemini API Key** (User-provided, free tier: 15 requests/min)
- **FFmpeg** (Bundled in deployment)
- **eSpeak NG** (Bundled portable version)

---

## 7. Success Criteria & KPIs

### 7.1 Product Launch Criteria (MVP)

- [ ] All P0 features implemented and tested
- [ ] Average video production time < 10 minutes
- [ ] TTS voice quality rated ≥ 3.5/5 by test users
- [ ] Zero crashes in 100 consecutive productions (stress test)
- [ ] User guide documentation complete

### 7.2 Post-Launch KPIs (3 Months)

- **Adoption:** 100+ active users
- **Retention:** 60% weekly active users
- **Production Volume:** 500+ videos created using the tool
- **Support Tickets:** < 10% of users need help (indicates good UX)
- **NPS Score:** ≥ 40 (users recommend to others)

---

## 8. Risks & Mitigations

| Risk                                    | Likelihood | Impact | Mitigation                                                               |
| --------------------------------------- | ---------- | ------ | ------------------------------------------------------------------------ |
| Gemini API rate limits                  | Medium     | High   | Allow users to bring their own key, implement retry logic                |
| TTS model quality insufficient          | Low        | High   | Offer model selection (future: multiple voice options)                   |
| Copyright issues from background videos | Medium     | Medium | Disclaimer + user responsibility clause, suggest Bilibili (more lenient) |
| FFmpeg installation issues              | Low        | Medium | Bundle FFmpeg in .exe, auto-download on first run                        |
| Large file size (.exe > 500MB)          | High       | Low    | Accept trade-off for offline capability, optimize model compression      |

---

## 9. Out of Scope (Future Versions)

### Version 2.0 Candidates

- ✨ Multiple voice models (male/female/child)
- ✨ Auto-upload to TikTok/YouTube via API
- ✨ Background music library (royalty-free)
- ✨ Subtitle auto-generation
- ✨ Batch processing (queue multiple videos)
- ✨ Web version (cloud-based)

### Explicitly Not Included

- ❌ macOS/Linux support (Windows only for MVP)
- ❌ Mobile app
- ❌ Real-time collaboration features
- ❌ Built-in video editor (beyond basic assembly)

---

## 10. Timeline & Milestones

| Milestone                     | Target Date | Deliverables                                  |
| ----------------------------- | ----------- | --------------------------------------------- |
| **M1: Architecture Complete** | Week 2      | Tech stack finalized, project structure setup |
| **M2: Core Modules Done**     | Week 4      | Script engine, TTS, video rendering working   |
| **M3: UI Complete**           | Week 6      | Wizard interface, all screens implemented     |
| **M4: Alpha Release**         | Week 8      | Internal testing with 5-10 users              |
| **M5: Beta Release**          | Week 10     | Public beta, gather feedback                  |
| **M6: MVP Launch**            | Week 12     | Production-ready v1.0                         |

---

## 11. Appendix

### 11.1 Glossary

- **Kịch Bản (Script):** Story narrative text
- **Làm mới (Rewrite):** Paraphrasing existing content
- **Sáng tạo (Create):** Generating original content
- **TTS:** Text-to-Speech
- **Wizard:** Step-by-step UI pattern

### 11.2 References

- [TAILIEUYEUCAU.md](file:///C:/Users/kiend/STORY-COOKER/docs/TAILIEUYEUCAU.md) - Technical Requirements (Vietnamese)
- [STATUS.md](file:///C:/Users/kiend/STORY-COOKER/docs/STATUS.md) - Project Status Tracker
- [CHANGELOG.md](file:///C:/Users/kiend/STORY-COOKER/CHANGELOG.md) - Change History

### 11.3 Approval Sign-off

| Role          | Name  | Signature    | Date   |
| ------------- | ----- | ------------ | ------ |
| Product Owner | [TBD] | **\_\_\_\_** | **\_** |
| Tech Lead     | [TBD] | **\_\_\_\_** | **\_** |
| UX Designer   | [TBD] | **\_\_\_\_** | **\_** |

---

**Document End**
