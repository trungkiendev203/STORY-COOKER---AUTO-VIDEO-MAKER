"""
STORY COOKER - Step 2: Voice Processing
Giao diện tạo giọng đọc từ kịch bản sử dụng VieNeu-TTS
"""
import customtkinter as ctk
import threading
from pathlib import Path
from tkinter import filedialog
import os
import subprocess
import time

from config import COLORS, FONTS, FONT_SIZES, SPACING, RADIUS, OUTPUT_DIR
from core.voice_engine import VoiceEngine
from core.tts_service import TTSService

class Step2Voice(ctk.CTkFrame):
    """
    Step 2: Xử lý giọng nói
    - Chọn giọng đọc (check connection)
    - Nghe thử
    - Tạo audio toàn bộ
    """
    
    def __init__(self, parent, main_window):
        """
        Args:
            parent: Parent widget
            main_window: MainWindow instance để access data storage
        """
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window
        self.tts_service = TTSService() # Unified Dispatcher handles both VieNeu and EdgeTTS
        
        # Grid layout: 2 columns
        self.grid_columnconfigure(0, weight=3)  # Left: Script preview
        self.grid_columnconfigure(1, weight=2)  # Right: Settings
        self.grid_rowconfigure(0, weight=1)
        
        self._create_left_panel()
        self._create_right_panel()
        
        # Auto-check connection on load
        self.after(1000, self._check_connection)

    def _create_left_panel(self):
        """Panel trái: Xem trước kịch bản"""
        left_frame = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=RADIUS["lg"])
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, SPACING["md"]))
        
        # Header
        header = ctk.CTkFrame(left_frame, fg_color="transparent")
        header.pack(fill="x", padx=SPACING["lg"], pady=(SPACING["lg"], SPACING["md"]))
        
        ctk.CTkLabel(
            header,
            text="📜 Kịch Bản Đã Tạo",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["primary"]
        ).pack(side="left")
        
        # Word count label with pill background
        count_frame = ctk.CTkFrame(header, fg_color=COLORS["surface_light"], corner_radius=RADIUS["full"])
        count_frame.pack(side="right")
        
        self.word_count_lbl = ctk.CTkLabel(
            count_frame,
            text="0 từ",
            font=(FONTS["primary"], FONT_SIZES["body_small"], "bold"),
            text_color=COLORS["text_primary"]
        )
        self.word_count_lbl.pack(padx=12, pady=2)
        
        # Script Textbox (Read-onlyish)
        self.script_preview = ctk.CTkTextbox(
            left_frame,
            fg_color=COLORS["background"],
            text_color=COLORS["text_primary"],
            border_color=COLORS["border"],
            border_width=2,
            font=(FONTS["primary"], FONT_SIZES["body"]),
            wrap="word",
            corner_radius=RADIUS["md"]
        )
        self.script_preview.pack(fill="both", expand=True, padx=SPACING["lg"], pady=(0, SPACING["lg"]))
        
        # Bind event to update word count and button state
        self.script_preview.bind("<KeyRelease>", self._on_text_change)
        
    def _create_right_panel(self):
        """Panel phải: Cấu hình giọng nói"""
        right_frame = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=RADIUS["lg"])
        right_frame.grid(row=0, column=1, sticky="nsew")
        
        # Container
        container = ctk.CTkFrame(right_frame, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["lg"])
        
        ctk.CTkLabel(
            container,
            text="🎙️ Cấu Hình Giọng Đọc",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, SPACING["lg"]))
        
        # 1. Connection Status
        self.status_frame = ctk.CTkFrame(container, fg_color=COLORS["background"], corner_radius=RADIUS["md"])
        self.status_frame.pack(fill="x", pady=(0, SPACING["lg"]))
        
        self.status_indicator = ctk.CTkLabel(
            self.status_frame,
            text="⚫ Đang kiểm tra kết nối...",
            font=(FONTS["primary"], FONT_SIZES["body"]),
            text_color=COLORS["text_secondary"]
        )
        self.status_indicator.pack(pady=SPACING["md"])
        
        # Reconnect button
        self.reconnect_btn = ctk.CTkButton(
            self.status_frame,
            text="Kết nối lại",
            width=100,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            command=self._check_connection
        )
        # Hidden by default
        
        # 2. Voice Selection Mode
        ctk.CTkLabel(
            container,
            text="Nguồn giọng đọc (Provider):",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            text_color=COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, SPACING["xs"]))

        self.provider_select = ctk.CTkOptionMenu(
            container,
            values=["VieNeu-TTS (AI Máy tính)", "Microsoft Edge (Đám mây)"],
            command=self._on_provider_change,
            font=(FONTS["primary"], FONT_SIZES["body"]),
            fg_color=COLORS["secondary"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"]
        )
        self.provider_select.set("Microsoft Edge (Đám mây)") # Default to EdgeTTS for quality
        self.provider_select.pack(fill="x", pady=(0, SPACING["md"]))

        ctk.CTkLabel(
            container,
            text="Chế độ:",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            text_color=COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, SPACING["xs"]))
        
        self.mode_select = ctk.CTkSegmentedButton(
            container,
            values=["Giọng có sẵn", "Clone giọng mới"],
            command=self._on_mode_change,
            font=(FONTS["primary"], 12, "bold"),
            selected_color=COLORS["primary"],
            selected_hover_color=COLORS["primary_hover"],
            fg_color=COLORS["surface_light"],
            unselected_color=COLORS["surface_light"],
            unselected_hover_color=COLORS["surface"]
        )
        self.mode_select.set("Giọng có sẵn")
        self.mode_select.pack(fill="x", pady=(0, SPACING["lg"]))
        
        # --- PRESET MODE UI ---
        self.preset_frame = ctk.CTkFrame(container, fg_color="transparent")
        self.preset_frame.pack(fill="x")
        
        ctk.CTkLabel(
            self.preset_frame,
            text="Chọn giọng đọc:",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            text_color=COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, SPACING["xs"]))
        
        self.voice_select = ctk.CTkOptionMenu(
            self.preset_frame,
            values=["Hoài My (Nữ Nam)", "Nam Minh (Nam Bắc)"], # Default EdgeTTS
            fg_color=COLORS["surface"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            text_color=COLORS["text_primary"],
            dropdown_fg_color=COLORS["surface_light"],
            dropdown_text_color=COLORS["text_primary"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["md"],
            height=40
        )
        self.voice_select.pack(fill="x", pady=(0, SPACING["lg"]))
        
        # --- CLONE MODE UI ---
        self.clone_frame = ctk.CTkFrame(container, fg_color="transparent")
        # Hidden by default
        
        ctk.CTkLabel(
            self.clone_frame,
            text="File giọng mẫu (3-10s):",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            text_color=COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, SPACING["xs"]))
        
        self.upload_btn = ctk.CTkButton(
            self.clone_frame,
            text="📂 Chọn File Audio (.wav, .mp3)",
            fg_color=COLORS["secondary"],
            hover_color=COLORS["primary_hover"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            command=self._select_file
        )
        self.upload_btn.pack(fill="x", pady=(0, SPACING["xs"]))
        
        self.file_label = ctk.CTkLabel(
            self.clone_frame,
            text="Chưa chọn file",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        )
        self.file_label.pack(anchor="w", pady=(0, SPACING["md"]))
        self.ref_audio_path = None
        
        ctk.CTkLabel(
            self.clone_frame,
            text="Nội dung file mẫu (Bắt buộc):",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            text_color=COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, SPACING["xs"]))
        
        self.ref_text_input = ctk.CTkTextbox(
            self.clone_frame,
            height=60,
            fg_color=COLORS["background"],
            text_color=COLORS["text_primary"],
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            corner_radius=RADIUS["sm"],
            border_width=1,
            border_color=COLORS["border"]
        )
        self.ref_text_input.pack(fill="x", pady=(0, SPACING["lg"]))
        self.ref_text_input.bind("<KeyRelease>", self._on_ref_text_change)

        # 3. Generate Actions
        ctk.CTkLabel(
            container,
            text="Tác vụ:",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            text_color=COLORS["text_primary"]
        ).pack(anchor="w", pady=(0, SPACING["xs"]))
        
        # Generate button with vivid Emerald
        self.generate_btn = ctk.CTkButton(
            container,
            text="▶️ Tạo File Âm Thanh",
            fg_color=COLORS["success"],
            hover_color=COLORS["primary_hover"],
            font=(FONTS["primary"], 16, "bold"),
            height=54,
            corner_radius=RADIUS["lg"],
            command=self._generate_audio,
            state="disabled"
        )
        self.generate_btn.pack(fill="x", pady=(0, SPACING["md"]))
        
        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(container, mode="indeterminate")
        self.progress_bar.set(0)
        self.progress_bar.pack_forget()
        
        # Output info
        self.output_label = ctk.CTkLabel(
            container,
            text="",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"],
            wraplength=250
        )
        self.output_label.pack(pady=SPACING["md"])
        
        # Play button (Hidden initially)
        self.play_btn = ctk.CTkButton(
            container,
            text="🔊 Nghe Ngay",
            fg_color=COLORS["secondary"],
            hover_color=COLORS["primary_hover"], 
            font=(FONTS["primary"], FONT_SIZES["body"]),
            command=self._play_audio
        )
        self.audio_file_path = None

    def update_data(self):
        """Update UI when tab is shown"""
        script = self.main_window.data.get("script", "")
        if script:
            self.script_preview.delete("1.0", "end")
            self.script_preview.insert("1.0", script)
        else:
             self.script_preview.delete("1.0", "end")
             self.script_preview.insert("1.0", "⚠️ Chưa có kịch bản! Vui lòng quay lại Bước 1 để tạo, hoặc dán kịch bản vào đây.")
        
        # Trigger update
        self._on_text_change()

    def _on_text_change(self, event=None):
        """Xử lý khi nội dung text thay đổi"""
        text = self.script_preview.get("1.0", "end").strip()
        count = len(text.split())
        self.word_count_lbl.configure(text=f"{count} từ")
        self._validate_generate_state()

    def _on_ref_text_change(self, event=None):
        """Xử lý khi nội dung ref text thay đổi"""
        self._validate_generate_state()

    def _validate_generate_state(self):
        """Check conditions to enable generate button"""
        text = self.script_preview.get("1.0", "end").strip()
        count = len(text.split())
        is_connected = self.status_indicator.cget("text").startswith("🟢")
        
        has_text = count > 0 and "⚠️ Chưa có kịch bản!" not in text
        
        # Mode check
        mode = self.mode_select.get()
        valid_config = True
        if mode == "Clone giọng mới":
             ref_text = self.ref_text_input.get("1.0", "end").strip()
             valid_config = (self.ref_audio_path is not None) and (len(ref_text) > 0)
            
        if has_text and is_connected and valid_config:
             self.generate_btn.configure(state="normal")
        elif mode == "Clone giọng mới" and not valid_config:
             # Optional: Show hint why disabled (omitted for clean UI)
             self.generate_btn.configure(state="disabled")
        else:
             self.generate_btn.configure(state="disabled")
    
    def _on_mode_change(self, value):
        """Handle mode switch"""
        if value == "Giọng có sẵn":
            self.clone_frame.pack_forget()
            self.preset_frame.pack(fill="x", after=self.mode_select)
        else:
            self.preset_frame.pack_forget()
            self.clone_frame.pack(fill="x", after=self.mode_select)
        
        self._validate_generate_state()

    def _select_file(self):
        """Open file dialog for ref audio"""
        file_path = filedialog.askopenfilename(
            title="Chọn file giọng mẫu",
            filetypes=[("Audio Files", "*.wav *.mp3 *.m4a")]
        )
        if file_path:
            self.ref_audio_path = file_path
            self.file_label.configure(text=f"✅ {os.path.basename(file_path)}", text_color=COLORS["success"])
            self._validate_generate_state()

    def _check_connection(self):
        """Check connection to TTS server"""
        self.status_indicator.configure(text="⏳ Đang kết nối VieNeu-TTS (Local)...", text_color=COLORS["text_secondary"])
        self.reconnect_btn.pack_forget()
        
        def check():
            is_connected = self.tts_service.check_connection()
            self.after(0, lambda: self._update_status(is_connected))
            
        threading.Thread(target=check).start()

    def _update_status(self, is_connected):
        """Update connection status UI"""
        if is_connected:
            self.status_indicator.configure(text="🟢 Đã kết nối VieNeu-TTS", text_color=COLORS["success"])
            
            # Update voices
            voices = self.tts_service.get_voices()
            if voices:
                self.voice_select.configure(values=voices)
                self.voice_select.set(voices[0])
                
            # Re-validate button state
            self._validate_generate_state()
        else:
            self.status_indicator.configure(text="🔴 Mất kết nối (Cần chạy Docker)", text_color=COLORS["error"])
            self.generate_btn.configure(state="disabled")
            self.reconnect_btn.pack(pady=(0, SPACING["md"]))
            
    def _on_provider_change(self, value):
        """Handle provider switch"""
        if value == "Microsoft Edge (Cloud)":
            # EdgeTTS: Hide connection status, Hide clone mode
            self.status_frame.pack_forget()
            self.mode_select.set("Giọng có sẵn")
            self.mode_select.configure(state="disabled")
            self._on_mode_change("Giọng có sẵn")
            
            # Update voices
            self.voice_select.configure(values=["Hoài My (Nữ Nam)", "Nam Minh (Nam Bắc)"])
            self.voice_select.set("Hoài My (Nữ Nam)")
            
            # Auto enable generate (no connection check needed for cloud)
            self.generate_btn.configure(state="normal")
            
        else:
            # VieNeu-TTS: Show connection status, Enable clone mode
            self.status_frame.pack(fill="x", pady=(0, SPACING["lg"]), before=self.provider_select)
            self.mode_select.configure(state="normal")
            
            # Restore voices
            try:
                voices = self.tts_service.get_voices()
                if voices:
                    self.voice_select.configure(values=voices)
                    self.voice_select.set(voices[0])
            except:
                pass
                
            self._check_connection()

    def _generate_audio(self):
        """Generate audio from script (Preview)"""
        script = self.script_preview.get("1.0", "end").strip()
        if not script:
            return
            
        # UI Loading
        self.generate_btn.configure(state="disabled", text="⏳ Đang xử lý bản nháp... (Vui lòng đợi)")
        self.progress_bar.pack(fill="x", pady=(0, SPACING["md"]))
        self.progress_bar.start()
        
        # Hide previous review UI
        if hasattr(self, 'review_frame'):
            self.review_frame.pack_forget()
        self.output_label.configure(text="Đang gửi yêu cầu tới Server...")
        
        def run_task():
            # Create temp path
            os.makedirs(OUTPUT_DIR / "temp", exist_ok=True)
            output_filename = f"preview_{int(time.time())}.wav"
            self.temp_audio_path = str(OUTPUT_DIR / "temp" / output_filename)
            
            # Check inputs
            provider = "VieNeu-TTS"
            if hasattr(self, 'provider_select'):
                 raw_prov = self.provider_select.get()
                 if "Edge" in raw_prov:
                      provider = "EdgeTTS"
            
            mode = self.mode_select.get()
            
            params = {
                "provider": provider,
                "mode": mode,
                "text": script,
                "output_path": self.temp_audio_path,
                "voice_name": self.voice_select.get() if mode != "Clone giọng mới" else None,
                "ref_audio_path": self.ref_audio_path if mode == "Clone giọng mới" else None,
                "ref_text": self.ref_text_input.get("1.0", "end").strip() if mode == "Clone giọng mới" else None
            }
            
            print(f"DEBUG: Tới Server TTS. Params length: {len(str(params))}")
            success, result = self.tts_service.generate_audio(params)
            
            # Callback returns control to GUI Thread
            self.after(0, lambda: self._on_generate_finish(success, result))

        threading.Thread(target=run_task).start()
        
    def _on_generate_finish(self, success, result):
        """Callback when generation finishes"""
        self.progress_bar.stop()
        self.progress_bar.pack_forget()
        self.generate_btn.configure(state="normal", text="🔄 Tạo lại bản nháp")
        
        if success and result and os.path.exists(result):
            self.output_label.configure(text="✅ Đã tạo bản nháp! Hãy nghe thử và điều chỉnh tốc độ.", text_color=COLORS["success"])
            self._show_review_ui()
        else:
            err_msg = result if isinstance(result, str) else "Lỗi sinh Audio không xác định từ Server."
            self.output_label.configure(text=f"❌ {err_msg}", text_color=COLORS["error"])

    def _show_review_ui(self):
        """Show the Play/Speed/Save UI"""
        if not hasattr(self, 'review_frame'):
            self.review_frame = ctk.CTkFrame(self.status_frame.master, fg_color=COLORS["background"], corner_radius=RADIUS["md"])
            
            ctk.CTkLabel(
                self.review_frame, 
                text="🎚️ Điều chỉnh & Lưu", 
                font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
                text_color=COLORS["text_primary"]
            ).pack(anchor="w", padx=SPACING["md"], pady=(SPACING["md"],0))
            
            # Speed Control
            speed_frame = ctk.CTkFrame(self.review_frame, fg_color="transparent")
            speed_frame.pack(fill="x", padx=SPACING["md"], pady=SPACING["sm"])
            
            ctk.CTkLabel(speed_frame, text="Tốc độ:", text_color=COLORS["text_primary"]).pack(side="left")
            self.speed_slider = ctk.CTkSlider(
                speed_frame, 
                from_=0.5, to=2.0, 
                number_of_steps=15,
                command=self._on_speed_change
            )
            self.speed_slider.set(1.0)
            self.speed_slider.pack(side="left", fill="x", expand=True, padx=SPACING["sm"])
            
            self.speed_label = ctk.CTkLabel(speed_frame, text="1.0x", width=40, text_color=COLORS["text_primary"])
            self.speed_label.pack(side="right")
            
            # Action Buttons
            btn_frame = ctk.CTkFrame(self.review_frame, fg_color="transparent")
            btn_frame.pack(fill="x", padx=SPACING["md"], pady=(0, SPACING["md"]))
            
            self.play_preview_btn = ctk.CTkButton(
                btn_frame,
                text="🔊 Nghe thử",
                fg_color=COLORS["secondary"],
                hover_color=COLORS["primary_hover"],
                width=100,
                command=self._play_preview
            )
            self.play_preview_btn.pack(side="left", padx=(0, SPACING["sm"]))
            
            self.save_btn = ctk.CTkButton(
                btn_frame,
                text="💾 Lưu chính thức",
                fg_color=COLORS["success"],
                hover_color=COLORS["secondary"], 
                width=100,
                command=self._save_final_audio
            )
            self.save_btn.pack(side="right")

        self.review_frame.pack(fill="x", pady=(0, SPACING["lg"]), after=self.generate_btn)
        
    def _on_speed_change(self, value):
        self.speed_label.configure(text=f"{value:.1f}x")
        
    def _play_preview(self):
        """Play temp audio efficiently"""
        speed = self.speed_slider.get()
        target_file = self.temp_audio_path
        
        # If speed != 1.0, we technically need to process it to hear effect
        # Simple pitch-shift playback for preview (fastest)
        # Using pydub to generate a temp pitched file
        if abs(speed - 1.0) > 0.05:
            try:
                from pydub import AudioSegment
                sound = AudioSegment.from_file(self.temp_audio_path)
                
                # Simple speed change (changes pitch too)
                new_sample_rate = int(sound.frame_rate * speed)
                pitched_sound = sound._spawn(sound.raw_data, overrides={'frame_rate': new_sample_rate})
                pitched_sound = pitched_sound.set_frame_rate(44100) # Standardize output
                
                preview_file = str(OUTPUT_DIR / "temp" / "preview_pitched.wav")
                pitched_sound.export(preview_file, format="wav")
                target_file = preview_file
            except ImportError:
                 print("⚠️ Pydub not found. Playing original speed.")
            except Exception as e:
                 print(f"⚠️ Error changing speed: {e}")

        if os.name == 'nt':
            os.startfile(target_file)
        else:
            subprocess.call(["xdg-open", target_file])

    def _save_final_audio(self):
        """Process speed and save to final path"""
        try:
            os.makedirs(OUTPUT_DIR / "audio", exist_ok=True)
            output_filename = f"audio_{int(time.time())}.wav"
            final_path = str(OUTPUT_DIR / "audio" / output_filename)
            
            speed = self.speed_slider.get()
            
            # Apply speed permanently
            if abs(speed - 1.0) > 0.05:
                try:
                    from pydub import AudioSegment
                    sound = AudioSegment.from_file(self.temp_audio_path)
                    new_sample_rate = int(sound.frame_rate * speed)
                    pitched_sound = sound._spawn(sound.raw_data, overrides={'frame_rate': new_sample_rate})
                    pitched_sound = pitched_sound.set_frame_rate(44100)
                    pitched_sound.export(final_path, format="wav")
                except Exception as e:
                    print(f"Error processing final save: {e}")
                    # Fallback copy
                    import shutil
                    shutil.copy2(self.temp_audio_path, final_path)
            else:
                import shutil
                shutil.copy2(self.temp_audio_path, final_path)
                
            self.output_label.configure(text=f"✅ Đã lưu file thành công!\n{output_filename}", text_color=COLORS["success"])
            self.review_frame.pack_forget() # Hide review after save
            self.main_window.data["audio_path"] = final_path
            
        except Exception as e:
             self.output_label.configure(text=f"❌ Lỗi khi lưu: {e}", text_color=COLORS["error"])

    def _play_audio(self):
        # Legacy method kept for compatibility if needed, but UI uses _play_preview now
        if self.audio_file_path:
             os.startfile(self.audio_file_path)
