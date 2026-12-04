"""
Laptop-mic mode: use the laptop's microphone instead of the INMP441.

    laptop mic -> server.py (scheduler: edge or cloud) -> actions -> ESP32 -> OLED + servos

Setup (once):
    pip install sounddevice numpy
Run (server.py must already be running in another terminal):
    python laptop_mic.py --esp 192.168.1.25
    python laptop_mic.py --esp 192.168.1.25 --mode cloud     # force a baseline for the demo
The ESP32's IP is shown on its OLED after it connects to Wi-Fi.
"""

import argparse
import json
import time
import urllib.parse
import urllib.request

import numpy as np
import sounddevice as sd

RATE = 16000
SECONDS = 2.5


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--esp", help="ESP32 IP address shown on the OLED (omit to test without the ESP32)")
    parser.add_argument("--server", default="http://192.168.1.4:8000/infer")
    parser.add_argument("--mode", choices=["adaptive", "edge", "cloud"], default=None,
                        help="override the server's mode for these requests")
    args = parser.parse_args()

    print(f"Laptop-mic mode ({args.mode or 'server default'}). Press Enter, then speak for 2.5 s. Ctrl+C to quit.")
    while True:
        input("\n[Enter] to talk ")
        print("Listening...")
        audio = sd.rec(int(SECONDS * RATE), samplerate=RATE, channels=1, dtype="int16")
        sd.wait()
        print(f"Peak level: {int(np.abs(audio).max())} (should be in the thousands when you speak)")

        headers = {"Content-Type": "application/octet-stream", "X-Sample-Rate": str(RATE)}
        if args.mode:
            headers["X-Mode"] = args.mode
        t0 = time.perf_counter()
        req = urllib.request.Request(args.server, data=audio.tobytes(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read())
        except Exception as e:
            print("Server problem:", e, "- check the server terminal for errors, then try again")
            continue
        ai_ms = (time.perf_counter() - t0) * 1000
        tier = result.get("tier", "?")
        print(f"Heard: {result.get('transcript')!r} -> actions {result.get('actions')}")
        print(f"Tier: {tier.upper()}  rule: {result.get('rule', '')}  "
              f"(edge {result.get('edge_ms', 0)} ms, cloud {result.get('cloud_ms', 0)} ms, total {ai_ms:.0f} ms)")

        if args.esp:
            query = urllib.parse.urlencode({
                "a": ",".join(result.get("actions", [])),
                "t": result.get("transcript", "")[:60],
                "k": f"{tier} {ai_ms:.0f}ms",      # shown on the OLED's bottom line
            })
            try:
                urllib.request.urlopen(f"http://{args.esp}/do?{query}", timeout=5).read()
                print(f"Sent to ESP32. Total: {(time.perf_counter() - t0) * 1000:.0f} ms")
            except Exception as e:
                print("Could not reach the ESP32:", e, "- check the IP on the OLED and that both are on the same Wi-Fi")


if __name__ == "__main__":
    main()
