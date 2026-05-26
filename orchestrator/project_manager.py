import uuid
import json
import os
from typing import Dict, List, Optional
from storage.sqlite_store import SQLiteStore

# Video style definitions — each style has a prompt DNA that gets injected into every scene
VIDEO_STYLES = {
    "realistic": {
        "name": "🎬 Chân thực (Realistic)",
        "style_dna": "photorealistic, cinematic lighting, natural colors, 8k resolution, film grain, shallow depth of field, professional cinematography"
    },
    "3d_animation": {
        "name": "🎮 3D Animation",
        "style_dna": "3D rendered animation, Pixar quality, vibrant colors, smooth lighting, detailed textures, volumetric rendering, high quality CGI"
    },
    "anime": {
        "name": "🌸 Anime",
        "style_dna": "anime style, cel shading, vibrant saturated colors, dramatic lighting, detailed backgrounds, Studio Ghibli quality, Japanese animation aesthetic"
    },
    "watercolor": {
        "name": "🎨 Tranh màu nước",
        "style_dna": "watercolor painting style, soft brush strokes, dreamy pastel colors, artistic, flowing textures, hand-painted aesthetic"
    },
    "comic": {
        "name": "💥 Truyện tranh (Comic)",
        "style_dna": "comic book style, bold outlines, halftone dots, dynamic angles, vivid pop colors, action-packed composition, graphic novel aesthetic"
    },
    "cinematic_dark": {
        "name": "🌑 Điện ảnh tối (Noir)",
        "style_dna": "cinematic noir, high contrast black and white, dramatic chiaroscuro lighting, sharp shadows, moody atmosphere, film noir aesthetic"
    }
}

class ProjectManager:
    """
    Business logic for managing Projects, Episodes, and Scenes.
    Interacts with SQLiteStore for persistence.
    """
    def __init__(self, store: SQLiteStore):
        self.store = store

    def get_video_styles(self) -> List[Dict]:
        """Return list of available video styles for UI."""
        return [{"id": k, "name": v["name"]} for k, v in VIDEO_STYLES.items()]

    def get_style_dna(self, style_id: str) -> str:
        """Get the prompt DNA for a video style."""
        style = VIDEO_STYLES.get(style_id, VIDEO_STYLES["realistic"])
        return style["style_dna"]

    def create_project(self, name: str, aspect_ratio: str = "16:9", video_style: str = "realistic") -> str:
        """
        Create a new project with user-chosen aspect ratio and video style.
        No more presets — the user picks what they want directly.
        """
        project_id = str(uuid.uuid4())
        
        # Validate aspect ratio
        if aspect_ratio not in ["16:9", "9:16"]:
            aspect_ratio = "16:9"

        # Get style DNA from selected video style
        style_dna = self.get_style_dna(video_style)
        style_name = VIDEO_STYLES.get(video_style, VIDEO_STYLES["realistic"])["name"]

        # Create initial snapshot with style DNA
        snapshot_id = str(uuid.uuid4())
        dna = {
            "character_dna": "",
            "environment_dna": "",
            "style_dna": style_dna
        }
        self.store.save_snapshot(snapshot_id, project_id, dna)

        # Create project with metadata
        metadata = {
            "name": name,
            "description": f"Video style: {style_name}",
            "version": "1.0",
            "aspect_ratio": aspect_ratio,
            "duration_target": 5,
            "video_style": video_style,
            "memory_snapshot_id": snapshot_id
        }
        self.store.create_project(project_id, name, metadata)
        
        # Update project level memory
        self.store.update_project_memory(
            project_id, 
            "",  # character_dna — user can fill later in advanced mode
            "",  # environment_dna
            style_dna
        )
        
        self.store.log_event("project_created", project_id, metadata)
        return project_id

    def update_memory(self, project_id: str, char_dna: str, env_dna: str, style_dna: str):
        self.store.update_project_memory(project_id, char_dna, env_dna, style_dna)
        self.store.log_event("memory_updated", project_id, {
            "char_dna_len": len(char_dna),
            "env_dna_len": len(env_dna),
            "style_dna_len": len(style_dna)
        })

    def create_episode(self, project_id: str, title: str) -> str:
        # Get project to find current snapshot
        project = self.store.get_project(project_id)
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        snapshot_id = project.get('memory_snapshot_id')
        if not snapshot_id:
            raise ValueError(f"Project {project_id} has no bound memory snapshot")

        episode_id = str(uuid.uuid4())
        self.store.create_episode(episode_id, project_id, snapshot_id, title)
        self.store.log_event("episode_started", episode_id, {"project_id": project_id, "title": title})
        return episode_id

    def add_scenes(self, episode_id: str, scenes_data: List[Dict]):
        """
        Add batch of scenes to an episode.
        Inherit duration from project if not specified.
        """
        # Find episode and project to get duration
        with self.store._get_connection() as conn:
            row = conn.execute("""
                SELECT p.duration_target FROM projects p 
                JOIN episodes e ON e.project_id = p.id 
                WHERE e.id = ?
            """, (episode_id,)).fetchone()
            default_duration = row['duration_target'] if row else 5

        for idx, data in enumerate(scenes_data):
            if 'duration_target' not in data:
                data['duration_target'] = default_duration
            
            scene_id = str(uuid.uuid4())
            self.store.upsert_scene(scene_id, episode_id, idx, data)
        
        self.store.log_event("scenes_added", episode_id, {"count": len(scenes_data)})

    def get_episode_details(self, episode_id: str) -> Dict:
        with self.store._get_connection() as conn:
            row = conn.execute("SELECT * FROM episodes WHERE id = ?", (episode_id,)).fetchone()
            if not row:
                raise ValueError(f"Episode {episode_id} not found")
            
            episode = dict(row)
            episode['scenes'] = self.store.get_scenes_by_episode(episode_id)
            return episode

    def get_project_list(self) -> List[Dict]:
        with self.store._get_connection() as conn:
            rows = conn.execute("SELECT id, name, created_at, memory_snapshot_id FROM projects ORDER BY created_at DESC").fetchall()
            return [dict(row) for row in rows]
