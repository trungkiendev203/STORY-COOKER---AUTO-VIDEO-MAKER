import customtkinter as ctk
import threading
import time
import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional
from config import COLORS, FONTS, FONT_SIZES, SPACING, RADIUS, OUTPUT_DIR
from storage.sqlite_store import SQLiteStore
from orchestrator.project_manager import ProjectManager
from memory.memory_layer import MemoryLayer
from memory.snapshot_manager import SnapshotManager
from script.script_engine import ScriptEngine
from script.prompt_compiler import PromptCompiler
from orchestrator.orchestrator import Orchestrator
from render.veo_client import VeoClient
from render.render_queue import RenderQueue
from media.video_stitcher import VideoStitcher

class Step3VeoStudio(ctk.CTkFrame):
    """
    Step 3: AI Video Studio Orchestration
    - Project / Memory / Episode / Scene management
    """
    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window
        
        # Initialize Backend
        self.store = SQLiteStore()
        self.pm = ProjectManager(self.store)
        self.ml = MemoryLayer(self.store)
        self.sm = SnapshotManager(self.store, self.ml)
        self.se = ScriptEngine()
        self.pc = PromptCompiler()
        self.orchestrator = Orchestrator(self.pm, self.sm, self.se, self.pc)
        
        self.client = VeoClient()
        self.queue = RenderQueue(self.store, self.client)
        self.stitcher = VideoStitcher()
        self.queue.start()

        self.current_project_id = None
        self.current_episode_id = None
        self.final_video_path = None
        self.is_auto_processing = False
        self.is_stitching = False
        self.aspect_ratio_var = ctk.StringVar(value="16:9")

        # Layout
        self.grid_columnconfigure(0, weight=2) # Left: Project/Memory
        self.grid_columnconfigure(1, weight=5) # Right: Scene Grid
        self.grid_rowconfigure(0, weight=1)

        self._create_sidebar()
        self._create_main_area()

    def _create_sidebar(self):
        sidebar = ctk.CTkFrame(self, fg_color=COLORS["sidebar_bg"], corner_radius=RADIUS["lg"])
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, SPACING["md"]))
        
        container = ctk.CTkScrollableFrame(sidebar, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=SPACING["md"], pady=SPACING["md"])

        logo_label = ctk.CTkLabel(container, text="🎬 VEO STUDIO", font=(FONTS["primary"], 24, "bold"), text_color=COLORS["primary"])
        logo_label.pack(anchor="w", pady=(0, SPACING["lg"]))

        # Section: Project Management
        ctk.CTkLabel(container, text="DỰ ÁN HIỆN TẠI", font=(FONTS["primary"], 12, "bold"), text_color=COLORS["text_secondary"]).pack(anchor="w")
        
        self.project_selector = ctk.CTkOptionMenu(
            container, 
            values=["Đang Tải..."], 
            command=self._on_project_select,
            fg_color=COLORS["surface"],
            button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"]
        )
        self.project_selector.pack(fill="x", pady=(SPACING["xs"], SPACING["lg"]))
        
        # New Project Section
        new_proj_frame = ctk.CTkFrame(container, fg_color=COLORS["surface_light"], corner_radius=RADIUS["md"])
        new_proj_frame.pack(fill="x", pady=(0, SPACING["xl"]))
        
        sub_p = ctk.CTkFrame(new_proj_frame, fg_color="transparent")
        sub_p.pack(padx=12, pady=12, fill="both")
        
        ctk.CTkLabel(sub_p, text="Tạo Project mới", font=(FONTS["primary"], 13, "bold"), text_color=COLORS["text_primary"]).pack(anchor="w")
        self.new_proj_name = ctk.CTkEntry(sub_p, placeholder_text="Tên dự án...", height=32, border_color=COLORS["border"])
        self.new_proj_name.pack(fill="x", pady=(SPACING["sm"], SPACING["xs"]))
        
        # Aspect Ratio & Style
        ctk.CTkLabel(sub_p, text="Khung hình & Phong cách", font=(FONTS["primary"], 10), text_color=COLORS["text_secondary"]).pack(anchor="w")
        
        ar_frame = ctk.CTkFrame(sub_p, fg_color="transparent")
        ar_frame.pack(fill="x", pady=SPACING["xs"])
        ctk.CTkRadioButton(ar_frame, text="16:9", variable=self.aspect_ratio_var, value="16:9", font=(FONTS["primary"], 11)).pack(side="left")
        ctk.CTkRadioButton(ar_frame, text="9:16", variable=self.aspect_ratio_var, value="9:16", font=(FONTS["primary"], 11)).pack(side="left", padx=10)
        
        styles = self.pm.get_video_styles()
        self.style_ids = [s["id"] for s in styles]
        self.style_names = [s["name"] for s in styles]
        self.style_selector = ctk.CTkOptionMenu(sub_p, values=self.style_names, height=28, font=(FONTS["primary"], 11))
        self.style_selector.pack(fill="x", pady=SPACING["xs"])
        
        ctk.CTkButton(sub_p, text="+ Create", height=32, font=(FONTS["primary"], 12, "bold"), fg_color=COLORS["primary"], command=self._create_new_project).pack(fill="x", pady=(SPACING["sm"], 0))

        # DNA / Config
        ctk.CTkLabel(container, text="CẤU HÌNH AI & DNA", font=(FONTS["primary"], 12, "bold"), text_color=COLORS["text_secondary"]).pack(anchor="w")
        
        self.advanced_mode = ctk.BooleanVar(value=False)
        self.adv_switch = ctk.CTkSwitch(container, text="Chế độ Nâng cao", variable=self.advanced_mode, command=self._toggle_advanced, progress_color=COLORS["primary"])
        self.adv_switch.pack(anchor="w", pady=SPACING["sm"])

        self.dna_panel = ctk.CTkFrame(container, fg_color="transparent")
        
        ctk.CTkLabel(self.dna_panel, text="DNA Nhân vật:", font=(FONTS["primary"], 10), text_color=COLORS["text_secondary"]).pack(anchor="w")
        self.char_dna_text = ctk.CTkTextbox(self.dna_panel, height=80, font=(FONTS["primary"], 11), border_color=COLORS["border"], border_width=1)
        self.char_dna_text.pack(fill="x", pady=SPACING["xs"])

        ctk.CTkLabel(self.dna_panel, text="DNA Phong cách:", font=(FONTS["primary"], 10), text_color=COLORS["text_secondary"]).pack(anchor="w")
        self.style_dna_text = ctk.CTkTextbox(self.dna_panel, height=60, font=(FONTS["primary"], 11), border_color=COLORS["border"], border_width=1)
        self.style_dna_text.pack(fill="x", pady=SPACING["xs"])

        self.save_mem_btn = ctk.CTkButton(self.dna_panel, text="💾 Lưu DNA", height=28, fg_color=COLORS["surface_light"], command=self._save_memory)
        self.save_mem_btn.pack(fill="x", pady=(SPACING["sm"], SPACING["md"]))

        # Episode Idea
        ctk.CTkLabel(container, text="💡 Ý tưởng tập mới:", font=(FONTS["primary"], FONT_SIZES["body"], "bold")).pack(anchor="w", pady=(SPACING["xl"], 0))
        self.idea_text = ctk.CTkTextbox(container, height=100)
        self.idea_text.pack(fill="x", pady=SPACING["xs"])

        self.run_btn = ctk.CTkButton(container, text="🚀 Sinh Episode", height=48, fg_color=COLORS["success"], command=self._run_pipeline)
        self.run_btn.pack(fill="x", pady=SPACING["md"])

        self._refresh_project_list()

    def _create_main_area(self):
        self.main_area = ctk.CTkFrame(self, fg_color=COLORS["background"], corner_radius=RADIUS["lg"])
        self.main_area.grid(row=0, column=1, sticky="nsew")
        
        # Master Control Header
        header = ctk.CTkFrame(self.main_area, fg_color=COLORS["surface"], corner_radius=RADIUS["lg"])
        header.pack(fill="x", padx=SPACING["md"], pady=SPACING["md"])
        
        h_inner = ctk.CTkFrame(header, fg_color="transparent")
        h_inner.pack(padx=20, pady=20, fill="x")
        
        ctk.CTkLabel(h_inner, text="🎬 Rendering Workspace", font=(FONTS["primary"], 18, "bold")).pack(side="left")
        
        # Global Progress (Right aligned)
        self.progress_frame = ctk.CTkFrame(h_inner, fg_color="transparent")
        self.progress_frame.pack(side="right", fill="y")
        
        self.global_status_lbl = ctk.CTkLabel(self.progress_frame, text="Ready", font=(FONTS["primary"], 12), text_color=COLORS["text_secondary"])
        self.global_status_lbl.pack(side="left", padx=SPACING["md"])
        
        self.global_progress = ctk.CTkProgressBar(self.progress_frame, width=200, height=8, progress_color=COLORS["primary"])
        self.global_progress.pack(side="left", pady=10)
        self.global_progress.set(0)
        self.progress_frame.pack_forget()

        self.scene_scroll = ctk.CTkScrollableFrame(self.main_area, fg_color="transparent")
        self.scene_scroll.pack(fill="both", expand=True, padx=SPACING["md"], pady=(0, SPACING["md"]))
        
        # Inner frame for actual content to avoid destroying internal scrollable machinery
        self.scene_container = ctk.CTkFrame(self.scene_scroll, fg_color="transparent")
        self.scene_container.pack(fill="x")
        
        self._update_scene_grid([])

    def _toggle_advanced(self):
        if self.advanced_mode.get():
            self.dna_panel.pack(fill="x", pady=SPACING["sm"], before=self.idea_text)
        else:
            self.dna_panel.pack_forget()

    def _on_project_select(self, name):
        projects = self.pm.get_project_list()
        project = next((p for p in projects if p['name'] == name), None)
        if project:
            self.current_project_id = project['id']
            # Load Memory for display
            mem = self.ml.get_memory(self.current_project_id)
            self.char_dna_text.delete("1.0", "end")
            self.char_dna_text.insert("1.0", str(mem.get('character_dna', '') or ''))
            self.style_dna_text.delete("1.0", "end")
            self.style_dna_text.insert("1.0", str(mem.get('style_dna', '') or ''))
            
            # Check Lock Status
            ep_count = self.store.get_episode_count(self.current_project_id)
            if ep_count > 0:
                self.save_mem_btn.configure(state="disabled", text="🔒 Project đã khóa")
                self.char_dna_text.configure(state="disabled")
                self.style_dna_text.configure(state="disabled")
            else:
                self.save_mem_btn.configure(state="normal", text="💾 Lưu DNA")
                self.char_dna_text.configure(state="normal")
                self.style_dna_text.configure(state="normal")

    def _create_new_project(self):
        name = self.new_proj_name.get().strip()
        if not name: return
        
        aspect_ratio = self.aspect_ratio_var.get()
        
        # Get selected video style ID from the name
        style_name = self.style_selector.get()
        style_idx = self.style_names.index(style_name) if style_name in self.style_names else 0
        video_style = self.style_ids[style_idx]
        
        pid = self.pm.create_project(name, aspect_ratio, video_style)
        self.new_proj_name.delete(0, "end")
        self._refresh_project_list()
        self.project_selector.set(name)
        self._on_project_select(name)

    def _save_memory(self):
        if not self.current_project_id: return
        try:
            self.pm.update_memory(
                self.current_project_id,
                self.char_dna_text.get("1.0", "end").strip(),
                "", # env
                self.style_dna_text.get("1.0", "end").strip()
            )
            print("✅ Memory Saved")
        except ValueError as e:
            print(f"❌ {e}")

    def _run_pipeline(self):
        if not self.current_project_id:
            self.global_status_lbl.configure(text="⚠️ Hãy chọn hoặc tạo Project trước!", text_color="orange")
            self.progress_frame.pack(fill="x", padx=SPACING["md"], pady=(SPACING["md"], 0))
            return
        idea = self.idea_text.get("1.0", "end").strip()
        if not idea:
            self.global_status_lbl.configure(text="⚠️ Hãy nhập ý tưởng tập phim!", text_color="orange")
            self.progress_frame.pack(fill="x", padx=SPACING["md"], pady=(SPACING["md"], 0))
            return

        self.is_auto_processing = True
        self.is_stitching = False
        self.run_btn.configure(state="disabled", text="⏳ Đang tự động xử lý...")
        self.progress_frame.pack(fill="x", padx=SPACING["md"], pady=(SPACING["md"], 0))
        self.global_status_lbl.configure(text="Đang phân tích kịch bản...")
        self.global_progress.set(0)
        
        def task():
            try:
                eid = self.orchestrator.run_full_pipeline(self.current_project_id, idea, "Tập phim mới")
                self.current_episode_id = eid
                self.after(0, lambda: self._on_pipeline_done(eid))
            except Exception as e:
                error_msg = f"❌ Lỗi: {str(e)}"
                def show_error():
                    self.global_status_lbl.configure(text=error_msg, text_color="red")
                    self.run_btn.configure(state="normal", text="🚀 Thử lại")
                    print(error_msg)
                self.after(0, show_error)

        threading.Thread(target=task, daemon=True).start()

    def _refresh_scenes(self):
        if not self.current_episode_id: return
        scenes = self.store.get_scenes_by_episode(self.current_episode_id)
        self._update_scene_grid(scenes)
        
        is_active = any(s['status'] in ['pending', 'rendering', 'retrying'] for s in scenes)
        
        # Auto-stitch check
        if self.is_auto_processing and not is_active and scenes:
            if all(s['status'] == 'completed' for s in scenes):
                if not self.is_stitching:
                    self.is_stitching = True
                    self.after(500, self._on_stitch_click)
        
        if is_active:
            self.after(3000, self._refresh_scenes)

    def _update_scene_grid(self, scenes: List[Dict]):
        for widget in self.scene_container.winfo_children():
            widget.destroy()

        if not scenes:
            ctk.CTkLabel(self.scene_container, text="Chưa có cảnh phim nào. Hãy nhập ý tưởng và sinh tập mới!").pack(pady=100)
            return

        # Update Global Progress
        if scenes and self.is_auto_processing:
            done = len([s for s in scenes if s['status'] == 'completed'])
            total = len(scenes)
            self.global_progress.set(done / total)
            self.global_status_lbl.configure(text=f"Tiến độ: {done}/{total} cảnh đã render")

        # If all scenes are completed, show the Stitch panel
        if all(s['status'] == 'completed' for s in scenes) and scenes:
            self._show_stitch_panel()

        for i, scene in enumerate(scenes):
            card = ctk.CTkFrame(self.scene_container, fg_color=COLORS["surface"], corner_radius=RADIUS["lg"], border_width=1, border_color=COLORS["border"])
            card.pack(fill="x", pady=SPACING["sm"])
            
            # Content layout
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="both", padx=15, pady=12)
            
            # Left side: Icon or Placeholder for "Clip"
            icon_f = ctk.CTkFrame(inner, width=80, height=60, fg_color=COLORS["surface_light"], corner_radius=RADIUS["md"])
            icon_f.pack(side="left", padx=(0, 15))
            icon_f.pack_propagate(False)
            ctk.CTkLabel(icon_f, text="🎞️", font=(FONTS["primary"], 24)).pack(expand=True)
            
            # Center: Information
            info_f = ctk.CTkFrame(inner, fg_color="transparent")
            info_f.pack(side="left", fill="both", expand=True)
            
            title_line = ctk.CTkFrame(info_f, fg_color="transparent")
            title_line.pack(fill="x")
            
            ctk.CTkLabel(title_line, text=f"Scene {i+1}", font=(FONTS["primary"], 14, "bold"), text_color=COLORS["text_primary"]).pack(side="left")
            ctk.CTkLabel(title_line, text=f"v{str(scene.get('attempt_count', 1)) or '1'}", font=(FONTS["primary"], 10), text_color=COLORS["text_secondary"]).pack(side="left", padx=8)
            
            content = ctk.CTkLabel(info_f, text=str(scene.get('narration', '')) or '', wraplength=500, justify="left", font=(FONTS["primary"], 12), text_color=COLORS["text_secondary"])
            content.pack(fill="x", anchor="w", pady=2)
            
            # Right side: Status & Actions
            action_f = ctk.CTkFrame(inner, fg_color="transparent")
            action_f.pack(side="right", fill="y", padx=(10, 0))
            
            status_map = {
                'pending': ('⏳ Pending', COLORS["text_secondary"]),
                'rendering': ('🎬 Rendering', COLORS["secondary"]),
                'completed': ('✅ Done', COLORS["success"]),
                'failed': ('❌ Failed', COLORS["error"]),
                'retrying': ('🔄 Retry', COLORS["warning"])
            }
            raw_status = scene.get('status') or 'pending'
            status_text, status_color = status_map.get(raw_status, (raw_status, COLORS["text_secondary"]))
            
            ctk.CTkLabel(action_f, text=status_text, text_color=status_color, font=(FONTS["primary"], 11, "bold")).pack(pady=(0, 5))
            
            if scene['status'] in ['completed', 'failed']:
                ctk.CTkButton(
                    action_f, 
                    text="Render", 
                    width=70, 
                    height=24, 
                    fg_color=COLORS["surface_light"],
                    hover_color=COLORS["primary"],
                    font=(FONTS["primary"], 11),
                    command=lambda s=scene: self._re_render_scene(s)
                ).pack()

    def _re_render_scene(self, scene: Dict):
        # Increment version and reset status
        new_attempt = scene.get('attempt_count', 1) + 1
        self.store.upsert_scene(scene['id'], scene['episode_id'], scene['scene_index'], {
            "status": "pending",
            "attempt_count": new_attempt
        })
        self._refresh_scenes()

    def _on_pipeline_done(self, eid):
        # In auto mode, we don't enable the run button yet, we wait for stitching
        if not self.is_auto_processing:
            self.run_btn.configure(state="normal", text="🚀 Sinh Episode")
        
        self.main_window.data["current_episode_id"] = eid
        self.idea_text.delete("1.0", "end")
        self._refresh_scenes()

    def _show_stitch_panel(self):
        """Hiển thị bảng điều khiển ghép video tại vị trí thích hợp"""
        if hasattr(self, 'stitch_panel') and self.stitch_panel.winfo_exists():
            self.stitch_panel.destroy()
            
        self.stitch_panel = ctk.CTkFrame(self.scene_container, fg_color=COLORS["success"], corner_radius=RADIUS["md"])
        
        # Pack at the top
        children = [c for c in self.scene_container.winfo_children() if c.winfo_manager() == 'pack' and c != self.stitch_panel]
        if children:
            self.stitch_panel.pack(fill="x", pady=(0, SPACING["md"]), before=children[0])
        else:
            self.stitch_panel.pack(fill="x", pady=(0, SPACING["md"]))
        
        inner = ctk.CTkFrame(self.stitch_panel, fg_color="transparent")
        inner.pack(padx=SPACING["md"], pady=SPACING["sm"], fill="x")
        
        ctk.CTkLabel(inner, text="✅ Tất cả cảnh quay đã sẵn sàng để ghép video!", font=(FONTS["primary"], FONT_SIZES["body"], "bold"), text_color="white").pack(side="left")
        
        self.stitch_btn = ctk.CTkButton(
            inner, 
            text="🎬 Ghép & Tạo Video Cuối Cùng", 
            fg_color="white", 
            text_color=COLORS["success"],
            hover_color=COLORS["background"],
            font=(FONTS["primary"], FONT_SIZES["body_small"], "bold"),
            command=self._on_stitch_click
        )
        self.stitch_btn.pack(side="right")
        
        # Progress bar (hidden initially)
        self.stitch_progress = ctk.CTkProgressBar(self.stitch_panel, mode="indeterminate", progress_color="white", fg_color=COLORS["success"])
        self.stitch_progress.pack(fill="x", padx=SPACING["md"], pady=(0, SPACING["sm"]))
        self.stitch_progress.pack_forget()

    def _on_stitch_click(self):
        if not self.current_episode_id: return

        self.stitch_btn.configure(state="disabled", text="⏳ Đang ghép video...")
        if self.is_auto_processing:
            self.global_status_lbl.configure(text="Đang ghép nối video cuối cùng...")
            
        self.stitch_progress.pack(fill="x", padx=SPACING["md"], pady=(0, SPACING["sm"]))
        self.stitch_progress.start()

        threading.Thread(target=self._stitch_task, daemon=True).start()

    def _stitch_task(self):
        try:
            scenes = self.store.get_scenes_by_episode(self.current_episode_id)
            scene_paths = [s['render_output_path'] for s in scenes if s['render_output_path'] and os.path.exists(s['render_output_path'])]
            
            if len(scene_paths) < len(scenes):
                missing = len(scenes) - len(scene_paths)
                self.after(0, lambda: self._on_stitch_error(f"Thiếu {missing} cảnh quay!"))
                return

            final_path = self.stitcher.stitch(self.current_episode_id, scene_paths)
            self.final_video_path = final_path
            
            self.after(0, self._on_stitch_success)
        except Exception as e:
            err_msg = str(e)
            self.after(0, lambda: self._on_stitch_error(err_msg))

    def _on_stitch_success(self):
        if not self.stitch_panel or not self.stitch_panel.winfo_exists(): return
        
        self.is_auto_processing = False
        self.is_stitching = False
        self.run_btn.configure(state="normal", text="🚀 Sinh Episode")
        self.progress_frame.pack_forget()

        self.stitch_progress.stop()
        self.stitch_progress.pack_forget()
        self.stitch_panel.configure(fg_color=COLORS["primary"])
        if hasattr(self, 'stitch_btn'): self.stitch_btn.destroy()
        
        # Clear inner and show result buttons
        for widget in self.stitch_panel.winfo_children():
             if isinstance(widget, ctk.CTkFrame):
                 for w in widget.winfo_children(): w.destroy()
                 
                 ctk.CTkLabel(widget, text="🎉 Video đã hoàn thành!", font=(FONTS["primary"], FONT_SIZES["body"], "bold"), text_color="white").pack(side="left")
                 
                 btn_frame = ctk.CTkFrame(widget, fg_color="transparent")
                 btn_frame.pack(side="right")
                 
                 ctk.CTkButton(
                     btn_frame, text="▶️ Xem", width=60, fg_color="white", text_color=COLORS["primary"],
                     command=lambda: os.startfile(self.final_video_path) if os.name == 'nt' else subprocess.call(['xdg-open', self.final_video_path])
                 ).pack(side="left", padx=SPACING["xs"])
                 
                 ctk.CTkButton(
                     btn_frame, text="📂 Thư mục", width=80, fg_color="transparent", text_color="white", border_width=1, border_color="white",
                     command=lambda: os.startfile(os.path.dirname(self.final_video_path))
                 ).pack(side="left", padx=SPACING["xs"])

    def _on_stitch_error(self, msg):
        self.is_auto_processing = False
        self.is_stitching = False
        self.run_btn.configure(state="normal", text="🚀 Thử lại")
        
        self.stitch_progress.stop()
        self.stitch_progress.pack_forget()
        self.stitch_btn.configure(state="normal", text="🚀 Thử lại ghép")
        print(f"❌ Stitch error: {msg}")

    def _refresh_project_list(self):
        projects = self.pm.get_project_list()
        names = [p['name'] for p in projects]
        if names:
            self.project_selector.configure(values=names)
            if not self.current_project_id:
                self.project_selector.set(names[0])
                self._on_project_select(names[0])
