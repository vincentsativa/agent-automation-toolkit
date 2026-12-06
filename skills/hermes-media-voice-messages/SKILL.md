---
name: voice-messages
description: Use when a voice note needs transcribing. Reply to content.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [audio, transcription, telegram, voice, whisper]
    related_skills: [writing-style, vinny-constitution]
---

# Voice notes and audio files

## When to Use

A voice note arrives with a "could not be transcribed automatically" note, or any
audio file (.ogg, .wav, .mp3) needs turning into words. This skill covers both the
transcript and the reply that must follow it.

Telegram voice notes arrive as .ogg files under
`/data/home/.hermes/cache/documents/native-inputs/<hash>/audio_*.ogg`, usually with a
"voice message could not be transcribed automatically" note.

## Always-on rules

- **Respond to the content, never to the transcript.** Transcribing is only the
  prerequisite to answering what the user actually said. Returning the transcript
  (or a paraphrase of it) with no reaction to its point is a failed turn: the user asked a question or made
  an argument, and that is what gets answered. Quote a line
  only when the quote itself carries the point.
- Keep the standing tone/format rules from `writing-style` and `vinny-constitution`
  in the reply (blank line between sections, no em dashes, concise).

## Procedure

1. Install once per environment (fast, no GPU needed):
   ```
   pip install faster-whisper
   ```
2. Do **not** point `vision_analyze` at audio, it rejects non-image sources. Do not
   hunt for a `whisper`/`vosk` CLI; none is installed.
3. Decode to raw PCM with the bundled ffmpeg (write intermediates into the scratch
   dir / `$TMPDIR`, never `/tmp`):
   ```
   /data/home/.hermes/tools/ffmpeg-9.0.1-linux-x64/bin/ffmpeg \
     -i <audio.ogg> -f s16le -acodec pcm_s16le -ar 16000 -ac 1 <out.pcm> -y
   ```
4. Transcribe by feeding the **numpy array**, not a path:
   ```python
   import numpy as np
   from faster_whisper import WhisperModel
   audio = np.fromfile(pcm, dtype=np.int16).astype(np.float32) / 32768.0
   model = WhisperModel("base", device="cpu", compute_type="int8")
   segments, info = model.transcribe(audio, language="en")
   ```
5. Read the output, then write the actual reply to what was said.

## Pitfalls

- Pass a file path to `model.transcribe()` and it dies inside `av.open(...,
  metadata_errors="ignore")` with `TypeError: open() got an unexpected keyword
  argument`. faster-whisper's `decode_audio` uses a kwarg the installed `av` build
  does not accept. Handing over a numpy array bypasses `decode_audio` entirely, so
  decode with ffmpeg yourself; that is why steps 3-4 are mandatory, not stylistic.
- `base` on CPU transcribes ~45s of speech in a few seconds and is accurate enough
  for conversational notes; skip larger models unless a transcript comes back
  garbled.
- Run the whole decode+transcribe inside one `execute_code` call; the session kernel
  persists, so `faster-whisper` installed in an earlier call stays importable.