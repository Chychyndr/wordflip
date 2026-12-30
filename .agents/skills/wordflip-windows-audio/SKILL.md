---
name: wordflip-windows-audio
description: Diagnose Windows microphone capture, WASAPI playback, VB-CABLE routing, sample rates and dropouts in wordflip.
---

Run `uv run wordflip devices` and identify the physical capture device and the playback endpoint on the same host API. Device IDs can change. Select CABLE Input for playback and CABLE Output in the receiving application. Verify the cable with a known recording before testing a microphone.

Use each endpoint's native sample rate. Check channel counts and callback status. Keep inference, file I/O and blocking waits out of audio callbacks. For latency, use the capture ADC and playback DAC timestamps or an external loopback recording. Record the device configuration and any overflow or underflow.
