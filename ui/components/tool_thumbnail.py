"""
STORY COOKER - Thumbnail Generator Tool
UI tab for generating AI-powered thumbnails with text overlay.
"""
import customtkinter as ctk
import threading
import os
import time
from pathlib import Path
from PIL import Image
from config import (
    COLORS, FONTS, FONT_SIZES, SPACING, RADIUS,
    THUMBNAILS_DIR, THUMBNAIL_ASPECT_RATIOS,
)


class ToolThumbnail(ctk.CTkFrame):
    """Thumbnail generator UI with prompt editor, preview, and export."""

    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window
        self.preview_image = None  # Keep reference to prevent GC
        self.last_generated_path = None
        self._build_ui()

    def _build_ui(self):
        """Build the thumbnail generator interface."""
        # Title
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", pady=(0, SPACING["md"]))

        ctk.CTkLabel(
            title_frame,
            text="🖼️ Tạo Thumbnail AI",
            font=(FONTS["primary"], FONT_SIZES["heading_1"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text="Tạo ảnh bìa chuyên nghiệp, không cần internet",
            font=(FONTS["primary"], FONT_SIZES["caption"]),
            text_color=COLORS["text_secondary"],
        ).pack(side="left", padx=(SPACING["md"], 0))

        # Main layout: left (controls) + right (preview)
        main_layout = ctk.CTkFrame(self, fg_color="transparent")
        main_layout.pack(fill="both", expand=True)
        main_layout.columnconfigure(0, weight=1)
        main_layout.columnconfigure(1, weight=1)
        main_layout.rowconfigure(0, weight=1)

        # === LEFT PANEL: Controls ===
        left_panel = ctk.CTkScrollableFrame(
            main_layout,
            fg_color=COLORS["surface"],
            corner_radius=RADIUS["lg"],
        )
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, SPACING["sm"]))

        pad = SPACING["md"]

        # --- Prompt Section ---
        ctk.CTkLabel(
            left_panel,
            text="📝 Mô tả Thumbnail",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=pad, pady=(pad, SPACING["xs"]))

        ctk.CTkLabel(
            left_panel,
            text="Mô tả hình ảnh bạn muốn tạo (bằng tiếng Anh cho kết quả tốt nhất)",
            font=(FONTS["primary"], FONT_SIZES["caption"]),
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", padx=pad, pady=(0, SPACING["sm"]))

        self.prompt_input = ctk.CTkTextbox(
            left_panel,
            height=120,
            font=(FONTS["primary"], FONT_SIZES["body"]),
            fg_color=COLORS["background"],
            text_color=COLORS["text_primary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=RADIUS["md"],
        )
        self.prompt_input.pack(fill="x", padx=pad, pady=(0, SPACING["md"]))
        self.prompt_input.insert(
            "1.0",
            "A dramatic cinematic scene with vibrant colors, professional lighting, movie poster style"
        )

        # --- Title/Subtitle Section ---
        ctk.CTkLabel(
            left_panel,
            text="✏️ Tiêu đề Overlay",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=pad, pady=(SPACING["sm"], SPACING["xs"]))

        ctk.CTkLabel(
            left_panel,
            text="Tiêu đề chính (hiển thị lớn trên ảnh)",
            font=(FONTS["primary"], FONT_SIZES["caption"]),
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", padx=pad, pady=(0, 4))

        self.title_input = ctk.CTkEntry(
            left_panel,
            placeholder_text="Nhập tiêu đề chính...",
            font=(FONTS["primary"], FONT_SIZES["body"]),
            fg_color=COLORS["background"],
            text_color=COLORS["text_primary"],
            border_color=COLORS["border"],
            corner_radius=RADIUS["md"],
        )
        self.title_input.pack(fill="x", padx=pad, pady=(0, SPACING["sm"]))

        ctk.CTkLabel(
            left_panel,
            text="Phụ đề (hiển thị nhỏ bên dưới)",
            font=(FONTS["primary"], FONT_SIZES["caption"]),
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", padx=pad, pady=(0, 4))

        self.subtitle_input = ctk.CTkEntry(
            left_panel,
            placeholder_text="Nhập phụ đề (tuỳ chọn)...",
            font=(FONTS["primary"], FONT_SIZES["body"]),
            fg_color=COLORS["background"],
            text_color=COLORS["text_primary"],
            border_color=COLORS["border"],
            corner_radius=RADIUS["md"],
        )
        self.subtitle_input.pack(fill="x", padx=pad, pady=(0, SPACING["md"]))

        # --- Settings Row ---
        settings_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        settings_frame.pack(fill="x", padx=pad, pady=(0, SPACING["md"]))

        # Aspect Ratio
        ar_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        ar_frame.pack(side="left", fill="x", expand=True, padx=(0, SPACING["sm"]))

        ctk.CTkLabel(
            ar_frame,
            text="📐 Tỷ lệ khung hình",
            font=(FONTS["primary"], FONT_SIZES["body_small"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", pady=(0, 4))

        ratio_labels = [f"{k} — {v}" for k, v in THUMBNAIL_ASPECT_RATIOS.items()]
        self.aspect_var = ctk.StringVar(value=ratio_labels[0])
        self.aspect_menu = ctk.CTkOptionMenu(
            ar_frame,
            values=ratio_labels,
            variable=self.aspect_var,
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            fg_color=COLORS["background"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface"],
            dropdown_hover_color=COLORS["surface_light"],
            corner_radius=RADIUS["md"],
        )
        self.aspect_menu.pack(fill="x")

        # Color Preset
        preset_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        preset_frame.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            preset_frame,
            text="🎨 Phong cách màu",
            font=(FONTS["primary"], FONT_SIZES["body_small"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", pady=(0, 4))

        PRESETS = [
            "🌌 cinematic — Cinematic",
            "🎭 drama — Kịch tính",
            "💕 romance — Lãng mạn",
            "⚡ action — Hành động",
            "😂 comedy — Hài hước",
            "👻 horror — Kinh dị",
            "🧙 fantasy — Kỳ ảo",
            "📰 documentary — Tài liệu",
        ]
        self.preset_var = ctk.StringVar(value=PRESETS[0])
        self.preset_menu = ctk.CTkOptionMenu(
            preset_frame,
            values=PRESETS,
            variable=self.preset_var,
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            fg_color=COLORS["background"],
            button_color=COLORS["secondary"],
            button_hover_color="#7c3aed",
            dropdown_fg_color=COLORS["surface"],
            dropdown_hover_color=COLORS["surface_light"],
            corner_radius=RADIUS["md"],
        )
        self.preset_menu.pack(fill="x")

        # --- Action Buttons ---
        btn_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        btn_frame.pack(fill="x", padx=pad, pady=(SPACING["sm"], pad))

        self.generate_btn = ctk.CTkButton(
            btn_frame,
            text="🎨 Tạo Thumbnail",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            corner_radius=RADIUS["md"],
            height=44,
            command=self._on_generate,
        )
        self.generate_btn.pack(fill="x", pady=(0, SPACING["sm"]))

        self.save_btn = ctk.CTkButton(
            btn_frame,
            text="💾 Lưu Thumbnail",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            fg_color=COLORS["success"],
            hover_color="#059669",
            corner_radius=RADIUS["md"],
            height=40,
            command=self._on_save,
            state="disabled",
        )
        self.save_btn.pack(fill="x")

        # Status Label
        self.status_label = ctk.CTkLabel(
            left_panel,
            text="",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"],
        )
        self.status_label.pack(anchor="w", padx=pad, pady=(0, pad))

        # === RIGHT PANEL: Preview ===
        right_panel = ctk.CTkFrame(
            main_layout,
            fg_color=COLORS["surface"],
            corner_radius=RADIUS["lg"],
        )
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(SPACING["sm"], 0))

        ctk.CTkLabel(
            right_panel,
            text="👁️ Xem trước",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w", padx=SPACING["md"], pady=(SPACING["md"], SPACING["sm"]))

        # Preview canvas area
        self.preview_container = ctk.CTkFrame(
            right_panel,
            fg_color=COLORS["background"],
            corner_radius=RADIUS["md"],
        )
        self.preview_container.pack(
            fill="both", expand=True,
            padx=SPACING["md"], pady=(0, SPACING["md"]),
        )

        # Placeholder text
        self.preview_placeholder = ctk.CTkLabel(
            self.preview_container,
            text="🖼️\n\nThumbnail sẽ hiển thị ở đây\nsau khi tạo xong",
            font=(FONTS["primary"], FONT_SIZES["body"]),
            text_color=COLORS["text_disabled"],
            justify="center",
        )
        self.preview_placeholder.pack(expand=True)

        # Preview image label (hidden initially)
        self.preview_label = ctk.CTkLabel(
            self.preview_container, text="",
        )

    def _get_aspect_ratio(self) -> str:
        """Extract ratio key from dropdown selection (e.g. '16:9 — YouTube' → '16:9')."""
        return self.aspect_var.get().split(" — ")[0].strip()

    def _get_preset(self) -> str:
        """Extract preset key from dropdown selection (e.g. '🌌 cinematic — ...' → 'cinematic')."""
        raw = self.preset_var.get()  # e.g. '🌌 cinematic — Cinematic'
        # Remove emoji prefix then get first word after space
        parts = raw.split(" ")
        for p in parts:
            if p and p.isascii() and p.replace("_", "").isalpha():
                return p
        return "cinematic"

    def _on_generate(self):
        """Start thumbnail generation in background thread."""
        prompt = self.prompt_input.get("1.0", "end-1c").strip()
        if not prompt:
            self.status_label.configure(
                text="❌ Vui lòng nhập mô tả thumbnail!",
                text_color=COLORS["error"],
            )
            return

        title = self.title_input.get().strip()
        subtitle = self.subtitle_input.get().strip()
        aspect_ratio = self._get_aspect_ratio()
        color_preset = self._get_preset()

        # Disable button during generation
        self.generate_btn.configure(state="disabled", text="⏳ Đang tạo...")
        self.save_btn.configure(state="disabled")
        self.status_label.configure(
            text="🎨 Đang render thumbnail...",
            text_color=COLORS["warning"],
        )

        def task():
            try:
                from core.thumbnail_generator import ThumbnailGenerator
                generator = ThumbnailGenerator()

                # Generate unique filename
                timestamp = int(time.time())
                filename = f"thumb_{timestamp}.png"
                save_path = str(THUMBNAILS_DIR / filename)

                result_path = generator.generate_thumbnail(
                    prompt=prompt,
                    save_path=save_path,
                    title=title,
                    subtitle=subtitle,
                    aspect_ratio=aspect_ratio,
                    color_preset=color_preset,
                )

                # Update UI on main thread
                self.after(0, lambda: self._on_generate_success(result_path))

            except Exception as e:
                error_msg = str(e)
                self.after(0, lambda: self._on_generate_error(error_msg))

        threading.Thread(target=task, daemon=True).start()

    def _on_generate_success(self, path: str):
        """Handle successful thumbnail generation."""
        self.last_generated_path = path
        self.generate_btn.configure(state="normal", text="🎨 Tạo Thumbnail")
        self.save_btn.configure(state="normal")
        self.status_label.configure(
            text=f"✅ Thumbnail đã tạo thành công!",
            text_color=COLORS["success"],
        )
        self._show_preview(path)

    def _on_generate_error(self, error: str):
        """Handle generation error."""
        self.generate_btn.configure(state="normal", text="🎨 Tạo Thumbnail")
        msg = f"❌ Lỗi: {error[:150]}"
        self.status_label.configure(text=msg, text_color=COLORS["error"])

    def _show_preview(self, path: str):
        """Display generated thumbnail in the preview area."""
        try:
            img = Image.open(path)

            # Calculate display size to fit preview area
            self.preview_container.update_idletasks()
            max_w = max(self.preview_container.winfo_width() - 32, 300)
            max_h = max(self.preview_container.winfo_height() - 32, 200)

            # Maintain aspect ratio
            ratio = min(max_w / img.width, max_h / img.height)
            display_w = int(img.width * ratio)
            display_h = int(img.height * ratio)
            img_resized = img.resize((display_w, display_h), Image.Resampling.LANCZOS)

            # Use CTkImage for proper HighDPI/scaling support
            self.preview_image = ctk.CTkImage(
                light_image=img_resized,
                dark_image=img_resized,
                size=(display_w, display_h),
            )

            # Hide placeholder, show image
            self.preview_placeholder.pack_forget()
            self.preview_label.configure(image=self.preview_image)
            self.preview_label.pack(expand=True, padx=SPACING["md"], pady=SPACING["md"])

        except Exception as e:
            print(f"⚠️ Preview error: {e}")
            self.status_label.configure(
                text=f"⚠️ Không thể hiển thị preview: {e}",
                text_color=COLORS["warning"],
            )

    def _on_save(self):
        """Open file dialog to save thumbnail to custom location."""
        if not self.last_generated_path or not os.path.exists(self.last_generated_path):
            self.status_label.configure(
                text="❌ Không có thumbnail để lưu!",
                text_color=COLORS["error"],
            )
            return

        try:
            from tkinter import filedialog
            save_path = filedialog.asksaveasfilename(
                defaultextension=".png",
                filetypes=[
                    ("PNG Image", "*.png"),
                    ("JPEG Image", "*.jpg"),
                    ("All Files", "*.*"),
                ],
                initialfile=os.path.basename(self.last_generated_path),
                title="Lưu Thumbnail",
            )
            if save_path:
                import shutil
                shutil.copy2(self.last_generated_path, save_path)
                self.status_label.configure(
                    text=f"✅ Đã lưu: {os.path.basename(save_path)}",
                    text_color=COLORS["success"],
                )
        except Exception as e:
            self.status_label.configure(
                text=f"❌ Lỗi khi lưu: {e}",
                text_color=COLORS["error"],
            )
