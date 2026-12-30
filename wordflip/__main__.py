import argparse
import sys
import wave
from pathlib import Path
from queue import Empty

import sounddevice as sd

from .models import setup
from .pipeline import live
from .replay import replay
from .record import record


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Reverse Russian speech word by word.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup", help="Download local Russian speech models")
    commands.add_parser("devices", help="List audio device IDs")
    run = commands.add_parser("run", help="Listen to a microphone and play reversed words")
    run.add_argument("--input", type=int, required=True, help="Microphone device ID")
    run.add_argument("--output", type=int, required=True, help="Playback device ID")
    file = commands.add_parser("replay", help="Process a WAV at real-time speed and measure latency")
    file.add_argument("source")
    file.add_argument("target")
    for command in (run, file):
        command.add_argument("--voice", type=Path, help="Local Russian Piper ONNX voice")
    clips = commands.add_parser("record", help="Record private training clips from a prompt list")
    clips.add_argument("--input", type=int, required=True, help="Microphone device ID")
    clips.add_argument("prompts", type=Path, help="UTF-8 text file with one phrase per line")
    args = parser.parse_args()
    try:
        if args.command == "setup":
            setup()
        elif args.command == "devices":
            print(sd.query_devices())
        elif args.command == "run":
            live(args.input, args.output, args.voice)
        elif args.command == "record":
            record(args.input, args.prompts)
        else:
            replay(args.source, args.target, args.voice)
    except (KeyboardInterrupt, EOFError):
        parser.exit(0, "Stopped.\n")
    except Empty:
        parser.exit(1, "Error: No microphone data received for two seconds. Check the input device.\n")
    except (OSError, ValueError, RuntimeError, wave.Error, sd.PortAudioError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
