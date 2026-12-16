"""
Myst Voice Director — multi-voice narration and dialogue for the Myst GM.

The GM MUST use this tool to voice narration, NPCs, and player dialogue when a
scene benefits from distinct speakers. It sends a directed script to the Fish
Audio native API and returns the rendered MP3 saved into tmp/.

IMPORTANT — multi-speaker format (this is what actually separates voices):
Prefix EACH line with a speaker tag `<|speaker:N|>` (N = 0, 1, 2, ...) and put
the delivery direction in square brackets right after it:

    <|speaker:0|>[low, gravelly, world-weary noir narrator] The rain fell.
    <|speaker:1|>[gruff male guard, suspicious] Halt. State your business.
    <|speaker:2|>[young female netrunner, confident] I have a message.

- Each `<|speaker:N|>` maps to a voice slot. Untagged text defaults to speaker 0.
- Bracket directions change how that line is DELIVERED within its voice.
- Keep each character on the SAME speaker tag throughout the scene.

The model and API key are read from the environment:

  FISH_API_KEY  = your Fish Audio API key (sk-fish-...)
  FISH_MODEL    = Fish model slug. Default 's2.1-pro-free' (free tier).
                  Paid alternatives: 'drama-3', 's2.1-pro', 's3-pro'.

Reference clips: if you later want a fixed, distinctive voice per speaker,
provide `reference_ids=["model-or-clip-id-0", "...1"]` (one per speaker) or add
a reference audio clip per speaker. Without references the model uses its
default voices — speaker tags still separate the lines.
"""
import json
import os
import re
import urllib.request

FISH_URL = "https://api.fish.audio/v1/tts"


def _normalize_speaker_tags(text: str) -> str:
    """Accept '< | speaker:0 | >' or '<|speaker:0|>', output '<|speaker:0|>'."""
    return re.sub(r"<\s*\|\s*speaker\s*:\s*(\d+)\s*\|\s*>", r"<|speaker:\1|>", text)


class Tools:
    class Valves:
        # Optional. Prefer FISH_API_KEY in the environment (set via .env.local).
        FISH_API_KEY: str = ""

    def voice_scene(self, script: str, reference_ids: list = None) -> str:
        """
        Render a multi-speaker scene to audio via Fish Audio's native API.

        Provide a script where each line is prefixed with a speaker tag and a
        bracketed voice direction, e.g.:
            "<|speaker:0|>[calm narrator] The rain fell."
            "<|speaker:1|>[gruff guard] Halt."
        Returns a short confirmation with the scene id and line count; the MP3
        is saved into the myst workspace's tmp/ folder.

        :param script: The directed scene text (speaker tags + directions).
        :param reference_ids: Optional list of Fish voice/reference IDs, one
            per speaker (e.g. ["voice-a", "voice-b"]). Omit to use defaults.
        :return: A confirmation string with the scene id and line count.
        """
        key = os.environ.get("FISH_API_KEY") or self.Valves.FISH_API_KEY
        model = os.environ.get("FISH_MODEL") or "s2.1-pro-free"
        if not key:
            return "Error: FISH_API_KEY not set. Add it to .env.local and restart the stack."

        script = _normalize_speaker_tags(script.strip())
        scene_id = self._hash(script)
        audio = self._synthesize(script, key, model, reference_ids)
        out_path = self._save_audio(scene_id, audio)
        lines = self._count_lines(script)
        return f"Voiced scene {scene_id}: {lines} line(s). Audio saved to {out_path}"

    # ------------------------------------------------------------------ #

    def _synthesize(self, script: str, key: str, model: str, reference_ids) -> bytes:
        payload = {"text": script, "format": "mp3", "normalize": True}
        if reference_ids:
            payload["reference_id"] = list(reference_ids)
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            FISH_URL,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {key}",
                "model": model,
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.read()

    def _save_audio(self, scene_id: str, audio: bytes) -> str:
        base_dir = os.path.join(os.path.dirname(__file__), "..", "tmp")
        os.makedirs(base_dir, exist_ok=True)
        out_path = os.path.join(base_dir, f"scene_{scene_id}.mp3")
        with open(out_path, "wb") as f:
            f.write(audio)
        return out_path

    def _hash(self, text: str) -> str:
        import hashlib

        return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]

    def _count_lines(self, script: str) -> int:
        parts = re.split(r"\[[^\]]*\]", script)
        return sum(1 for p in parts if p.strip())