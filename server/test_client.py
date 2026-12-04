"""
Test the server WITHOUT the ESP32: sends a WAV file exactly the way the ESP32 does.

Record a clip on your phone saying "wave your hand", then convert it:
    ffmpeg -i clip.m4a -ar 16000 -ac 1 -sample_fmt s16 clip.wav
Run:
    python test_client.py clip.wav
    python test_client.py clip.wav --url http://192.168.1.50:8000/infer
"""

import argparse
import time
import urllib.request
import wave


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("wav", help="16 kHz, mono, 16-bit WAV file")
    parser.add_argument("--url", default="http://127.0.0.1:8000/infer")
    args = parser.parse_args()

    with wave.open(args.wav, "rb") as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2:
            raise SystemExit("WAV must be mono 16-bit. Use the ffmpeg command in this file's header.")
        rate = w.getframerate()
        pcm = w.readframes(w.getnframes())

    req = urllib.request.Request(
        args.url,
        data=pcm,
        headers={"Content-Type": "application/octet-stream", "X-Sample-Rate": str(rate)},
        method="POST",
    )
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode()
    print(f"Round trip: {(time.perf_counter() - t0) * 1000:.0f} ms")
    print(body)


if __name__ == "__main__":
    main()
