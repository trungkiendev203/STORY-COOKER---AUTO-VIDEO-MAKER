import uuid
import json
from typing import Dict, Optional
from storage.sqlite_store import SQLiteStore

class MemoryLayer:
    """
    Handles Character, Environment, and Style DNA.
    Memory is updated only at the Project level.
    """
    def __init__(self, store: SQLiteStore):
        self.store = store

    def get_memory(self, project_id: str) -> Dict:
        project = self.store.get_project(project_id)
        if not project:
            return {}
        return {
            "character_dna": project.get("character_memory") or "",
            "environment_dna": project.get("environment_memory") or "",
            "style_dna": project.get("style_dna") or ""
        }

    def update_memory(self, project_id: str, char_dna: str, env_dna: str, style_dna: str):
        self.store.update_project_memory(project_id, char_dna, env_dna, style_dna)
