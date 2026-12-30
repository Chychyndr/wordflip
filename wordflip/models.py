import hashlib
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path("models")
ASR = ROOT / "vosk-model-small-ru-0.22"
VOICE = ROOT / "ru_RU-irina-medium.onnx"
PIPER = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/ru/ru_RU/irina/medium/"
CHECKSUMS = {
    ASR: "a0aca8390078ecd70541304d495a6dde0d04e2d5d5cb3068ed5fec5e88955c86",
    VOICE: "8ff38212d23da300bbe3705c645e6e5b9475f0bfde01558eb17813e22acaaaaa",
    VOICE.with_suffix(".onnx.json"): "c2ec28bb38e2b59e93b959b3e40348c1afebbd272f30fed5d41205d08e98a9d7",
}


def download(url, destination):
    with urlopen(url, timeout=45) as source, destination.open("wb") as target:
        shutil.copyfileobj(source, target)


def verify(path):
    if path.is_dir():
        digest = hashlib.sha256()
        for item in sorted(path.rglob("*")):
            if item.is_file():
                digest.update(item.relative_to(path).as_posix().encode())
                digest.update(hashlib.sha256(item.read_bytes()).digest())
    else:
        digest = hashlib.sha256(path.read_bytes())
    if digest.hexdigest() != CHECKSUMS[ROOT / path.name]:
        raise ValueError(f"Checksum mismatch: {path.name}")


def setup():
    ROOT.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=ROOT) as folder:
        temp = Path(folder)
        if not ASR.exists():
            print("Downloading Russian speech recognition model...", flush=True)
            archive = temp / "vosk.zip"
            download(f"https://alphacephei.com/vosk/models/{ASR.name}.zip", archive)
            with ZipFile(archive) as source:
                source.extractall(temp)
            verify(temp / ASR.name)
            (temp / ASR.name).rename(ASR)
        for path in (VOICE, VOICE.with_suffix(".onnx.json")):
            if not path.exists():
                print(f"Downloading {path.name}...", flush=True)
                download(PIPER + path.name, temp / path.name)
                verify(temp / path.name)
                (temp / path.name).rename(path)
    for path in CHECKSUMS:
        verify(path)
    print("Models ready.")


if __name__ == "__main__":
    setup()
