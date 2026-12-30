# wordflip

wordflip listens to Russian speech, reverses the letters of each recognized word and speaks the result in the original word order. It runs locally on Windows 11. The command-line interface is in English.

## Setup

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands from the repository root in PowerShell.

```powershell
uv sync --locked
uv run --locked wordflip setup
uv run --locked wordflip devices
```

The first setup downloads the [Vosk Russian small model](https://alphacephei.com/vosk/models) and [Piper Irina](https://huggingface.co/rhasspy/piper-voices/tree/v1.0.0/ru/ru_RU/irina/medium) into `models/` and checks their hashes. After setup, use `uv run --offline --locked` for offline operation. The models stay on disk. Live mode keeps microphone audio in memory.

## Listen through headphones

Choose the input and output IDs printed by `devices`. Prefer Windows WASAPI. The following example uses a headset microphone and headphones. Device IDs vary by machine.

```powershell
uv run --offline --locked wordflip run --input 16 --output 15
```

Wait for the listening message, then speak. Press Ctrl+C to finish the current utterance and drain playback. Use headphones to prevent feedback.

## Personal voice

The default voice is Irina. To use your own voice, record training clips and fine-tune a Russian Piper model locally. See [voice setup](VOICE.md). Both `run` and `replay` accept `--voice models/my-voice.onnx` with the matching `my-voice.onnx.json` configuration.

## Route speech to a virtual microphone

Install [VB-CABLE](https://vb-audio.com/Cable/) separately and restart Windows if prompted. Run `devices` again. Choose the physical microphone as input and the **CABLE Input** playback device as output. In Discord, Telegram or the game, choose **CABLE Output** as the microphone. Check the receiving application's microphone meter while speaking.

## Replay a recording

```powershell
uv run --locked wordflip replay input.wav reversed.wav
```

Use a mono 16-bit PCM WAV at 16 kHz or higher. Replay feeds the same pipeline at real-time speed and writes consecutive synthesized words to the output file. The report includes synthesis times, a separate Vosk alignment pass and simulated playback times. Hardware latency requires a loopback measurement.

## Current limits

The decoder processes 40 ms blocks. A word can be released after 80 ms of stability with a following word, or after 480 ms of stability on its own. Final recognition flushes the remaining words. A later correction cannot retract audio that has already played. Very fast speech can build a playback backlog when synthesized speech lasts longer than the input.

The current models run on the CPU. The 200 ms target remains open. See [measurements](BENCHMARK.md) for the test conditions and results.

## Checks

```powershell
uv run --locked python .manifest/scripts/manifest.py check .
uv run --locked python .manifest/scripts/manifest.py run .
```
