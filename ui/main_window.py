"""
STORY COOKER - Main Window
Cửa sổ chính với 3 tab: Script → Voice → Video Studio
"""
import customtkinter as ctk
import os
from config import COLORS, FONTS, FONT_SIZES, SPACING, RADIUS


class MainWindow(ctk.CTkFrame):
    """
    Main application window with tabbed navigation.
    Provides shared data storage for cross-tab communication.
    """
    
    def __init__(self, parent):
        super().__init__(parent, fg_color="transparent")
        self.pack(fill="both", expand=True)
        
        # Shared data storage for cross-tab communication
        self.data = {
            "script": "",
            "audio_path": None,
            "current_episode_id": None,
        }
        
        self._create_ui()

    def _create_ui(self):
        """Build the interface."""
        # Set dark theme as requested
        ctk.set_appearance_mode("dark")
        
        # Main container
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)
        
        # Child Frames
        self.home_frame = ctk.CTkScrollableFrame(self.container, fg_color="transparent")
        self.main_content_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        
        # Show home by default
        self.home_frame.pack(fill="both", expand=True)
        
        self._build_home_ui()
        self._build_main_content_ui()

    def _build_home_ui(self):
        """Xây dựng giao diện trang chủ cao cấp"""
        # App Title with subtle glow effect simulation via text color
        header_container = ctk.CTkFrame(self.home_frame, fg_color="transparent")
        header_container.pack(pady=(60, 40))
        
        ctk.CTkLabel(
            header_container,
            text="🎬 STORY COOKER",
            font=(FONTS["primary"], 64, "bold"),
            text_color=COLORS["primary"]
        ).pack()
        
        ctk.CTkLabel(
            header_container,
            text="AI Video Studio Orchestration Engine",
            font=(FONTS["primary"], 16),
            text_color=COLORS["text_secondary"]
        ).pack(pady=(5, 0))
        
        # Button Grid Frame with better spacing
        btn_grid_inner = ctk.CTkFrame(self.home_frame, fg_color="transparent")
        btn_grid_inner.pack(pady=20)
        
        def create_feature_card(parent, title, subtitle, icon, cmd, color, row, col, colspan=1):
            card = ctk.CTkFrame(parent, fg_color=COLORS["surface"], corner_radius=RADIUS["lg"], border_width=1, border_color=COLORS["border"])
            card.grid(row=row, column=col, columnspan=colspan, padx=15, pady=15, sticky="nsew")
            
            # Content
            content = ctk.CTkFrame(card, fg_color="transparent")
            content.pack(expand=True, padx=20, pady=20)
            
            ctk.CTkLabel(content, text=icon, font=(FONTS["primary"], 32)).pack(pady=(0, 5))
            ctk.CTkLabel(content, text=title, font=(FONTS["primary"], 18, "bold"), text_color=COLORS["text_primary"]).pack()
            ctk.CTkLabel(content, text=subtitle, font=(FONTS["primary"], 12), text_color=COLORS["text_secondary"]).pack(pady=(2, 10))
            
            btn = ctk.CTkButton(
                content,
                text="Bắt đầu ngay",
                font=(FONTS["primary"], 13, "bold"),
                fg_color=color,
                hover_color=COLORS["primary_hover"],
                corner_radius=RADIUS["md"],
                height=32,
                command=cmd
            )
            btn.pack(fill="x", pady=(5, 0))
            return card

        # Grid configuration
        btn_grid_inner.columnconfigure(0, weight=1, minsize=280)
        btn_grid_inner.columnconfigure(1, weight=1, minsize=280)

        create_feature_card(btn_grid_inner, "Sáng tạo mới", "Viết kịch bản từ ý tưởng", "✨", 
                            lambda: self.navigate_to("script", "create"), COLORS["primary"], 0, 0)
        
        create_feature_card(btn_grid_inner, "Làm mới nội dung", "Paraphrase script tự động", "🔄", 
                            lambda: self.navigate_to("script", "refresh"), COLORS["secondary"], 0, 1)
        
        create_feature_card(btn_grid_inner, "YouTube Transcript", "Lấy nội dung từ URL", "⬇️", 
                            lambda: self.navigate_to("script", "ytb"), "#e11d48", 1, 0)
        
        create_feature_card(btn_grid_inner, "Tạo giọng nói", "AI TTS & Voice Clone", "🔊", 
                            lambda: self.navigate_to("voice", None), "#7c3aed", 1, 1)
        # Bilibili Tool Card
        create_feature_card(btn_grid_inner, "Bilibili Scraper", "Tìm & tải video làm tư liệu", "📺", 
                            lambda: self.navigate_to("bilibili", None), "#fb923c", 2, 0)
                            
        # Video Editor Card
        create_feature_card(btn_grid_inner, "Video Editor", "Cắt ghép & mix âm thanh", "✂️", 
                            lambda: self.navigate_to("editor", None), "#10b981", 2, 1)
        
        # Thumbnail Generator Card
        create_feature_card(btn_grid_inner, "Tạo Thumbnail", "AI thumbnail cho video", "🖼️", 
                            lambda: self.navigate_to("thumbnail", None), "#f43f5e", 3, 0)
        
        # AI Dubbing Card
        create_feature_card(btn_grid_inner, "Lồng Tiếng AI", "Dịch & lồng tiếng tự động", "🎙️", 
                            lambda: self.navigate_to("dubbing", None), "#0ea5e9", 3, 1)
        
        # Studio Card (Wide)
        studio_card = ctk.CTkFrame(btn_grid_inner, fg_color=COLORS["surface_light"], corner_radius=RADIUS["lg"], border_width=1, border_color=COLORS["primary"])
        studio_card.grid(row=4, column=0, columnspan=2, padx=15, pady=15, sticky="nsew")
        studio_btn_content = ctk.CTkFrame(studio_card, fg_color="transparent")
        studio_btn_content.pack(side="left", padx=40, pady=25)
        
        ctk.CTkLabel(studio_btn_content, text="🎬", font=(FONTS["primary"], 40)).pack(side="left", padx=(0, 20))
        text_f = ctk.CTkFrame(studio_btn_content, fg_color="transparent")
        text_f.pack(side="left")
        ctk.CTkLabel(text_f, text="Phòng Sản Xuất Video (Studio)", font=(FONTS["primary"], 22, "bold"), text_color=COLORS["text_primary"]).pack(anchor="w")
        ctk.CTkLabel(text_f, text="Dựng series video chuyên nghiệp với AI Render Pipeline", font=(FONTS["primary"], 14), text_color=COLORS["text_secondary"]).pack(anchor="w")
        
        ctk.CTkButton(
            studio_card,
            text="Mở Studio 🚀",
            font=(FONTS["primary"], 16, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            corner_radius=RADIUS["md"],
            width=180,
            height=50,
            command=lambda: self.navigate_to("video", None)
        ).pack(side="right", padx=40)
        
        # Settings Button
        ctk.CTkButton(
            self.home_frame,
            text="⚙️ Cài Đặt API Key",
            font=(FONTS["primary"], 14),
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text_secondary"],
            hover_color=COLORS["surface"],
            command=self._open_api_settings,
            width=200,
            height=40
        ).pack(pady=40)

    def _build_main_content_ui(self):
        """Xây dựng giao diện công cụ chính"""
        # Top Header Frame
        self.header_frame = ctk.CTkFrame(self.main_content_frame, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=SPACING["md"], pady=(SPACING["md"], 0))
        
        # Home Button
        ctk.CTkButton(
            self.header_frame,
            text="🏠 Trang chủ",
            font=(FONTS["primary"], FONT_SIZES["body_small"], "bold"),
            fg_color=COLORS["surface"],
            text_color=COLORS["text_primary"],
            hover_color=COLORS["border"],
            width=100,
            command=self.show_home
        ).pack(side="left", padx=SPACING["sm"])
        
        # App Title
        app_title_frame = ctk.CTkFrame(self.header_frame, fg_color="transparent")
        app_title_frame.pack(side="left", padx=SPACING["sm"])
        
        ctk.CTkLabel(
            app_title_frame,
            text="🎬 STORY COOKER",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["primary"]
        ).pack(side="left")
        
        version_tag = ctk.CTkFrame(app_title_frame, fg_color=COLORS["surface_light"], corner_radius=RADIUS["sm"])
        version_tag.pack(side="left", padx=10)
        ctk.CTkLabel(version_tag, text="STUDIO PRO", font=(FONTS["primary"], 10, "bold"), text_color=COLORS["text_secondary"]).pack(padx=8, pady=2)
        
        # API Key Settings Button
        self.settings_btn = ctk.CTkButton(
            self.header_frame,
            text="⚙️ Cài Đặt API Key",
            font=(FONTS["primary"], FONT_SIZES["body_small"], "bold"),
            fg_color=COLORS["surface"],
            text_color=COLORS["text_primary"],
            hover_color=COLORS["border"],
            width=140,
            command=self._open_api_settings
        )
        self.settings_btn.pack(side="right", padx=SPACING["sm"])

        # Main content container (replaces TabView)
        self.content_container = ctk.CTkFrame(self.main_content_frame, fg_color="transparent")
        self.content_container.pack(fill="both", expand=True, padx=SPACING["md"], pady=(SPACING["sm"], SPACING["md"]))

        # Lazy-load components to avoid slow startup
        from ui.components.step1_script import Step1Script
        from ui.components.step2_voice import Step2Voice
        from ui.components.step3_veo_studio import Step3VeoStudio
        from ui.components.tool_bilibili import ToolBilibili
        from ui.components.tool_video_editor import ToolVideoEditor
        from ui.components.tool_thumbnail import ToolThumbnail
        from ui.components.tool_dubbing import ToolDubbing

        self.step1 = Step1Script(self.content_container, self)
        self.step2 = Step2Voice(self.content_container, self)
        self.step3 = Step3VeoStudio(self.content_container, self)
        self.tool_bili = ToolBilibili(self.content_container, self)
        self.tool_editor = ToolVideoEditor(self.content_container, self)
        self.tool_thumb = ToolThumbnail(self.content_container, self)
        self.tool_dubbing = ToolDubbing(self.content_container, self)


    def show_home(self):
        """Quay lại trang chủ"""
        self.main_content_frame.pack_forget()
        self.home_frame.pack(fill="both", expand=True)
        
    def navigate_to(self, feature: str, sub_feature: str):
        """Điều hướng tới tính năng cụ thể"""
        self.home_frame.pack_forget()
        self.main_content_frame.pack(fill="both", expand=True)
        
        # Hide all feature panels
        self.step1.pack_forget()
        self.step2.pack_forget()
        self.step3.pack_forget()
        self.tool_bili.pack_forget()
        self.tool_editor.pack_forget()
        self.tool_thumb.pack_forget()
        self.tool_dubbing.pack_forget()
        
        if feature == "script":
            self.step1.pack(fill="both", expand=True)
            self.step1.show_feature(sub_feature)
        elif feature == "voice":
            self.step2.pack(fill="both", expand=True)
        elif feature == "video":
            self.step3.pack(fill="both", expand=True)
        elif feature == "bilibili":
            self.tool_bili.pack(fill="both", expand=True)
            self.tool_bili.update_data()
        elif feature == "editor":
            self.tool_editor.pack(fill="both", expand=True)
            self.tool_editor.update_data()
        elif feature == "thumbnail":
            self.tool_thumb.pack(fill="both", expand=True)
        elif feature == "dubbing":
            self.tool_dubbing.pack(fill="both", expand=True)
            self.tool_dubbing.update_data()

    def save_script(self, script_text: str):
        """Save script text to shared data for use by other tabs."""
        self.data["script"] = script_text
        print(f"✅ Script saved ({len(script_text)} chars)")

    def _open_api_settings(self):
        """Open a dialog to set API Keys and AI Provider."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Cài Đặt API")
        dialog.geometry("550x580")
        dialog.attributes("-topmost", True)
        dialog.grab_set()
        
        # Center the dialog
        dialog.update_idletasks()
        x = self.master.winfo_x() + (self.master.winfo_width() // 2) - 275
        y = self.master.winfo_y() + (self.master.winfo_height() // 2) - 290
        dialog.geometry(f"+{x}+{y}")
        
        container = ctk.CTkFrame(dialog, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["lg"])
        
        ctk.CTkLabel(
            container,
            text="🔑 Cài Đặt API & Nhà Cung Cấp AI",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold")
        ).pack(anchor="w", pady=(0, SPACING["md"]))
        
        # --- Provider Selector ---
        provider_frame = ctk.CTkFrame(container, fg_color=COLORS["surface"], corner_radius=RADIUS["md"])
        provider_frame.pack(fill="x", pady=(0, SPACING["md"]))
        
        provider_inner = ctk.CTkFrame(provider_frame, fg_color="transparent")
        provider_inner.pack(fill="x", padx=SPACING["md"], pady=SPACING["sm"])
        
        ctk.CTkLabel(
            provider_inner,
            text="Nhà cung cấp AI mặc định:",
            font=(FONTS["primary"], FONT_SIZES["body"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w", pady=(0, 4))
        
        current_provider = os.getenv("AI_PROVIDER", "gemini")
        provider_var = ctk.StringVar(value=current_provider)
        
        provider_seg = ctk.CTkSegmentedButton(
            provider_inner,
            values=["gemini", "openai", "deepseek"],
            variable=provider_var,
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            selected_color=COLORS["primary"],
            selected_hover_color=COLORS["primary_hover"],
        )
        provider_seg.pack(fill="x", pady=(0, 4))
        
        # --- Gemini API Key ---
        gemini_frame = ctk.CTkFrame(container, fg_color=COLORS["surface"], corner_radius=RADIUS["md"])
        gemini_frame.pack(fill="x", pady=(0, SPACING["sm"]))
        
        gemini_inner = ctk.CTkFrame(gemini_frame, fg_color="transparent")
        gemini_inner.pack(fill="x", padx=SPACING["md"], pady=SPACING["sm"])
        
        ctk.CTkLabel(
            gemini_inner,
            text="🟦 Google Gemini API Key",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            gemini_inner,
            text="Lấy key tại: aistudio.google.com/app/apikey",
            font=(FONTS["primary"], FONT_SIZES["caption"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w", pady=(0, 4))
        
        gemini_key_input = ctk.CTkEntry(
            gemini_inner,
            placeholder_text="AIzaSy...",
            font=(FONTS["primary"], FONT_SIZES["body"]),
        )
        gemini_key_input.insert(0, os.getenv("GEMINI_API_KEY", ""))
        gemini_key_input.pack(fill="x", pady=(0, 4))
        
        # --- OpenAI API Key ---
        openai_frame = ctk.CTkFrame(container, fg_color=COLORS["surface"], corner_radius=RADIUS["md"])
        openai_frame.pack(fill="x", pady=(0, SPACING["sm"]))
        
        openai_inner = ctk.CTkFrame(openai_frame, fg_color="transparent")
        openai_inner.pack(fill="x", padx=SPACING["md"], pady=SPACING["sm"])
        
        ctk.CTkLabel(
            openai_inner,
            text="🟩 OpenAI API Key",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            openai_inner,
            text="Lấy key tại: platform.openai.com/api-keys",
            font=(FONTS["primary"], FONT_SIZES["caption"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w", pady=(0, 4))
        
        openai_key_input = ctk.CTkEntry(
            openai_inner,
            placeholder_text="sk-...",
            font=(FONTS["primary"], FONT_SIZES["body"]),
        )
        openai_key_input.insert(0, os.getenv("OPENAI_API_KEY", ""))
        openai_key_input.pack(fill="x", pady=(0, 4))
        
        # --- DeepSeek API Key ---
        deepseek_frame = ctk.CTkFrame(container, fg_color=COLORS["surface"], corner_radius=RADIUS["md"])
        deepseek_frame.pack(fill="x", pady=(0, SPACING["sm"]))
        
        deepseek_inner = ctk.CTkFrame(deepseek_frame, fg_color="transparent")
        deepseek_inner.pack(fill="x", padx=SPACING["md"], pady=SPACING["sm"])
        
        ctk.CTkLabel(
            deepseek_inner,
            text="🐋 DeepSeek API Key",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            deepseek_inner,
            text="Lấy key tại: platform.deepseek.com/api_keys",
            font=(FONTS["primary"], FONT_SIZES["caption"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w", pady=(0, 4))
        
        deepseek_key_input = ctk.CTkEntry(
            deepseek_inner,
            placeholder_text="sk-...",
            font=(FONTS["primary"], FONT_SIZES["body"]),
        )
        deepseek_key_input.insert(0, os.getenv("DEEPSEEK_API_KEY", ""))
        deepseek_key_input.pack(fill="x", pady=(0, 4))
        
        # Status Label
        status_lbl = ctk.CTkLabel(container, text="", text_color=COLORS["success"], font=(FONTS["primary"], FONT_SIZES["body_small"]))
        status_lbl.pack(pady=(SPACING["sm"], SPACING["sm"]))
        
        def save_keys():
            new_gemini = gemini_key_input.get().strip()
            new_openai = openai_key_input.get().strip()
            new_deepseek = deepseek_key_input.get().strip()
            new_provider = provider_var.get()
            
            # Validate: provider đã chọn phải có key
            if new_provider == "gemini" and not new_gemini:
                status_lbl.configure(text="⚠️ Bạn chọn Gemini nhưng chưa nhập Gemini key!", text_color=COLORS["warning"])
                return
            if new_provider == "openai" and not new_openai:
                status_lbl.configure(text="⚠️ Bạn chọn OpenAI nhưng chưa nhập OpenAI key!", text_color=COLORS["warning"])
                return
            if new_provider == "deepseek" and not new_deepseek:
                status_lbl.configure(text="⚠️ Bạn chọn DeepSeek nhưng chưa nhập DeepSeek key!", text_color=COLORS["warning"])
                return
            
            # Update env vars in current session
            os.environ["GEMINI_API_KEY"] = new_gemini
            os.environ["OPENAI_API_KEY"] = new_openai
            os.environ["DEEPSEEK_API_KEY"] = new_deepseek
            os.environ["AI_PROVIDER"] = new_provider
            
            # Update config module in-memory
            import config
            config.GEMINI_API_KEY = new_gemini
            config.OPENAI_API_KEY = new_openai
            config.DEEPSEEK_API_KEY = new_deepseek
            config.AI_PROVIDER = new_provider
            
            # Save to .env file
            env_path = os.path.abspath(".env")
            try:
                lines = []
                if os.path.exists(env_path):
                    with open(env_path, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                
                env_keys = {
                    "GEMINI_API_KEY": new_gemini,
                    "OPENAI_API_KEY": new_openai,
                    "DEEPSEEK_API_KEY": new_deepseek,
                    "AI_PROVIDER": new_provider,
                }
                
                for env_key, env_val in env_keys.items():
                    found = False
                    for i, line in enumerate(lines):
                        if line.startswith(f"{env_key}="):
                            lines[i] = f"{env_key}={env_val}\n"
                            found = True
                            break
                    if not found:
                        lines.append(f"{env_key}={env_val}\n")
                
                with open(env_path, "w", encoding="utf-8") as f:
                    f.writelines(lines)
                
                if new_provider == "gemini":
                    provider_label = "Google Gemini"
                elif new_provider == "openai":
                    provider_label = "OpenAI GPT"
                else:
                    provider_label = "DeepSeek"
                status_lbl.configure(
                    text=f"✅ Đã lưu! Provider: {provider_label}",
                    text_color=COLORS["success"]
                )
                
                dialog.after(1200, dialog.destroy)
                
            except Exception as e:
                status_lbl.configure(text=f"❌ Lỗi khi lưu file: {e}", text_color=COLORS["error"])
        
        btn_frame = ctk.CTkFrame(container, fg_color="transparent")
        btn_frame.pack(fill="x")
        
        ctk.CTkButton(
            btn_frame,
            text="Hủy",
            fg_color=COLORS["surface"],
            text_color=COLORS["text_primary"],
            hover_color=COLORS["border"],
            width=100,
            command=dialog.destroy
        ).pack(side="right", padx=(SPACING["sm"], 0))
        
        ctk.CTkButton(
            btn_frame,
            text="Lưu Thay Đổi",
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            width=140,
            command=save_keys
        ).pack(side="right")
