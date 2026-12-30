import json
import time
import wave
from pathlib import Path

import numpy as np
import vosk
from rapidfuzz.distance import Levenshtein

from .pipeline import Pipeline
from .speech import BLOCK_MS, reverse_text

RATE = 22050


def report(label, seconds):
    p50, p95 = np.percentile(seconds, [50, 95]) * 1000
    print(f"{label} (ms)  P50 {p50:.1f}  P95 {p95:.1f}")


def match_words(reference, emitted):
    pairs = []
    for edit in Levenshtein.opcodes(reference, emitted):
        if edit.tag == "equal":
            pairs.extend(zip(range(edit.src_start, edit.src_end),
                             range(edit.dest_start, edit.dest_end)))
    return pairs


def replay(source, target, voice=None):
    if Path(source).resolve() == Path(target).resolve():
        raise ValueError("Choose a separate output file.")
    with wave.open(str(source), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ValueError("Expected a mono 16-bit PCM WAV file.")
        rate = wav.getframerate()
        if rate < 16000:
            raise ValueError("Expected a sample rate of at least 16000 Hz.")
        pcm = wav.readframes(wav.getnframes())

    audio = []
    pipeline = Pipeline(rate, RATE, audio.append, voice)
    step = rate * BLOCK_MS // 1000 * 2
    with pipeline:
        origin = time.perf_counter()
        for offset in range(0, len(pcm), step):
            block = pcm[offset:offset + step]
            deadline = origin + (offset + len(block)) / (2 * rate)
            time.sleep(max(0, deadline - time.perf_counter()))
            pipeline.feed(block)
        pipeline.submit(pipeline.recognizer.finish())

    if not audio:
        raise ValueError("No speech recognized.")
    with wave.open(str(target), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", ""))
        for chunk in audio:
            wav.writeframes(np.clip(chunk * 32767, -32768, 32767).astype("<i2").tobytes())

    words, recognized, started, ready, lengths = map(list, zip(*pipeline.timings))
    print("Recognized:", " ".join(words))
    print("Reversed:  ", reverse_text(" ".join(words)))
    print(f"Input {len(pcm) / (2 * rate):.2f}s  Output {sum(lengths) / RATE:.2f}s")
    print(f"Longest recognition block: {pipeline.max_decode_ms:.1f} ms")
    report("Synthesis", np.subtract(ready, started))
    report("Synthesis queue", np.subtract(started, recognized))

    # Obtain reference word boundaries in a separate pass to keep the live
    # decoder free of the overhead of partial word alignment.
    reference = vosk.KaldiRecognizer(pipeline.recognizer.model, rate)
    reference.SetWords(True)
    reference.AcceptWaveform(pcm)
    aligned = json.loads(reference.FinalResult()).get("result", [])
    playback = []
    cursor = 0
    for timestamp, length in zip(ready, lengths):
        cursor = max(cursor, timestamp - origin)
        playback.append(cursor)
        cursor += length / RATE
    print(f"Playback finishes {cursor - len(pcm) / (2 * rate):.2f}s after input.")
    reference_words = [item["word"] for item in aligned]
    pairs = match_words(reference_words, words)
    print(f"Matched {len(pairs)} of {len(words)} emitted words to {len(aligned)} reference words.")
    if not pairs:
        return
    ends = np.array([aligned[a]["end"] for a, _ in pairs])
    indices = [b for _, b in pairs]
    print("Estimates based on Vosk word ends and simulated playback")
    report("Recognition delay", np.array(recognized)[indices] - origin - ends)
    delays = np.array(playback)[indices] - ends
    report("Playback delay", delays)
    if len(delays) >= 20:
        print(f"Median playback delay, first 10 words: {np.median(delays[:10])*1000:.0f} ms")
        print(f"Median playback delay, last 10 words: {np.median(delays[-10:])*1000:.0f} ms")
