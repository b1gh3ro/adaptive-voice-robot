"""
Laptop-mic mode: use the laptop's microphone instead of the INMP441.

    laptop mic -> server.py (scheduler: edge or cloud) -> actions -> ESP32 -> OLED + servos

Run (server.py must already be running in another terminal):
    python laptop_mic.py --esp 192.168.1.25                  # adaptive (the server's default)
    python laptop_mic.py --esp 192.168.1.25 --mode edge      # always-edge baseline
    python laptop_mic.py --esp 192.168.1.25 --mode cloud     # always-cloud baseline
    python laptop_mic.py --esp 192.168.1.25 --type           # type commands (noisy-room backup)
The ESP32's IP is shown on its OLED after it connects to Wi-Fi.
Server address: --server, or $env:ROBOT_SERVER (see client_common.py).
"""

import argparse
import urllib.parse
import urllib.request

from client_common import DEFAULT_SERVER, RATE, SECONDS, record, send_audio, send_text


def send_to_esp(esp: str, result: dict, total_ms: int) -> None:
    query = urllib.parse.urlencode({
        "a": ",".join(result.get("actions", [])),
        "t": result.get("transcript", "")[:60],
        "k": f"{result.get('tier', '?')} {total_ms}ms",      # shown on the OLED's bottom line
        "r": result.get("reply", "")[:42],                   # the robot "says" this first
    })
    try:
        urllib.request.urlopen(f"http://{esp}/do?{query}", timeout=5).read()
        print("Sent to ESP32.")
    except Exception as e:
        print("Could not reach the ESP32:", e, "- check the IP on the OLED and that both are on the same Wi-Fi")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--esp", help="ESP32 IP address shown on the OLED (omit to test without the ESP32)")
    parser.add_argument("--server", default=DEFAULT_SERVER)
    parser.add_argument("--mode", choices=["adaptive", "edge", "cloud"], default=None,
                        help="override the server's mode for these requests")
    parser.add_argument("--type", action="store_true",
                        help="type commands instead of speaking (backup for noisy rooms; same scheduler, no Whisper)")
    args = parser.parse_args()

    how = "Type a command and press Enter" if args.type else f"Press Enter, then speak for {SECONDS} s"
    print(f"[{(args.mode or 'adaptive').upper()}] {how}. Ctrl+C to quit.")
    while True:
        try:
            if args.type:
                text = input("\nCommand> ").strip()
                if not text:
                    continue
                result, ms = send_text(args.server, text, args.mode)
            else:
                input("\n[Enter] to talk ")
                print("Listening...")
                audio, peak = record()
                print(f"Peak level: {peak} (should be in the thousands when you speak)")
                result, ms = send_audio(args.server, audio.tobytes(), RATE, args.mode)
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return
        except Exception as e:
            print("Server problem:", e, "- check the server terminal for errors, then try again")
            continue

        model = f" via {result['cloud_model']}" if result.get("cloud_model") else ""
        print(f"Heard: {result.get('transcript')!r} -> actions {result.get('actions')}")
        print(f"Tier: {result.get('tier', '?').upper()}{model}  rule: {result.get('rule', '')}  "
              f"(edge {result.get('edge_ms', 0)} ms, cloud {result.get('cloud_ms', 0)} ms, total {ms} ms)")
        if result.get("reply"):
            print(f"Robot says: {result['reply']}")
        if args.esp:
            send_to_esp(args.esp, result, ms)


if __name__ == "__main__":
    main()
