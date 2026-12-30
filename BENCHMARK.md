# Speech replay measurements

The test used Windows 11, Python 3.11, Vosk 0.3.45 with the small Russian 0.22 model and Piper 1.9.3 with Irina medium. Both models ran on the CPU. Input was mono 16 kHz PCM and output was 22,050 Hz. Model loading and warmup preceded timing.

## Input

The [Russian speech sample](https://github.com/wudale/whisper-asr-server/blob/main/samples/ru.wav) lasts 4.41 seconds and contains ten words. Its SHA-256 is `78be2bfdee49ad48be7b21659e46a93ad46bc0a5585a1b3dbc99b5ccbf307326`. The longer test repeats this sample 14 times with 200 ms of silence after each copy. Its 64.56 seconds cover repeated phrases, with limited variation in speakers and vocabulary.

```powershell
uv run --offline --locked wordflip replay sample.wav output.wav
uv run --offline --locked python -c "import wave; f=wave.open('sample.wav'); data=f.readframes(f.getnframes()); f.close(); out=wave.open('continuous.wav','wb'); out.setparams((1,2,16000,0,'NONE','')); out.writeframes((data+bytes(6400))*14); out.close()"
uv run --offline --locked wordflip replay continuous.wav continuous-out.wav
```

## Method

The replay clock follows the input in real time. Synthesis times use the elapsed time around each call. A separate Vosk pass estimates word ends. Levenshtein alignment matches identical words in order, and the report excludes unmatched words from latency percentiles. Playback starts at the later of synthesis completion and the previous word's predicted end. These estimates omit device buffering and depend on the recognizer's timing. Use manually annotated speech and a loopback recording for acoustic latency.

## Model selection

On the short input, Vosk with partial timestamps first reported a word at 2.08 seconds. With partial text alone it reported the first hypothesis at 0.40 seconds and the second at 1.36 seconds. The second word disappeared at 1.60 seconds and returned at 1.84 seconds. The [T-one streaming model](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/online-ctc/t-one-ctc-models.html) through sherpa-onnx reported the first complete word at 1.52 seconds and the second at 2.12 seconds. This trial favored Vosk partial text with a stability check.

On the short recording, changing Piper's length scale from 0.72 to 0.62 cut output duration from 4.26 to 3.75 seconds in two runs. Allowing a stable last word to play before a new word arrived brought the estimated median playback delay from 933 to 740 ms. Speech duration and timing vary between runs.

## Current configuration

These runs used the default ONNX Runtime thread count with worker spinning disabled. Times are in milliseconds.

| Input | Matched / emitted / reference | Synthesis P50 / P95 | Recognition P50 / P95 | Playback P50 / P95 |
| --- | --- | --- | --- | --- |
| 4.41 s | 10 / 10 / 10 | 43 / 72 | 504 / 697 | 745 / 944 |
| 64.56 s | 138 / 141 / 140 | 45 / 66 | 497 / 802 | 824 / 1,003 |

The longer run included one substitution and one word split into two. Median estimated playback delay was 743 ms for the first ten matches and 815 ms for the last ten. Playback ended 0.89 seconds after the input. The test did not cover gaming load or a virtual audio cable.
