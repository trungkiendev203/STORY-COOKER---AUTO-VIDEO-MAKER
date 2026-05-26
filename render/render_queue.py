import threading
import time
import os
from typing import List, Dict
from storage.sqlite_store import SQLiteStore
from render.veo_client import VeoClient

class RenderQueue:
    """
    Async job manager for video rendering.
    Ensures idempotency and handles retries.
    """
    def __init__(self, store: SQLiteStore, client: VeoClient):
        self.store = store
        self.client = client
        self.is_running = False
        self._worker_thread = None

    def start(self):
        if not self.is_running:
            self.is_running = True
            # CRASH RECOVERY: Detect unfinished jobs and reset status to 'pending'
            self._recover_jobs()
            self._worker_thread = threading.Thread(target=self._process_queue, daemon=True)
            self._worker_thread.start()
            print("🔊 RenderQueue started with recovery enabled.")

    def _recover_jobs(self):
        """Scan for jobs stuck in 'rendering' and reset them."""
        with self.store._get_connection() as conn:
            conn.execute("UPDATE scenes SET status = 'pending' WHERE status = 'rendering'")
            conn.commit()

    def stop(self):
        self.is_running = False

    def submit_episode(self, episode_id: str):
        """Mark all scenes in an episode as pending for the worker to pick up."""
        self.store.log_event("render_batch_submitted", episode_id, {})

    def _process_queue(self):
        """Continuous worker that polls the DB for pending jobs."""
        while self.is_running:
            # Process ONE scene at a time to avoid rate limit floods
            with self.store._get_connection() as conn:
                row = conn.execute(
                    "SELECT * FROM scenes WHERE status = 'pending' OR status = 'retrying' ORDER BY scene_index ASC LIMIT 1"
                ).fetchone()
            
            if row:
                scene = dict(row)
                self._render_scene(scene)
                time.sleep(10)  # Wait between jobs to avoid rate limits
            else:
                time.sleep(5)  # No jobs, poll again later

    def _render_scene(self, scene: Dict):
        scene_id = scene['id']
        prompt = scene['prompt']
        episode_id = scene['episode_id']
        attempt = scene.get('attempt_count') or 1
        
        try:
            # 0. Get Project Metadata for aspect ratio
            with self.store._get_connection() as conn:
                proj = conn.execute("""
                    SELECT p.aspect_ratio FROM projects p 
                    JOIN episodes e ON e.project_id = p.id 
                    WHERE e.id = ?
                """, (episode_id,)).fetchone()
            aspect_ratio = proj['aspect_ratio'] if proj else "16:9"

            # 1. Update status to 'rendering'
            self.store.upsert_scene(scene_id, episode_id, scene['scene_index'], {"status": "rendering"})
            self.store.log_event("scene_render_started", scene_id, {"attempt": attempt})

            # 2. Generate and download video in one call (blocking)
            output_path = f"output/episodes/{episode_id}/scene_{scene_id}_v{attempt}.mp4"
            self.client.generate_and_download(
                prompt=prompt, 
                save_path=output_path, 
                aspect_ratio=aspect_ratio
            )
            
            # 3. Mark as completed
            self.store.upsert_scene(scene_id, episode_id, scene['scene_index'], {
                "status": "completed",
                "render_output_path": output_path,
                "attempt_count": attempt
            })
            self.store.log_event("scene_render_completed", scene_id, {"path": output_path, "version": attempt})

        except Exception as e:
            err_str = str(e)
            print(f"❌ Error rendering scene {scene_id}: {err_str}")
            
            # Rate limit handling: wait and retry later
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                wait = 30 * attempt  # 30s, 60s, 90s
                print(f"⏳ Rate limited. Waiting {wait}s before retrying...")
                time.sleep(wait)
                self.store.upsert_scene(scene_id, episode_id, scene['scene_index'], {
                    "status": "retrying",
                    "attempt_count": attempt + 1
                })
            else:
                self.store.upsert_scene(scene_id, episode_id, scene['scene_index'], {"status": "failed"})
            
            self.store.log_event("scene_render_failed", scene_id, {"error": err_str})

    def wait_until_done(self, episode_id: str):
        """Blocking call used by CLI/Orchestrator to wait for an episode to finish."""
        while True:
            scenes = self.store.get_scenes_by_episode(episode_id)
            if all(s['status'] == 'completed' for s in scenes):
                return True
            if any(s['status'] == 'failed' for s in scenes):
                return False
            time.sleep(5)
