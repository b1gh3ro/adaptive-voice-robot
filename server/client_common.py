"""
Shared helpers for the scripts that talk to server.py
(laptop_mic.py, record_dataset.py, evaluate.py, test_client.py) and for server.py itself.

Server address: pass --server, or set it once per terminal with
    $env:ROBOT_SERVER="http://192.168.1.4:8000"
Use the laptop's LAN IP, not 127.0.0.1: on some Windows machines WSL answers on localhost.
Either the base URL or the full ".../infer" URL is accepted.
"""

import io
import json
import os
import time
import urllib.request
import wave

RATE = 16000          # Hz, mono, 16-bit: what Whisper and the ESP32 both use
SECONDS = 2.5         # length of one spoken command
DEFAULT_SERVER = os.environ.get("ROBOT_SERVER", "http://192.168.1.4:8000")


def base_url(server: str) -> str:
    """'http://host:8000/infer' or 'http://host:8000/' -> 'http://host:8000'."""
    s = server.rstrip("/")
    for suffix in ("/infer_text", "/infer"):
        if s.endswith(suffix):
            s = s[: -len(suffix)]
    return s


# ------------------------------------------------------------------ audio
def record(seconds: float = SECONDS, rate: int = RATE):
    """Record from the default microphone. Returns (int16 numpy array, peak level)."""
    import numpy as np
    import sounddevice as sd          # imported here so server.py never needs it
    audio = sd.rec(int(seconds * rate), samplerate=rate, channels=1, dtype="int16")
    sd.wait()
    return audio, int(np.abs(audio).max())


def wav_bytes(pcm: bytes, rate: int = RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def read_wav(path):
    """Returns (pcm bytes, sample rate). Requires mono 16-bit."""
    with wave.open(str(path), "rb") as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise ValueError(f"{path}: WAV must be mono 16-bit")
        return w.readframes(w.getnframes()), w.getframerate()


# ------------------------------------------------------------------ server calls
def _post(url: str, body: bytes, headers: dict, timeout: float = 60):
    """POST and parse JSON. Returns (response dict, round-trip ms)."""
    t0 = time.perf_counter()
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        result = json.loads(resp.read())
    return result, round((time.perf_counter() - t0) * 1000)


def _mode_header(mode):
    return {"X-Mode": mode} if mode else {}


def send_audio(server: str, pcm: bytes, rate: int = RATE, mode=None):
    """Raw 16-bit PCM -> /infer (Whisper + scheduler). Returns (result, ms)."""
    headers = {"Content-Type": "application/octet-stream", "X-Sample-Rate": str(rate), **_mode_header(mode)}
    return _post(base_url(server) + "/infer", pcm, headers)


def send_text(server: str, text: str, mode=None):
    """Typed command -> /infer_text (same scheduler, no Whisper). Returns (result, ms)."""
    headers = {"Content-Type": "text/plain; charset=utf-8", **_mode_header(mode)}
    return _post(base_url(server) + "/infer_text", text.encode("utf-8"), headers)
