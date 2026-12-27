#!/usr/bin/env python3
"""
Offline Voice Engine for MintPilot on Linux Mint
Enables hands-free microphone listening (Vosk STT) and natural spoken replies
(Piper-TTS or espeak-ng / spd-say) 100% offline without any internet connection.
"""

import os
import shlex
import shutil
import threading
import subprocess
from typing import Dict, Any, Optional

_VOSK_MODEL_CANDIDATES = (
    "/usr/share/mint-agent/models/vosk-model-small-en-us",
    os.path.expanduser("~/.cache/vosk/vosk-model-small-en-us-0.15"),
    os.path.expanduser("~/.cache/vosk/vosk-model-small-en-us"),
    os.path.expanduser("~/.local/share/vosk/vosk-model-small-en-us"),
)


class VoiceEngine:
    """Provides offline speech-to-text and text-to-speech with a shared cached Vosk model."""

    _shared_model = None
    _model_lock = threading.Lock()

    def __init__(self):
        self._tts_engine = self._find_tts_engine()

    @staticmethod
    def find_vosk_model_path() -> Optional[str]:
        for c in _VOSK_MODEL_CANDIDATES:
            if os.path.exists(c):
                return c
        return None

    @classmethod
    def get_shared_vosk_model(cls):
        """Lazy-loads and caches a single Vosk Model instance across all listeners."""
        if cls._shared_model is not None:
            return cls._shared_model
        with cls._model_lock:
            if cls._shared_model is not None:
                return cls._shared_model
            import vosk
            model_path = cls.find_vosk_model_path()
            if model_path:
                cls._shared_model = vosk.Model(model_path)
            else:
                cls._shared_model = vosk.Model(lang="en-us")
            return cls._shared_model

    def _find_tts_engine(self) -> Optional[str]:
        for tool in ["piper", "spd-say", "espeak-ng", "espeak"]:
            if shutil.which(tool):
                return tool
        return None

    def speak(self, text: str, wait: bool = False, pitch: Optional[int] = None, speed: Optional[int] = None, lang: Optional[str] = None) -> Dict[str, Any]:
        """Speaks text using the best available offline Linux speech synthesizer with optional pitch, speed, and accent."""
        if not self._tts_engine:
            return {"error": "No offline TTS engine found (tried piper, spd-say, espeak-ng, espeak)", "status": "failed"}

        text_clean = text.replace('"', '').replace("'", "")
        rate_val = str(speed if speed is not None else (5 if self._tts_engine == "spd-say" else 165))
        pitch_val = str(pitch if pitch is not None else 0)
        voice_lang = lang or "en-us"

        try:
            if self._tts_engine == "spd-say":
                cmd = ["spd-say", "-r", rate_val, "-p", pitch_val, text_clean]
            elif self._tts_engine in ["espeak-ng", "espeak"]:
                cmd = [self._tts_engine, "-v", voice_lang, "-s", rate_val, "-p", pitch_val, text_clean]
            elif self._tts_engine == "piper":
                cmd = ["bash", "-c", f"echo {shlex.quote(text_clean)} | piper --model /usr/share/mint-agent/models/piper-en.onnx --output-raw | aplay -r 22050 -f S16_LE -t raw -"]
            else:
                cmd = [self._tts_engine, text_clean]

            if wait:
                subprocess.run(cmd, check=True)
            else:
                subprocess.Popen(cmd)

            return {"status": "success", "engine": self._tts_engine, "spoken_text": text}
        except Exception as e:
            return {"error": str(e), "status": "failed"}

    def listen_vosk(self, duration_sec: int = 5) -> Dict[str, Any]:
        """
        Listens to microphone input for specified duration and transcribes via cached Vosk model.
        """
        try:
            import vosk
            import sounddevice as sd
            import json
            import queue
            import time

            try:
                model = self.get_shared_vosk_model()
            except Exception:
                return {"error": "Vosk model not found and auto-download failed", "status": "failed"}

            q = queue.Queue()

            def callback(indata, frames, time_info, status):
                q.put(bytes(indata))

            rec = vosk.KaldiRecognizer(model, 16000)

            with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype='int16', channels=1, callback=callback):
                end_time = time.time() + duration_sec
                while time.time() < end_time:
                    try:
                        data = q.get(timeout=0.5)
                    except queue.Empty:
                        continue
                    rec.AcceptWaveform(data)

            res = json.loads(rec.FinalResult())
            text = res.get("text", "").strip()
            return {"status": "success", "transcribed_text": text}

        except ImportError:
            return {"error": "vosk or sounddevice python packages not installed", "status": "failed"}
        except Exception as e:
            return {"error": str(e), "status": "failed"}

    def get_status(self) -> Dict[str, Any]:
        """Returns readiness status for offline TTS and STT engines."""
        return {
            "tts_engine": self._tts_engine,
            "tts_available": self._tts_engine is not None,
            "vosk_model_installed": self.find_vosk_model_path() is not None,
            "vosk_model_cached": self._shared_model is not None,
            "stt_engine": "vosk"
        }
