"""Narration on the user's own computer with Kokoro (Apache-2.0 voice model), or none at all."""

from __future__ import annotations

import urllib.request
import wave
from pathlib import Path

import numpy as np

from channelcrew_core.config import resolve
from channelcrew_core.safety import file_hash

RATE = 24000
RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {"kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
         "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"}
_loaded = None


def _files(cfg: dict) -> list[str]:
    """Downloads the voice model once. A file that is not exactly the expected one is never used."""
    folder = resolve(cfg, "models/kokoro")
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for name, digest in FILES.items():
        target = folder / name
        if not target.exists():
            print(f"Downloading the narrator ({name}). This happens only once...")
            part = folder / (name + ".part")
            urllib.request.urlretrieve(RELEASE + name, part)
            if file_hash(part) != digest:
                part.unlink()
                raise RuntimeError(f"the download of {name} was not the expected file, so it was deleted")
            part.replace(target)
        out.append(str(target))
    return out


def _model(cfg: dict):
    global _loaded
    if _loaded is None:
        try:
            from kokoro_onnx import Kokoro
        except ImportError:
            raise RuntimeError("the narrator is not installed. See 'Narrator' in docs/setup.md, "
                               "or set lessons.voice to none in config.yaml for a video without speech") from None
        _loaded = Kokoro(*_files(cfg))
    return _loaded


def _trim(sound: np.ndarray) -> np.ndarray:
    loud = np.flatnonzero(np.abs(sound) > 0.006)
    return sound[max(0, loud[0] - 1200):loud[-1] + 2400] if len(loud) else sound


def speak(cfg: dict, text: str) -> np.ndarray:
    """Sound for one scene. Without a narrator: silence long enough to read the text."""
    settings = cfg["lessons"]
    if settings["voice"] == "none":
        return np.zeros(int(RATE * max(2.0, len(text.split()) / 2.6)), dtype="float32")
    sound, rate = _model(cfg).create(text, voice=str(settings["voice"]), speed=float(settings["speed"]), lang=str(settings["voice_language"]))
    if rate != RATE:
        raise RuntimeError("the narrator sent an unexpected sound format")
    return _trim(np.asarray(sound, dtype="float32"))


def save(sound: np.ndarray, path: Path) -> None:
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
