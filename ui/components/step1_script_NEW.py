"""
STORY COOKER - Step 1: Script Tools UI
Giao diện menu chức năng xử lý kịch bản
"""
import customtkinter as ctk
from tkinter import filedialog
import threading
from config import COLORS, FONTS, FONT_SIZES, SPACING, RADIUS, PARAPHRASE_LEVELS, POV_OPTIONS, GENRES, EMOTIONS, ENDINGS, WORD_COUNT_RANGE
from core.script_engine import ScriptEngine
from core.youtube_transcript import extract_video_id, get_transcript


class Step1Script(ctk.CTkFrame):
    """
    Step 1: Script Tools với Button Menu
    
    3 Chức năng:
    - Làm mới kịch bản (Rewrite)
    - Sáng tạo mới (Create)
    - Lấy từ YouTube (Transcript)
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
        
        # Current view state
        self.current_view = "menu"  # "menu", "rewrite", "create", "youtube"
        
        # Container frames
        self.menu_frame = None
        self.rewrite_frame = None
        self.create_frame = None
        self.youtube_frame = None
        
        # Setup UI
        self._create_header()
        self._create_menu()
        self._create_rewrite_panel()
        self._create_create_panel()
        self._create_youtube_panel()
        
        # Show menu by default
        self._show_menu()
        
        self.pack(fill="both", expand=True, padx=SPACING["md"], pady=SPACING["md"])
    
    def _create_header(self):
        """Tạo header với title"""
        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.pack(fill="x", padx=SPACING["lg"], pady=(SPACING["lg"], SPACING get_md"]))
        
        title = ctk.CTkLabel(
            self.header,
            text="① TẠO KỊCH BẢN",
            font=(FONTS["primary"], FONT_SIZES["heading_1"], "bold"),
            text_color=COLORS["text_primary"]
        )
        title.pack(side="left")
        
        # Hint (will change based on current view)
        self.hint_label = ctk.CTkLabel(
            self.header,
            text="💡 Chọn chức năng bên dưới",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        )
        self.hint_label.pack(side="right")
    
    def _create_menu(self):
        """Tạo menu với 3 buttons"""
        self.menu_frame = ctk.CTkFrame(self, fg_color="transparent")
        
        # Title
        menu_title = ctk.CTkLabel(
            self.menu_frame,
            text="Chọn chức năng:",
            font=(FONTS["primary"], FONT_SIZES["heading_2"], "bold"),
            text_color=COLORS["text_primary"]
        )
        menu_title.pack(pady=(SPACING["xl"], SPACING["md"]))
        
        # Buttons container
        buttons_container = ctk.CTkFrame(self.menu_frame, fg_color="transparent")
        buttons_container.pack(fill="both", expand=True, padx=SPACING["2xl"], pady=SPACING["xl"])
        
        # Button 1: Rewrite
        btn_rewrite = ctk.CTkButton(
            buttons_container,
            text="📝 Làm Mới Kịch Bản\n\nViết lại kịch bản cũ để tránh bản quyền",
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            corner_radius=RADIUS["lg"],
            height=100,
            command=lambda: self._show_panel("rewrite")
        )
        btn_rewrite.pack(fill="x", pady=SPACING["md"])
        
        # Button 2: Create
        btn_create = ctk.CTkButton(
            buttons_container,
            text="🎨 Sáng Tạo Kịch Bản Mới\n\nTạo kịch bản từ ý tưởng của bạn",
            fg_color=COLORS["secondary"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            corner_radius=RADIUS["lg"],
            height=100,
            command=lambda: self._show_panel("create")
        )
        btn_create.pack(fill="x", pady=SPACING["md"])
        
        # Button 3: YouTube
        btn_youtube = ctk.CTkButton(
            buttons_container,
            text="🎬 Lấy Từ YouTube\n\nTrích xuất phụ đề từ video YouTube",
            fg_color=COLORS["success"],
            hover_color=COLORS["primary_hover"],
            text_color="#FFFFFF",
            font=(FONTS["primary"], FONT_SIZES["button"], "bold"),
            corner_radius=RADIUS["lg"],
            height=100,
            command=lambda: self._show_panel("youtube")
        )
        btn_youtube.pack(fill="x", pady=SPACING["md"])
    
    def _show_menu(self):
        """Hiện menu, ẩn tất cả panels"""
        self.current_view = "menu"
        self.hint_label.configure(text="💡 Chọn chức năng bên dưới")
        
        # Hide all panels
        if self.rewrite_frame:
            self.rewrite_frame.pack_forget()
        if self.create_frame:
            self.create_frame.pack_forget()
        if self.youtube_frame:
            self.youtube_frame.pack_forget()
        
        # Show menu
        if self.menu_frame:
            self.menu_frame.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["md"])
    
    def _show_panel(self, panel_name: str):
        """
        Hiện panel chỉ định, ẩn tất cả panels khác
        
        Args:
            panel_name: "rewrite", "create", "youtube"
        """
        self.current_view = panel_name
        
        # Update hint
        hints = {
            "rewrite": "💡 Viết lại kịch bản để tránh bản quyền",
            "create": "💡 Kịch bản tốt: 500-1000 từ, nhiều đối thoại",
            "youtube": "💡 Video cần có phụ đề Tiếng Việt hoặc English"
        }
        self.hint_label.configure(text=hints.get(panel_name, ""))
        
        # Hide menu
        self.menu_frame.pack_forget()
        
        # Hide all panels
        self.rewrite_frame.pack_forget()
        self.create_frame.pack_forget()
        self.youtube_frame.pack_forget()
        
        # Show selected panel
        if panel_name == "rewrite":
            self.rewrite_frame.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["md"])
        elif panel_name == "create":
            self.create_frame.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["md"])
        elif panel_name == "youtube":
            self.youtube_frame.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["md"])
    
    # NOTE: The rest of the methods (_create_rewrite_panel, _create_create_panel, etc.) 
    # will keep the same implementation from the old tabs,
    # just need to add a "← Quay lại" button at the top of each panel
    
    # I'll continue implementation in the next file update...
