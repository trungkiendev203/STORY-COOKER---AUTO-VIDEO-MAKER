"""
STORY COOKER - AI Dubbing Tool
UI tab cho chức năng lồng tiếng tự động
"""
import customtkinter as ctk
import threading
import os
from tkinter import filedialog
from pathlib import Path
from config import (
    COLORS, FONTS, FONT_SIZES, SPACING, RADIUS,
    OUTPUT_DIR,
)


# Step definitions for progress display
PIPELINE_STEPS = [
    ("extract_audio",        "🔧 Trích xuất Audio"),
    ("transcribe",           "🎤 Nhận diện Giọng nói"),
    ("translate",            "🌐 Dịch sang Tiếng Việt"),
    ("generate_tts",         "🔊 Tạo Giọng đọc"),
    ("sync_audio",           "🔄 Đồng bộ Audio"),
    ("generate_subtitles",   "📝 Tạo Phụ đề"),
    ("export",               "🎬 Xuất Video"),
]


class ToolDubbing(ctk.CTkFrame):
    """AI Dubbing Tool - Lồng tiếng video tự động."""

    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window
        self.pipeline = None
        self.current_job = None
        self._pipeline_thread = None
        self._build_ui()

    def _build_ui(self):
        """Build the dubbing interface."""
        # ── Title Bar ──
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", pady=(0, SPACING["md"]))

        ctk.CTkLabel(
            title_frame,
            text="🎙️ Lồng Tiếng AI",
            font=(FONTS["primary"], FONT_SIZES["heading_1"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text="Tự động dịch & lồng tiếng video sang tiếng Việt",
            font=(FONTS["primary"], FONT_SIZES["caption"]),
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(SPACING["md"], 0))

        # ── Main Layout: Left (Controls) + Right (Preview/Progress) ──
        main_layout = ctk.CTkFrame(self, fg_color="transparent")
        main_layout.pack(fill="both", expand=True)
        main_layout.columnconfigure(0, weight=2)
        main_layout.columnconfigure(1, weight=3)
        main_layout.rowconfigure(0, weight=1)

        # ═══════════════════════════════════════════
        # LEFT PANEL: Controls & Settings
        # ═══════════════════════════════════════════
        left_panel = ctk.CTkScrollableFrame(
            main_layout,
            fg_color=COLORS["surface"],
            corner_radius=RADIUS["lg"],
        )
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, SPACING["sm"]))
        pad = SPACING["md"]

        # ── Import Video ──
        ctk.CTkLabel(
            left_panel,
            text="📁 Video đầu vào",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=pad, pady=(pad, SPACING["xs"]))

        file_row = ctk.CTkFrame(left_panel, fg_color="transparent")
        file_row.pack(fill="x", padx=pad, pady=(0, SPACING["md"]))

        self.file_path_var = ctk.StringVar(value="")
        self.file_entry = ctk.CTkEntry(
            file_row,
            textvariable=self.file_path_var,
            placeholder_text="Chọn file video...",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            fg_color=COLORS["background"],
            text_color=COLORS["text_primary"],
            border_color=COLORS["border"],
            corner_radius=RADIUS["md"],
            state="disabled",
        )
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0, SPACING["sm"]))

        ctk.CTkButton(
            file_row,
            text="📂 Chọn",
            font=(FONTS["primary"], FONT_SIZES["body_small"], "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            corner_radius=RADIUS["md"],
            width=80,
            command=self._on_browse,
        ).pack(side="right")

        # ── Translation Settings ──
        ctk.CTkLabel(
            left_panel,
            text="🌐 Dịch thuật",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=pad, pady=(SPACING["sm"], SPACING["xs"]))

        trans_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        trans_frame.pack(fill="x", padx=pad, pady=(0, SPACING["sm"]))

        ctk.CTkLabel(
            trans_frame,
            text="Công cụ:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, SPACING["sm"]))

        self.trans_provider_var = ctk.StringVar(value="Google Translate (Nhanh)")
        ctk.CTkOptionMenu(
            trans_frame,
            values=["Google Translate (Nhanh)", "Gemini 3.1 Flash Lite", "DeepSeek (deepseek-chat)"],
            variable=self.trans_provider_var,
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            fg_color=COLORS["background"],
            button_color=COLORS["secondary"],
            button_hover_color="#7c3aed",
            dropdown_fg_color=COLORS["surface"],
            dropdown_hover_color=COLORS["surface_light"],
            corner_radius=RADIUS["md"],
            width=200,
        ).pack(side="left")

        # ── TTS Settings ──
        ctk.CTkLabel(
            left_panel,
            text="🔊 Cài đặt Giọng đọc",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=pad, pady=(SPACING["sm"], SPACING["xs"]))

        # Provider
        prov_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        prov_frame.pack(fill="x", padx=pad, pady=(0, SPACING["sm"]))

        ctk.CTkLabel(
            prov_frame,
            text="Provider:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, SPACING["sm"]))

        self.provider_var = ctk.StringVar(value="EdgeTTS")
        ctk.CTkOptionMenu(
            prov_frame,
            values=["EdgeTTS", "VieNeu-TTS"],
            variable=self.provider_var,
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            fg_color=COLORS["background"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface"],
            dropdown_hover_color=COLORS["surface_light"],
            corner_radius=RADIUS["md"],
            width=160,
        ).pack(side="left")

        # Voice
        voice_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        voice_frame.pack(fill="x", padx=pad, pady=(0, SPACING["sm"]))

        ctk.CTkLabel(
            voice_frame,
            text="Giọng:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, SPACING["sm"]))

        self.voice_var = ctk.StringVar(value="Hoài My (Nữ Nam)")
        ctk.CTkOptionMenu(
            voice_frame,
            values=["Hoài My (Nữ Nam)", "Nam Minh (Nam Bắc)"],
            variable=self.voice_var,
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            fg_color=COLORS["background"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface"],
            dropdown_hover_color=COLORS["surface_light"],
            corner_radius=RADIUS["md"],
            width=200,
        ).pack(side="left")

        # ── Subtitle Settings ──
        ctk.CTkLabel(
            left_panel,
            text="📝 Phụ đề",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=pad, pady=(SPACING["sm"], SPACING["xs"]))

        sub_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        sub_frame.pack(fill="x", padx=pad, pady=(0, SPACING["sm"]))

        ctk.CTkLabel(
            sub_frame,
            text="Chế độ:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, SPACING["sm"]))

        self.sub_mode_var = ctk.StringVar(value="Cả hai")
        ctk.CTkOptionMenu(
            sub_frame,
            values=["File SRT riêng", "Burn-in vào video", "Cả hai"],
            variable=self.sub_mode_var,
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            fg_color=COLORS["background"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface"],
            dropdown_hover_color=COLORS["surface_light"],
            corner_radius=RADIUS["md"],
            width=180,
        ).pack(side="left")

        # ── Audio Mix Settings ──
        ctk.CTkLabel(
            left_panel,
            text="🎵 Nhạc nền gốc",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=pad, pady=(SPACING["sm"], SPACING["xs"]))

        bg_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        bg_frame.pack(fill="x", padx=pad, pady=(0, SPACING["sm"]))

        self.keep_bg_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            bg_frame,
            text="Giữ nhạc nền gốc (giảm volume)",
            variable=self.keep_bg_var,
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_primary"],
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
        ).pack(side="left")

        vol_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        vol_frame.pack(fill="x", padx=pad, pady=(0, SPACING["md"]))

        ctk.CTkLabel(
            vol_frame,
            text="Volume nền:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(0, SPACING["sm"]))

        self.bg_vol_var = ctk.DoubleVar(value=0.10)
        self.vol_slider = ctk.CTkSlider(
            vol_frame,
            from_=0.0, to=0.5,
            variable=self.bg_vol_var,
            width=140,
            fg_color=COLORS["background"],
            progress_color=COLORS["primary"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
        )
        self.vol_slider.pack(side="left", padx=(0, SPACING["sm"]))

        self.vol_label = ctk.CTkLabel(
            vol_frame,
            text="10%",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"],
            width=40,
        )
        self.vol_label.pack(side="left")
        self.bg_vol_var.trace_add("write", self._on_vol_change)

        # ── Action Buttons ──
        btn_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        btn_frame.pack(fill="x", padx=pad, pady=(SPACING["sm"], pad))

        self.start_btn = ctk.CTkButton(
            btn_frame,
            text="🚀 Bắt đầu Lồng tiếng",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            fg_color="#e11d48",
            hover_color="#be123c",
            corner_radius=RADIUS["md"],
            height=48,
            command=self._on_start,
        )
        self.start_btn.pack(fill="x", pady=(0, SPACING["sm"]))

        self.cancel_btn = ctk.CTkButton(
            btn_frame,
            text="⏹️ Hủy",
            font=(FONTS["primary"], FONT_SIZES["button"]),
            fg_color=COLORS["surface_light"],
            hover_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            corner_radius=RADIUS["md"],
            height=36,
            command=self._on_cancel,
            state="disabled",
        )
        self.cancel_btn.pack(fill="x")

        # ═══════════════════════════════════════════
        # RIGHT PANEL: Progress + Transcript Preview
        # ═══════════════════════════════════════════
        right_panel = ctk.CTkFrame(
            main_layout,
            fg_color=COLORS["surface"],
            corner_radius=RADIUS["lg"],
        )
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(SPACING["sm"], 0))

        # ── Progress Section ──
        ctk.CTkLabel(
            right_panel,
            text="📊 Tiến trình",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=pad, pady=(pad, SPACING["sm"]))

        # Step indicators
        self.step_frames = {}
        self.step_labels = {}
        self.step_status_labels = {}

        steps_container = ctk.CTkFrame(right_panel, fg_color="transparent")
        steps_container.pack(fill="x", padx=pad, pady=(0, SPACING["md"]))

        for step_key, step_label in PIPELINE_STEPS:
            row = ctk.CTkFrame(steps_container, fg_color="transparent")
            row.pack(fill="x", pady=2)

            indicator = ctk.CTkLabel(
                row,
                text="⬜",
                font=(FONTS["primary"], 14),
                width=24,
            )
            indicator.pack(side="left", padx=(0, SPACING["xs"]))

            name_lbl = ctk.CTkLabel(
                row,
                text=step_label,
                font=(FONTS["primary"], FONT_SIZES["body_small"]),
                text_color=COLORS["text_secondary"],
            )
            name_lbl.pack(side="left")

            status_lbl = ctk.CTkLabel(
                row,
                text="",
                font=(FONTS["primary"], FONT_SIZES["caption"]),
                text_color=COLORS["text_disabled"],
            )
            status_lbl.pack(side="right")

            self.step_frames[step_key] = indicator
            self.step_labels[step_key] = name_lbl
            self.step_status_labels[step_key] = status_lbl

        # Overall progress bar
        self.progress_bar = ctk.CTkProgressBar(
            right_panel,
            fg_color=COLORS["background"],
            progress_color=COLORS["primary"],
            height=8,
            corner_radius=4,
        )
        self.progress_bar.pack(fill="x", padx=pad, pady=(0, SPACING["sm"]))
        self.progress_bar.set(0)

        self.progress_label = ctk.CTkLabel(
            right_panel,
            text="Sẵn sàng",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"],
        )
        self.progress_label.pack(anchor="w", padx=pad, pady=(0, SPACING["md"]))

        # ── Transcript Preview ──
        ctk.CTkLabel(
            right_panel,
            text="📋 Transcript Preview",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=pad, pady=(0, SPACING["xs"]))

        self.transcript_box = ctk.CTkTextbox(
            right_panel,
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            fg_color=COLORS["background"],
            text_color=COLORS["text_primary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=RADIUS["md"],
            wrap="word",
        )
        self.transcript_box.pack(fill="both", expand=True, padx=pad, pady=(0, pad))
        self.transcript_box.insert("1.0", "Transcript sẽ hiển thị ở đây sau khi nhận diện giọng nói...")
        self.transcript_box.configure(state="disabled")

    # ────────────────────────────────────────────
    # Event Handlers
    # ────────────────────────────────────────────

    def _on_vol_change(self, *_args):
        val = self.bg_vol_var.get()
        self.vol_label.configure(text=f"{int(val * 100)}%")

    def _on_browse(self):
        path = filedialog.askopenfilename(
            title="Chọn video đầu vào",
            filetypes=[
                ("Video Files", "*.mp4 *.mkv *.avi *.mov *.webm *.flv"),
                ("All Files", "*.*"),
            ],
        )
        if path:
            self.file_path_var.set(path)
            self.file_entry.configure(state="normal")
            self.file_entry.delete(0, "end")
            self.file_entry.insert(0, path)
            self.file_entry.configure(state="disabled")

    def _on_start(self):
        video_path = self.file_path_var.get().strip()
        if not video_path or not os.path.exists(video_path):
            self.progress_label.configure(
                text="❌ Vui lòng chọn file video hợp lệ!",
                text_color=COLORS["error"],
            )
            return

        # Map subtitle mode
        sub_mode_map = {
            "File SRT riêng": "srt",
            "Burn-in vào video": "burn_in",
            "Cả hai": "both",
        }

        trans_provider_map = {
            "Google Translate (Nhanh)": "google",
            "Gemini 3.1 Flash Lite": "gemini",
            "DeepSeek (deepseek-chat)": "deepseek",
        }

        # Lock UI
        self.start_btn.configure(state="disabled", text="⏳ Đang xử lý...")
        self.cancel_btn.configure(state="normal")
        self._reset_progress()

        # Settings
        settings = {
            "translation_provider": trans_provider_map.get(self.trans_provider_var.get(), "google"),
            "tts_provider": self.provider_var.get(),
            "tts_voice": self.voice_var.get(),
            "subtitle_mode": sub_mode_map.get(self.sub_mode_var.get(), "srt"),
            "keep_bg_audio": self.keep_bg_var.get(),
            "bg_volume": self.bg_vol_var.get(),
        }

        def run():
            try:
                from core.dubbing_pipeline import DubbingPipeline

                self.pipeline = DubbingPipeline()
                self.pipeline.set_progress_callback(self._on_pipeline_progress)

                job = self.pipeline.create_job(video_path, **settings)
                self.current_job = job
                self.pipeline.run_full_pipeline(job)

                # Success
                self.after(0, lambda: self._on_pipeline_done(job))

            except InterruptedError:
                self.after(0, lambda: self._on_pipeline_cancelled())
            except Exception as e:
                error_msg = str(e)
                self.after(0, lambda: self._on_pipeline_error(error_msg))

        self._pipeline_thread = threading.Thread(target=run, daemon=True)
        self._pipeline_thread.start()

    def _on_cancel(self):
        if self.pipeline:
            self.pipeline.cancel()
        self.cancel_btn.configure(state="disabled")
        self.progress_label.configure(
            text="⏳ Đang hủy...",
            text_color=COLORS["warning"],
        )

    # ────────────────────────────────────────────
    # Pipeline Callbacks
    # ────────────────────────────────────────────

    def _on_pipeline_progress(self, step: str, message: str):
        """Called from pipeline thread - schedule UI update on main thread."""
        self.after(0, lambda: self._update_progress_ui(step, message))

    def _update_progress_ui(self, step: str, message: str):
        """Update progress indicators on main thread."""
        self.progress_label.configure(
            text=message,
            text_color=COLORS["text_primary"],
        )

        # Update step indicators
        step_keys = [s[0] for s in PIPELINE_STEPS]
        found = False
        for i, key in enumerate(step_keys):
            if key == step:
                found = True
                self.step_frames[key].configure(text="🔵")
                self.step_labels[key].configure(text_color=COLORS["primary"])
                self.step_status_labels[key].configure(
                    text="đang xử lý...",
                    text_color=COLORS["primary"],
                )
                self.progress_bar.set((i + 0.5) / len(step_keys))
            elif not found:
                self.step_frames[key].configure(text="✅")
                self.step_labels[key].configure(text_color=COLORS["success"])
                self.step_status_labels[key].configure(
                    text="hoàn tất",
                    text_color=COLORS["success"],
                )

        # Update transcript preview after translation step
        if step == "generate_tts" and self.current_job:
            self._show_transcript_preview()

    def _show_transcript_preview(self):
        """Show transcript with translation in preview box."""
        if not self.current_job or not self.current_job.translated_segments:
            return

        self.transcript_box.configure(state="normal")
        self.transcript_box.delete("1.0", "end")

        for seg in self.current_job.translated_segments:
            start = seg.get("start", 0)
            end = seg.get("end", 0)
            original = seg.get("original", "")
            optimized = seg.get("optimized", seg.get("translated", ""))

            self.transcript_box.insert(
                "end",
                f"[{start:.1f}s - {end:.1f}s]\n"
                f"  Gốc: {original}\n"
                f"  VN:  {optimized}\n\n"
            )

        self.transcript_box.configure(state="disabled")

    def _on_pipeline_done(self, job):
        """Pipeline completed successfully."""
        # Mark all steps done
        for key in self.step_frames:
            self.step_frames[key].configure(text="✅")
            self.step_labels[key].configure(text_color=COLORS["success"])
            self.step_status_labels[key].configure(
                text="hoàn tất", text_color=COLORS["success"]
            )
        self.progress_bar.set(1.0)

        output_info = ""
        if job.final_video:
            output_info = f"\n📁 Output: {job.final_video}"
        if job.srt_path:
            output_info += f"\n📝 SRT: {job.srt_path}"

        self.progress_label.configure(
            text=f"✅ Lồng tiếng hoàn tất!{output_info}",
            text_color=COLORS["success"],
        )

        self._show_transcript_preview()
        self._unlock_ui()

    def _on_pipeline_cancelled(self):
        self.progress_label.configure(
            text="⚠️ Pipeline đã bị hủy.",
            text_color=COLORS["warning"],
        )
        self._unlock_ui()

    def _on_pipeline_error(self, error: str):
        self.progress_label.configure(
            text=f"❌ Lỗi: {error[:200]}",
            text_color=COLORS["error"],
        )
        self._unlock_ui()

    def _unlock_ui(self):
        self.start_btn.configure(state="normal", text="🚀 Bắt đầu Lồng tiếng")
        self.cancel_btn.configure(state="disabled")

    def _reset_progress(self):
        """Reset all step indicators to default state."""
        for key in self.step_frames:
            self.step_frames[key].configure(text="⬜")
            self.step_labels[key].configure(text_color=COLORS["text_secondary"])
            self.step_status_labels[key].configure(text="", text_color=COLORS["text_disabled"])
        self.progress_bar.set(0)
        self.progress_label.configure(
            text="Đang khởi tạo...",
            text_color=COLORS["text_secondary"],
        )
        self.transcript_box.configure(state="normal")
        self.transcript_box.delete("1.0", "end")
        self.transcript_box.insert("1.0", "Đang xử lý...")
        self.transcript_box.configure(state="disabled")

    def update_data(self):
        """Called when tab is shown - refresh any needed data."""
        pass
