import sqlite3
import json
import os
from pathlib import Path
from typing import List, Optional, Dict, Any

class SQLiteStore:
    """
    Persistence layer using SQLite for atomic writes and crash recovery.
    Follows the spec in flow.md.
    """
    def __init__(self, db_path: str = "storage/story_cooker.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Initialize tables if they don't exist."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Projects Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    metadata TEXT,
                    character_memory TEXT,
                    environment_memory TEXT,
                    style_dna TEXT,
                    aspect_ratio TEXT,
                    duration_target INTEGER,
                    preset_version TEXT,
                    memory_snapshot_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Memory Snapshots Table (Immutable)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memory_snapshots (
                    id TEXT PRIMARY KEY,
                    project_id TEXT,
                    character_dna TEXT,
                    environment_dna TEXT,
                    style_dna TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (project_id) REFERENCES projects (id)
                )
            """)
            
            # Episodes Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS episodes (
                    id TEXT PRIMARY KEY,
                    project_id TEXT,
                    snapshot_id TEXT,
                    title TEXT,
                    status TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (project_id) REFERENCES projects (id),
                    FOREIGN KEY (snapshot_id) REFERENCES memory_snapshots (id)
                )
            """)
            
            # Scenes Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS scenes (
                    id TEXT PRIMARY KEY,
                    episode_id TEXT,
                    scene_index INTEGER,
                    prompt TEXT,
                    status TEXT,
                    render_output_path TEXT,
                    narration TEXT,
                    action TEXT,
                    mood TEXT,
                    duration_target INTEGER,
                    attempt_count INTEGER DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (episode_id) REFERENCES episodes (id)
                )
            """)
            
            # Event Log Table (Append-only)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS event_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT,
                    entity_id TEXT,
                    data TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
        
        # Run migrations for existing databases
        self._run_migrations()

    def _run_migrations(self):
        """Adds missing columns to existing tables."""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Get existing columns for projects
            cursor.execute("PRAGMA table_info(projects)")
            cols = [row['name'] for row in cursor.fetchall()]
            
            migrations = [
                ("aspect_ratio", "TEXT"),
                ("duration_target", "INTEGER"),
                ("preset_version", "TEXT"),
                ("memory_snapshot_id", "TEXT"),
                ("character_memory", "TEXT"),
                ("environment_memory", "TEXT"),
                ("style_dna", "TEXT")
            ]
            
            for col_name, col_type in migrations:
                if col_name not in cols:
                    try:
                        cursor.execute(f"ALTER TABLE projects ADD COLUMN {col_name} {col_type}")
                        print(f"🔧 Migrated: Added {col_name} to projects")
                    except sqlite3.OperationalError:
                        pass # Column might already exist or table is empty

            # Episodes migrations
            cursor.execute("PRAGMA table_info(episodes)")
            ep_cols = [row['name'] for row in cursor.fetchall()]
            if "snapshot_id" not in ep_cols:
                try:
                    cursor.execute("ALTER TABLE episodes ADD COLUMN snapshot_id TEXT")
                    print("🔧 Migrated: Added snapshot_id to episodes")
                except sqlite3.OperationalError:
                    pass
            if "thumbnail_path" not in ep_cols:
                try:
                    cursor.execute("ALTER TABLE episodes ADD COLUMN thumbnail_path TEXT")
                    print("🔧 Migrated: Added thumbnail_path to episodes")
                except sqlite3.OperationalError:
                    pass

            # Scenes migrations
            cursor.execute("PRAGMA table_info(scenes)")
            sc_cols = [row['name'] for row in cursor.fetchall()]
            if "attempt_count" not in sc_cols:
                try:
                    cursor.execute("ALTER TABLE scenes ADD COLUMN attempt_count INTEGER DEFAULT 1")
                    print("🔧 Migrated: Added attempt_count to scenes")
                except sqlite3.OperationalError:
                    pass
            
            # memory_snapshots migrations (check for new character_dna etc)
            cursor.execute("PRAGMA table_info(memory_snapshots)")
            ms_cols = [row['name'] for row in cursor.fetchall()]
            ms_migrations = [
                ("character_dna", "TEXT"),
                ("environment_dna", "TEXT"),
                ("style_dna", "TEXT")
            ]
            for col_name, col_type in ms_migrations:
                if col_name not in ms_cols:
                    try:
                        cursor.execute(f"ALTER TABLE memory_snapshots ADD COLUMN {col_name} {col_type}")
                        print(f"🔧 Migrated: Added {col_name} to memory_snapshots")
                    except sqlite3.OperationalError:
                        pass

            # Sanitize unsupported aspect_ratios in existing projects
            conn.execute("UPDATE projects SET aspect_ratio = '16:9' WHERE aspect_ratio NOT IN ('16:9', '9:16')")

            # Clean up corrupted scenes with NULL prompts (from old upsert bug)
            conn.execute("UPDATE scenes SET status = 'failed' WHERE prompt IS NULL AND status IN ('pending', 'retrying', 'rendering')")

            conn.commit()

    # --- Project Operations ---
    
    def create_project(self, project_id: str, name: str, metadata: Dict):
        with self._get_connection() as conn:
            conn.execute(
                """INSERT INTO projects 
                   (id, name, metadata, aspect_ratio, duration_target, preset_version, memory_snapshot_id) 
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    project_id, name, json.dumps(metadata), 
                    metadata.get('aspect_ratio'), metadata.get('duration_target'),
                    metadata.get('preset_version'), metadata.get('memory_snapshot_id')
                )
            )
            conn.commit()

    def update_project_memory(self, project_id: str, char_mem: str, env_mem: str, style_dna: str):
        # Check if project is locked
        if self.get_episode_count(project_id) > 0:
            raise ValueError("Project is locked: Cannot modify memory after episodes are created.")
            
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE projects SET character_memory = ?, environment_memory = ?, style_dna = ? WHERE id = ?",
                (char_mem, env_mem, style_dna, project_id)
            )
            conn.commit()

    def get_project(self, project_id: str) -> Optional[Dict]:
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
            return dict(row) if row else None

    # --- Snapshot Operations ---

    def save_snapshot(self, snapshot_id: str, project_id: str, dna: Dict):
        with self._get_connection() as conn:
            conn.execute(
                """INSERT INTO memory_snapshots (id, project_id, character_dna, environment_dna, style_dna) 
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    snapshot_id, project_id, 
                    dna.get('character_dna'), dna.get('environment_dna'), dna.get('style_dna')
                )
            )
            conn.commit()

    def get_snapshot(self, snapshot_id: str) -> Optional[Dict]:
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM memory_snapshots WHERE id = ?", (snapshot_id,)).fetchone()
            return dict(row) if row else None

    def get_episode_count(self, project_id: str) -> int:
        with self._get_connection() as conn:
            row = conn.execute("SELECT COUNT(*) as cnt FROM episodes WHERE project_id = ?", (project_id,)).fetchone()
            return row['cnt'] if row else 0

    def get_scenes_by_episode(self, episode_id: str) -> List[Dict]:
        with self._get_connection() as conn:
            rows = conn.execute("SELECT * FROM scenes WHERE episode_id = ? ORDER BY scene_index ASC", (episode_id,)).fetchall()
            return [dict(row) for row in rows]

    # --- Episode Operations ---

    def create_episode(self, episode_id: str, project_id: str, snapshot_id: str, title: str):
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO episodes (id, project_id, snapshot_id, title, status) VALUES (?, ?, ?, ?, ?)",
                (episode_id, project_id, snapshot_id, title, "created")
            )
            conn.commit()

    def update_episode_thumbnail(self, episode_id: str, thumbnail_path: str):
        """Update the thumbnail path for an episode."""
        with self._get_connection() as conn:
            conn.execute(
                "UPDATE episodes SET thumbnail_path = ? WHERE id = ?",
                (thumbnail_path, episode_id)
            )
            conn.commit()

    # --- Scene Operations ---

    def upsert_scene(self, scene_id: str, episode_id: str, scene_index: int, data: Dict):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM scenes WHERE id = ?", (scene_id,))
            if cursor.fetchone():
                # Only update fields that are present in data dict
                allowed_fields = ['prompt', 'status', 'render_output_path', 'narration', 'action', 'mood', 'duration_target', 'attempt_count']
                set_parts = []
                values = []
                for field in allowed_fields:
                    if field in data:
                        set_parts.append(f"{field} = ?")
                        values.append(data[field])
                if set_parts:
                    values.append(scene_id)
                    sql = f"UPDATE scenes SET {', '.join(set_parts)} WHERE id = ?"
                    cursor.execute(sql, values)
            else:
                cursor.execute("""
                    INSERT INTO scenes (
                        id, episode_id, scene_index, prompt, status, 
                        render_output_path, narration, action, mood, duration_target, attempt_count
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    scene_id, episode_id, scene_index, data.get('prompt'), 
                    data.get('status', 'pending'), data.get('render_output_path'),
                    data.get('narration'), data.get('action'), data.get('mood'), 
                    data.get('duration_target', 8), data.get('attempt_count', 1)
                ))
            conn.commit()

    def get_scenes_by_episode(self, episode_id: str) -> List[Dict]:
        with self._get_connection() as conn:
            rows = conn.execute("SELECT * FROM scenes WHERE episode_id = ? ORDER BY scene_index", (episode_id,)).fetchall()
            return [dict(row) for row in rows]

    # --- Log Operations ---

    def log_event(self, event_type: str, entity_id: str, data: Dict):
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO event_logs (event_type, entity_id, data) VALUES (?, ?, ?)",
                (event_type, entity_id, json.dumps(data))
            )
            conn.commit()
