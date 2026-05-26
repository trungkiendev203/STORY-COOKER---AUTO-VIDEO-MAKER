import uuid
import json
from typing import Dict
from storage.sqlite_store import SQLiteStore
from memory.memory_layer import MemoryLayer

class SnapshotManager:
    """
    Creates and manages immutable memory snapshots for episodes.
    """
    def __init__(self, store: SQLiteStore, memory_layer: MemoryLayer):
        self.store = store
        self.memory_layer = memory_layer

    def freeze(self, project_id: str) -> str:
        """
        Captures the current state of project memory into an immutable snapshot.
        Returns snapshot_id.
        """
        memory_data = self.memory_layer.get_memory(project_id)
        snapshot_id = str(uuid.uuid4())
        
        # dna dict should match store expectings
        dna = {
            "character_dna": memory_data.get('character_dna', ''),
            "environment_dna": memory_data.get('environment_dna', ''),
            "style_dna": memory_data.get('style_dna', '')
        }
        self.store.save_snapshot(snapshot_id, project_id, dna)
        self.store.log_event("memory_frozen", snapshot_id, {"project_id": project_id})
        
        return snapshot_id

    def get_snapshot(self, snapshot_id: str) -> Dict:
        return self.store.get_snapshot(snapshot_id)
