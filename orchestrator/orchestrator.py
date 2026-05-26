import time
from typing import List, Dict, Optional
from orchestrator.project_manager import ProjectManager
from memory.snapshot_manager import SnapshotManager
from script.script_engine import ScriptEngine
from script.prompt_compiler import PromptCompiler

class Orchestrator:
    """
    Main pipeline controller. Orchestrates Idea -> Video Series.
    Follows coordinates only - no lower-level rendering or script logic.
    """
    def __init__(
        self, 
        project_manager: ProjectManager,
        snapshot_manager: SnapshotManager,
        script_engine: ScriptEngine,
        prompt_compiler: PromptCompiler
    ):
        self.project_manager = project_manager
        self.snapshot_manager = snapshot_manager
        self.script_engine = script_engine
        self.prompt_compiler = prompt_compiler

    def run_full_pipeline(self, project_id: str, idea: str, episode_title: str):
        """
        Executes the full automated workflow.
        """
        # 1. Fetch Project for Snapshot and Settings
        project = self.project_manager.store.get_project(project_id)
        if not project:
            raise ValueError("Project not found")
        
        snapshot_id = project.get('memory_snapshot_id')
        if not snapshot_id:
            # For legacy projects, create a snapshot now
            print(f"⚠️ Legacy project {project_id} detected. Creating snapshot...")
            snapshot_id = self.snapshot_manager.freeze(project_id)
            # Bind it to the project so we don't do this again
            with self.project_manager.store._get_connection() as conn:
                conn.execute("UPDATE projects SET memory_snapshot_id = ? WHERE id = ?", (snapshot_id, project_id))
                conn.commit()

        snapshot = self.project_manager.store.get_snapshot(snapshot_id)
        if not snapshot:
            raise ValueError("Snapshot not found")

        # 2. Create Episode Record
        episode_id = self.project_manager.create_episode(project_id, episode_title)

        # 3. Generate and Breakdown Script
        script = self.script_engine.generate_script(idea)
        scenes_data = self.script_engine.breakdown_to_scenes(script)

        # 4. Compile Prompts with DNA and Seed
        for scene in scenes_data:
            scene['prompt'] = self.prompt_compiler.compile(scene, snapshot)
            # Deterministic seed logic
            seed = self.prompt_compiler.generate_seed(str(scene.get('action', '')) or 'default', snapshot_id)
            scene['prompt'] = f"{scene['prompt']} --seed {seed}"
            scene['status'] = 'pending'
            scene['duration_target'] = project.get('duration_target') or 8

        # 5. Save Scenes to Storage
        self.project_manager.add_scenes(episode_id, scenes_data)

        return episode_id

    def update_scene_prompt(self, scene_id: str, new_prompt_raw: str):
        """
        Allows manual prompt adjustment before re-rendering.
        """
        # Fetch existing scene and snapshot context
        # Then re-compile or manually override
        pass
