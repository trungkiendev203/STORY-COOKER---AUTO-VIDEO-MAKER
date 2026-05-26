import os
import subprocess
import json
import uuid
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class Clip:
    filepath: str
    media_duration: float
    timeline_start: float
    timeline_end: float
    source_start: float
    source_end: float
    scale: float = 1.0
    position_x: float = 0.5  # Normalized center 0-1
    position_y: float = 0.5  # Normalized center 0-1
    rotation: float = 0.0
    is_muted: bool = False
    is_audio_only: bool = False
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    @property
    def duration(self):
        return self.timeline_end - self.timeline_start

class Track:
    def __init__(self, track_id: int):
        self.id = track_id
        self.clips: List[Clip] = []

    def add_clip(self, clip: Clip):
        self.clips.append(clip)
        self._sort_clips()

    def remove_clip(self, clip_id: str):
        self.clips = [c for c in self.clips if c.id != clip_id]
        
    def _sort_clips(self):
        self.clips.sort(key=lambda c: c.timeline_start)

class Timeline:
    def __init__(self):
        self.video_tracks: List[Track] = [Track(0)]
        self.audio_tracks: List[Track] = [Track(0)]
        
    @property
    def duration(self) -> float:
        max_t = 0.0
        for t in self.video_tracks + self.audio_tracks:
            for c in t.clips:
                if c.timeline_end > max_t:
                    max_t = c.timeline_end
        return max_t
        
    def add_video_clip(self, clip: Clip, track_idx: int = 0):
        while len(self.video_tracks) <= track_idx:
            self.video_tracks.append(Track(len(self.video_tracks)))
        self.video_tracks[track_idx].add_clip(clip)
        
    def add_audio_clip(self, clip: Clip, track_idx: int = 0):
        while len(self.audio_tracks) <= track_idx:
            self.audio_tracks.append(Track(len(self.audio_tracks)))
        self.audio_tracks[track_idx].add_clip(clip)

    def get_clip(self, clip_id: str) -> Optional[Clip]:
        for t in self.video_tracks + self.audio_tracks:
            for c in t.clips:
                if c.id == clip_id:
                    return c
        return None

    def delete_clip(self, clip_id: str):
        for t in self.video_tracks + self.audio_tracks:
            t.remove_clip(clip_id)

    def trim_clip(self, clip_id: str, new_timeline_start: Optional[float] = None, new_timeline_end: Optional[float] = None, new_source_start: Optional[float] = None, new_source_end: Optional[float] = None):
        """Pure intent method to modify clip boundaries."""
        clip = self.get_clip(clip_id)
        if not clip: return
        
        if new_timeline_start is not None:
            clip.timeline_start = new_timeline_start
        if new_timeline_end is not None:
            clip.timeline_end = new_timeline_end
        if new_source_start is not None:
            clip.source_start = new_source_start
        if new_source_end is not None:
            clip.source_end = new_source_end

        for t in self.video_tracks + self.audio_tracks:
            if clip in t.clips:
                t._sort_clips()
                break

    def split_clip(self, clip_id: str, time: float) -> Optional[Clip]:
        """Splits a clip at the given timeline time, returns the new right-hand clip."""
        clip = self.get_clip(clip_id)
        if not clip: return None
        if time <= clip.timeline_start or time >= clip.timeline_end: return None
        
        # Calculate local split point
        split_offset = time - clip.timeline_start
        split_source_in = clip.source_start + split_offset
        
        import copy
        new_clip = copy.deepcopy(clip)
        new_clip.id = str(uuid.uuid4())
        
        old_out = clip.timeline_end
        old_source_out = clip.source_end
        
        clip.timeline_end = time
        clip.source_end = split_source_in
        
        new_clip.timeline_start = time
        new_clip.timeline_end = old_out
        new_clip.source_start = split_source_in
        new_clip.source_end = old_source_out
        
        for t in self.video_tracks + self.audio_tracks:
            if clip in t.clips:
                t.add_clip(new_clip)
                break
                
        return new_clip

    def move_clip(self, clip_id: str, new_timeline_start: float):
        """Moves a clip without altering its duration or source mapping."""
        clip = self.get_clip(clip_id)
        if not clip: return
        dur = clip.duration
        clip.timeline_start = new_timeline_start
        clip.timeline_end = new_timeline_start + dur
        
        for t in self.video_tracks + self.audio_tracks:
            if clip in t.clips:
                t._sort_clips()
                break

