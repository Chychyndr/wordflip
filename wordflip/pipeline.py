import time
from collections import deque
from queue import SimpleQueue
from threading import Thread

import sounddevice as sd

from .speech import BLOCK_MS, Recognizer, Synthesizer


class Pipeline:
    def __init__(self, input_rate, output_rate, sink, voice=None):
        self.recognizer = Recognizer(input_rate)
        self.synth = Synthesizer(output_rate, voice)
        self.sink = sink
        self.words = SimpleQueue()
        self.worker = Thread(target=self.render)
        self.error = None
        self.timings = []
        self.max_decode_ms = 0

    def render(self):
        try:
            while (item := self.words.get()) is not None:
                word, recognized = item
                started = time.perf_counter()
                audio = self.synth.speak(word)
                ready = time.perf_counter()
                self.sink(audio)
                self.timings.append((word, recognized, started, ready, len(audio)))
        except Exception as exc:
            self.error = exc

    def submit(self, words):
        now = time.perf_counter()
        for word in words:
            self.words.put((word, now))

    def feed(self, pcm):
        if self.error:
            raise self.error
        started = time.perf_counter()
        self.submit(self.recognizer.feed(pcm))
        self.max_decode_ms = max(self.max_decode_ms, (time.perf_counter() - started) * 1000)

    def __enter__(self):
        self.worker.start()
        return self

    def __exit__(self, *exc):
        self.words.put(None)
        self.worker.join()
        if self.error:
            raise self.error


class Playback:
    def __init__(self):
        self.buffers = deque()
        self.offset = 0
        self.underruns = 0

    def write(self, outdata, frames, timing, status):
        self.underruns += int(status.output_underflow)
        outdata.fill(0)
        position = 0
        while position < frames and self.buffers:
            audio = self.buffers[0]
            count = min(frames - position, len(audio) - self.offset)
            outdata[position:position + count] = audio[self.offset:self.offset + count, None]
            position += count
            self.offset += count
            if self.offset == len(audio):
                self.buffers.popleft()
                self.offset = 0


def live(input_id, output_id, voice=None):
    source = sd.query_devices(input_id, "input")
    target = sd.query_devices(output_id, "output")
    input_rate = int(source["default_samplerate"])
    output_rate = int(target["default_samplerate"])
    channels = min(2, source["max_input_channels"])
    capture = SimpleQueue()
    playback = Playback()

    def read(indata, frames, timing, status):
        capture.put((indata.copy(), status.input_overflow))

    print(f"Input  {source['name']} ({input_rate} Hz)")
    print(f"Output {target['name']} ({output_rate} Hz)")
    print("Warming up models...", flush=True)
    pipeline = Pipeline(input_rate, output_rate, playback.buffers.append, voice)
    with sd.OutputStream(device=output_id, samplerate=output_rate, dtype="float32",
                         channels=min(2, target["max_output_channels"]),
                         latency="low", callback=playback.write):
        with pipeline:
            try:
                with sd.InputStream(device=input_id, samplerate=input_rate, dtype="int16",
                                    channels=channels, blocksize=input_rate * BLOCK_MS // 1000,
                                    latency="low", callback=read):
                    print("Listening. Press Ctrl+C to stop.", flush=True)
                    while True:
                        block, overflow = capture.get(timeout=2)
                        if overflow:
                            raise RuntimeError("Input overflow. Audio was lost.")
                        pipeline.feed(block[:, 0].tobytes())
            except KeyboardInterrupt:
                pipeline.submit(pipeline.recognizer.finish())
        while playback.buffers:
            time.sleep(0.01)
    print(f"Processed {len(pipeline.timings)} words. Output underruns: {playback.underruns}")
