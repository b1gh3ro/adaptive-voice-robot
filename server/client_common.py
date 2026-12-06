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
import subprocess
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


# ------------------------------------------------------------------ speech out
_voice = {"proc": None, "pending": 0}

# One long-running Windows voice process: started once, then each line we send is spoken.
# (Starting PowerShell per reply took seconds; this way speech starts immediately.)
_VOICE_SCRIPT = ("Add-Type -AssemblyName System.Speech; "
                 "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate = 1; "
                 "while (($line = [Console]::In.ReadLine()) -ne $null) { "
                 "  $v, $t = $line.Split('|', 2); $s.Volume = [int]$v; $s.Speak($t); "
                 "  [Console]::Out.WriteLine('done'); [Console]::Out.Flush() }")


def speak(text: str, wait: bool = False, volume: int = 100) -> bool:
    """Say text out loud on the laptop with the voice built into Windows (offline, no install).

    wait=False returns immediately (Robo talks while it moves). Use wait=True in hands-free
    mode, so the microphone isn't listening while Robo talks and it never hears itself.
    Returns True if something was spoken.
    """
    text = " ".join(str(text or "").split())[:120]
    if not text:
        return False
    if os.name != "nt":                                   # other systems: optional pyttsx3
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("volume", volume / 100)
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception:
            return False
    proc = _voice["proc"]
    if proc is None or proc.poll() is not None:           # start (or restart) the voice
        proc = _voice["proc"] = subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", _VOICE_SCRIPT],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, bufsize=1, creationflags=0x08000000)   # CREATE_NO_WINDOW
        _voice["pending"] = 0
    try:
        proc.stdin.write(f"{int(volume)}|{text}\n")
        proc.stdin.flush()
        _voice["pending"] += 1
        if wait:                                          # read every "done", including earlier ones
            while _voice["pending"] > 0:
                if not proc.stdout.readline():
                    break
                _voice["pending"] -= 1
        return True
    except OSError:
        _voice["proc"] = None
        return False


# ------------------------------------------------------------------ server calls
def _post(url: str, body: bytes, headers: dict, timeout: float = 60):
    """POST and parse JSON. Returns (response dict, round-trip ms)."""
    t0 = time.perf_counter()
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        result = json.loads(resp.read())
    return result, round((time.perf_counter() - t0) * 1000)


def _options(mode=None, wake=None, armed=False, camera=False) -> dict:
    """Optional headers: X-Mode (baseline), X-Wake (robot names, hands-free), X-Wake-Armed,
    X-Camera (this client can send a camera frame for "imitate me")."""
    h = {"X-Camera": "1"} if camera else {}
    if mode:
        h["X-Mode"] = mode
    if wake:
        h["X-Wake"] = ",".join(wake)
        if armed:
            h["X-Wake-Armed"] = "1"
    return h


def send_audio(server: str, pcm: bytes, rate: int = RATE, mode=None, wake=None, armed=False,
               camera=False):
    """Raw 16-bit PCM -> /infer (Whisper + scheduler). Returns (result, ms)."""
    headers = {"Content-Type": "application/octet-stream", "X-Sample-Rate": str(rate),
               **_options(mode, wake, armed, camera)}
    return _post(base_url(server) + "/infer", pcm, headers)


def send_image(server: str, jpeg: bytes, request_text: str):
    """Camera frame + the request already heard ("imitate me") -> /see. Returns (result, ms)."""
    import urllib.parse
    url = base_url(server) + "/see?q=" + urllib.parse.quote(request_text or "")
    return _post(url, jpeg, {"Content-Type": "image/jpeg"})


def send_text(server: str, text: str, mode=None, wake=None, armed=False):
    """Typed command -> /infer_text (same scheduler, no Whisper). Returns (result, ms)."""
    headers = {"Content-Type": "text/plain; charset=utf-8", **_options(mode, wake, armed)}
    return _post(base_url(server) + "/infer_text", text.encode("utf-8"), headers)


def speech_segments(rate: int = RATE, cooldown_s: float = 0.8):
    """Hands-free listening: yields one int16 array per spoken phrase.

    Simple energy voice-activity detection: calibrates to the room for 1 s, starts a phrase
    after 90 ms above the threshold (keeping 300 ms before it), ends it after 800 ms of quiet
    or 6 s. After each phrase is handled, audio that piled up meanwhile (including the
    robot's own servo noise) is thrown away for cooldown_s.
    """
    import collections
    import numpy as np
    import sounddevice as sd
    frame = int(rate * 0.03)                                  # 30 ms blocks
    level = lambda b: float(np.abs(b.astype(np.int32)).mean())

    with sd.InputStream(samplerate=rate, channels=1, dtype="int16", blocksize=frame) as stream:
        background = float(np.median([level(stream.read(frame)[0]) for _ in range(33)]))
        threshold = max(150.0, 3.0 * background)
        print(f"Room calibrated: background {background:.0f}, speech threshold {threshold:.0f}")
        pre = collections.deque(maxlen=10)
        while True:
            loud = 0
            while loud < 3:                                   # wait for speech
                block = stream.read(frame)[0][:, 0]
                pre.append(block)
                loud = loud + 1 if level(block) > threshold else 0
            phrase, quiet = list(pre), 0
            pre.clear()
            while quiet < 27 and len(phrase) < 200:           # until 800 ms quiet, max 6 s
                block = stream.read(frame)[0][:, 0]
                phrase.append(block)
                quiet = quiet + 1 if level(block) <= threshold else 0
            if len(phrase) >= 15:                             # ignore clicks shorter than ~0.45 s
                yield np.concatenate(phrase)
            stale = stream.read_available + int(cooldown_s * rate)
            while stale > 0:                                  # drop what piled up while we were busy
                n = min(stale, frame * 10)
                stream.read(n)
                stale -= n
