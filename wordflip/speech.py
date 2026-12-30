import json
import re

import numpy as np
import onnxruntime as ort
import vosk
from piper_tts import PiperConfig, PiperVoice, SynthesisConfig

from .models import ASR, VOICE

BLOCK_MS = 40
STABILITY_SECONDS = 0.08
TAIL_SECONDS = 0.48


def reverse_text(text):
    def reverse(match):
        word = match.group()
        if word.istitle():
            return word.lower()[::-1].capitalize()
        return word[::-1]

    return re.sub(r"[А-Яа-яЁё]+", reverse, text)


class WordTracker:
    """Commit a stable prefix, using a longer wait for the last hypothesis."""

    def __init__(self):
        self.sent = []
        self.pending = []
        self.first_seen = []

    def update(self, words, now, final=False):
        if final and words[:len(self.sent)] != self.sent:
            # A final revision cannot retract audio. Reconcile at the last
            # matching suffix instead of replaying the entire utterance.
            for size in range(len(self.sent), 0, -1):
                matches = [
                    i + size for i in range(len(words) - size + 1)
                    if words[i:i + size] == self.sent[-size:]
                ]
                if matches:
                    return words[min(matches, key=lambda n: abs(n - len(self.sent))):]
            return words[len(self.sent):]

        # A substitution in already spoken text must not stall later words.
        if len(words) >= len(self.sent):
            self.sent = words[:len(self.sent)]
        remaining = words[len(self.sent):]
        if final:
            return remaining

        common = 0
        for old, new in zip(self.pending, remaining):
            if old != new:
                break
            common += 1
        self.pending = remaining
        self.first_seen[common:] = [now] * (len(remaining) - common)
        count = 0
        while count < len(remaining) - 1 and now - self.first_seen[count] >= STABILITY_SECONDS:
            count += 1
        if count == len(remaining) - 1 and now - self.first_seen[count] >= TAIL_SECONDS:
            count += 1
        ready = remaining[:count]
        self.sent.extend(ready)
        del self.pending[:count]
        del self.first_seen[:count]
        return ready


class Recognizer:
    def __init__(self, rate):
        vosk.SetLogLevel(-1)
        self.model = vosk.Model(str(ASR))
        self.rate = rate
        self.decoder = vosk.KaldiRecognizer(self.model, rate)
        self.tracker = WordTracker()
        self.frames = 0
        self.decoder.AcceptWaveform(bytes(rate // 2))
        self.decoder.Reset()

    def feed(self, pcm):
        self.frames += len(pcm) // 2
        if self.decoder.AcceptWaveform(pcm):
            return self.finish(self.decoder.Result())
        partial = json.loads(self.decoder.PartialResult())["partial"]
        return self.tracker.update(partial.split(), self.frames / self.rate)

    def finish(self, result=None):
        data = json.loads(result or self.decoder.FinalResult())
        ready = self.tracker.update(data["text"].split(), self.frames / self.rate, final=True)
        self.tracker = WordTracker()
        return ready


class Synthesizer:
    def __init__(self, rate, voice=None):
        path = voice or VOICE
        if not path.is_file():
            raise ValueError(f"Voice model not found: {path}")
        config = json.loads(path.with_suffix(".onnx.json").read_text(encoding="utf-8"))
        if config.get("espeak", {}).get("voice") != "ru" or config.get("num_speakers") != 1:
            raise ValueError("Expected a single-speaker Russian Piper voice.")
        # Leave CPU time for the streaming decoder between words.
        options = ort.SessionOptions()
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")
        session = ort.InferenceSession(str(path), sess_options=options,
                                       providers=["CPUExecutionProvider"])
        self.voice = PiperVoice(session, PiperConfig.from_dict(config))
        self.rate = rate
        self.config = SynthesisConfig(length_scale=0.62, noise_scale=0.4)
        self.speak("привет")

    def speak(self, word):
        chunk = next(self.voice.synthesize(reverse_text(word), self.config))
        audio = chunk.audio_float_array
        # Keep a small margin around quiet consonants and remove model padding.
        active = np.flatnonzero(np.abs(audio) > 0.008)
        if not len(active):
            raise ValueError(f"Silent synthesis for {word!r}")
        margin = chunk.sample_rate // 100
        audio = audio[max(0, active[0] - margin):active[-1] + margin + 1]
        if self.rate != chunk.sample_rate:
            positions = np.arange(0, len(audio), chunk.sample_rate / self.rate)
            audio = np.interp(positions, np.arange(len(audio)), audio).astype(np.float32)
        fade = min(len(audio) // 2, self.rate // 500)
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        audio[:fade] *= ramp
        audio[-fade:] *= ramp[::-1]
        return audio
