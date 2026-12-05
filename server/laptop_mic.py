"""
Laptop-mic mode: use the laptop's microphone instead of the INMP441.

    laptop mic -> server.py (scheduler: edge or cloud) -> actions -> ESP32 -> OLED + servos

Run (server.py must already be running in another terminal):
    python laptop_mic.py --esp 192.168.1.25                  # press Enter, then speak
    python laptop_mic.py --esp 192.168.1.25 --listen         # hands-free: "Robo, look left"
    python laptop_mic.py --esp 192.168.1.25 --mode edge      # always-edge baseline
    python laptop_mic.py --esp 192.168.1.25 --mode cloud     # always-cloud baseline
    python laptop_mic.py --esp 192.168.1.25 --type           # type commands (noisy-room backup)
The ESP32's IP is shown on its OLED after it connects to Wi-Fi.
Server address: --server, or $env:ROBOT_SERVER (see client_common.py).

Robo says its replies out loud through the laptop speakers (Windows' built-in voice,
offline). Use --mute to keep it quiet.

Hands-free (--listen): say the robot's name with the command ("Robo, wave your hand",
"look left, robo"), or the name alone and then the command within 6 s. Speech without the
name is ignored - except "stop", which always works.
"""

import argparse
import time
import urllib.parse
import urllib.request

from client_common import (DEFAULT_SERVER, RATE, SECONDS, record, send_audio, send_text, speak,
                           speech_segments)

ARMED_SECONDS = 6      # after hearing just the name, how long to wait for the command


def send_to_esp(esp: str, params: dict) -> None:
    try:
        urllib.request.urlopen(f"http://{esp}/do?{urllib.parse.urlencode(params)}", timeout=5).read()
    except Exception as e:
        print("Could not reach the ESP32:", e, "- check the IP on the OLED and that both are on the same Wi-Fi")


def act(esp, result: dict, ms: int, talk: bool = True, wait_talk: bool = False) -> None:
    """Print what happened, send the actions (plus reply and tier) to the robot, and say the reply."""
    model = f" via {result['cloud_model']}" if result.get("cloud_model") else ""
    print(f"Heard: {result.get('transcript')!r} -> actions {result.get('actions')}")
    print(f"Tier: {result.get('tier', '?').upper()}{model}  rule: {result.get('rule', '')}  "
          f"(edge {result.get('edge_ms', 0)} ms, cloud {result.get('cloud_ms', 0)} ms, total {ms} ms)")
    if result.get("reply"):
        print(f"Robot says: {result['reply']}")
    if esp:
        send_to_esp(esp, {
            "a": ",".join(result.get("actions", [])),
            "t": result.get("transcript", "")[:60],
            "k": f"{result.get('tier', '?')} {ms}ms",       # OLED bottom line
            "r": result.get("reply", "")[:42],              # the robot "says" this first
        })
    if talk:
        speak(result.get("reply", ""), wait=wait_talk)       # out loud, while it moves


def listen_loop(args, names) -> None:
    print(f"Hands-free: say \"{names[0].title()}, look left\" (or the name, then the command). "
          f"\"Stop\" works without the name. Ctrl+C to quit.")
    armed_until = 0.0
    for audio in speech_segments():
        armed = time.time() < armed_until
        try:
            result, ms = send_audio(args.server, audio.tobytes(), RATE, args.mode,
                                    wake=names, armed=armed)
        except Exception as e:
            print("Server problem:", e)
            continue
        rule = result.get("rule", "")
        if rule == "R0-not-addressed":
            print(f"  (ignored, not addressed: {result.get('transcript')!r})")
            continue
        if rule == "R0-wake-only":
            armed_until = time.time() + ARMED_SECONDS
            print(f"\n{names[0].title()} is listening... ({ARMED_SECONDS} s)")
            if args.esp:
                send_to_esp(args.esp, {"m": "listen", "r": result.get("reply", "Yes?")})
            if not args.mute:
                speak(result.get("reply", "Yes?"), wait=True)
            continue
        armed_until = 0.0
        print()
        # wait_talk: the mic is ignored while Robo talks, so it never reacts to its own voice
        act(args.esp, result, ms, talk=not args.mute, wait_talk=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--esp", help="ESP32 IP address shown on the OLED (omit to test without the ESP32)")
    parser.add_argument("--server", default=DEFAULT_SERVER)
    parser.add_argument("--mode", choices=["adaptive", "edge", "cloud"], default=None,
                        help="override the server's mode for these requests")
    parser.add_argument("--type", action="store_true",
                        help="type commands instead of speaking (backup for noisy rooms; same scheduler, no Whisper)")
    parser.add_argument("--listen", action="store_true",
                        help="hands-free: always listening, acts only when addressed by name")
    parser.add_argument("--mute", action="store_true",
                        help="don't say the robot's replies out loud (they're spoken through the laptop by default)")
    parser.add_argument("--name", default="robo,robot,rubik",
                        help="robot name(s) for --listen, comma-separated; include common mishearings (default: robo,robot,rubik)")
    args = parser.parse_args()
    if not args.mute:
        speak("Robo is ready!")          # also starts the voice, so later replies are instant

    if args.listen:
        try:
            listen_loop(args, [n.strip() for n in args.name.split(",") if n.strip()])
        except KeyboardInterrupt:
            print("\nBye.")
        return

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
        act(args.esp, result, ms, talk=not args.mute)


if __name__ == "__main__":
    main()
