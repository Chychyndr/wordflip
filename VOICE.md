# Personal voice

wordflip recognizes the original word, reverses its letters and synthesizes the new pronunciation. Reversing the waveform would also reverse each sound. A personal Piper model lets the synthesizer produce the new pronunciation directly in your voice.

## Record a pilot

Use the same microphone, distance and room throughout. Disable audio effects and keep the input level below clipping. Select a microphone ID with `wordflip devices`.

```powershell
uv run --offline --locked wordflip record --input 16 prompts/pilot.txt
```

Press Enter to start, read the displayed phrase and press Enter to stop. Keep the take with Enter or retry with R. Quit with Q between takes. Rerun the same command to continue. The recorder writes mono WAV files and a UTF-8 `metadata.csv` under `voice-data/pilot/`. Keep the recordings and checkpoints local.

The 20 pilot phrases are for checking the recording setup. Listen to the clips and check that every transcript matches the spoken words. For the first training run, aim for about an hour of clean Russian speech in short phrases. Use a larger UTF-8 prompt file with one phrase per line and a new filename. Include different stresses, consonant clusters and short words. Keep some phrases and reversed words aside for evaluation.

## Train once

Use a separate training environment with a CUDA-enabled PyTorch build. Follow the [Piper training guide](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/TRAINING.md) for the build and dependencies. The [Russian medium checkpoints](https://huggingface.co/datasets/rhasspy/piper-checkpoints/tree/main/ru/ru_RU) provide starting weights. Check the model card for the chosen checkpoint. Use the training checkpoint rather than the inference ONNX file.

Example from a Linux training environment with the project directory mounted as the working directory. Replace the paths with your session and checkpoint. Start with a small batch and adjust it for the available GPU memory.

```bash
python -m piper_tts.train fit \
  --data.voice_name my-voice \
  --data.csv_path voice-data/session/metadata.csv \
  --data.audio_dir voice-data/session \
  --data.espeak_voice ru \
  --data.cache_dir voice-data/cache \
  --data.config_path models/my-voice.onnx.json \
  --data.batch_size 8 \
  --model.sample_rate 22050 \
  --model.warmstart_ckpt models/base.ckpt \
  --trainer.default_root_dir voice-data/training \
  --trainer.accelerator gpu --trainer.devices 1

python -m piper_tts.train.export_onnx \
  --checkpoint voice-data/training/lightning_logs/version_0/checkpoints/last.ckpt \
  --output-file models/my-voice.onnx
```

## Evaluate and use

Keep the exported ONNX model and its matching JSON together. Compare a recording held out from training with the default voice using the same input. Listen for recognizable timbre and clear consonants. Compare synthesis times and playback delay before switching to live mode.

```powershell
uv run --offline --locked wordflip replay sample.wav personal.wav --voice models/my-voice.onnx
uv run --offline --locked wordflip run --input 16 --output 15 --voice models/my-voice.onnx
```

Personal voice quality and speed require a trained model and a listening test. The pilot recorder and voice selector work independently of training.
