import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add root to sys.path
sys.path.append(str(Path(__file__).parent))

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

def main():
    load_dotenv()
    
    # 1. Initialize Components
    store = SQLiteStore()
    pm = ProjectManager(store)
    ml = MemoryLayer(store)
    sm = SnapshotManager(store, ml)
    se = ScriptEngine()
    pc = PromptCompiler()
    
    orchestrator = Orchestrator(pm, sm, se, pc)
    
    client = VeoClient()
    queue = RenderQueue(store, client)
    stitcher = VideoStitcher()

    # Start the async render worker
    queue.start()

    print("--- 🎬 STORY-COOKER PROTOTYPE DEMO ---")
    
    # 2. Create or Select Project
    project_name = "Space Odyssey"
    project_id = pm.create_project(project_name, "A story about a lost astronaut.")
    print(f"✅ Project Created: {project_id}")

    # 3. Setup Memory (Character DNA)
    char_dna = "A veteran astronaut in a white suit with a gold visor, slightly weathered."
    style_dna = "Cyberpunk cinematic, anamorphic lens, neon lighting."
    pm.update_memory(project_id, char_dna, "A spaceship cockpit with many buttons.", style_dna)
    print("✅ Memory Initialized.")

    # 4. Run Full Pipeline for Episode 1
    print("\n📝 Generating Episode 1...")
    episode_id = orchestrator.run_full_pipeline(
        project_id, 
        idea="The astronaut finds a mysterious monolith at the edge of the galaxy.",
        episode_title="The Monolith"
    )
    print(f"🚀 Episode Pipeline Started: {episode_id}")

    # 5. Wait for Rendering (This normally happens in the background)
    print("⏳ Waiting for scenes to render (Simulated)...")
    if queue.wait_until_done(episode_id):
        print("✅ Rendering Completed.")
        
        # 6. Final Stitching
        scenes = store.get_scenes_by_episode(episode_id)
        scene_paths = [s['render_output_path'] for s in scenes]
        
        print("🎬 Stitching Final Episode...")
        final_video = stitcher.stitch(episode_id, scene_paths)
        print(f"🎉 SUCCESS! Final video at: {final_video}")
    else:
        print("❌ Rendering Failed.")

    queue.stop()

if __name__ == "__main__":
    main()
