import wave
from pathlib import Path

import numpy as np
import sounddevice as sd


def capture(device, rate, channels):
    blocks = []

    def read(data, frames, timing, status):
        if len(blocks) * frames <= rate * 20:
            blocks.append((data[:, 0].copy(), status.input_overflow))

    with sd.InputStream(device=device, channels=channels, samplerate=rate,
                        blocksize=rate // 20, dtype="int16", callback=read):
        input("Recording. Press Enter to stop. ")
    if not blocks or any(overflow for _, overflow in blocks):
        print("Incomplete recording. Try again.")
        return None
    pcm = np.concatenate([block for block, _ in blocks])
    peak = np.max(np.abs(pcm.astype(np.int32)))
    if peak < 300 or peak >= 32767 or not rate // 2 <= len(pcm) <= rate * 20:
        print("Check the volume and keep the clip between 0.5 and 20 seconds.")
        return None
    return pcm


def record(device, prompts):
    phrases = [line.strip() for line in prompts.read_text(encoding="utf-8-sig").splitlines()
               if line.strip()]
    if not phrases or any("|" in phrase for phrase in phrases):
        raise ValueError("Provide one phrase per line without pipe characters.")
    source = sd.query_devices(device, "input")
    rate = int(source["default_samplerate"])
    channels = min(2, source["max_input_channels"])
    if prompts.stem in ("", ".", ".."):
        raise ValueError("Choose a named prompt file.")
    folder = Path("voice-data") / prompts.stem
    folder.mkdir(parents=True, exist_ok=True)
    metadata = folder / "metadata.csv"
    saved = metadata.read_text(encoding="utf-8").splitlines() if metadata.exists() else []
    if any(line != f"{i:04d}.wav|{phrase}" for i, (line, phrase) in
           enumerate(zip(saved, phrases), 1)) or len(saved) > len(phrases):
        raise ValueError("Prompts differ from the saved session. Use a new prompt file name.")
    print(f"Input  {source['name']} ({rate} Hz). Saving to {folder}")
    for i, phrase in enumerate(phrases, 1):
        path = folder / f"{i:04d}.wav"
        if i <= len(saved):
            if not path.is_file():
                raise ValueError(f"Missing saved clip: {path}")
            continue
        if path.exists():
            raise ValueError(f"Unlisted recording exists: {path}")
        print(f"\n{i}/{len(phrases)}  {phrase}")
        while True:
            if input("Enter to start, Q to quit. ").strip().lower() == "q":
                return
            pcm = capture(device, rate, channels)
            if pcm is not None and input("Enter to keep, R to retry. ").strip().lower() != "r":
                break
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", ""))
            wav.writeframes(pcm.tobytes())
        with metadata.open("a", encoding="utf-8") as file:
            file.write(f"{path.name}|{phrase}\n")
    print(f"Saved {len(phrases)} clips.")
