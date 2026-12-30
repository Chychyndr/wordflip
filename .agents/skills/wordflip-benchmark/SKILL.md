---
name: wordflip-benchmark
description: Measure wordflip latency, recognition accuracy, synthesis speed and queue growth with reproducible Russian speech samples.
---

Replay the same mono PCM WAV with `uv run wordflip replay input.wav output.wav`. Warm up both models before timing. Record the model revision, audio duration, hardware, sample rate and chunk size. Compare P50 and P95 on identical audio.

Use manually checked word end times for true latency. Label Vosk alignment and simulated playback as estimates. Report the number of matched words and errors separately. Compare the first and last minute of sustained speech for backlog growth. Capture CPU, GPU and memory use with the target workload running. Keep private recordings outside Git.
