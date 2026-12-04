"""
Test the server WITHOUT the ESP32: sends a WAV file exactly the way the ESP32 does.

Record a clip on your phone saying "wave your hand", then convert it:
    ffmpeg -i clip.m4a -ar 16000 -ac 1 -sample_fmt s16 clip.wav
Run:
    python test_client.py clip.wav
    python test_client.py clip.wav --server http://192.168.1.50:8000 --mode edge
"""

import argparse
import json

from client_common import DEFAULT_SERVER, read_wav, send_audio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("wav", help="16 kHz, mono, 16-bit WAV file")
    parser.add_argument("--server", "--url", default=DEFAULT_SERVER)
    parser.add_argument("--mode", choices=["adaptive", "edge", "cloud"], default=None)
    args = parser.parse_args()

    try:
        pcm, rate = read_wav(args.wav)
    except ValueError as e:
        raise SystemExit(f"{e}. Use the ffmpeg command in this file's header.")
    result, ms = send_audio(args.server, pcm, rate, args.mode)
    print(f"Round trip: {ms} ms")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
