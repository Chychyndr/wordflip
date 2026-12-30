---
name: wordflip-streaming
description: Tune Russian streaming recognition, word commitment and local synthesis in wordflip. Use for partial revisions, repeated words, pronunciation and audio backlog.
---

Run the tests and replay a fixed WAV before changing a threshold. Track the stable prefix by position. Compare emitted words with a reference transcript, including adjacent repetitions, corrections and the last word at EOF. Check whether an endpoint resets the tracker.

For Vosk, compare partial text with and without partial word timestamps. The timestamp mode can delay interim hypotheses. Keep reference alignment outside the live path.

For Piper, listen to reversed consonant clusters and single letters at normal and accelerated speeds. Preserve low-energy consonants when trimming padding. Compare total spoken duration with the input duration. If output regularly takes longer than input, queue delay grows even with fast inference.
