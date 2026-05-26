"""
STORY COOKER - Step 1: Script Creation UI
Giao diện tạo và viết lại kịch bản
"""
import customtkinter as ctk
from tkinter import filedialog
import threading
from config import COLORS, FONTS, FONT_SIZES, SPACING, RADIUS, PARAPHRASE_LEVELS, POV_OPTIONS, GENRES, EMOTIONS, ENDINGS, WORD_COUNT_RANGE
from core.script_engine import ScriptEngine
from core.youtube_transcript import extract_video_id, get_transcript


class Step1Script(ctk.CTkFrame):
    """
    Step 1: Tạo/Viết lại kịch bản
    
    2 Tabs:
    - Tab 1: Làm mới kịch bản (Rewrite)
    - Tab 2: Sáng tạo mới (Create)
    """
    
    def __init__(self, parent, main_window):
        """
        Args:
            parent: Parent widget
            main_window: MainWindow instance để access data storage
        """
        super().__init__(parent, fg_color=COLORS["surface"], corner_radius=RADIUS["lg"])
        
        self.main_window = main_window
        self.script_engine = None  # Sẽ init khi cần
        self.is_processing = False  # Flag để track trạng thái xử lý
        
        # Setup UI
        self._create_header()
        self._create_tabs()
        
        self.pack(fill="both", expand=True, padx=SPACING["md"], pady=SPACING["md"])
    
    def _create_header(self):
        """Tạo header với title cao cấp"""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=SPACING["lg"], pady=(SPACING["lg"], SPACING["md"]))
        
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(side="left")
        
        self.title_label = ctk.CTkLabel(
            title_frame,
            text="① TẠO KỊCH BẢN",
            font=(FONTS["primary"], FONT_SIZES["heading_1"], "bold"),
            text_color=COLORS["primary"]
        )
        self.title_label.pack(anchor="w")
        
        subtitle = ctk.CTkLabel(
            title_frame,
            text="Biến ý tưởng thành kịch bản chuyên nghiệp",
            font=(FONTS["primary"], FONT_SIZES["body"]),
            text_color=COLORS["text_secondary"]
        )
        subtitle.pack(anchor="w", pady=(2, 0))
        
        # Hint tag
        hint_frame = ctk.CTkFrame(header, fg_color=COLORS["surface_light"], corner_radius=RADIUS["full"])
        hint_frame.pack(side="right", fill="y", pady=10)
        
        hint = ctk.CTkLabel(
            hint_frame,
            text="✨ Khuyên dùng: 500-1000 từ, đối thoại thú vị",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_primary"]
        )
        hint.pack(padx=15, pady=4)
    
    def _create_tabs(self):
        """Khởi tạo container chứa các chức năng (thay vì tabview)"""
        self.container_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.container_frame.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["md"])

        self.rewrite_frame = ctk.CTkFrame(self.container_frame, fg_color="transparent")
        self.create_frame = ctk.CTkFrame(self.container_frame, fg_color="transparent")
        self.youtube_frame = ctk.CTkFrame(self.container_frame, fg_color="transparent")

        self._build_rewrite_tab(self.rewrite_frame)
        self._build_create_tab(self.create_frame)
        self._build_youtube_tab(self.youtube_frame)

    def show_feature(self, feature):
        """Hiển thị một chức năng cụ thể"""
        for f in (self.rewrite_frame, self.create_frame, self.youtube_frame):
            f.pack_forget()

        if feature == "refresh":
            self.title_label.configure(text="① LÀM MỚI KỊCH BẢN")
            self.rewrite_frame.pack(fill="both", expand=True)
        elif feature == "create":
            self.title_label.configure(text="① SÁNG TẠO MỚI")
            self.create_frame.pack(fill="both", expand=True)
        elif feature == "ytb":
            self.title_label.configure(text="① LẤY TỪ YOUTUBE")
            self.youtube_frame.pack(fill="both", expand=True)
    
    def _build_rewrite_tab(self, parent):
        """Tab 1: Làm mới kịch bản (Rewrite)"""
        # Input area
        input_frame = ctk.CTkFrame(parent, fg_color="transparent")
        input_frame.pack(fill="both", expand=True, pady=SPACING["md"])
        
        # Label
        label = ctk.CTkLabel(
            input_frame,
            text="Văn bản gốc:",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            text_color=COLORS["text_primary"],
            anchor="w"
        )
        label.pack(fill="x", pady=(0, SPACING["xs"]))
        
        # Textarea + Upload button row
        textarea_row = ctk.CTkFrame(input_frame, fg_color="transparent")
        textarea_row.pack(fill="both", expand=True)
        
        # Textarea
        self.rewrite_input = ctk.CTkTextbox(
            textarea_row,
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            border_width=2,
            text_color=COLORS["text_primary"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["md"],
            wrap="word"
        )
        self.rewrite_input.pack(side="left", fill="both", expand=True, padx=(0, SPACING["sm"]))
        
        # Upload button (vertical)
        upload_btn = ctk.CTkButton(
            textarea_row,
            text="📁\nTải file\n.txt",
            width=80,
            fg_color=COLORS["surface_light"],
            hover_color=COLORS["secondary"],
            text_color=COLORS["text_primary"],
            font=(FONTS["primary"], FONT_SIZES["body_small"], "bold"),
            corner_radius=RADIUS["md"],
            command=self._upload_txt_file
        )
        upload_btn.pack(side="right", fill="y")
        
        # Options row
        options_row = ctk.CTkFrame(parent, fg_color="transparent")
        options_row.pack(fill="x", pady=SPACING["md"])
        
        # Mức độ thay đổi
        level_frame = ctk.CTkFrame(options_row, fg_color="transparent")
        level_frame.pack(side="left", fill="x", expand=True, padx=(0, SPACING["sm"]))
        
        ctk.CTkLabel(
            level_frame,
            text="Mức độ thay đổi:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w")
        
        self.rewrite_level = ctk.CTkComboBox(
            level_frame,
            values=list(PARAPHRASE_LEVELS.values()),
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface_light"],
            dropdown_text_color=COLORS["text_primary"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["md"],
            height=40
        )
        self.rewrite_level.pack(fill="x", pady=(SPACING["xs"], 0))
        self.rewrite_level.set(list(PARAPHRASE_LEVELS.values())[1])
        
        # Ngôi kể
        pov_frame = ctk.CTkFrame(options_row, fg_color="transparent")
        pov_frame.pack(side="right", fill="x", expand=True, padx=(SPACING["sm"], 0))
        
        ctk.CTkLabel(
            pov_frame,
            text="Ngôi kể:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w")
        
        self.rewrite_pov = ctk.CTkComboBox(
            pov_frame,
            values=list(POV_OPTIONS.values()),
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface_light"],
            dropdown_text_color=COLORS["text_primary"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["md"],
            height=40
        )
        self.rewrite_pov.pack(fill="x", pady=(SPACING["xs"], 0))
        self.rewrite_pov.set(list(POV_OPTIONS.values())[0])
        
        # Action button with distinct styling
        self.rewrite_btn = ctk.CTkButton(
            parent,
            text="✨ Viết Lại Kịch Bản",
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            font=(FONTS["primary"], 16, "bold"),
            corner_radius=RADIUS["lg"],
            height=54,
            command=self._rewrite_script
        )
        self.rewrite_btn.pack(fill="x", pady=SPACING["md"])
    
    def _build_create_tab(self, parent):
        """Tab 2: Sáng tạo mới (Create)"""
        # Scroll frame cho nhiều inputs
        scroll = ctk.CTkScrollableFrame(
            parent,
            fg_color="transparent"
        )
        scroll.pack(fill="both", expand=True, pady=SPACING["md"])
        
        # Chủ đề
        ctk.CTkLabel(
            scroll,
            text="Chủ đề truyện:",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            text_color=COLORS["text_primary"],
            anchor="w"
        ).pack(fill="x", pady=(0, SPACING["xs"]))
        
        self.create_topic = ctk.CTkEntry(
            scroll,
            placeholder_text="VD: Cô gái nghèo bị mẹ chồng khinh thường...",
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            border_width=2,
            text_color=COLORS["text_primary"],
            placeholder_text_color=COLORS["text_disabled"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["md"],
            height=44
        )
        self.create_topic.pack(fill="x", pady=(0, SPACING["md"]))
        
        # Row: Thể loại + Cảm xúc
        row1 = ctk.CTkFrame(scroll, fg_color="transparent")
        row1.pack(fill="x", pady=(0, SPACING["md"]))
        
        # Thể loại
        genre_frame = ctk.CTkFrame(row1, fg_color="transparent")
        genre_frame.pack(side="left", fill="x", expand=True, padx=(0, SPACING["sm"]))
        
        ctk.CTkLabel(
            genre_frame,
            text="Thể loại:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w")
        
        self.create_genre = ctk.CTkComboBox(
            genre_frame,
            values=GENRES,
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["sm"],
            height=40
        )
        self.create_genre.pack(fill="x", pady=(SPACING["xs"], 0))
        self.create_genre.set(GENRES[0])
        
        # Cảm xúc
        emotion_frame = ctk.CTkFrame(row1, fg_color="transparent")
        emotion_frame.pack(side="right", fill="x", expand=True, padx=(SPACING["sm"], 0))
        
        ctk.CTkLabel(
            emotion_frame,
            text="Cảm xúc:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w")
        
        self.create_emotion = ctk.CTkComboBox(
            emotion_frame,
            values=EMOTIONS,
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["sm"],
            height=40
        )
        self.create_emotion.pack(fill="x", pady=(SPACING["xs"], 0))
        self.create_emotion.set(EMOTIONS[0])
        
        # Row: Kết thúc + Ngôi kể
        row2 = ctk.CTkFrame(scroll, fg_color="transparent")
        row2.pack(fill="x", pady=(0, SPACING["md"]))
        
        # Kết thúc
        ending_frame = ctk.CTkFrame(row2, fg_color="transparent")
        ending_frame.pack(side="left", fill="x", expand=True, padx=(0, SPACING["sm"]))
        
        ctk.CTkLabel(
            ending_frame,
            text="Kiểu kết thúc:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w")
        
        self.create_ending = ctk.CTkComboBox(
            ending_frame,
            values=ENDINGS,
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["sm"],
            height=40
        )
        self.create_ending.pack(fill="x", pady=(SPACING["xs"], 0))
        self.create_ending.set(ENDINGS[0])
        
        # Ngôi kể
        pov_frame = ctk.CTkFrame(row2, fg_color="transparent")
        pov_frame.pack(side="right", fill="x", expand=True, padx=(SPACING["sm"], 0))
        
        ctk.CTkLabel(
            pov_frame,
            text="Ngôi kể:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w")
        
        self.create_pov = ctk.CTkComboBox(
            pov_frame,
            values=list(POV_OPTIONS.values()),
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["sm"],
            height=40
        )
        self.create_pov.pack(fill="x", pady=(SPACING["xs"], 0))
        self.create_pov.set(list(POV_OPTIONS.values())[0])  # Default: Giữ nguyên
        
        # Row: Độ dài
        row3 = ctk.CTkFrame(scroll, fg_color="transparent")
        row3.pack(fill="x", pady=(0, SPACING["md"]))
        
        # Độ dài (slider)
        length_frame = ctk.CTkFrame(row3, fg_color="transparent")
        length_frame.pack(fill="x")
        
        self.length_label = ctk.CTkLabel(
            length_frame,
            text=f"Độ dài: 800 từ",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        )
        self.length_label.pack(anchor="w")
        
        self.create_length = ctk.CTkSlider(
            length_frame,
            from_=WORD_COUNT_RANGE[0],
            to=WORD_COUNT_RANGE[1],
            number_of_steps=30,
            fg_color=COLORS["border"],
            progress_color=COLORS["secondary"],
            button_color=COLORS["secondary"],
            button_hover_color=COLORS["primary_hover"],
            height=20,
            command=self._update_length_label
        )
        self.create_length.pack(fill="x", pady=(SPACING["xs"], 0))
        self.create_length.set(800)  # Default
        
        # Create button with vivid violet
        self.create_btn = ctk.CTkButton(
            parent,
            text="🎨 Tạo Kịch Bản Mới",
            fg_color=COLORS["secondary"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            font=(FONTS["primary"], 16, "bold"),
            corner_radius=RADIUS["lg"],
            height=54,
            command=self._create_script
        )
        self.create_btn.pack(fill="x", pady=SPACING["md"])
    
    def _build_youtube_tab(self, parent):
        """Tab 3: Lấy từ YouTube (Transcript)"""
        # Title
        title_label = ctk.CTkLabel(
            parent,
            text="Trích xuất phụ đề từ video YouTube",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"]
        )
        title_label.pack(pady=(SPACING["lg"], SPACING["md"]))
        
        # URL Input
        ctk.CTkLabel(
            parent,
            text="URL Video YouTube:",
            font=(FONTS["primary"], FONT_SIZES["body"], "bold"),
            text_color=COLORS["text_primary"],
            anchor="w"
        ).pack(fill="x", pady=(0, SPACING["xs"]))
        
        self.youtube_url = ctk.CTkEntry(
            parent,
            placeholder_text="https://www.youtube.com/watch?v=...",
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            placeholder_text_color=COLORS["text_disabled"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["sm"],
            height=40
        )
        self.youtube_url.pack(fill="x", pady=(0, SPACING["md"]))
        
        # Language Selection
        lang_frame = ctk.CTkFrame(parent, fg_color="transparent")
        lang_frame.pack(fill="x", pady=(0, SPACING["md"]))
        
        ctk.CTkLabel(
            lang_frame,
            text="Ngôn ngữ ưu tiên:",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w")
        
        self.youtube_lang = ctk.CTkComboBox(
            lang_frame,
            values=["Tiếng Việt", "Tiếng Anh", "Tiếng Việt + Tiếng Anh"],
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["surface"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["sm"],
            height=40
        )
        self.youtube_lang.pack(fill="x", pady=(SPACING["xs"], 0))
        self.youtube_lang.set("Tiếng Việt")
        
        # Info
        info = ctk.CTkLabel(
            parent,
            text="💡 Chỉ video có phụ đề mới lấy được transcript",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        )
        info.pack(pady=SPACING["md"])
        
        # Fetch button
        self.youtube_btn = ctk.CTkButton(
            parent,
            text="🎬 Lấy Kịch Bản",
            fg_color=COLORS["success"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            corner_radius=RADIUS["md"],
            height=48,
            command=self._fetch_youtube_transcript
        )
        self.youtube_btn.pack(fill="x", pady=SPACING["md"])
    
    def _fetch_youtube_transcript(self):
        """Xử lý lấy transcript từ YouTube"""
        # Validation
        url = self.youtube_url.get().strip()
        if not url:
            self._show_error("Vui lòng nhập URL YouTube!")
            return
        
        # Extract video ID
        video_id = extract_video_id(url)
        if not video_id:
            self._show_error("URL không hợp lệ! Vui lòng nhập URL YouTube hợp lệ.")
            return
        
        if self.is_processing:
            return
        
        # Get language preference
        lang_choice = self.youtube_lang.get()
        languages = {
            "Tiếng Việt": ['vi'],
            "Tiếng Anh": ['en'],
            "Tiếng Việt + Tiếng Anh": ['vi', 'en']
        }.get(lang_choice, ['vi', 'en'])
        
        # Disable button, show loading
        self.is_processing = True
        self.youtube_btn.configure(text="⏳ Đang lấy transcript...", state="disabled")
        
        # Run in thread
        def task():
            try:
                # Call YouTube API
                transcript_text, language_used = get_transcript(video_id, languages)
                
                # Success
                self.after(0, lambda: self._on_youtube_success(transcript_text, language_used))
            except Exception as e:
                # Error
                error_msg = f"❌ Lỗi: {str(e)}"
                self.after(0, lambda: self._on_youtube_error(error_msg))
        
        threading.Thread(target=task, daemon=True).start()
    
    def _on_youtube_success(self, transcript_text: str, language_used: str):
        """Callback khi lấy transcript thành công"""
        self.is_processing = False
        self.youtube_btn.configure(text="🎬 Lấy Kịch Bản", state="normal")
        
        # Show result dialog (reuse the same dialog as rewrite/create)
        self._show_result_dialog(transcript_text)
    
    def _on_youtube_error(self, error_msg: str):
        """Callback khi có lỗi"""
        self.is_processing = False
        self.youtube_btn.configure(text="🎬 Lấy Kịch Bản", state="normal")
        self._show_error(error_msg)
    
    def _update_length_label(self, value):
        """Update length label khi slider thay đổi"""
        self.length_label.configure(text=f"Độ dài: {int(value)} từ")
    
    def _upload_txt_file(self):
        """Upload file .txt vào textarea"""
        filepath = filedialog.askopenfilename(
            title="Chọn file văn bản",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if filepath:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.rewrite_input.delete("1.0", "end")
                self.rewrite_input.insert("1.0", content)
            except Exception as e:
                self._show_error(f"Không thể đọc file: {str(e)}")
    
    def _init_script_engine(self):
        """Khởi tạo Script Engine (lazy loading)"""
        if self.script_engine is None:
            try:
                self.script_engine = ScriptEngine()
            except Exception as e:
                raise Exception(f"Không thể khởi tạo Script Engine: {str(e)}")
    
    def _rewrite_script(self):
        """Xử lý viết lại kịch bản"""
        # Validation
        text = self.rewrite_input.get("1.0", "end").strip()
        if not text:
            self._show_error("Vui lòng nhập văn bản cần viết lại!")
            return
        
        if self.is_processing:
            return
        
        # Get options
        level = self.rewrite_level.get()
        pov = self.rewrite_pov.get()
        
        # Disable button, show loading
        self._set_loading(True, "Đang viết lại...")
        
        # Run in thread
        def task():
            try:
                # Init engine first
                self._init_script_engine()
                
                # Call API
                result = self.script_engine.rewrite_script(text, level, pov)
                
                # Success
                self.after(0, lambda: self._on_script_success(result))
            except ValueError as e:
                # API key error
                error_msg = f"❌ Lỗi API Key\n\n{str(e)}\n\nVui lòng click button '⚙️ Cài Đặt API Key' ở sidebar để nhập API key!"
                self.after(0, lambda: self._on_script_error(error_msg))
            except Exception as e:
                # Other errors
                error_msg = f"❌ Lỗi: {str(e)}"
                self.after(0, lambda: self._on_script_error(error_msg))
        
        threading.Thread(target=task, daemon=True).start()
    
    def _create_script(self):
        """Xử lý tạo kịch bản mới"""
        # Validation
        topic = self.create_topic.get().strip()
        if not topic:
            self._show_error("Vui lòng nhập chủ đề truyện!")
            return
        
        if self.is_processing:
            return
        
        # Get options
        genre = self.create_genre.get()
        emotion = self.create_emotion.get()
        ending = self.create_ending.get()
        pov = self.create_pov.get()
        word_count = int(self.create_length.get())
        
        # Disable button, show loading
        self._set_loading(False, "Đang tạo kịch bản...")
        
        # Run in thread
        def task():
            try:
                # Init engine first
                self._init_script_engine()
                
                # Call API
                result = self.script_engine.create_script(
                    topic, genre, emotion, ending, pov, word_count
                )
                
                # Success
                self.after(0, lambda: self._on_script_success(result))
            except ValueError as e:
                # API key error
                error_msg = f"❌ Lỗi API Key\n\n{str(e)}\n\nVui lòng click button '⚙️ Cài Đặt API Key' ở sidebar để nhập API key!"
                self.after(0, lambda: self._on_script_error(error_msg))
            except Exception as e:
                # Other errors
                error_msg = f"❌ Lỗi: {str(e)}"
                self.after(0, lambda: self._on_script_error(error_msg))
        
        threading.Thread(target=task, daemon=True).start()
    
    def _on_script_success(self, script_text: str):
        """Callback khi tạo script thành công"""
        self._set_loading(None, "")
        
        # Show result dialog
        self._show_result_dialog(script_text)
    
    def _on_script_error(self, error_msg: str):
        """Callback khi có lỗi"""
        self._set_loading(None, "")
        self._show_error(error_msg)
    
    def _set_loading(self, is_rewrite: bool, text: str):
        """
        Set loading state
        
        Args:
            is_rewrite: True = rewrite tab, False = create tab, None = reset
            text: Loading text
        """
        if is_rewrite is None:
            # Reset
            self.is_processing = False
            self.rewrite_btn.configure(text="✨ Viết Lại Kịch Bản", state="normal")
            self.create_btn.configure(text="🎨 Tạo Kịch Bản Mới", state="normal")
        elif is_rewrite:
            self.is_processing = True
            self.rewrite_btn.configure(text=f"⏳ {text}", state="disabled")
        else:
            self.is_processing = True
            self.create_btn.configure(text=f"⏳ {text}", state="disabled")
    
    def _show_result_dialog(self, script_text: str):
        """Hiển thị dialog với kết quả kịch bản - Chunked lazy loading"""
        # Create top-level window
        dialog = ctk.CTkToplevel(self)
        dialog.title("Kết Quả Kịch Bản")
        dialog.geometry("700x600")
        dialog.transient(self)
        dialog.grab_set()
        
        # Header
        header = ctk.CTkLabel(
            dialog,
            text="✅ Kịch bản đã được tạo thành công!",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["success"]
        )
        header.pack(pady=SPACING["lg"])
        
        # Chunk configuration
        CHUNK_SIZE = 2000  # Characters per chunk
        chunks = []
        current_chunk_index = [0]  # Use list to allow modification in nested function
        
        # Split text into chunks
        total_length = len(script_text)
        for i in range(0, total_length, CHUNK_SIZE):
            chunks.append(script_text[i:i + CHUNK_SIZE])
        
        total_chunks = len(chunks)
        
        # Textarea with result
        result_text = ctk.CTkTextbox(
            dialog,
            fg_color=COLORS["background"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_primary"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            corner_radius=RADIUS["sm"],
            wrap="word"
        )
        result_text.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["md"])
        
        # Load first chunk immediately
        if chunks:
            result_text.insert("end", chunks[0])
            current_chunk_index[0] = 1
        
        # Scroll event handler for lazy loading
        def on_scroll(*args):
            """Load next chunk when scrolling near bottom"""
            if current_chunk_index[0] >= total_chunks:
                return  # All chunks loaded
            
            # Get scroll position (0.0 to 1.0)
            try:
                scroll_pos = result_text.yview()[1]  # Bottom position
                
                # If scrolled past 80%, load next chunk
                if scroll_pos > 0.8:
                    # Append next chunk
                    next_chunk = chunks[current_chunk_index[0]]
                    result_text.insert("end", next_chunk)
                    current_chunk_index[0] += 1
                    
                    # Update status
                    if current_chunk_index[0] < total_chunks:
                        status_label.configure(
                            text=f"📄 Đã tải {current_chunk_index[0]}/{total_chunks} phần"
                        )
                    else:
                        status_label.configure(text="✅ Đã tải toàn bộ nội dung")
            except:
                pass
        
        # Bind scroll event (both scrollbar and mousewheel)
        result_text.bind("<MouseWheel>", lambda e: dialog.after(100, on_scroll))
        result_text.bind("<Button-4>", lambda e: dialog.after(100, on_scroll))  # Linux scroll up
        result_text.bind("<Button-5>", lambda e: dialog.after(100, on_scroll))  # Linux scroll down
        
        # Status label
        word_count = len(script_text.split())
        char_count = len(script_text)
        
        if total_chunks > 1:
            status_text = f"📊 {word_count} từ | {char_count} ký tự | 📄 Đã tải 1/{total_chunks} phần"
        else:
            status_text = f"📊 {word_count} từ | {char_count} ký tự"
        
        status_label = ctk.CTkLabel(
            dialog,
            text=status_text,
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        )
        status_label.pack(pady=SPACING["xs"])
        
        # Buttons
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=SPACING["lg"], pady=SPACING["lg"])
        
        def copy_to_clipboard():
            """Copy FULL script to clipboard (not just visible text)"""
            dialog.clipboard_clear()
            dialog.clipboard_append(script_text)  # Use original variable, not textbox
            dialog.update()  # Required for clipboard to work
            
            # Show success feedback
            success_label = ctk.CTkLabel(
                btn_frame,
                text="✅ Đã copy toàn bộ vào clipboard!",
                font=(FONTS["primary"], FONT_SIZES["body_small"]),
                text_color=COLORS["success"]
            )
            success_label.pack(side="left", padx=SPACING["sm"])
            
            # Remove after 2s
            dialog.after(2000, success_label.destroy)
        
        
        def export_to_txt():
            """Export script to .txt file"""
            from datetime import datetime
            from pathlib import Path
            
            script_text = result_text.get("1.0", "end").strip()
            
            # Suggest filename with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            default_filename = f"script_{timestamp}.txt"
            
            # Open save dialog
            filepath = filedialog.asksaveasfilename(
                title="Xuất kịch bản",
                defaultextension=".txt",
                initialfile=default_filename,
                initialdir=str(Path(__file__).parent.parent.parent / "output" / "scripts"),
                filetypes=[("Tệp văn bản", "*.txt"), ("Tất cả tệp", "*.*")]
            )
            
            if filepath:
                try:
                    # Ensure output directory exists
                    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
                    
                    # Write file
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write(script_text)
                    
                    # Show success feedback
                    success_label = ctk.CTkLabel(
                        btn_frame,
                        text=f"✅ Đã lưu: {Path(filepath).name}",
                        font=(FONTS["primary"], FONT_SIZES["body_small"]),
                        text_color=COLORS["success"]
                    )
                    success_label.pack(pady=SPACING["xs"])
                    dialog.after(3000, success_label.destroy)
                    
                except Exception as e:
                    # Show error
                    error_label = ctk.CTkLabel(
                        btn_frame,
                        text=f"❌ Lỗi: {str(e)}",
                        font=(FONTS["primary"], FONT_SIZES["body_small"]),
                        text_color=COLORS["error"]
                    )
                    error_label.pack(pady=SPACING["xs"])
                    dialog.after(3000, error_label.destroy)
        
        # Copy button
        ctk.CTkButton(
            btn_frame,
            text="📋 Copy Kịch Bản",
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            corner_radius=RADIUS["lg"],
            height=48,
            command=copy_to_clipboard
        ).pack(side="left", fill="x", expand=True, padx=(0, SPACING["sm"]))
        
        # Export button
        ctk.CTkButton(
            btn_frame,
            text="💾 Xuất .txt",
            fg_color=COLORS["secondary"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            corner_radius=RADIUS["lg"],
            height=48,
            command=export_to_txt
        ).pack(side="left", fill="x", expand=True, padx=SPACING["xs"])
        
        # Close button
        ctk.CTkButton(
            btn_frame,
            text="Đóng",
            fg_color="transparent",
            hover_color=COLORS["surface_light"],
            text_color=COLORS["text_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            font=(FONTS["primary"], FONT_SIZES["button"]),
            corner_radius=RADIUS["lg"],
            height=48,
            command=dialog.destroy
        ).pack(side="right", fill="x", expand=True, padx=(SPACING["sm"], 0))
    
    def _show_error(self, message: str):
        """Hiển thị error dialog"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Lỗi")
        dialog.geometry("500x250")
        dialog.transient(self)
        dialog.grab_set()
        
        ctk.CTkLabel(
            dialog,
            text="❌ Có lỗi xảy ra",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["error"]
        ).pack(pady=SPACING["lg"])
        
        # Error message textbox
        error_text = ctk.CTkTextbox(
            dialog,
            fg_color=COLORS["background"],
            border_color=COLORS["error"],
            border_width=2,
            text_color=COLORS["text_primary"],
            font=(FONTS["primary"], FONT_SIZES["body"]),
            height=100,
            wrap="word"
        )
        error_text.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["md"])
        error_text.insert("1.0", message)
        
        ctk.CTkButton(
            dialog,
            text="Đóng",
            fg_color=COLORS["error"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            corner_radius=RADIUS["lg"],
            height=40,
            command=dialog.destroy
        ).pack(pady=SPACING["md"])
