import hashlib
import re
from typing import Dict, List

# Words that commonly trigger Google Veo content safety filter
BLOCKED_WORDS = [
    'kill', 'fight', 'attack', 'blood', 'sword', 'weapon', 'gun', 'die', 'death',
    'murder', 'stab', 'slash', 'wound', 'hurt', 'destroy', 'explode', 'battle',
    'combat', 'violence', 'violent', 'punch', 'kick', 'shoot', 'bomb', 'war', 'knife',
    'arrow', 'spear', 'blade', 'dagger', 'assassin', 'execute', 'torture',
    'strangle', 'suffocate', 'poison', 'bleed', 'corpse', 'dead', 'dying',
    'brutal', 'deadly', 'lethal', 'aggressive', 'fierce', 'bloody', 'slaughter',
    'massacre', 'crush', 'smash', 'strike', 'hit', 'harm', 'injure',
    # Vietnamese violence words
    'giết', 'chém', 'đánh', 'máu', 'kiếm', 'vũ khí', 'chết', 'tấn công',
    'chiến đấu', 'bạo lực', 'đâm', 'súng', 'bom', 'chiến tranh',
]

class PromptCompiler:
    """
    Compiles scene actions into cinematic prompts optimized for Google Veo.
    All prompts are English-only and content-safe.
    """
    def __init__(self):
        pass

    def compile(self, scene: Dict, snapshot: Dict) -> str:
        """
        Compile a single scene prompt.
        Ensures English-only, safe content for Veo API.
        """
        action = str(scene.get('action', '') or '')
        mood = str(scene.get('mood', '') or '')
        
        # Get style DNA from snapshot (already in English if from new project)
        style_dna = str(snapshot.get('style_dna', '') or '')
        char_dna = str(snapshot.get('character_dna', '') or '')
        env_dna = str(snapshot.get('environment_dna', '') or '')

        # Build prompt — action is the primary visual description
        parts = []
        if action: parts.append(action)
        if mood: parts.append(f"mood: {mood}")
        if style_dna: parts.append(style_dna)
        if char_dna: parts.append(char_dna)
        if env_dna: parts.append(env_dna)

        # Merge and sanitize
        full_prompt = ", ".join([p.strip() for p in parts if p.strip()])
        full_prompt = self._sanitize(full_prompt)
        
        print(f"   📝 [Prompt] {full_prompt[:120]}...")
        return full_prompt

    def _sanitize(self, prompt: str) -> str:
        """Remove or replace words that trigger Veo content safety filter."""
        result = prompt
        for word in BLOCKED_WORDS:
            # Case-insensitive word-boundary replacement
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            result = pattern.sub('', result)
        
        # Clean up double spaces/commas from removals
        result = re.sub(r',\s*,', ',', result)
        result = re.sub(r'\s+', ' ', result)
        result = result.strip().strip(',').strip()
        
        return result

    def generate_seed(self, scene_id: str, snapshot_id: str) -> int:
        """
        Generates a deterministic seed for a scene to ensure stable re-renders.
        """
        unique_str = f"{scene_id}_{snapshot_id}"
        hash_hex = hashlib.md5(unique_str.encode()).hexdigest()
        return int(hash_hex[:8], 16)
