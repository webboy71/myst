"""
Myst Voice Director — multi-voice narration and dialogue for the Myst GM.

The GM MUST use this tool to voice narration, NPCs, and player dialogue when a
scene benefits from distinct speakers. It renders a directed scene using
Kokoro 82M (hexgrad/kokoro-82m) via OpenRouter — one voice per speaker, stitched
into a single MP3 — then ATTACHES that audio file to the chat so the player can
click and play it right in the conversation (no file hunting). It does not leave
temp copies around; to re-listen, the GM (or player) simply re-runs voice_scene.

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
"""
import io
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
    """Split a script into (speaker_index, spoken_text) pairs."""
    speaker = 0
    lines = []
    pos = 0
    for m in SPEAKER_RE.finditer(script):
        if m.start() > pos:
            chunk = _clean(script[pos:m.start()])
            if chunk:
                lines.append((speaker, chunk))
        speaker = int(m.group(1))
        pos = m.end()
    tail = _clean(script[pos:])
    if tail:
        lines.append((speaker, tail))
    return lines


def _clean(text: str) -> str:
    """Strip bracket directions and surrounding whitespace."""
    return " ".join(DIRECTION_RE.sub("", text).split()).strip()


class Tools:
    class Valves:
        # Prefer OPENROUTER_API_KEY in the environment (set via .env.local).
        OPENROUTER_API_KEY: str = ""

    async def voice_scene(
        self,
        script: str,
        __request__=None,
        __user__=None,
        __event_emitter__=None,
        __chat_id__=None,
        __message_id__=None,
    ) -> str:
        """
        Render a multi-speaker scene with Kokoro 82M voices and attach the audio
        to the chat so the player can play it inline (clickable audio block).

        Provide a script where each line is prefixed with a speaker tag and
        (optionally) a bracketed delivery direction, e.g.:
            "<|speaker:0|>[calm narrator] The rain fell."
            "<|speaker:1|>[gruff guard] Halt."
        Each speaker slot is voiced by its configured Kokoro voice.

        :param script: The directed scene text (speaker tags + text).
        :return: A confirmation string; the audio is attached as a playable file
            in the chat (and a file url/path string is included).
        """
        key = os.environ.get("OPENROUTER_API_KEY") or self.Valves.OPENROUTER_API_KEY
        voices = [v.strip() for v in os.environ.get("KOKORO_VOICES", "").split(",") if v.strip()]
        if not key:
            return "Error: OPENROUTER_API_KEY not set. Add it to .env.local and restart the stack."
        if not voices:
            return "Error: KOKORO_VOICES not set in .env.local."

        scene_id = self._hash(script.strip())
        lines = _split_lines(script)
        if not lines:
            return "Error: no dialogue detected. Put each line after a <|speaker:N|> tag."

        segments = []
        rendered = []
        for idx, (speaker, text) in enumerate(lines):
            voice = voices[speaker % len(voices)]
            data = self._synthesize(text, voice, key)
            if not data:
                return f"Error: TTS failed for line {idx + 1} (speaker {speaker})."
            segments.append(data)
            rendered.append((speaker, voice))

        mp3_bytes = self._stitch(scene_id, segments)
        if not mp3_bytes:
            return "Error: ffmpeg failed to stitch the audio."

        # Attach the audio to the chat so the player can click it.
        attach = await self._attach_audio(
            mp3_bytes, scene_id, __request__, __user__, __event_emitter__, __chat_id__, __message_id__
        )
        lines_desc = ", ".join(f"spk{sp}:{v}" for sp, v in rendered)
        return (
            f"Voiced scene {scene_id}: {len(rendered)} line(s) [{lines_desc}]. "
            f"{attach}"
        )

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
        """Concatenate MP3 segments into one MP3 in memory (no persistent copy)."""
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
        """Upload the mp3 into Open WebUI as a chat file, so it plays inline."""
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

            # Persist bytes into Open WebUI storage and register the file.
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

            # Persist to the current message so it survives refresh.
            if chat_id and message_id:
                try:
                    updated = await Chats.add_message_files_by_id_and_message_id(chat_id, message_id, [file_entry])
                    if updated is None:
                        # chat not saved yet; still emit below
                        pass
                except Exception as e:
                    print("add_message_files error:", e)

            # Emit to the UI so the audio appears inline now.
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