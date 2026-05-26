import customtkinter as ctk
import threading
import os
import webbrowser
from typing import Dict
from PIL import Image
import requests
from io import BytesIO

from config import COLORS, FONTS, FONT_SIZES, SPACING, RADIUS, OUTPUT_DIR
from core.bilibili_scraper import BilibiliScraper

class ToolBilibili(ctk.CTkFrame):
    """
    Bilibili Scraper Tool UI
    Allows searching and downloading videos from Bilibili using yt-dlp.
    """
    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window
        
        # Initialize Core
        self.download_dir = os.path.join(OUTPUT_DIR, "downloads", "bilibili")
        os.makedirs(self.download_dir, exist_ok=True)
        self.scraper = BilibiliScraper(self.download_dir)
        
        self.is_searching = False
        self.current_results = []
        self.current_keyword = ""
        self.current_page = 1
        
        # Image Cache to avoid redownloading active thumbnails
        self.image_cache = {}
        
        # UI Layout
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self._create_header()
        self._create_search_area()
        self._create_results_area()
        
    def _create_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=SPACING["lg"], pady=(SPACING["lg"], 0))
        
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(side="left")
        
        ctk.CTkLabel(
            title_frame,
            text="📺 CÔNG CỤ BILIBILI",
            font=(FONTS["primary"], 24, "bold"),
            text_color=COLORS["primary"]
        ).pack(anchor="w")
        
        ctk.CTkLabel(
            title_frame,
            text="Tìm kiếm và tải video nguyên gốc làm tư liệu (hỗ trợ yt-dlp)",
            font=(FONTS["primary"], FONT_SIZES["body_small"]),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w", pady=(2, 0))
        
        # Open Downloads Button
        ctk.CTkButton(
            header,
            text="📂 Mở Thư mục Tải về",
            fg_color=COLORS["surface_light"],
            hover_color=COLORS["primary"],
            text_color=COLORS["text_primary"],
            font=(FONTS["primary"], 12, "bold"),
            height=36,
            command=lambda: os.startfile(self.download_dir) if os.name == 'nt' else None
        ).pack(side="right", pady=SPACING["sm"])

    def _create_search_area(self):
        search_frame = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=RADIUS["lg"])
        search_frame.grid(row=1, column=0, sticky="ew", padx=SPACING["lg"], pady=SPACING["md"])
        
        inner = ctk.CTkFrame(search_frame, fg_color="transparent")
        inner.pack(padx=20, pady=20, fill="x")
        
        self.search_input = ctk.CTkEntry(
            inner,
            placeholder_text="Nhập từ khóa tìm kiếm (vd: cooking, vlog, animation...)",
            height=48,
            font=(FONTS["primary"], 14),
            border_color=COLORS["border"],
            border_width=2,
            corner_radius=RADIUS["md"]
        )
        self.search_input.pack(side="left", fill="x", expand=True, padx=(0, SPACING["md"]))
        self.search_input.bind("<Return>", lambda e: self._perform_search())
        
        self.search_btn = ctk.CTkButton(
            inner,
            text="🔍 Tìm Kiếm",
            height=48,
            width=120,
            font=(FONTS["primary"], 14, "bold"),
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            corner_radius=RADIUS["md"],
            command=self._perform_search
        )
        self.search_btn.pack(side="right")
        
    def _create_results_area(self):
        # Results container with scroll
        self.results_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=COLORS["background"],
            corner_radius=RADIUS["lg"]
        )
        self.results_scroll.grid(row=2, column=0, sticky="nsew", padx=SPACING["lg"], pady=(0, SPACING["lg"]))
        
        # Inner wrapper to hold rows
        self.results_container = ctk.CTkFrame(self.results_scroll, fg_color="transparent")
        self.results_container.pack(fill="both", expand=True)
        
        self.status_label = ctk.CTkLabel(
            self.results_container,
            text="Nhập từ khóa bên trên để bắt đầu tìm kiếm",
            font=(FONTS["primary"], 14),
            text_color=COLORS["text_secondary"]
        )
        self.status_label.pack(pady=40)
        
    def _set_status(self, msg: str, is_error=False):
        # Clear existing
        for widget in self.results_container.winfo_children():
            widget.destroy()
            
        color = COLORS["error"] if is_error else COLORS["text_secondary"]
        self.status_label = ctk.CTkLabel(
            self.results_container,
            text=msg,
            font=(FONTS["primary"], 14),
            text_color=color
        )
        self.status_label.pack(pady=40)
        
    def _perform_search(self, is_load_more=False):
        if not is_load_more:
            self.current_keyword = self.search_input.get().strip()
            self.current_page = 1
            self.current_results = []
            
        if not self.current_keyword or self.is_searching:
            return
            
        self.is_searching = True
        
        if is_load_more:
            # Change the load more button text if it exists
            if hasattr(self, 'load_more_btn') and self.load_more_btn.winfo_exists():
                self.load_more_btn.configure(text="⏳ Đang tải...", state="disabled")
        else:
            self.search_btn.configure(text="⏳ Đang tìm", state="disabled")
            self._set_status("Đang lấy kết quả từ Bilibili...")
        
        def task():
            try:
                data = self.scraper.search_videos(self.current_keyword, page=self.current_page, page_size=20)
                new_videos = data.get('videos', [])
                self.current_results.extend(new_videos)
                
                # Update UI in main thread
                self.after(0, lambda: self._render_results(append_only=is_load_more, new_items=new_videos))
            except Exception as e:
                if not is_load_more:
                    self.after(0, lambda: self._set_status(f"Lỗi: {str(e)}", is_error=True))
                # For load more error, we could show a toast or just reset button
            finally:
                self.after(0, lambda: self._reset_search_state(is_load_more))
                
        threading.Thread(target=task, daemon=True).start()
        
    def _reset_search_state(self, is_load_more):
        self.is_searching = False
        if not is_load_more:
            self.search_btn.configure(text="🔍 Tìm Kiếm", state="normal")
        elif hasattr(self, 'load_more_btn') and self.load_more_btn.winfo_exists():
            self.load_more_btn.configure(text="⬇️ Xem Thêm", state="normal")
        
    def _render_results(self, append_only=False, new_items=None):
        if not append_only:
            # Clear container
            for widget in self.results_container.winfo_children():
                widget.destroy()
                
            if not self.current_results:
                self._set_status("Không tìm thấy kết quả nào. Hãy thử từ khóa khác.")
                return
                
            # Top info row
            self.info_row = ctk.CTkFrame(self.results_container, fg_color="transparent")
            self.info_row.pack(fill="x", padx=10, pady=(10, 20))
            
            self.count_label = ctk.CTkLabel(
                self.info_row,
                text=f"Đang hiển thị {len(self.current_results)} kết quả",
                font=(FONTS["primary"], 12, "bold"),
                text_color=COLORS["text_secondary"]
            )
            self.count_label.pack(side="left")
            
            items_to_render = self.current_results
        else:
            # Update count
            if hasattr(self, 'count_label') and self.count_label.winfo_exists():
                self.count_label.configure(text=f"Đang hiển thị {len(self.current_results)} kết quả")
                
            # Remove the old Load More button before appending
            if hasattr(self, 'load_more_btn') and self.load_more_btn.winfo_exists():
                self.load_more_btn.destroy()
                
            items_to_render = new_items or []
            
        # Render cards
        start_idx = len(self.current_results) - len(items_to_render)
        for i, video in enumerate(items_to_render):
            self._create_video_card(video, start_idx + i)
            
        # Add a new Load More button at the bottom
        if self.current_results:
            self.load_more_btn = ctk.CTkButton(
                self.results_container,
                text="⬇️ Xem Thêm",
                height=40,
                width=200,
                font=(FONTS["primary"], 14, "bold"),
                fg_color=COLORS["surface_light"],
                hover_color=COLORS["primary"],
                text_color=COLORS["text_primary"],
                corner_radius=RADIUS["md"],
                command=self._load_next_page
            )
            self.load_more_btn.pack(pady=(20, 40))

    def _load_next_page(self):
        if self.is_searching: return
        self.current_page += 1
        self._perform_search(is_load_more=True)
            
    def _create_video_card(self, video: Dict, index: int):
        card = ctk.CTkFrame(
            self.results_container,
            fg_color=COLORS["surface"],
            corner_radius=RADIUS["md"],
            border_width=1,
            border_color=COLORS["border"]
        )
        card.pack(fill="x", padx=10, pady=10)
        
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", padx=15, pady=15)
        
        # Thumbnail placeholder / badge
        thumb_f = ctk.CTkFrame(inner, width=120, height=80, fg_color=COLORS["surface_light"], corner_radius=RADIUS["md"])
        thumb_f.pack(side="left", padx=(0, 15))
        thumb_f.pack_propagate(False)
        
        thumb_lbl = ctk.CTkLabel(thumb_f, text="📺", font=(FONTS["primary"], 32))
        thumb_lbl.pack(expand=True)
        
        # Async image load
        def load_image():
            img_url = video.get('thumbnail', '')
            if not img_url: return
            
            try:
                if img_url in self.image_cache:
                    img = self.image_cache[img_url]
                else:
                    response = requests.get(img_url, timeout=5)
                    response.raise_for_status()
                    img_data = Image.open(BytesIO(response.content))
                    
                    # Crop/resize to fit 120x80 while maintaining aspect ratio
                    # Simple resize for now
                    img_data = img_data.resize((120, 80), Image.Resampling.LANCZOS)
                    img = ctk.CTkImage(light_image=img_data, dark_image=img_data, size=(120, 80))
                    self.image_cache[img_url] = img
                
                # Update UI
                if thumb_lbl.winfo_exists():
                    self.after(0, lambda: thumb_lbl.configure(image=img, text=""))
            except Exception as e:
                pass # Fallback to emoji
                
        threading.Thread(target=load_image, daemon=True).start()
        
        # Info
        info_f = ctk.CTkFrame(inner, fg_color="transparent")
        info_f.pack(side="left", fill="both", expand=True)
        
        ctk.CTkLabel(
            info_f,
            text=video['title'],
            font=(FONTS["primary"], 14, "bold"),
            text_color=COLORS["text_primary"],
            wraplength=400,
            justify="left"
        ).pack(anchor="w")
        
        meta_text = f"👤 {video['author']}   ⏱️ {video['duration']}   👁️ {video['views']}"
        ctk.CTkLabel(
            info_f,
            text=meta_text,
            font=(FONTS["primary"], 12),
            text_color=COLORS["text_secondary"]
        ).pack(anchor="w", pady=(4, 0))
        
        # Link Label
        url_lbl = ctk.CTkLabel(
            info_f,
            text=video['url'],
            font=(FONTS["primary"], 10, "underline"),
            text_color=COLORS["primary"],
            cursor="hand2"
        )
        url_lbl.pack(anchor="w", pady=(2, 0))
        url_lbl.bind("<Button-1>", lambda e, url=video['url']: webbrowser.open(url))
        
        # Action Area
        action_f = ctk.CTkFrame(inner, fg_color="transparent", width=150)
        action_f.pack(side="right", fill="y", padx=(10, 0))
        
        # Status Label inside action frame
        status_lbl = ctk.CTkLabel(action_f, text="", font=(FONTS["primary"], 10), text_color=COLORS["text_secondary"])
        status_lbl.pack(pady=(0, 5))
        
        # Setup specific download context for this card
        dl_btn = ctk.CTkButton(
            action_f,
            text="⬇️ Tải Video",
            width=100,
            height=32,
            font=(FONTS["primary"], 12, "bold"),
            fg_color=COLORS["secondary"],
            hover_color=COLORS["primary_hover"],
            corner_radius=RADIUS["md"]
        )
        dl_btn.pack()
        
        prog_bar = ctk.CTkProgressBar(action_f, width=100, height=6, progress_color=COLORS["success"])
        prog_bar.set(0)
        
        # Assign command after creation to capture the changing UI elements
        dl_btn.configure(command=lambda: self._start_download(video, dl_btn, prog_bar, status_lbl))

    def _start_download(self, video: Dict, btn: ctk.CTkButton, prog: ctk.CTkProgressBar, status: ctk.CTkLabel):
        btn.configure(state="disabled", text="⏳ Đang chuẩn bị")
        prog.pack(pady=(8, 0))
        prog.set(0)
        status.configure(text="Khởi tạo yt-dlp...")
        
        def download_task():
            try:
                def progress_cb(pct, text):
                    self.after(0, lambda p=pct, t=text: self._update_progress(p, t, prog, status))
                    
                final_path = self.scraper.download_video(video['bvid'], video['url'], on_progress=progress_cb)
                
                self.after(0, lambda: self._on_download_complete(final_path, btn, prog, status))
            except Exception as e:
                self.after(0, lambda: self._on_download_error(str(e), btn, prog, status))
                
        threading.Thread(target=download_task, daemon=True).start()

    def _update_progress(self, pct: float, text: str, prog: ctk.CTkProgressBar, status: ctk.CTkLabel):
        prog.set(pct / 100.0)
        status.configure(text=text)
        
    def _on_download_complete(self, final_path: str, btn: ctk.CTkButton, prog: ctk.CTkProgressBar, status: ctk.CTkLabel):
        prog.set(1.0)
        status.configure(text="✅ Tải thành công", text_color=COLORS["success"])
        btn.configure(text="📂 Mở File", state="normal", fg_color=COLORS["success"], command=lambda: os.startfile(final_path) if os.name == 'nt' else None)
        
    def _on_download_error(self, err_msg: str, btn: ctk.CTkButton, prog: ctk.CTkProgressBar, status: ctk.CTkLabel):
        status.configure(text="❌ Lỗi tải xuống", text_color=COLORS["error"])
        btn.configure(text="🔄 Tải Lại", state="normal", fg_color=COLORS["error"])
        prog.pack_forget()

    def update_data(self):
        """Called automatically by MainWindow when this tab is selected"""
        pass
