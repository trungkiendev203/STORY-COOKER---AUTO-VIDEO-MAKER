import subprocess
import os
from typing import List
from pathlib import Path

class VideoStitcher:
    """
    Uses FFMPEG to stitch scenes into a final episode.
    """
    def stitch(self, episode_id: str, scene_paths: List[str], output_filename: str = "episode_final.mp4"):
        """
        Concatenates a list of mp4 files.
        """
        if not scene_paths:
            raise ValueError("No scenes to stitch")

        # Ensure output directory exists
        output_dir = Path(f"output/episodes/{episode_id}")
        output_dir.mkdir(parents=True, exist_ok=True)
        final_path = output_dir / output_filename

        # Create FFMPEG concat file
        concat_file = output_dir / "concat_list.txt"
        with open(concat_file, 'w', encoding='utf-8') as f:
            for path in scene_paths:
                # FFMPEG expects escaped paths or relative paths in the list file
                f.write(f"file '{os.path.abspath(path)}'\n")

        try:
            # Run FFMPEG concat command
            # -f concat: Use concat demuxer
            # -safe 0: Allow absolute paths
            # -c copy: Just copy streams (no re-encoding, extremely fast)
            cmd = [
                "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                "-i", str(concat_file),
                "-c", "copy",
                str(final_path)
            ]
            
            print(f"🎬 [Stitcher] Concatenating {len(scene_paths)} scenes...")
            subprocess.run(cmd, check=True, capture_output=True)
            
            print(f"✅ [Stitcher] Episode final created: {final_path}")
            return str(final_path)
            
        except subprocess.CalledProcessError as e:
            print(f"❌ [Stitcher] FFMPEG failed: {e.stderr.decode()}")
            raise Exception(f"FFMPEG stitching failed: {e.stderr.decode()}")
        finally:
            if concat_file.exists():
                concat_file.unlink() # Cleanup
