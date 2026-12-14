"""
Myst Voice Director — multi-voice narration and dialogue for the Myst GM.

The GM MUST use this tool to voice narration, NPCs, and player dialogue when a
scene benefits from distinct speakers. It sends a directed script to the
Fish Audio `drama-3` model.

IMPORTANT — multi-speaker format (this is what actually separates voices):
Prefix EACH line with a speaker tag `< | speaker:N | >` (N = 0, 1, 2, ...) and
put the delivery direction in square brackets right after it:

    < | speaker:0 | >[low, gravelly, world-weary noir narrator] The rain fell.
    < | speaker:1 | >[gruff male guard, suspicious] Halt. State your business.
    < | speaker:2 | >[young female netrunner, confident] I have a message.

- Each `< | speaker:N | >` maps to a voice slot. Untagged text defaults to speaker 0.
- Bracket directions change how that line is DELIVERED within its voice.
- Only so many turns back-to-back on the same speaker keep that voice consistent.
- Keep each character on the SAME speaker tag throughout the scene.

For a single line (or a plain message with no tags), it still works — pass the
text with no brackets and it will be voiced in a neutral narration style.
"""
import base64
import json
import os
import re
import urllib.request

OPENROUTER_URL = "https://openrouter.ai/api/v1/audio/speech"
# Voice model used for multi-speaker scenes. Defaults to Fish Audio drama-3
# (a directed-performance model). Override with MYST_VOICE_MODEL in .env.local.
MODEL = os.environ.get("MYST_VOICE_MODEL") or "fish-audio/drama-3"


class Tools:
    class Valves:
        # Optional. Prefer the OPENROUTER_API_KEY environment variable (set on the
        # Myst host). This valve exists only as a fallback for environments that
        # cannot set the env var.
        OPENROUTER_API_KEY: str = ""

    def voice_scene(self, script: str, api_key: str = "") -> str:
        """
        Render a multi-speaker scene to audio using directed voices.

        Provide a script where each line is prefixed with a bracketed voice
        direction, e.g. "[gruff guard] Halt." / "[calm narrator] The rain fell."
        Returns a short confirmation with the number of voiced lines. The audio
        is saved into the myst workspace's tmp/ folder so the player can play it.

        :param script: The directed scene text. Put a [voice direction] before
            each line you want voiced distinctly.
        :param api_key: Your OpenRouter API key. If empty, the tool reads it from
            the OPENROUTER_API_KEY environment variable, then the valve.
        :return: A confirmation string with the scene id and line count.
        """
        import os

        key = api_key or os.environ.get("OPENROUTER_API_KEY") or getattr(self.Valves, "OPENROUTER_API_KEY", "")
        scene_id = self._hash(script)
        audio = self._synthesize(script, key)
        out_path = self._save_audio(scene_id, audio)
        lines = self._count_lines(script)
        return f"Voiced scene {scene_id}: {lines} line(s). Audio saved to {out_path}"

    # ------------------------------------------------------------------ #

    def _synthesize(self, script: str, key: str) -> bytes:
        payload = {
            "model": MODEL,
            "input": script.strip(),
            "response_format": "mp3",
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            OPENROUTER_URL,
            data=data,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()

    def _save_audio(self, scene_id: str, audio: bytes) -> str:
        import os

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