class FFmpegCompiler:
    """
    Translates Timeline data into exact FFmpeg filter graphs matching preview.
    Uses overlay logic over a canvas and exact adelay for audio.
    """
    CANVAS_WIDTH = 1280
    CANVAS_HEIGHT = 720

    @staticmethod
    def get_media_info(filepath: str) -> dict:
        cmd = [
            'ffprobe', '-v', 'quiet', '-print_format', 'json', 
            '-show_format', '-show_streams', filepath
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', check=True)
            data = json.loads(result.stdout)
            
            duration = float(data['format'].get('duration', 0.0))
            has_video = any(s['codec_type'] == 'video' for s in data['streams'])
            has_audio = any(s['codec_type'] == 'audio' for s in data['streams'])
            v_stream = next((s for s in data['streams'] if s['codec_type'] == 'video'), None)
            
            width = int(v_stream.get('width', 0)) if v_stream else 0
            height = int(v_stream.get('height', 0)) if v_stream else 0
            
            return {
                'duration': duration,
                'has_video': has_video,
                'has_audio': has_audio,
                'width': width,
                'height': height
            }
        except Exception as e:
            print(f"Error reading {filepath}: {e}")
            return {'duration': 10.0, 'has_video': True, 'has_audio': True, 'width': 1280, 'height': 720}
            
    @staticmethod
    def extract_frame(filepath: str, time_sec: float) -> Optional['Image.Image']:
        from PIL import Image
        import io
        cmd = [
            'ffmpeg', '-y', '-ss', str(time_sec), '-i', filepath,
            '-vframes', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, check=True)
            if result.stdout:
                return Image.open(io.BytesIO(result.stdout))
        except Exception:
            pass
        return None

    @staticmethod
    def render_timeline(timeline: Timeline, output_path: str, progress_callback=None):
        tl_dur = timeline.duration
        if tl_dur <= 0.0:
            raise ValueError("Timeline is empty")

        inputs = []
        filter_complex = []
        
        # Background Canvas
        filter_complex.append(f"color=c=black:s={FFmpegCompiler.CANVAS_WIDTH}x{FFmpegCompiler.CANVAS_HEIGHT}:d={tl_dur}[bg]")
        last_video_out = "[bg]"
        audio_mix_inputs = []
        
        input_idx = 0
        
        for track in timeline.video_tracks:
            for clip in track.clips:
                inputs.extend(["-i", clip.filepath])
                
                # Video Filter Chain
                v_tag = f"[v{input_idx}]"
                # Start with trim and pts shifting to absolute timeline time
                v_filter = f"[{input_idx}:v]trim=start={clip.source_start}:end={clip.source_end},setpts=PTS-STARTPTS+{clip.timeline_start}/TB"
                
                # Transform logic: scale -> rotate
                if clip.scale != 1.0 or clip.rotation != 0.0:
                    v_filter += f",scale=iw*{clip.scale}:ih*{clip.scale}"
                    if clip.rotation != 0.0:
                        v_filter += f",rotate={clip.rotation}*PI/180:c=black@0:ow=rotw({clip.rotation}*PI/180):oh=roth({clip.rotation}*PI/180)"
                        
                filter_complex.append(f"{v_filter}{v_tag}")
                
                # Overlay onto base
                # x and y logic: position_x=0.5 means center of clip is at center of canvas, etc.
                # In overlay, x,y is top-left.
                # CW = Canvas Width (1280), CH = Canvas Height (720)
                # target_cx = CW * clip.position_x
                # target_cy = CH * clip.position_y
                # overlay_x = target_cx - (overlay_w / 2)
                
                new_v_out = f"[vout_{input_idx}]"
                x_expr = f"{FFmpegCompiler.CANVAS_WIDTH}*{clip.position_x}-w/2"
                y_expr = f"{FFmpegCompiler.CANVAS_HEIGHT}*{clip.position_y}-h/2"
                
                # Overlay at specific time range
                overlay_f = f"{last_video_out}{v_tag}overlay=enable='between(t,{clip.timeline_start},{clip.timeline_end})':x={x_expr}:y={y_expr}{new_v_out}"
                filter_complex.append(overlay_f)
                last_video_out = new_v_out
                
                # Audio Filter Chain (if not muted)
                if not clip.is_muted:
                    a_tag = f"[a{input_idx}]"
                    delay_ms = int(clip.timeline_start * 1000)
                    a_filter = f"[{input_idx}:a]atrim=start={clip.source_start}:end={clip.source_end},asetpts=PTS-STARTPTS"
                    if delay_ms > 0:
                        a_filter += f",adelay={delay_ms}|{delay_ms}"
                    filter_complex.append(f"{a_filter}{a_tag}")
                    audio_mix_inputs.append(a_tag)
                
                input_idx += 1
                
        # Audio Tracks processing
        for track in timeline.audio_tracks:
            for clip in track.clips:
                inputs.extend(["-i", clip.filepath])
                if not clip.is_muted:
                    a_tag = f"[a{input_idx}]"
                    delay_ms = int(clip.timeline_start * 1000)
                    a_filter = f"[{input_idx}:a]atrim=start={clip.source_start}:end={clip.source_end},asetpts=PTS-STARTPTS"
                    if delay_ms > 0:
                        a_filter += f",adelay={delay_ms}|{delay_ms}"
                    filter_complex.append(f"{a_filter}{a_tag}")
                    audio_mix_inputs.append(a_tag)
                input_idx += 1
                
        # Audio Mixing
        final_audio = "[a_final]"
        if len(audio_mix_inputs) > 0:
            mix_str = "".join(audio_mix_inputs)
            filter_complex.append(f"{mix_str}amix=inputs={len(audio_mix_inputs)}:duration=longest{final_audio}")
        else:
            # Generate silent audio if no audio tracks at all
            filter_complex.append(f"anullsrc=r=44100:cl=stereo,trim=duration={tl_dur}{final_audio}")

        cmd = ["ffmpeg", "-y"]
        cmd.extend(inputs)
        
        filter_str = ";".join(filter_complex)
        cmd.extend(["-filter_complex", filter_str])
        
        cmd.extend([
            "-map", last_video_out,
            "-map", final_audio,
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-shortest", 
            output_path
        ])
        
        if progress_callback:
            progress_callback(0, "Khởi tạo render engine...")
            
        print("Running FFmpeg Render:", " ".join(cmd))
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            encoding='utf-8',
            errors='replace',
        )
        for line in process.stdout:
            pass # Basic parsing could go here
        process.wait()
        
        if process.returncode != 0:
            raise Exception(f"FFmpeg render failed! Exit code: {process.returncode}")
            
        if progress_callback:
            progress_callback(100, "Render hoàn tất!")
