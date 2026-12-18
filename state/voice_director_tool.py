"""
Myst Voice Director — multi-voice narration and dialogue for the Myst GM.

The GM uses this tool to voice narration, NPCs, and player dialogue. It renders a
directed scene with Kokoro 82M (hexgrad/kokoro-82m) via OpenRouter — one voice per
character, stitched into one MP3 — and ATTACHES it to the chat so the player can
play it inline while reading the scene. It does not leave temp copies around; to
re-listen, re-run voice_scene.

CONSISTENT VOICES: label each line by CHARACTER NAME, not a slot number. The GM
reads `state/voice_casting.md` (single source of truth for character->voice) and
passes the resulting map via the `casting` parameter. The same character always
resolves to the same Kokoro voice, scene after scene.

SCRIPT FORMAT — prefix each line with a character tag, then (optionally) a
direction in square brackets, then the spoken text:

    <|character:Narrator|>[low, gravelly, world-weary noir narrator] The rain fell.
    <|character:Juno Kade|>[smoked-out fixer, wheedling] Moth. You're late.
    <|character:Brass|>[flat muscle, monotone] Brass. Muscle. Mostly.

Backward-compatible: `<|speaker:N|>` is also accepted and uses KOKORO_VOICES by index.

Parameters:
  script   - the directed scene text (character tags + text)
  casting  - optional JSON object mapping character name -> Kokoro voice,
             e.g. {"Narrator":"am_onyx","Juno Kade":"am_echo","Brass":"am_fenrir"}.
             Characters not in casting fall back to KOKORO_VOICES by appearance
             order (first new character = KOKORO_VOICES[0], etc.) so a scene still
             renders even if the GM omitted the map; the returned message lists
             which voice each character used so the GM can persist it to
             voice_casting.md.

Environment (see .env.local):
  OPENROUTER_API_KEY  = your OpenRouter key
  KOKORO_VOICES       = comma-separated Kokoro voice IDs, default pool
"""
import io
import json
import os
import re
import subprocess
import tempfile
import urllib.request

KOKORO_URL = "https://openrouter.ai/api/v1/audio/speech"
CHAR_RE = re.compile(r"<\s*\|\s*character\s*:\s*([^|]+?)\s*\|\s*>", re.IGNORECASE)
SPEAKER_RE = re.compile(r"<\s*\|\s*speaker\s*:\s*(\d+)\s*\|\s*>", re.IGNORECASE)
DIRECTION_RE = re.compile(r"\[[^\]]*\]")


def _split_lines(script: str):
    """Return [(label, spoken_text), ...] where label is a character name or
    a '#N' speaker index for numeric tags. Directions are stripped."""
    lines = []
    # Find all character tags with their positions
    char_tags = [(m.start(), m.group(1).strip(), m.end()) for m in CHAR_RE.finditer(script)]
    spk_tags = [(m.start(), m.group(1), m.end()) for m in SPEAKER_RE.finditer(script)]

    if char_tags:
        # Mix character and speaker tags in order
        tags = sorted(char_tags + [(s, f"#{i}", e) for s, i, e in spk_tags])
        last_end = 0
        cur_label = "#0"
        for start, label, end in tags:
            text = script[last_end:start]
            if _clean(text):
                lines.append((cur_label, _clean(text)))
            cur_label = label
            last_end = end
        tail = script[last_end:]
        if _clean(tail):
            lines.append((cur_label, _clean(tail)))
    else:
        # numeric only
        speaker = 0
        pos = 0
        for m in SPEAKER_RE.finditer(script):
            if m.start() > pos:
                chunk = _clean(script[pos:m.start()])
                if chunk:
                    lines.append((f"#{speaker}", chunk))
            speaker = int(m.group(1))
            pos = m.end()
        tail = _clean(script[pos:])
        if tail:
            lines.append((f"#{speaker}", tail))
    return lines


def _clean(text: str) -> str:
    """Strip bracket directions and collapse whitespace."""
    return " ".join(DIRECTION_RE.sub("", text).split()).strip()


def _resolve(voices_pool, casting, used, label):
    """Resolve a character label to a Kokoro voice id."""
    if isinstance(casting, dict):
        key = label.lstrip("#") if label.startswith("#") else label
        if key in casting and casting[key]:
            return casting[key]
    if label.startswith("#"):
        idx = int(label[1:])
        return voices_pool[idx % len(voices_pool)]
    # named character: first appearance gets next unused pool voice
    if label not in used:
        taken = set(casting.values()) if casting else set()
        for v in voices_pool:
            if v not in taken and v not in set(used.values()):
                used[label] = v
                break
        else:
            used[label] = voices_pool[len(used) % len(voices_pool)]
    return used[label]


