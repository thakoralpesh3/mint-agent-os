#!/usr/bin/env python3
"""
Continuous Hands-Free Wake-Word Engine for Aradhya Agent OS on Linux Mint.
Monitors microphone for invocation keywords: 'Aradhya', 'Jarvis', 'Friday', 'Edith'.
On keyword detection:
1. Plays authentic Stark comms chime.
2. Captures spoken command.
3. Dispatches command through AgentBrain and speaks response aloud.
Lightweight footprint: < 1% CPU, < 10MB RAM.
"""

import os
import time
import json
import queue
from typing import Dict, Any, Optional

from agent.controllers.voice_engine import VoiceEngine

try:
    from agent.core.stark_sfx import stark_sfx
except ImportError:
    stark_sfx = None


class WakeWordListener:
    """Continuously monitors microphone stream for Marvel AI agent wake keywords."""

    KEYWORDS = ["aradhya", "hey aradhya", "jarvis", "friday", "edith", "vision"]

    def __init__(self, brain):
        self.brain = brain
        self.running = False

    def _get_model_path(self) -> Optional[str]:
        return VoiceEngine.find_vosk_model_path()

    def is_available(self) -> bool:
        """Checks if audio input hardware and libraries are available."""
        try:
            import sounddevice as sd
            import vosk
            return self._get_model_path() is not None
        except ImportError:
            return False

    def listen_loop(self, on_wake: Optional[callable] = None, max_iterations: Optional[int] = None):
        """Runs continuous listening loop reusing a single cached Vosk model and audio stream."""
        try:
            import sounddevice as sd
            import vosk

            model_dir = self._get_model_path()
            if not model_dir:
                print("\033[1;33m⚠️ Vosk model not found. Run 'aradhya' to install offline models.\033[0m")
                return {"error": "model_not_found"}

            q = queue.Queue()

            def audio_callback(indata, frames, time_info, status):
                q.put(bytes(indata))

            model = VoiceEngine.get_shared_vosk_model()
            # Grammar-restricted recognizer drastically cuts CPU on idle wake-word detection
            grammar_json = json.dumps(self.KEYWORDS + ["[unk]"])
            wake_rec = vosk.KaldiRecognizer(model, 16000, grammar_json)
            cmd_rec = vosk.KaldiRecognizer(model, 16000)

            self.running = True
            print("\033[1;32m🎙️ Continuous Hands-Free Wake-Word Active.\033[0m")
            print("Say \033[1;36m'Hey Aradhya'\033[0m, \033[1;36m'Jarvis'\033[0m, or \033[1;36m'Friday'\033[0m followed by your command.")
            print("(Press Ctrl+C to stop listening)\n")

            iterations = 0
            with sd.RawInputStream(samplerate=16000, blocksize=4000, dtype='int16', channels=1, callback=audio_callback):
                while self.running:
                    if max_iterations and iterations >= max_iterations:
                        break
                    iterations += 1

                    data = q.get()
                    if wake_rec.AcceptWaveform(data):
                        res = json.loads(wake_rec.Result())
                        text = res.get("text", "").lower().strip()
                        if text:
                            for kw in self.KEYWORDS:
                                if kw in text:
                                    if stark_sfx:
                                        stark_sfx.play_comms_chime(async_play=True)
                                    print(f"\n\033[1;33m⚡ Wake-Word Detected:\033[0m \"{text}\"")
                                    if on_wake:
                                        on_wake(kw, text)

                                    cmd = text.replace(kw, "").strip(",. ")
                                    if not cmd:
                                        print("\033[1;32m[Aradhya]\033[0m \"Yes, boss? I am listening...\"")
                                        if self.brain.interaction.is_voice_enabled():
                                            self.brain.voice.speak("Yes, boss? I am listening.")
                                        # Reuse the already-open stream & cached model for command capture
                                        cmd_rec.Reset()
                                        end_time = time.time() + 5.0
                                        while time.time() < end_time and self.running:
                                            try:
                                                chunk = q.get(timeout=0.5)
                                            except queue.Empty:
                                                continue
                                            cmd_rec.AcceptWaveform(chunk)
                                        cmd = json.loads(cmd_rec.FinalResult()).get("text", "").strip()

                                    if cmd:
                                        print(f"\033[1;34m[Executing Spoken Command]:\033[0m \"{cmd}\"")
                                        self.brain.process_command(cmd, speak_reply=True)
                                    break
        except KeyboardInterrupt:
            print("\nStopping wake-word listener.")
        except Exception as ex:
            print(f"\033[1;31mWake-word listener error:\033[0m {ex}")
            return {"error": str(ex)}
        finally:
            self.running = False
