import customtkinter as ctk
import os
import uuid
import threading
from tkinter import filedialog, Menu
import cv2
import time
import subprocess
import pygame
from typing import Optional, List, Dict
from PIL import Image, ImageDraw, ImageTk

from config import COLORS, FONTS, FONT_SIZES, SPACING, RADIUS
from core.video_editor_core import Timeline, Clip, FFmpegCompiler

class ToolVideoEditor(ctk.CTkFrame):
    """
    Professional Video Editor MVP with SSOT timeline, precise OpenCV scrubbing, 
    aspect-ratio preservation, thumbnail tracks, and interaction overlay.
    """
    def __init__(self, parent, main_window):
        super().__init__(parent, fg_color="transparent")
        self.main_window = main_window
        self.timeline = Timeline()
        
        self.pps = 50.0  # Pixels per second zoom
        self.media_library = [] 
        self.thumbnail_cache = {}  # Cache generated thumbnails
        self.audio_cache = {} # clip_id -> wav_path
        
        # Initialize Audio Engine
        try:
            pygame.mixer.init()
        except Exception as e:
            print(f"Warning: Could not initialize audio mixer: {e}")
            
        self.audio_cache_dir = "assets/temp/audio_cache"
        os.makedirs(self.audio_cache_dir, exist_ok=True)
        
        self.selected_clip_id = None
        self.interaction_state = None  # None, "move", "trim_left", "trim_right", "transform_move", "transform_scale"
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.drag_start_clip_state = {}
        
        self.playhead_time = 0.0
        self.is_scrubbing = False
        self.is_playing = False
        self.playback_speed = ctk.DoubleVar(value=1.0)
        
        self.cv2_cap = None
        self.current_preview_filepath = None
        self.video_thread = None
        self._stop_event = threading.Event()
        
        # Concurrency safety for Preview
        self.preview_lock = threading.Lock()
        self._preview_request_event = threading.Event()
        self._preview_force = False
        
        # Keep references to Tk images to prevent GC
        self.tk_images = []
        
        self.grid_rowconfigure(0, weight=3)
        self.grid_rowconfigure(1, weight=2)
        self.grid_columnconfigure(0, weight=1)
        
        self._build_top_panel()
        self._build_timeline_panel()
        
        # Start thumbnail generation worker
        self.thumbnail_worker_stop = threading.Event()
        threading.Thread(target=self._thumbnail_worker, daemon=True).start()

    def _build_top_panel(self):
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.grid(row=0, column=0, sticky="nsew", padx=SPACING["md"], pady=(SPACING["md"], SPACING["sm"]))
        
        top_frame.grid_columnconfigure(0, weight=1)
        top_frame.grid_columnconfigure(1, weight=3)
        top_frame.grid_rowconfigure(0, weight=1)
        
        self.media_bin_f = ctk.CTkFrame(top_frame, fg_color=COLORS["surface"], corner_radius=RADIUS["md"])
        self.media_bin_f.grid(row=0, column=0, sticky="nsew", padx=(0, SPACING["md"]))
        
        ctk.CTkLabel(self.media_bin_f, text="Media Bin", font=(FONTS["primary"], 16, "bold"), text_color=COLORS["text_primary"]).pack(pady=10)
        self.media_list = ctk.CTkScrollableFrame(self.media_bin_f, fg_color="transparent")
        self.media_list.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        btn_frame = ctk.CTkFrame(self.media_bin_f, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=10)
        ctk.CTkButton(btn_frame, text="+ Import Media", font=(FONTS["primary"], 12), command=self._import_media).pack(fill="x")
        
        self.preview_f = ctk.CTkFrame(top_frame, fg_color="#000000", corner_radius=RADIUS["md"])
        self.preview_f.grid(row=0, column=1, sticky="nsew")
        # self.preview_f.pack_propagate(False) # Removed to prevent layout issues
        
        # 1. Transport Tools FIRST (at bottom)
        tools_f = ctk.CTkFrame(self.preview_f, fg_color="transparent")
        tools_f.pack(side="bottom", fill="x", padx=10, pady=10)

        # 2. Preview Area LAST (expands to fill remaining top space)
        self.preview_wrapper = ctk.CTkFrame(self.preview_f, fg_color="black")
        self.preview_wrapper.pack(side="top", fill="both", expand=True)
        
        self.preview_lbl = ctk.CTkLabel(self.preview_wrapper, text="", fg_color="black")
        self.preview_lbl.pack(fill="both", expand=True)
        
        # Center-aligned Transport Controls
        transport_f = ctk.CTkFrame(tools_f, fg_color="transparent")
        transport_f.pack(side="left", fill="none", expand=True)
        
        # Speed Control
        self.speed_menu = ctk.CTkOptionMenu(
            tools_f, width=70, 
            values=["0.5x", "1.0x", "1.5x", "2.0x"],
            command=self._change_speed
        )
        self.speed_menu.set("1.0x")
        self.speed_menu.pack(side="left")
        
        ctk.CTkButton(transport_f, text="⏮", width=40, font=(FONTS["primary"], 16), fg_color=COLORS["surface_light"], hover_color=COLORS["primary"], command=self._go_to_start).pack(side="left", padx=2)
        ctk.CTkButton(transport_f, text="⏪", width=40, font=(FONTS["primary"], 16), fg_color=COLORS["surface_light"], hover_color=COLORS["primary"], command=self._step_back).pack(side="left", padx=2)
        
        self.play_btn = ctk.CTkButton(
            transport_f, text="▶", width=60,
            font=(FONTS["primary"], 18, "bold"),
            command=self._toggle_playback
        )
        self.play_btn.pack(side="left", padx=5)
        
        ctk.CTkButton(transport_f, text="⏩", width=40, font=(FONTS["primary"], 16), fg_color=COLORS["surface_light"], hover_color=COLORS["primary"], command=self._step_forward).pack(side="left", padx=2)
        ctk.CTkButton(transport_f, text="⏭", width=40, font=(FONTS["primary"], 16), fg_color=COLORS["surface_light"], hover_color=COLORS["primary"], command=self._go_to_end).pack(side="left", padx=2)
        
        self.time_lbl = ctk.CTkLabel(tools_f, text="00:00:00.00 / 00:00:00.00", font=(FONTS["primary"], 12), width=150)
        self.time_lbl.pack(side="left", padx=10)
        
        self.render_btn = ctk.CTkButton(
            tools_f, text="Export Video", 
            fg_color=COLORS["primary"], 
            command=self._export_video
        )
        self.render_btn.pack(side="right")
        self.render_status = ctk.CTkLabel(tools_f, text="")
        self.render_status.pack(side="right", padx=10)

    def _build_timeline_panel(self):
        tl_frame = ctk.CTkFrame(self, fg_color=COLORS["surface"], corner_radius=RADIUS["md"])
        tl_frame.grid(row=1, column=0, sticky="nsew", padx=SPACING["md"], pady=(0, SPACING["md"]))
        
        tl_ctrls = ctk.CTkFrame(tl_frame, fg_color="transparent", height=40)
        tl_ctrls.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(tl_ctrls, text="Timeline", font=(FONTS["primary"], 14, "bold")).pack(side="left")
        ctk.CTkButton(tl_ctrls, text="✂ Split", width=60, command=self._split_clip_at_playhead).pack(side="left", padx=15)
        
        ctk.CTkButton(tl_ctrls, text="Zoom In", width=80, command=lambda: self._zoom(1.2)).pack(side="right", padx=5)
        ctk.CTkButton(tl_ctrls, text="Zoom Out", width=80, command=lambda: self._zoom(0.8)).pack(side="right", padx=5)
        
        self.canvas_frame = ctk.CTkFrame(tl_frame, fg_color="transparent")
        self.canvas_frame.pack(fill="both", expand=True)
        
        self.canvas = ctk.CTkCanvas(self.canvas_frame, bg=COLORS["background"], highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        
        self.canvas.bind("<Button-1>", self._on_tl_click)
        self.canvas.bind("<B1-Motion>", self._on_tl_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_tl_release)
        self.canvas.bind("<Button-3>", self._on_tl_right_click)
        
        self._delay_redraw()
        self._start_video_loop()

    def _import_media(self):
        files = filedialog.askopenfilenames(title="Select Media", filetypes=[("Media", "*.mp4 *.mkv *.avi *.mp3 *.wav")])
        if not files: return
        self.render_status.configure(text="Reading media info...")
        
        def task():
            for f in files:
                info = FFmpegCompiler.get_media_info(f)
                name = os.path.basename(f)
                self.media_library.append({'filepath': f, 'name': name, 'info': info})
            self.after(0, self._render_media_bin)
            self.after(0, lambda: self.render_status.configure(text=""))
        threading.Thread(target=task, daemon=True).start()
        
    def _render_media_bin(self):
        for w in self.media_list.winfo_children(): w.destroy()
        for item in self.media_library:
            f = ctk.CTkFrame(self.media_list, fg_color=COLORS["surface_light"], height=50)
            f.pack(fill="x", pady=2)
            f.pack_propagate(False)
            icon = "🎵" if item['info']['has_audio'] and not item['info']['has_video'] else "🎬"
            ctk.CTkLabel(f, text=icon, font=(FONTS["primary"], 20)).pack(side="left", padx=10)
            ctk.CTkLabel(f, text=item['name'][:20], font=(FONTS["primary"], 12)).pack(side="left")
            ctk.CTkButton(f, text="Add", width=40, command=lambda i=item: self._add_to_timeline(i)).pack(side="right", padx=10)

    def _add_to_timeline(self, item):
        is_audio = item['info']['has_audio'] and not item['info']['has_video']
        dur = item['info']['duration']
        start = self.timeline.duration
        
        clip = Clip(
            filepath=item['filepath'],
            media_duration=dur,
            timeline_start=start,
            timeline_end=start + dur,
            source_start=0.0,
            source_end=dur,
            is_audio_only=is_audio
        )
        if is_audio:
            self.timeline.add_audio_clip(clip)
        else:
            self.timeline.add_video_clip(clip)
            
        self._extract_audio_for_clip(clip)
        self._delay_redraw()

    def _extract_audio_for_clip(self, clip: Clip):
        """Extracts audio from a clip to a temporary wav file for preview."""
        if not clip.filepath: return
        import hashlib
        path_hash = hashlib.md5(clip.filepath.encode()).hexdigest()
        wav_path = os.path.abspath(os.path.join(self.audio_cache_dir, f"{path_hash}.wav"))
        
        self.audio_cache[clip.id] = wav_path
        if os.path.exists(wav_path):
            return

        cmd = [
            "ffmpeg", "-y", "-i", clip.filepath,
            "-vn", "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2",
            wav_path
        ]
        
        def run_extract():
            try:
                subprocess.run(cmd, capture_output=True, check=True)
                self.audio_cache[clip.id] = wav_path
            except Exception as e:
                print(f"Error extracting audio for {clip.filepath}: {e}")
                
        threading.Thread(target=run_extract, daemon=True).start()

    def _zoom(self, factor):
        self.pps *= factor
        if self.pps < 5.0: self.pps = 5.0
        if self.pps > 800.0: self.pps = 800.0
        self._delay_redraw()

    def _delay_redraw(self):
        self.after(10, self._draw_timeline)

    def _draw_timeline(self):
        self.canvas.delete("all")
        self.tk_images.clear()
        
        # Ruler background
        self.canvas.create_rectangle(0, 0, 10000, 25, fill=COLORS["surface_light"], outline="")
        
        track_h = 60
        y_off = 30
        
        # Video Tracks
        for t_idx, track in enumerate(self.timeline.video_tracks):
            self.canvas.create_text(10, y_off + track_h/2, text=f"V{t_idx+1}", fill=COLORS["text_secondary"], anchor="w")
            self.canvas.create_line(0, y_off + track_h, 10000, y_off + track_h, fill=COLORS["border"])
            for clip in track.clips:
                self._draw_clip(clip, y_off, track_h, is_video=True)
            y_off += track_h
            
        y_off += 10 # Spacer
        for t_idx, track in enumerate(self.timeline.audio_tracks):
            self.canvas.create_text(10, y_off + track_h/2, text=f"A{t_idx+1}", fill=COLORS["text_secondary"], anchor="w")
            self.canvas.create_line(0, y_off + track_h, 10000, y_off + track_h, fill=COLORS["border"])
            for clip in track.clips:
                self._draw_clip(clip, y_off, track_h, is_video=False)
            y_off += track_h
            
        # Playhead (vertical line across all tracks)
        px = 50 + self.playhead_time * self.pps
        self.canvas.create_line(px, 0, px, y_off, fill="#ef4444", width=2, tags="playhead")
        self.canvas.create_polygon(px-6, 0, px+6, 0, px, 8, fill="#ef4444", tags="playhead")
            
    def _draw_clip(self, clip: Clip, y: int, h: int, is_video: bool):
        x1 = 50 + clip.timeline_start * self.pps
        x2 = 50 + clip.timeline_end * self.pps
        
        base_color = COLORS["primary"] if is_video else COLORS["secondary"]
        if clip.is_muted: base_color = COLORS["border"]
        
        outline_color = "#FFFFFF" if clip.id == self.selected_clip_id else COLORS["border"]
        
        # Draw base rect
        self.canvas.create_rectangle(
            x1, y+5, x2, y+h-5, 
            fill=base_color, outline=outline_color, width=2,
            tags=("clip", clip.id)
        )
        
        # Thumbnails for video
        if is_video and clip.id in self.thumbnail_cache:
            thumbs = self.thumbnail_cache[clip.id]
            # Simple approach: draw the first thumbnail if available
            # Pro approach: draw a strip of thumbnails
            thumb_w = 160 * (h-10) / 90 # approximate aspect ratio width
            curr_x = x1 + 2
            for img in thumbs:
                if curr_x + thumb_w > x2: break
                tk_img = ImageTk.PhotoImage(img)
                self.tk_images.append(tk_img)
                self.canvas.create_image(curr_x, y+5 + (h-10)/2, image=tk_img, anchor="w", tags=("clip", clip.id))
                curr_x += thumb_w

        # Trim handles (invisible but catch events, or small visual markers)
        # Left Handle
        self.canvas.create_rectangle(x1, y+5, x1+8, y+h-5, fill="", outline="", tags=("handle_left", clip.id))
        self.canvas.create_line(x1+4, y+10, x1+4, y+h-10, fill=outline_color, width=2, tags=("clip", clip.id))
        
        # Right Handle
        self.canvas.create_rectangle(x2-8, y+5, x2, y+h-5, fill="", outline="", tags=("handle_right", clip.id))
        self.canvas.create_line(x2-4, y+10, x2-4, y+h-10, fill=outline_color, width=2, tags=("clip", clip.id))
        
        name = os.path.basename(clip.filepath)
        self.canvas.create_text(
            x1 + 10, y + h/2, 
            text=f"{name[:15]}...", fill="#FFF", anchor="w",
            tags=("clip", clip.id)
        )

    def _thumbnail_worker(self):
        """Background thread generating thumbnails."""
        while not self.thumbnail_worker_stop.is_set():
            time.sleep(1)
            # Find clips that need thumbnails
            needed = []
            for t in self.timeline.video_tracks:
                for c in t.clips:
                    if c.id not in self.thumbnail_cache:
                        needed.append(c)
            
            for c in needed:
                if self.thumbnail_worker_stop.is_set(): break
                cap = cv2.VideoCapture(c.filepath)
                frames = []
                # Extract up to 5 frames spanning the clip duration
                interval = max(0.5, c.duration / 5)
                for i in range(5):
                    t_sec = c.source_start + i * interval
                    if t_sec > c.source_end: break
                    cap.set(cv2.CAP_PROP_POS_MSEC, t_sec * 1000)
                    ret, fr = cap.read()
                    if ret:
                        fr = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
                        img = Image.fromarray(fr)
                        # Resize to fit track height = 50px
                        img.thumbnail((300, 50))
                        frames.append(img)
                cap.release()
                if frames:
                    self.thumbnail_cache[c.id] = frames
                    self._delay_redraw()

    # --- Timeline Interaction (Pure Intent) ---
    def _on_tl_click(self, event):
        items = self.canvas.find_withtag("current")
        if event.y <= 25:
            # Scrub
            self.is_playing = False
            try: pygame.mixer.music.stop()
            except: pass
            self.play_btn.configure(text="▶")
            
            self.is_scrubbing = True
            time_val = (event.x - 50) / self.pps
            self.playhead_time = max(0.0, time_val)
            self._draw_timeline()
            self._update_preview_threadsafe(force=True)
            return

        if not items:
            self.selected_clip_id = None
            self.interaction_state = None
            self._draw_timeline()
            self._update_preview_threadsafe(force=True)
            return

        tags = self.canvas.gettags(items[0])
        if "clip" in tags or "handle_left" in tags or "handle_right" in tags:
            clip_id = tags[1]
            self.selected_clip_id = clip_id
            clip = self.timeline.get_clip(clip_id)
            if not clip: return
            
            self.drag_start_x = event.x
            self.drag_start_clip_state = {
                'timeline_start': clip.timeline_start,
                'timeline_end': clip.timeline_end,
                'source_start': clip.source_start,
                'source_end': clip.source_end
            }
            
            if "handle_left" in tags:
                self.interaction_state = "trim_left"
            elif "handle_right" in tags:
                self.interaction_state = "trim_right"
            else:
                self.interaction_state = "move"
                
            self._draw_timeline()
            self._update_preview_threadsafe(force=True)

    def _on_tl_drag(self, event):
        if self.is_scrubbing:
            self.playhead_time = max(0.0, (event.x - 50) / self.pps)
            self._draw_timeline()
            self._update_preview_threadsafe(force=True)
            return

        if not self.interaction_state or not self.selected_clip_id: return
        clip = self.timeline.get_clip(self.selected_clip_id)
        if not clip: return

        dx = event.x - self.drag_start_x
        dt = dx / self.pps
        st = self.drag_start_clip_state
        
        if self.interaction_state == "move":
            new_start = max(0.0, st['timeline_start'] + dt)
            self.timeline.move_clip(clip.id, new_start)
            
        elif self.interaction_state == "trim_left":
            new_tl_start = st['timeline_start'] + dt
            new_src_start = st['source_start'] + dt
            # Constrain
            if new_tl_start >= clip.timeline_end - 0.1:
                return # minimum 0.1s
            if new_src_start < 0:
                dt_adj = -st['source_start']
                new_tl_start = st['timeline_start'] + dt_adj
                new_src_start = 0.0
            self.timeline.trim_clip(clip.id, new_timeline_start=new_tl_start, new_source_start=new_src_start)
            
        elif self.interaction_state == "trim_right":
            new_tl_end = st['timeline_end'] + dt
            new_src_end = st['source_end'] + dt
            if new_tl_end <= clip.timeline_start + 0.1:
                return
            if new_src_end > clip.media_duration:
                dt_adj = clip.media_duration - st['source_end']
                new_tl_end = st['timeline_end'] + dt_adj
                new_src_end = clip.media_duration
            self.timeline.trim_clip(clip.id, new_timeline_end=new_tl_end, new_source_end=new_src_end)

        self._draw_timeline()
        # Preview the boundary being dragged
        if self.interaction_state == "trim_left":
            self.playhead_time = clip.timeline_start
        elif self.interaction_state == "trim_right":
            self.playhead_time = clip.timeline_end - 0.05
        self._update_preview_threadsafe(force=True)

    def _on_tl_release(self, event):
        self.is_scrubbing = False
        self.interaction_state = None

    def _on_tl_right_click(self, event):
        items = self.canvas.find_withtag("current")
        if not items: return
        tags = self.canvas.gettags(items[0])
        if "clip" in tags:
            clip_id = tags[1]
            clip = self.timeline.get_clip(clip_id)
            if not clip: return
            
            menu = Menu(self, tearoff=0)
            status = "Unmute" if clip.is_muted else "Mute"
            menu.add_command(label=status, command=lambda: self._toggle_mute(clip_id))
            menu.add_command(label="Delete", command=lambda: self._delete_clip(clip_id))
            menu.tk_popup(event.x_root, event.y_root)
            
    def _toggle_mute(self, clip_id):
        clip = self.timeline.get_clip(clip_id)
        if clip:
            clip.is_muted = not clip.is_muted
            self._delay_redraw()
            if self.is_playing:
                self._sync_audio_at_playhead()

    def _delete_clip(self, clip_id):
        self.timeline.delete_clip(clip_id)
        if self.selected_clip_id == clip_id:
            self.selected_clip_id = None
            self.interaction_state = None
        self._delay_redraw()
        self._update_preview_threadsafe(force=True)

    def _split_clip_at_playhead(self):
        # Find clip under playhead
        target = None
        for t in self.timeline.video_tracks + self.timeline.audio_tracks:
            for c in t.clips:
                if c.timeline_start < self.playhead_time < c.timeline_end:
                    target = c
                    break
        if target:
            new_clip = self.timeline.split_clip(target.id, self.playhead_time)
            if new_clip:
                self._extract_audio_for_clip(new_clip)
            self._delay_redraw()

    # --- Video Preview Engine ---
    def _toggle_playback(self):
        self.is_playing = not self.is_playing
        self.play_btn.configure(text="⏸" if self.is_playing else "▶")
        
        if self.is_playing:
            self._sync_audio_at_playhead()
        else:
            try:
                pygame.mixer.music.stop()
            except: pass

    def _sync_audio_at_playhead(self):
        if not self.is_playing: 
            try: pygame.mixer.music.stop()
            except: pass
            return
        
        active_clip = self._get_active_audio_clip()
                
        if active_clip and active_clip.id in self.audio_cache:
            wav_path = self.audio_cache[active_clip.id]
            local_offset = self.playhead_time - active_clip.timeline_start
            source_start = active_clip.source_start + local_offset
            
            try:
                pygame.mixer.music.load(wav_path)
                pygame.mixer.music.play(start=max(0.0, source_start))
            except Exception as e:
                print(f"Audio playback error: {e}")
        else:
            try: pygame.mixer.music.stop()
            except: pass

    def _get_active_audio_clip(self) -> Optional[Clip]:
        # Priority: Audio Tracks then Video Tracks
        for track in self.timeline.audio_tracks:
            for clip in track.clips:
                if not clip.is_muted and clip.timeline_start <= self.playhead_time < clip.timeline_end:
                    return clip
        for track in self.timeline.video_tracks:
            for clip in track.clips:
                if not clip.is_muted and clip.timeline_start <= self.playhead_time < clip.timeline_end:
                    return clip
        return None

    def _go_to_start(self):
        self.playhead_time = 0.0
        self._delay_redraw()
        if self.is_playing:
            self._sync_audio_at_playhead()
        else:
            self._update_preview_threadsafe(force=True)
        
    def _go_to_end(self):
        self.playhead_time = self.timeline.duration
        self._delay_redraw()
        if self.is_playing:
            self._sync_audio_at_playhead()
        else:
            self._update_preview_threadsafe(force=True)
        
    def _step_back(self):
        self.playhead_time = max(0.0, self.playhead_time - 10.0)
        self._delay_redraw()
        if self.is_playing:
            self._sync_audio_at_playhead()
        else:
            self._update_preview_threadsafe(force=True)
        
    def _step_forward(self):
        self.playhead_time = min(self.timeline.duration, self.playhead_time + 10.0)
        self._delay_redraw()
        if self.is_playing:
            self._sync_audio_at_playhead()
        else:
            self._update_preview_threadsafe(force=True)
        
    def _change_speed(self, value):
        # value is like "1.5x"
        speed = float(value.replace("x", ""))
        self.playback_speed.set(speed)

    def _start_video_loop(self):
        self._stop_event.clear()
        self.video_thread = threading.Thread(target=self._video_loop_thread, daemon=True)
        self.video_thread.start()
        
        # Auxiliary thread to handle extra preview requests (scrubbing/trimming)
        threading.Thread(target=self._preview_worker_thread, daemon=True).start()

    def _video_loop_thread(self):
        fps = 30.0
        frame_time = 1.0 / fps
        last_audio_clip_id = None
        
        while not self._stop_event.is_set():
            start_t = time.time()
            if self.is_playing and not self.is_scrubbing:
                # Check if audio clip changed
                active_audio = self._get_active_audio_clip()
                curr_id = active_audio.id if active_audio else None
                if curr_id != last_audio_clip_id:
                    self._sync_audio_at_playhead()
                    last_audio_clip_id = curr_id

                self.playhead_time += frame_time * self.playback_speed.get()
                if self.timeline.duration > 0 and self.playhead_time > self.timeline.duration:
                    self.playhead_time = self.timeline.duration
                    self.is_playing = False
                    self.after(0, lambda: self.play_btn.configure(text="▶"))
                
                # Update UI Playhead
                px = 50 + self.playhead_time * self.pps
                self.after(0, lambda p=px: self.canvas.coords("playhead", p, 0, p, 10000))
                
                def _fmt(t):
                    m = int(t // 60)
                    s = int(t % 60)
                    ms = int((t % 1) * 100)
                    return f"{m:02d}:{s:02d}.{ms:02d}"
                    
                time_str = f"{_fmt(self.playhead_time)} / {_fmt(self.timeline.duration)}"
                self.after(0, lambda txt=time_str: self.time_lbl.configure(text=txt))
                
                self._update_preview_sync()
                
            elapsed = time.time() - start_t
            if frame_time - elapsed > 0:
                time.sleep(frame_time - elapsed)

    def _update_preview_threadsafe(self, force=False):
        # Signaling the preview worker instead of spawning a new thread
        self._preview_force = self._preview_force or force
        self._preview_request_event.set()

    def _preview_worker_thread(self):
        """Dedicated thread to handle preview updates outside the main playback loop."""
        while not self._stop_event.is_set():
            if self._preview_request_event.wait(timeout=0.1):
                self._preview_request_event.clear()
                force = self._preview_force
                self._preview_force = False
                self._update_preview_sync(force=force)

    def _update_preview_sync(self, force=False):
        """Reads OpenCV frame and pushes to UI. Uses a lock to prevent concurrent access."""
        with self.preview_lock:
            self._do_update_preview(force)

    def _do_update_preview(self, force=False):
        """The actual logic for reading and rendering the frame."""
        active_clip = None
        for t in self.timeline.video_tracks:
            for c in t.clips:
                if c.timeline_start <= self.playhead_time <= c.timeline_end:
                    active_clip = c
                    break
            if active_clip: break
            
        canvas_w, canvas_h = FFmpegCompiler.CANVAS_WIDTH, FFmpegCompiler.CANVAS_HEIGHT # 1280x720 logic
        preview_w, preview_h = 640, 360 # UI container size
        
        if not active_clip:
            img = Image.new('RGB', (preview_w, preview_h), color='black')
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(preview_w, preview_h))
            self.after(0, lambda: self.preview_lbl.configure(image=ctk_img, text=""))
            if self.cv2_cap:
                self.cv2_cap.release()
                self.cv2_cap = None
            self.current_preview_filepath = None
            return

        # We have an active clip
        local_time_in_clip = self.playhead_time - active_clip.timeline_start
        source_time = active_clip.source_start + local_time_in_clip
        
        if self.current_preview_filepath != active_clip.filepath or self.cv2_cap is None:
            if self.cv2_cap: self.cv2_cap.release()
            self.cv2_cap = cv2.VideoCapture(active_clip.filepath)
            self.current_preview_filepath = active_clip.filepath
            force = True
            
        msec = int(source_time * 1000)
        
        if force or self.is_scrubbing:
            self.cv2_cap.set(cv2.CAP_PROP_POS_MSEC, msec)
            
        ret, frame = self.cv2_cap.read()
        
        if ret:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            src_img = Image.fromarray(frame)
            
            # 1. Base Letterboxing setup (preserving Aspect Ratio)
            bg = Image.new('RGB', (canvas_w, canvas_h), color='black')
            
            sw, sh = src_img.size
            if sw > 0 and sh > 0:
                # Fit aspect ratio inside the canvas
                ratio = min(canvas_w/sw, canvas_h/sh)
                new_w, new_h = int(sw * ratio), int(sh * ratio)
                
                # Apply clip transform scale
                final_w = int(new_w * active_clip.scale)
                final_h = int(new_h * active_clip.scale)
                
                if final_w > 0 and final_h > 0:
                    resized = src_img.resize((final_w, final_h), Image.Resampling.LANCZOS)
                    # Apply rotation if any (PIL rotate)
                    if active_clip.rotation != 0.0:
                        resized = resized.rotate(-active_clip.rotation, expand=True) # expand to fit turned bounding box
                    
                    # Apply position_x, position_y mapping
                    # position_x=0.5 -> center of canvas
                    cx = canvas_w * active_clip.position_x
                    cy = canvas_h * active_clip.position_y
                    
                    paste_x = int(cx - resized.width / 2)
                    paste_y = int(cy - resized.height / 2)
                    
                    bg.paste(resized, (paste_x, paste_y))
            
            # Now scale down the 1280x720 canvas to UI preview dims (640x360)
            bg = bg.resize((preview_w, preview_h), Image.Resampling.NEAREST)
            
            # Draw overlay if selected
            if active_clip.id == self.selected_clip_id:
                # Calculate the bounds of the image in the UI preview
                # Simplified bounding box drawing over the image itself 
                # (A proper system might use Canvas rectangles for interactive dragging, but this visualizes it)
                draw = ImageDraw.Draw(bg)
                
                pcx = preview_w * active_clip.position_x
                pcy = preview_h * active_clip.position_y
                pw_img = (final_w / canvas_w) * preview_w
                ph_img = (final_h / canvas_h) * preview_h
                
                bx1 = pcx - pw_img/2
                by1 = pcy - ph_img/2
                bx2 = pcx + pw_img/2
                by2 = pcy + ph_img/2
                
                # Bounding box
                draw.rectangle([bx1, by1, bx2, by2], outline="#00ff00", width=2)
                # Handles
                r=4
                draw.ellipse([bx1-r, by1-r, bx1+r, by1+r], fill="#00ff00")
                draw.ellipse([bx2-r, by1-r, bx2+r, by1+r], fill="#00ff00")
                draw.ellipse([bx1-r, by2-r, bx1+r, by2+r], fill="#00ff00")
                draw.ellipse([bx2-r, by2-r, bx2+r, by2+r], fill="#00ff00")
            
            ctk_img = ctk.CTkImage(light_image=bg, dark_image=bg, size=(preview_w, preview_h))
            self.after(0, lambda: self.preview_lbl.configure(image=ctk_img, text=""))

    def _export_video(self):
        out_path = filedialog.asksaveasfilename(defaultextension=".mp4", filetypes=[("MP4", "*.mp4")])
        if not out_path: return
        self.render_btn.configure(state="disabled")
        
        def cb(pct, msg):
            self.after(0, lambda: self.render_status.configure(text=msg))
            if pct == 100:
                self.after(0, lambda: self.render_btn.configure(state="normal"))
                
        def task():
            try:
                FFmpegCompiler.render_timeline(self.timeline, out_path, cb)
            except Exception as e:
                self.after(0, lambda: self.render_status.configure(text=f"Lỗi: {e}"))
                self.after(0, lambda: self.render_btn.configure(state="normal"))
                
        threading.Thread(target=task, daemon=True).start()

    def update_data(self):
        pass