class Tools:
    class Valves:
        # Prefer OPENROUTER_API_KEY in the environment (set via .env.local).
        OPENROUTER_API_KEY: str = ""

    async def voice_scene(
        self,
        script: str,
        casting: str = "",
        __request__=None,
        __user__=None,
        __event_emitter__=None,
        __chat_id__=None,
        __message_id__=None,
    ) -> str:
        """
        Render a multi-speaker scene with consistent per-character Kokoro voices
        and attach the audio to the chat (playable inline, no popup needed).

        Provide a script with a character tag before each line, e.g.:
            "<|character:Narrator|>[calm narrator] The rain fell."
            "<|character:Juno Kade|>[smoked-out fixer] Moth. You're late."
        Pass `casting` (JSON object of character->voice) so characters keep the
        same voice across scenes. Returns a confirmation including the character
        -> voice map used.

        :param script: The directed scene text (character tags + text).
        :param casting: Optional JSON object mapping character name to Kokoro voice.
        :return: Confirmation string with the voice map used; audio is attached
            to the chat as a playable file.
        """
        key = os.environ.get("OPENROUTER_API_KEY") or self.Valves.OPENROUTER_API_KEY
        if not key:
            return "Error: OPENROUTER_API_KEY not set. Add it to .env.local and restart the stack."
        voices_pool = [v.strip() for v in os.environ.get("KOKORO_VOICES", "").split(",") if v.strip()] or [
            "am_onyx", "am_echo", "am_fenrir", "af_nova", "am_adam",
            "am_puck", "am_eric", "am_liam", "am_michael", "af_kore",
        ]
        casting_obj = {}
        if casting:
            try:
                casting_obj = json.loads(casting)
            except Exception:
                # also accept "Name=voice,Name=voice"
                for pair in casting.split(","):
                    if "=" in pair:
                        k, v = pair.split("=", 1)
                        casting_obj[k.strip()] = v.strip()

        scene_id = self._hash(script.strip())
        lines = _split_lines(script)
        if not lines:
            return "Error: no dialogue detected. Put each line after a <|character:Name|> tag."

        segments = []
        resolved = []
        used_map = {}
        for label, text in lines:
            voice = _resolve(voices_pool, casting_obj, used_map, label)
            resolved.append((label, voice))
            data = self._synthesize(text, voice, key)
            if not data:
                return f"Error: TTS failed for line starting '{text[:30]}'."
            segments.append(data)

        mp3_bytes = self._stitch(scene_id, segments)
        if not mp3_bytes:
            return "Error: ffmpeg failed to stitch the audio."

        attach = await self._attach_audio(
            mp3_bytes, scene_id, __request__, __user__, __event_emitter__, __chat_id__, __message_id__
        )
        usage = "; ".join(f"{label} -> {voice}" for label, voice in resolved)
        return f"Voiced scene {scene_id}: {len(lines)} line(s). Casting used: {usage}. {attach}"

    # ------------------------------------------------------------------ #

    def _synthesize(self, text: str, voice: str, key: str):
        payload = {"model": "hexgrad/kokoro-82m", "input": text, "voice": voice, "response_format": "mp3"}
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

    def _stitch(self, scene_id: str, segments: list) -> bytes | None:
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
            out = os.path.join(td, "out.mp3")
            r = subprocess.run(
                ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listf, "-c", "copy", out],
                capture_output=True,
                text=True,
            )
            if r.returncode != 0:
                print("ffmpeg error:", r.stderr[-400:])
                return None
            with open(out, "rb") as f:
                return f.read()

    async def _attach_audio(self, mp3_bytes, scene_id, request, user, event_emitter, chat_id, message_id) -> str:
        try:
            from open_webui.models.files import Files, FileForm
            from open_webui.storage.provider import Storage
            from open_webui.models.chats import Chats

            if not request or not user:
                return "Audio ready (chat attachment unavailable in this context)."

            user_id = user.get("id") if isinstance(user, dict) else getattr(user, "id", None)
            if not user_id:
                return "Audio ready (no user id to attach)."

            import uuid

            file_id = str(uuid.uuid4())
            filename = f"voice_scene_{scene_id}.mp3"

            _, stored_path = Storage.upload_file(io.BytesIO(mp3_bytes), filename, {})
            file_item = await Files.insert_new_file(
                user_id,
                FileForm(
                    id=file_id,
                    filename=filename,
                    path=stored_path,
                    data={"content_type": "audio/mpeg"},
                    meta={"content_type": "audio/mpeg", "name": filename},
                ),
            )
            if not file_item:
                return "Audio ready (could not register file in Open WebUI)."

            content_url = f"/api/v1/files/{file_id}/content"
            file_entry = {
                "type": "file",
                "id": file_id,
                "name": filename,
                "url": content_url,
                "path": content_url,
                "content_type": "audio/mpeg",
                "size": len(mp3_bytes),
                "meta": {"content_type": "audio/mpeg", "name": filename},
            }

            if chat_id and message_id:
                try:
                    await Chats.add_message_files_by_id_and_message_id(chat_id, message_id, [file_entry])
                except Exception as e:
                    print("add_message_files error:", e)

            if event_emitter:
                try:
                    await event_emitter({"type": "chat:message:files", "data": {"files": [file_entry]}})
                except Exception as e:
                    print("event_emitter error:", e)

            return f"Audio attached to chat (playable inline): {content_url}"
        except Exception as e:
            print("attach_audio error:", e)
            return f"Audio ready but could not attach to chat: {e}"

    def _hash(self, text: str) -> str:
        import hashlib

        return hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]