"""
Myst Voice Director — multi-voice narration and dialogue for the Myst GM.

The GM MUST use this tool to voice narration, NPCs, and player dialogue when a
scene benefits from distinct speakers. It renders a directed scene using
Kokoro 82M (hexgrad/kokoro-82m) via OpenRouter — one voice per speaker, stitched
into a single MP3 saved into tmp/.

SCRIPT FORMAT — prefix EACH line with a speaker tag, then the spoken text
(optional delivery direction in square brackets is accepted but IGNORED,
because Kokoro's voice does the acting):

    <|speaker:0|>[low, gravelly, world-weary noir narrator] The rain fell.
    <|speaker:1|>[gruff male guard, suspicious] Halt. State your business.
    <|speaker:2|>[young female netrunner, confident] I have a message.

- Each <|speaker:N|> maps to voice slot N (0 = narrator).
- Keep each character on the SAME speaker tag throughout the scene.
- Untagged text defaults to speaker 0.

Voices are configured from the environment (see .env.local):

  OPENROUTER_API_KEY  = your OpenRouter key
  KOKORO_VOICES       = comma-separated Kokoro voice IDs, one per slot, e.g.
                       "am_onyx,am_echo,am_fenrir,af_nova,am_adam"
  KOKORO_MODEL        = model slug, default "hexgrad/kokoro-82m"
"""
import json
import os
import re
import subprocess
import tempfile
import urllib.request

KOKORO_URL = "https://openrouter.ai/api/v1/audio/speech"
SPEAKER_RE = re.compile(r"<\s*\|\s*speaker\s*:\s*(\d+)\s*\|\s*>", re.IGNORECASE)
DIRECTION_RE = re.compile(r"\[[^\]]*\]")


def _split_lines(script: str):
    """Split a script into (speaker_index, spoken_text) pairs.

    The script alternates text and speaker tags. We walk the text, tracking the
    most recent speaker tag; each chunk of plain text is emitted with that
    speaker. Bracket directions are stripped from the spoken text.
    """
    speaker = 0
    lines = []  # (speaker, text)
    pos = 0
    for m in SPEAKER_RE.finditer(script):
        if m.start() > pos:
            chunk = script[pos:m.start()]
            if _clean(chunk):
                lines.append((speaker, _clean(chunk)))
        speaker = int(m.group(1))
        pos = m.end()
    tail = script[pos:]
    if _clean(tail):
        lines.append((speaker, _clean(tail)))
    return lines


def _clean(text: str) -> str:
    """Strip bracket directions and surrounding whitespace."""
    return " ".join(DIRECTION_RE.sub("", text).split()).strip()


class Tools:
    class Valves:
        # Prefer OPENROUTER_API_KEY in the environment (set via .env.local).
        OPENROUTER_API_KEY: str = ""

    def voice_scene(self, script: str) -> str:
        """
        Render a multi-speaker scene to audio with Kokoro 82M voices.

        Provide a script where each line is prefixed with a speaker tag and
        (optionally) a bracketed delivery direction, e.g.:
            "<|speaker:0|>[calm narrator] The rain fell."
            "<|speaker:1|>[gruff guard] Halt."
        Each speaker slot is voiced by the Kokoro voice configured for it
        (KOKORO_VOICES env, one ID per slot). Returns a confirmation with the
        scene id and line count; the stitched MP3 is saved into myst/tmp/.

        :param script: The directed scene text (speaker tags + text).
        :return: A confirmation string with the scene id and line count.
        """
        key = os.environ.get("OPENROUTER_API_KEY") or self.Valves.OPENROUTER_API_KEY
        model = os.environ.get("KOKORO_MODEL") or "hexgrad/kokoro-82m"
        voices = os.environ.get("KOKORO_VOICES", "").split(",")
        voices = [v.strip() for v in voices if v.strip()]
        if not key:
            return "Error: OPENROUTER_API_KEY not set. Add it to .env.local and restart the stack."
        if not voices:
            return "Error: KOKORO_VOICES not set in .env.local (comma-separated Kokoro voice IDs, one per speaker)."

        scene_id = self._hash(script.strip())
        lines = _split_lines(script)
        if not lines:
            return "Error: no dialogue detected. Put each line after a <|speaker:N|> tag."

        audio_segments = []  # MP3 bytes per line
        rendered = []
        for idx, (speaker, text) in enumerate(lines):
            voice = voices[speaker % len(voices)]
            data = self._synthesize(text, voice, key, model)
            if not data:
                return f"Error: TTS failed for line {idx + 1} (speaker {speaker})."
            audio_segments.append(data)
            rendered.append((speaker, voice, text))

        out_path = self._save_audio(scene_id, audio_segments)
        lines_desc = ", ".join(f"spk{sp}:{v}" for sp, v, _ in rendered)
        return f"Voiced scene {scene_id}: {len(rendered)} line(s) [{lines_desc}]. Audio saved to {out_path}"

    # ------------------------------------------------------------------ #

    def _synthesize(self, text: str, voice: str, key: str, model: str) -> bytes | None:
        payload = {"model": model, "input": text, "voice": voice, "response_format": "mp3"}
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            KOKORO_URL,
            data=data,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            print(f"TTS error {e.code}: {e.read().decode('utf-8', 'replace')[:200]}")
            return None

    def _save_audio(self, scene_id: str, segments: list) -> str:
        base_dir = os.path.join(os.path.dirname(__file__), "..", "tmp")
        os.makedirs(base_dir, exist_ok=True)
        out_path = os.path.join(base_dir, f"scene_{scene_id}.mp3")
        if len(segments) == 1:
            with open(out_path, "wb") as f:
                f.write(segments[0])
            return out_path
        # Stitch multiple MP3 segments with ffmpeg (same codec/params per part).
        with tempfile.TemporaryDirectory() as td:
            parts = []
            for i, seg in enumerate(segments):
                p = os.path.join(td, f"p{i}.mp3")
                with open(p, "wb") as f:
                    f.write(seg)
                parts.append(p)
            listf = os.path.join(td, "list.txt")
            with open(listf, "w") as f:
                for p in parts:
                    f.write(f"file '{p}'\n")
            r = subprocess.run(
                ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listf, "-c", "copy", out_path],
                capture_output=True,
                text=True,
            )
            if r.returncode != 0:
                raise RuntimeError(f"ffmpeg stitch failed: {r.stderr[-400:]}")
        return out_path

    def _hash(self, text: str) -> str:
        import hashlib

        return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]